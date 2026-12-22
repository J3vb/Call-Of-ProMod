"""Field face coverings, eyewear and removable helmets. Dimensions in cm."""

from math import copysign, cos, exp, sin, tau


def _rings(g, mat, sections, deform, n=32, power=.86, band=False):
    """Wrap a profile over the face or crown. Close the brim around the rim only."""
    verts, faces = [], []

    def point(depth, cx, cy, dx, dy, a):
        u, v = cos(a), sin(a)
        return deform(cx + dx * copysign(abs(u)**power, u),
                      cy + dy * copysign(abs(v)**power, v), depth, a)

    for section in sections:
        start = len(verts)
        for i in range(n):
            verts.append(point(*section, tau * i / n))
            if start:
                a, b = start + i, start + (i + 1) % n
                faces.append((a - n, b - n, b, a))
    if band:
        last = len(verts) - n
        for i in range(n):
            j = (i + 1) % n
            faces.append((last + i, last + j, j, i))
    else:
        _caps(verts, faces, n)
    g.mesh(mat, verts, faces, smooth=True, ring_size=None if band else n)


def _caps(verts, faces, n):
    for start, step in ((0, -1), (len(verts) - n, 1)):
        center = len(verts)
        ring = verts[start:start + n]
        verts.append(tuple(sum(axis) / n for axis in zip(*ring)))
        for i in range(n):
            faces.append((start + i, start + (i + step) % n, center))


def _welt(g, mat, points, radius):
    for a, b in zip(points, points[1:]):
        g.rod(mat, a, b, radius, n=5)


def _mask(g, modern):
    g.part('Body', 'head')

    def hood(x, y, z, a):
        # Knit gathers under the cheekbones and stretches over the nose.
        front = max(0, cos(a))
        nose = front**17 * exp(-((z - 160.7) / 2.1)**2)
        cheek = exp(-((abs(y) - 5) / 2.8)**2) * front
        pull = exp(-((z - 157) / 3.8)**2) * sin(2.8 * z + .55 * abs(y) + .17 * y)
        # Diagonal tension folds from the bridge toward the lower harness.
        furrow = exp(-((z - 157.37 + .46 * abs(y)) / .66)**2)
        draw = (.73 * pull - .51 * furrow) * cheek
        jaw = exp(-((z - 154) / 3.8)**2) * front * .19
        return (x + 2.1 * nose + .75 * cheek * exp(-((z - 160) / 2)**2) + draw,
                y * (1 - jaw) + .37 * sin(a) * pull, z - max(0, 159 - z) * .17 * cos(a))

    profile = [
        (150, .5, 0, 6.7, 6.7), (152, 1, 0, 7.3, 7), (154, 1.4, 0, 8.3, 7.3),
        (155, 1, 0, 8.9, 7.4), (156, .9, 0, 8.8, 7.6), (157, .8, 0, 9.5, 7.9),
        (157.9, .7, 0, 9.7, 8), (158.6, .6, 0, 9.4, 8.1), (159.5, .5, 0, 9.8, 8.3),
        (161, .3, 0, 10.1, 8.5), (162, .1, 0, 10, 8.6), (164, -.4, 0, 10.3, 8.6),
        (167, -.4, 0, 10.8, 8.7), (170, -.4, 0, 10.4, 8.2), (174, -.6, 0, 8.1, 6.8),
        (176.7, -.5, 0, 4.3, 3.6), (177.2, -.5, 0, 1.2, 1.1)
    ]
    militia = g.kit == 'militia'
    _rings(g, 'scarf' if militia else 'glove' if modern else 'canvas', profile, hood, n=36)
    # Anchor the seams to the same fabric stations, including the stretched jaw.
    for sign in (-1, 0, 1):
        a = sign * tau / 9
        u, v = cos(a)**.86, copysign(abs(sin(a))**.86, sign)
        seam = [hood(x + rx * u, ry * v, z, a) for z, x, _, rx, ry in profile[2:10]]
        if not militia:
            _welt(g, 'canvas' if modern else 'wool', seam, .08 if sign else .105)
    g.loft('rubber' if modern else 'leather', 'z', [
        (162.4, -.4, 0, 10.8, 9.3), (166.4, -.4, 0, 11.2, 9.3)
    ], n=24)
    if militia:
        _goggles(g, 'rubber', 'black')
        _face_wrap(g)
    elif modern:
        _visor(g)
    else:
        _goggles(g)


def _visor(g, plain=False):
    # Plain keeps the frame and the lens without the two inner trims.
    def wrap(u, v, d, a):
        bridge = max(-v, 0) * .86 * exp(-.17 * u * u)
        brow = .29 * exp(-.13 * (abs(u) - 3.84)**2)
        return (d - .075 * u * u - .048 * v * v - .11 * v,
                u, 164.49 + v * (1 - .0023 * u * u) + bridge + brow - .003 * u * u)

    for mat, w, h, start, end in (
        ('rubber', 9.79, 3.69, 9.94, 13.4), ('lens', 9.12, 3.08, 13.2, 13.89)
    ) if plain else (
        ('rubber', 9.79, 3.69, 9.94, 12.79), ('polymer', 9.42, 3.4, 12.56, 13.27),
        ('black', 9.08, 3.06, 13.15, 13.49), ('lens', 8.86, 2.84, 13.4, 13.89)
    ):
        # Only the amber lens needs a continuous convex surface. The other
        # layers turn back under the rim where the next material overlaps.
        lens = mat == 'lens'
        rings = [(start, 0, 0, w * .97, h), (end - .2, 0, 0, w, h),
                 (end, 0, 0, w * .95, h * .95)]
        for scale in ((.72, .43, .22) if lens else (.81,)):
            rings.append((end, 0, 0, w * scale, h * scale))
        _rings(g, mat, rings, wrap, n=32, power=.75, band=not lens)
    for s in (-1, 1):
        g.box('glove', (6.2, s * 9.42, 164.75), (4.8, 1.52, 3.6), .41, rot=(0, 0, s * 10))
        if plain:
            continue
        g.box('polymer', (7.4, s * 10, 164.8), (1.23, .79, 3.37), .23, rot=(0, 0, s * 10))
        g.rod('black', (7.48, s * 10, 164.8), (7.48, s * 10.52, 164.8), .39, n=8)


def _goggles(g, frame='leather', trim='brass'):
    # A bronze lip, leather eye cups and two separately curved amber lenses.
    g.box(frame, (12.37, 0, 165), (1.23, 3.61, 1.38), .4)
    for s in (-1, 1):
        def cup(u, v, d, a):
            return (d - .41 * u - .05 * (u*u + v*v) - .091 * v,
                    s * (4.15 + .94 * u), 164.52 + .85 * v - .08 * u)

        for mat, start, end, w, h in (
            (frame, 6.3, 11.25, 4.9, 3.98), (trim, 10.81, 11.52, 4.45, 3.54),
            ('rubber', 11.35, 11.69, 4.22, 3.32), ('lens', 11.51, 11.98, 3.96, 3.13)
        ):
            _rings(g, mat, [(start, 0, 0, w, h), (end - .12, 0, 0, w, h),
                            (end, 0, 0, w * .96, h * .96), (end, 0, 0, w * .5, h * .5)],
                   cup, n=24, power=.94)
        g.rod(trim, (12.8, s, 165), (13.11, s, 165), .31, n=8)
        g.box(frame, (6.4, s * 9.2, 164.5), (4.7, 1.41, 3.68), .35)
        for x in (6.1, 7.9):
            g.rod(trim, (x, s * 9.99, 162.51), (x, s * 9.99, 166.45), .2, n=8)
        for z in (162.64, 166.32):
            g.rod(trim, (6, s * 9.99, z), (8, s * 9.99, z), .2, n=8)
        g.rod(trim, (4.8, s * 9.4, 164.5), (4.8, s * 10, 164.5), .36, n=8)


def _harness(g, modern):
    # Follow the cheek to a webbing chin cup. Keep this with the removable helmet.
    web = 'webbing' if modern else 'leather'
    trim = 'black' if modern else 'brass'
    for s in (-1, 1):
        g.loft(web, 'z', [
            (154, 4.88, s * 6.36, 1.05, .34), (155.6, 4.3, s * 7.08, 1.03, .39),
            (158.7, 3.54, s * 8.29, 1.07, .42), (162.2, 3.26, s * 9.01, 1.19, .45),
            (165.3, 2.3, s * 9.17, 1.21, .45)
        ], n=8, power=.37)
        g.rod(trim, (4.48, s * 7.05, 155.52), (4.48, s * 7.65, 155.52), .42, n=8)
        # Angled keeper with its tongue passing back through the buckle.
        turn = (0, 13, -s * 31)
        g.box(trim, (6.65, s * 5.85, 154.43), (2.12, .95, 2.22), .24, rot=turn)
        g.box(web, (6.65, s * 5.85, 154.43), (1.17, 1.12, 1.63), .17, rot=turn)
    g.loft(web, 'y', [
        (s * y, x, z, w, h)
        for s in (-1, 1)
        for y, x, z, w, h in sorted([
            (6.74, 4.48, 155, .8, .83), (5.82, 6.54, 154.46, .74, .82),
            (5.14, 8.3, 154, .61, .81), (3.63, 9.41, 153.7, .45, .87),
            (2, 9.81, 153.47, .45, 1.22), (.63, 9.93, 153.45, .45, 1.3)
        ], reverse=s < 0)
    ], n=8, power=.47)


def _cover(g, modern):
    # The crown, fabric panels and side rails all use the same fitting surface.
    # Stations run up from the brim. Loft the inner wall back into the crown.
    if modern:
        profile = [(164, 13.05, 11.63), (165.3, 12.86, 11.54), (168, 12.66, 11.38),
                   (171.1, 12.03, 10.97), (174.4, 10.78, 9.91), (176.7, 8.44, 7.98),
                   (178.38, 5.41, 5.39), (179.05, 2.63, 2.5), (179.28, .96, .91)]
    else:
        # Drawn steel with a flared, rolled lip, slightly lower at the nape.
        profile = [(165, 15.92, 14.56), (165.46, 15.66, 14.31), (166.82, 12.85, 11.86),
                   (167.67, 12.33, 11.47), (171.05, 11.98, 11.18), (174.5, 10.7, 10),
                   (177, 8.47, 7.6), (178.42, 5.14, 4.77), (179, 2.27, 2.13)]

    def cut(x, y, z, a):
        if modern:
            # Raised opening above the ear seals and sloping protection at the rear.
            rise = 3.46 * cos(a) + 1.53 * cos(2 * a) + 5.22 * exp(-6 * (cos(a) - .08)**4)
            fold = .083 * sin(13 * a + z * .61) * sin(6 * a - z * .14)
        else:
            rise = 2.22 * cos(a) + .36 * cos(2 * a) + .6
            fold = .034 * sin(9 * a + .15 * z)
        return x + fold * cos(a), y + fold * sin(a), z + rise * max(0, 1 - (z - 164) / 12)

    def station(row):
        z, width, depth = row
        return z, -.8, 0, width, depth

    z, width, depth = profile[0]
    inside = [(171, 10.7, 9.57), (z + 1.05, 11.32, 10.11), (z - .17, width - .42, depth - .42)]
    _rings(g, 'twill' if modern else 'steel', list(map(station, inside + profile)),
           cut, n=36, power=1)
    lip = [(-.22, -.23), (-.34, .02), (-.09, .27), (.21, .24), (.49, -.09)]
    _rings(g, 'rubber' if modern else 'black', [
        station((z + dz, width + extra, depth + extra)) for dz, extra in lip
    ], cut, n=36, power=1, band=True)

    def point(angle, course, offset=0):
        a = angle * tau / 360
        i = min(int(course), len(profile) - 2)
        p, q = profile[i:i + 2]
        h, rx, ry = [u + (v - u) * (course - i) for u, v in zip(p, q)]
        x, y, height = cut(-.8 + rx * cos(a), ry * sin(a), h, a)
        # Shift outward along the approximate normal, including the upper crown.
        slope = min(1.54, max(0, (course - 1) * .231))
        return (x + cos(a) * cos(slope) * offset, y + sin(a) * cos(slope) * offset,
                height + sin(slope) * offset)
    return point


def _panel(g, mat, point, stations, base, lift, closed=False):
    # A thin, closed strip following the shell around the temples.
    verts, faces = [], []
    for angle, bottom, top in stations:
        start = len(verts)
        for h, d in ((bottom, base), (bottom, lift), (top, lift), (top, base)):
            verts.append(point(angle, h, d))
        if start:
            for j in range(4):
                a, b = start + j, start + (j + 1) % 4
                faces.append((a - 4, b - 4, b, a))
    if closed:
        for j in range(4):
            k = (j + 1) % 4
            faces.append((start + j, start + k, k, j))
    else:
        faces.extend([(3, 2, 1, 0), tuple(range(start, start + 4))])
    g.mesh(mat, verts, faces, smooth=True)


def _fastener(g, point, angle, course, lift):
    g.rod('black', point(angle, course, lift - .31), point(angle, course, lift + .09),
          .53, n=8)
    g.rod('steel', point(angle, course, lift + .04), point(angle, course, lift + .16),
          .31, n=6)


def _rail(g, point, s):
    def patch(mat, stations, base, lift):
        _panel(g, mat, point, [(s * a, lo, hi) for a, lo, hi in stations], base, lift)

    # A slotted rail follows the temple and steps down behind the ear.
    patch('rubber', [(49, .85, 1.64), (57, .41, 2.35), (70, .36, 2.46), (80, .35, 2.43),
                     (90, .34, 2.41), (100, .4, 2.36), (110, .58, 2.43), (121, .46, 2.55),
                     (130, .35, 2.49), (137, .33, 1.95), (141, .49, 1.33)], -.3, .46)
    patch('polymer', [(51, .87, 1.63), (58, .62, 2.17), (70, .61, 2.23), (80, .61, 2.2),
                      (90, .61, 2.21), (100, .64, 2.19), (110, .73, 2.24), (121, .71, 2.32),
                      (130, .6, 2.27), (137, .56, 1.73), (139, .83, 1.41)], .28, .73)
    patch('black', [(61, .97, 1.66), (70, .89, 1.97), (80, .9, 1.95), (90, .9, 1.93),
                    (100, .9, 1.91), (110, 1, 1.94), (120, 1.04, 1.99), (125, 1.15, 1.84)],
          .57, .84)
    for a in (68, 74, 80, 86, 92, 98, 104, 110, 116, 121):
        patch('polymer', [(a - 1.16, 1.04, 1.97), (a + 1.16, 1.04, 1.97)], .72, .99)
    for a in (57, 132):
        _fastener(g, point, s * a, 1.37, .82)

    # Shell cover with stitched upper edge and a shock cord over the brow.
    patch('canvas', [(57, 2.6, 3.57), (62, 2.48, 4.26), (73, 2.46, 4.3),
                     (86, 2.43, 4.3), (98, 2.42, 4.3), (111, 2.49, 4.18), (116, 2.61, 3.62)],
          -.21, .13)
    _welt(g, 'glove', [point(s * a, h, .17) for a, h in (
        (19, .8), (19, 2), (23, 3), (27, 4), (36, 5), (57, 6), (89, 6.42),
        (120, 5.89), (138, 5), (146, 4), (151, 3), (154, 2)
    )], .14)
    _welt(g, 'rubber', [point(s * a, h, d) for a, h, d in (
        (12, 1.66, .53), (23, 1.24, .28), (32, .91, .21), (45, 1.07, .35), (57, 1.41, .98)
    )], .16)


def _earpiece(g, point, s):
    # Taper the rigid cap over the compressed rubber cushion.
    g.oval('rubber', (-1, s * 9.37, 161.32), (4.38, 2.36, 5.31), n=14, rings=7)
    g.loft('glove', 'y', [(s * y, -1, 161.32, w, h) for y, w, h in (
        (10.03, 4.18, 5.28), (11.24, 4.23, 5.21), (11.57, 4.06, 5.05)
    )], n=16, power=.86)
    g.loft('polymer', 'y', [(s * y, x, z, w, h) for y, x, z, w, h in (
        (11.45, -1, 161.37, 4.08, 5), (11.79, -1, 161.41, 4, 4.93),
        (12.68, -.94, 161.52, 3.34, 4.42), (13.01, -.89, 161.41, 2.61, 3.63)
    )], n=16, power=.73)
    g.loft('canvas', 'y', [(s * y, -.89, 161.6, w, h) for y, w, h in (
        (12.94, 2.37, 3.11), (13.23, 2.06, 2.77)
    )], n=12, power=.5)
    for x, attach in ((-4.34, 101), (2.47, 88)):
        _welt(g, 'black', [point(s * attach, 1.39, .87),
                           (x, s * 12.68, 164.5), (x, s * 12.85, 161.28)], .25)
        g.rod('rubber', (x, s * 11.63, 161.32), (x, s * 13.19, 161.32), .6, n=10)
        g.rod('steel', (x, s * 13.16, 161.32), (x, s * 13.29, 161.32), .31, n=6)
    for z in (159.95, 160.73, 161.51):
        g.box('rubber', (-1.01, s * 13.25, z), (2.31, .13, .31))
    g.rod('rubber', (-.65, 12.54 * s, 165.15), (-.65, 12.96 * s, 165.15), .42, n=8)


def _face_wrap(g):
    """Two loose turns of the scarf over the nose, open at the goggles."""
    def fold(x, y, z, a):
        front, side = cos(a), sin(a)
        nose = max(0, front) ** 9 * exp(-((z - 160) / 3.1) ** 2)
        crease = .34 * sin(1.7 * z + 2.6 * side + 1.1 * front) + .19 * sin(7 * a + .6 * z)
        drop = 1.35 * side + 1.5 * max(0, front) - .5 * front
        return x + crease * front + 1.75 * nose, y + crease * side, z + drop

    for lift, sections in ((0, [
            (149.6, .9, 0, 9.4, 9.2), (151.2, .9, 0, 10.6, 9.9), (153.4, .8, 0, 11, 9.9),
            (155.6, .6, 0, 11.1, 9.9), (157.5, .5, 0, 11, 9.9), (159, .4, 0, 10.8, 9.8),
            (160, .3, 0, 10.3, 9.3)]), (.75, [
            (152, .7, 0, 10.9, 10), (153, .7, 0, 11.8, 10.7), (154.7, .6, 0, 12, 10.7),
            (156.2, .5, 0, 11.8, 10.6), (157, .5, 0, 10.9, 9.9)])):
        _rings(g, 'scarf', sections, lambda x, y, z, a, b=lift: fold(x, y, z, a + b), n=32)


def _headwrap(g):
    """A tight scarf wrap with overlapping turns, a side knot and a loose tail."""
    def cloth(x, y, z, a):
        front, side = cos(a), sin(a)
        rise = 2.6 * max(0, front) * max(0, 1 - (z - 165) / 9) - 2.2 * max(0, -front)
        crease = .3 * sin(5 * a + .9 * z) + .21 * sin(9 * a - .7 * z)
        return x + crease * front, y + crease * side, z + rise * max(0, 1 - (z - 165) / 14)

    _rings(g, 'scarf', [
        (165.4, -.8, 0, 10.9, 9.5), (166, -.8, 0, 11.9, 10.3), (168.5, -.9, 0, 12.1, 10.5),
        (171.5, -1, 0, 11.9, 10.3), (174.4, -1.1, 0, 10.8, 9.4), (176.8, -1.2, 0, 8.6, 7.6),
        (178.4, -1.3, 0, 5.6, 5), (179, -1.3, 0, 2.2, 2)], cloth, n=36, power=1)

    # Rolled turns rake across the brow in alternating directions.
    for height, rake, tilt, size, drop in ((168.3, 1.35, .3, 1.32, 0), (170.6, -1.6, -.2, 1.2, -.35),
                                           (172.6, 1.1, .5, 1.02, -1.15)):
        def turn(x, y, z, a, height=height, rake=rake, tilt=tilt, size=size, drop=drop):
            twist = .2 * sin(6 * a + height) + .13 * sin(11 * a - height)
            swell = 1 + .16 * sin(3 * a + rake)
            section = tau * z / 8
            out = size * swell * cos(section) * .8 + twist + drop
            up = size * swell * sin(section) * 1.12
            return (-.9 + (12.1 + out) * cos(a), (10.5 + out) * sin(a),
                    height + up + rake * sin(a) + (1.7 + tilt) * cos(a))

        _rings(g, 'scarf', [(i, 0, 0, 1, 1) for i in range(8)], turn, n=36, power=1, band=True)

    g.oval('scarf', (-8.2, 9.3, 168.2), (2.5, 2, 2.2), n=12, rings=8, rot=(18, 0, 24))
    for y, x, tip, wide in ((10.4, -9.2, 151.6, 2.7), (8.4, -11.2, 156, 2.4)):
        g.loft('scarf', 'z', [
            (tip, x - 2.1, y + .9, .34, wide * 1.12), (tip + 3.5, x - 2.3, y + .8, .62, wide),
            (tip + 8, x - 1.5, y + .7, .75, wide * .86), (165, x - .5, y + .2, .9, wide * .6),
            (168, x + .6, y - .4, .8, 1.1)], n=10, power=.7)


def _band(g, point):
    """Elastic cover band with stitched loops around a plain covered helmet."""
    _panel(g, 'webbing', point, [(a, 1.35, 2.15) for a in range(-180, 180, 10)],
           -.2, .24, closed=True)
    for a in (28, 58, 92, 124, 236, 268, 302, 332):
        _panel(g, 'canvas', point, [(a + d, 1.18, 2.34) for d in (-2.6, 0, 2.6)], .12, .4)
    for s in (-1, 1):
        for a in (44, 76, 108):
            _welt(g, 'twill', [point(s * a, h, .06) for h in (2.5, 3.4, 4.4, 5.5, 6.3)], .11)


def _helmet(g, modern):
    g.part('Helmet', 'head')
    if g.kit == 'militia':
        _headwrap(g)
        return
    _harness(g, modern)
    point = _cover(g, modern)
    if modern:
        # Rear keeper, elastic loops and a recessed brow mount.
        _panel(g, 'canvas', point, [(a, .86, 2.74) for a in range(145, 216, 10)], -.3, .31)
        _panel(g, 'glove', point, [(a, 1.01, 2.59) for a in range(151, 210, 8)], .19, .51)
        _panel(g, 'polymer', point, [(a, .14, 1.81) for a in range(-14, 15, 7)], -.32, .86)
        g.box('black', (12.63, 0, 170.58), (1.11, 4.47, 3.23), .26, rot=(0, -18, 0))
        g.box('steel', (13.16, 0, 170.73), (.48, 2.65, 1.17), .12, rot=(0, -18, 0))
        headset = g.kit != 'marine'
        for s in (-1, 1):
            if headset:
                _rail(g, point, s)
                _earpiece(g, point, s)
            _panel(g, 'webbing', point, [(s * a, .65, 3.16) for a in (162, 166, 170)], .08, .68)
            _fastener(g, point, s * 157, 1.64, .5)
            _fastener(g, point, s * 10, .93, .93)
        # Paired reinforcement tapes over the crown and a short headset lead
        # on the boom side. Route it clear of the cheek resting on the stock.
        for center in (0, 180):
            for lo, hi in ((2.98, 3.99), (4, 4.96)):
                _panel(g, 'canvas', point, [(center + a, lo, hi) for a in range(-15, 16, 6)],
                       -.24, .17)
        if not headset:
            _band(g, point)
            return
        _welt(g, 'rubber', [point(165, 1.37, .82), point(149, 1.18, 1.02),
                            point(139, .53, 1.22), (-8.74, 10.74, 162),
                            (-7.15, 11.45, 160.73), (-4.2, 11.87, 160.97)], .21)
        _welt(g, 'black', [(1.37, 12.69, 160), (3.83, 12.12, 158.72),
                            (8.64, 8.55, 155.88), (12.1, 3.1, 155.31)], .32)
        g.oval('glove', (12.06, 2.86, 155.32), (1.18, 2.09, 1.13), n=12, rings=6)
    else:
        _panel(g, 'leather', point, [(a, 2.71, 3.87) for a in range(-180, 180, 10)], -.22, .39, closed=True)
        for s in (-1, 1):
            _panel(g, 'webbing', point, [(a * s, 2.47, 4.16) for a in (64, 69, 74)], .24, .49)
            _panel(g, 'webbing', point, [(a * s, 2.52, 4.06) for a in (144, 149, 154)], .24, .49)
            for h in (2.86, 3.71):
                _welt(g, 'wool', [point(s * a, h, .41) for a in range(0, 181, 10)], .072)
            for angle in (85, 126):
                _fastener(g, point, s * angle, 4.22, .11)
            for x, y, z in ((1.42, 11.82, 167.6), (3.28, 11.42, 168.28), (5.04, 10.8, 169)):
                g.rod('rubber', (x, s * (y - .64), z), (x, s * (y + .11), z), .21, n=6)
        for a in (93, 110):
            _welt(g, 'brass', [point(-a, h, .55) for h in (2.52, 4.04)], .17)
        for h in (2.52, 4.04):
            _welt(g, 'brass', [point(-a, h, .55) for a in (93, 101, 110)], .17)
        _welt(g, 'brass', [point(-a, 3.35, .59) for a in (93, 101, 113)], .15)

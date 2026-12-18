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
    g.mesh(mat, verts, faces, smooth=True)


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
        return (x + 2.1 * nose + cheek * (.6 * exp(-((z - 160) / 2)**2) + .42 * pull),
                y + .24 * sin(a) * pull, z - max(0, 159 - z) * .17 * cos(a))

    _rings(g, 'glove' if modern else 'canvas', [
        (150, .5, 0, 6.7, 6.7), (152, 1, 0, 7.3, 7), (154, 1.4, 0, 8.3, 7.3),
        (155, 1, 0, 8.9, 7.4), (156, .9, 0, 8.8, 7.6), (157, .8, 0, 9.5, 7.9),
        (157.9, .7, 0, 9.7, 8), (158.6, .6, 0, 9.4, 8.1), (159.5, .5, 0, 9.8, 8.3),
        (161, .3, 0, 10.1, 8.5), (162, .1, 0, 10, 8.6), (164, -.4, 0, 10.3, 8.6),
        (167, -.4, 0, 10.8, 8.7), (170, -.4, 0, 10.4, 8.2), (174, -.6, 0, 8.1, 6.8),
        (176.7, -.5, 0, 4.3, 3.6), (177.2, -.5, 0, 1.2, 1.1)
    ], hood, n=28)
    # Centre seam over the bridge and down to the chin.
    _welt(g, 'canvas' if modern else 'wool', [
        (9.5, 0, 153), (9.86, 0, 154.4), (9.7, 0, 155.5), (10.4, 0, 156.7),
        (10.78, 0, 157.7), (10.76, 0, 158.6), (11.85, 0, 159.5), (12.52, 0, 161)
    ], .105)
    g.loft('rubber' if modern else 'leather', 'z', [
        (162.4, -.4, 0, 10.8, 9.3), (166.4, -.4, 0, 11.2, 9.3)
    ], n=24)
    if modern:
        _visor(g)
    else:
        _goggles(g)


def _visor(g):
    def wrap(u, v, d, a):
        bridge = max(-v, 0) * .7 * exp(-.25 * u * u)
        return (d - .063 * u * u - .038 * v * v,
                u, 164.55 + v + bridge + .007 * u * u)

    for mat, w, h, start, end in (
        ('rubber', 10.2, 3.98, 9, 13.2), ('tan', 10.05, 3.64, 12.7, 13.7),
        ('black', 9.54, 3.28, 13.5, 13.9), ('lens', 9.25, 2.99, 13.6, 14.35)
    ):
        # Only the amber lens needs a continuous convex surface. The other
        # layers turn back under the rim where the next material overlaps.
        lens = mat == 'lens'
        rings = [(start, 0, 0, w * .97, h), (end - .2, 0, 0, w, h),
                 (end, 0, 0, w * .95, h * .95)]
        for scale in ((.72, .43, .22) if lens else (.81,)):
            rings.append((end, 0, 0, w * scale, h * scale))
        _rings(g, mat, rings, wrap, n=32, power=.6, band=not lens)
    for s in (-1, 1):
        g.box('glove', (6.2, s * 9.42, 164.75), (4.8, 1.52, 3.6), .41, rot=(0, 0, s * 10))
        g.box('tan', (7.4, s * 10, 164.8), (1.38, .82, 3.84), .23, rot=(0, 0, s * 10))
        g.rod('black', (7.48, s * 10, 164.8), (7.48, s * 10.52, 164.8), .39, n=8)


def _goggles(g):
    # A bronze lip, leather eye cups and two separately curved amber lenses.
    g.box('leather', (12.3, 0, 165), (1.5, 4.1, 1.84), .4)
    for s in (-1, 1):
        def cup(u, v, d, a):
            return d - .32 * u - .045 * (u*u + v*v), s * (4.54 + u), 164.48 + v + .08 * u

        for mat, start, end, w, h in (
            ('leather', 6.3, 11.25, 4.9, 3.98), ('brass', 10.81, 11.52, 4.45, 3.54),
            ('rubber', 11.35, 11.69, 4.22, 3.32), ('lens', 11.51, 11.98, 3.96, 3.13)
        ):
            _rings(g, mat, [(start, 0, 0, w, h), (end - .12, 0, 0, w, h),
                            (end, 0, 0, w * .96, h * .96), (end, 0, 0, w * .5, h * .5)],
                   cup, n=20, power=.83)
        g.rod('brass', (12.8, s, 165), (13.11, s, 165), .31, n=8)
        g.box('leather', (6.4, s * 9.2, 164.5), (4.7, 1.41, 3.68), .35)
        for x in (6.1, 7.9):
            g.rod('brass', (x, s * 9.99, 162.51), (x, s * 9.99, 166.45), .2, n=8)
        for z in (162.64, 166.32):
            g.rod('brass', (6, s * 9.99, z), (8, s * 9.99, z), .2, n=8)
        g.rod('brass', (4.8, s * 9.4, 164.5), (4.8, s * 10, 164.5), .36, n=8)


def _harness(g, modern):
    # Follow the cheek to a webbing chin cup. Keep this with the removable helmet.
    web = 'webbing' if modern else 'leather'
    trim = 'black' if modern else 'brass'
    for s in (-1, 1):
        g.loft(web, 'z', [
            (154, 4.88, s * 7.19, 1.05, .34), (155.6, 4.3, s * 7.73, 1.03, .39),
            (158.7, 3.54, s * 8.29, 1.07, .42), (162.2, 3.26, s * 9.01, 1.19, .45),
            (165.3, 2.3, s * 9.17, 1.21, .45)
        ], n=8, power=.37)
        g.rod(trim, (4.48, s * 7.76, 155.52), (4.48, s * 8.25, 155.52), .42, n=8)
        # Angled keeper with its tongue passing back through the buckle.
        turn = (0, 13, -s * 31)
        g.box(trim, (6.65, s * 6.45, 154.43), (2.12, .95, 2.22), .24, rot=turn)
        g.box(web, (6.65, s * 6.45, 154.43), (1.17, 1.12, 1.63), .17, rot=turn)
    g.loft(web, 'y', [
        (s * y, x, z, w, h)
        for s in (-1, 1)
        for y, x, z, w, h in sorted([
            (7.36, 4.48, 155, .8, .83), (6.48, 6.54, 154.46, .74, .82),
            (5.14, 8.3, 154, .61, .81), (3.63, 9.41, 153.7, .45, .87),
            (2, 9.81, 153.47, .45, 1.22), (.63, 9.93, 153.45, .45, 1.3)
        ], reverse=s < 0)
    ], n=8, power=.47)


def _helmet(g, modern):
    g.part('Helmet', 'head')
    _harness(g, modern)

    def cut(x, y, z, a):
        ear = max(0, 1 - abs(cos(a)) * 1.8) if modern else 0
        drop = 3.65 * cos(a) + 1.45 * cos(2 * a) + ear * 4
        return x, y, z + drop * max(0, 1 - (z - 164) / 12)

    brim = 11.7 if modern else 13.8
    _rings(g, 'canvas' if modern else 'steel', [
        (169, -.8, 0, 10.8, 9.7), (165.3, -.8, 0, 11.6, 10.6),
        (164, -.85, 0, brim + 1.3, brim), (164.5, -.8, 0, brim + 1.55, brim + .18),
        (166, -.8, 0, 12.8, 11.6), (169, -.8, 0, 12.5, 11.3),
        (173, -.8, 0, 11.6, 10.5), (176.5, -.8, 0, 9, 8.3),
        (178.7, -.9, 0, 5.8, 5.4), (179.5, -.9, 0, 2.4, 2.4)
    ], cut, n=32)
    _rings(g, 'rubber' if modern else 'black', [
        (164.5, -.85, 0, brim + .87, brim - .43),
        (163.8, -.85, 0, brim + 1.6, brim + .13), (164.4, -.85, 0, brim + 1.8, brim + .34),
        (164.9, -.85, 0, brim + 1.6, brim + .15)
    ], cut, band=True)
    if modern:
        # Covered rear adjustment tab and recessed brow plate.
        g.box('canvas', (-12.74, 0, 168.5), (1.84, 9.4, 5.32), .74, rot=(0, 12, 0))
        g.box('glove', (-13.59, 0, 168.5), (.7, 7.24, 3.64), .26, rot=(0, 12, 0))
        g.box('webbing', (-13.9, 0, 168.5), (.36, 1.97, 4.06), rot=(0, 12, 0))
        g.box('tan', (11.4, 0, 171.5), (1.6, 6, 5.3), .61, rot=(0, -18, 0))
        g.box('black', (12.16, 0, 171.5), (.7, 4, 3.4), .26, rot=(0, -18, 0))
        g.box('steel', (12.5, 0, 171.6), (.5, 2.5, 1.1), .16, rot=(0, -18, 0))
        for s in (-1, 1):
            for x, z in ((12.5, 170), (11.58, 173.04)):
                g.rod('black', (x - .27, s * 2.4, z), (x + .23, s * 2.4, z), .27, n=6)
            _welt(g, 'wool', [
                (11.4, s * 3.8, 169.1), (10.25, s * 3.96, 174), (7.66, s * 4, 176.53),
                (3.92, s * 3.39, 178.71), (-.9, s * 2.44, 179.56), (-5.76, s * 3.32, 178.71),
                (-9.1, s * 3.9, 176.53), (-11.96, s * 4, 172.6), (-13, s * 4, 167.7)
            ], .27)
            g.box('webbing', (-1, s * 11.15, 169.6), (10.4, 1.2, 3.6), .46, rot=(s * -10, -5, 0))
            g.box('polymer', (-1, s * 11.78, 169.6), (8.5, .68, 1.9), .25, rot=(0, -5, 0))
            for x in (-4.2, 2.2):
                g.rod('steel', (x, s * 12, 169.65), (x, s * 12.4, 169.65), .56, n=10)
            # Retention cord under the brow, running into a keeper on the side rail.
            _welt(g, 'rubber', [(3.2, s * 11.68, 170.4), (6.59, s * 9.5, 169.1),
                                (9.24, s * 7.24, 169.3), (11.88, s * 2.49, 170.06)], .18)
            for x in (-2.35, -1.02, .31):
                g.box('rubber', (x, s * 12.12, 169.6), (.76, .13, 1.04), rot=(0, -5, 0))
            # Padded communications cups and sprung yokes.
            g.oval('rubber', (-.5, s * 9.36, 161), (5.4, 2.8, 6.6), n=14, rings=7)
            g.loft('black', 'y', [(s * 10.67, -.6, 161, 4.97, 5.91),
                                  (s * 11.67, -.6, 161, 4.92, 5.83)], n=16, power=.86)
            g.loft('tan', 'y', [(s * 11.51, -.6, 161, 4.79, 5.71),
                                (s * 12.23, -.6, 161, 4.69, 5.63),
                                (s * 13.41, -.6, 161, 3.21, 4.35),
                                (s * 13.77, -.6, 161, 2.31, 3.29)], n=16, power=.82)
            for x in (-3.7, 2.7):
                g.rod('steel', (x * .45, s * 12, 169.5), (x, s * 13.2, 161), .33, n=6)
                g.rod('black', (x, s * 12.4, 161), (x, s * 13.9, 161), .73, n=10)
            g.box('polymer', (-.6, s * 13.75, 161), (3.4, 1, 4.9), .44)
            for z in (159.73, 160.54, 161.35, 162.16):
                g.box('rubber', (-.6, s * 14.24, z), (2.12, .23, .36))
            for z in (157.2, 164.8):
                g.rod('black', (-.6, s * 13, z), (-.6, s * 13.73, z), .31, n=6)
        g.rod('black', (1, 13.1, 160), (9, 9, 155.3), .34, n=8)
        g.rod('black', (9, 9, 155.3), (12, 3, 155), .34, n=8)
        g.oval('glove', (12, 2.8, 155), (1.36, 2.23, 1.27), n=12, rings=6)
    else:
        _rings(g, 'leather', [
            (167, -.8, 0, 12.37, 11.21), (167, -.8, 0, 13, 11.9),
            (169.4, -.8, 0, 12.8, 11.7), (169.4, -.8, 0, 12.13, 11.03)
        ], cut, band=True)
        for s in (-1, 1):
            # Helmet band buckle, slotted pin and sizing holes.
            g.box('leather', (-3, s * 11.69, 166.45), (3.8, .91, 2.82), .32,
                  rot=(0, -9, s * 8))
            for x, y, z in ((-4.34, 11.99, 166.17), (-1.71, 12.37, 166.63)):
                g.rod('brass', (x, s * y, z - 1.53), (x, s * y, z + 1.53), .18, n=6)
            for dz in (-1.41, 1.41):
                g.rod('brass', (-4.34, s * 11.99, 166.17 + dz),
                      (-1.71, s * 12.37, 166.63 + dz), .18, n=6)
            g.rod('brass', (-4.51, s * 11.99, 166.17), (-1.4, s * 12.37, 166.63), .14, n=6)
            for x, y, z in ((1.42, 11.82, 167.6), (3.28, 11.42, 168.28), (5.04, 10.8, 169)):
                g.rod('rubber', (x, s * (y - .64), z), (x, s * (y + .11), z), .21, n=6)
            g.rod('brass', (-1, s * 11, 167), (-1, s * 12, 167), .73, n=12)
            g.rod('black', (-1, s * 10, 171), (-1, s * 11.4, 171), .86, n=16)
            g.rod('rubber', (-1, s * 11.3, 171), (-1, s * 11.54, 171), .59, n=12)

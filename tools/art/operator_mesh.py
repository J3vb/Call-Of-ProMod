"""Field operator in centimetres. The mask, jacket and trousers deform independently
of the detachable load carrier, helmet and field gear.
"""

from math import copysign, cos, exp, sin, tau


def _curve(t, power):
    return copysign(abs(t) ** power, t)


def _drape(angle, height, phase):
    """Bias folds across the grain and break up the silhouette at compression."""
    return (
        .24 * sin(7 * angle + .17 * height + phase)
        + .16 * sin(4 * angle - .2 * height - phase)
        + .10 * sin(9 * angle - .16 * height + phase)
    )


def _transition(height, levels):
    """Interpolate the closest two bone anchors along a garment."""
    lower_z, lower = levels[0]
    if height <= lower_z:
        return {lower: 1.0}
    for upper_z, upper in levels[1:]:
        if height < upper_z:
            t = (height - lower_z) / (upper_z - lower_z)
            return {lower: 1.0 - t, upper: t}
        lower_z, lower = upper_z, upper
    return {lower: 1.0}


def _welt(g, mat, points, radius=.14):
    for a, b in zip(points, points[1:]):
        g.rod(mat, a, b, radius, n=6)


def _shell(g, mat, sections, deform, n=24, power=.86):
    """Loft horizontal rings, then sculpt their surface and hem."""
    verts, faces = [], []
    for z, cx, cy, dx, dy in sections:
        for i in range(n):
            angle = tau * i / n
            x = cx + dx * _curve(cos(angle), power)
            y = cy + dy * _curve(sin(angle), power)
            verts.append(deform(x, y, z, angle))
    for j in range(0, len(verts) - n, n):
        for i in range(n):
            a, b = j + i, j + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    for start, direction in ((0, -1), (len(verts) - n, 1)):
        ring = verts[start:start + n]
        center = len(verts)
        verts.append(tuple(sum(axis) / n for axis in zip(*ring)))
        for i in range(n):
            faces.append((start + i, start + (i + direction) % n, center))
    g.mesh(mat, verts, faces, smooth=True)


def _boot(g, s, side, modern):
    y = 12 * s
    upper = 'webbing' if modern else 'leather'
    base = 'polymer' if modern else 'rubber'
    # Keep the sole rigid and let the leather shaft bend up into the trouser cuff.
    g.part('Body', lambda x, v, z: _transition(z, [(8, 'foot_' + side), (17, 'calf_' + side)]))

    def mold(x, v, z, angle):
        # Toes splay slightly outward. Heel and arch are slimmer than the toe box.
        width = .77 + .22 * min(1, max(0, (x + 5) / 17))
        return x, y + v * width + s * x * .085, z + max(0, x - 18) * .28

    _shell(g, 'rubber', [
        (.55, 7, 0, 14.9, 6), (1.2, 7, 0, 15.3, 6.4),
        (3.4, 7, 0, 15.3, 6.4), (3.8, 7, 0, 15, 6.2)
    ], mold, 20, .58)
    for x in (-5.5, -2, 7, 10.5, 14, 17.5):
        g.box('rubber', (x, y + s * x * .085, .7), (2.5, 9.5 if x < 1 else 11.6, 1.4), .2)
    _shell(g, upper, [
        (3.6, 7, 0, 14.9, 6.2), (5, 7, 0, 14.8, 6.1), (6.6, 6.8, 0, 14.2, 6),
        (7.5, 6, 0, 12.5, 5.9), (8.5, 3.9, 0, 10.5, 5.8), (10, 2.1, 0, 8.6, 5.7),
        (12, .5, 0, 7, 5.9), (15, 0, 0, 6.6, 6.4), (18, 0, 0, 6.9, 6.7),
        (20, 0, 0, 6.8, 6.6)
    ], mold, 20, .68)
    _shell(g, base, [
        (3.4, 7, 0, 15.2, 6.3), (4.4, 7, 0, 15.1, 6.4),
        (5, 7, 0, 14.9, 6.2)
    ], lambda x, v, z, a: mold(x, v, z + max(0, z - 4.4) * max(x - 13, 0) * .26, a), 20, .6)
    g.loft(base, 'z', [(17, -.3, y, 7.1, 5.9), (19, -.3, y, 7.5, 6.2),
                       (20.6, -.3, y, 7.2, 6.1), (21, -.3, y, 6.8, 5.7)], n=16)
    g.loft(base, 'z', [(7.6, 13, y + s, 2.2, 3), (10, 9.8, y + s, 2, 3.6),
                       (13, 6.2, y + s * .55, 1.8, 3.4), (19, 6, y, 1.1, 3)], n=12, power=.56)
    for k in (-1, 1):
        _welt(g, base, [(-6, y + k * 3, 5), (1, y + k * 4.93, 7.8),
                        (6, y + k * 4.15 + s * .5, 11), (8, y + k * 3.25 + s * .6, 12.5)], .29)
    last = []
    for x, z in ((13.5, 8.3), (11.4, 10), (9.1, 11.8), (7.4, 13.7), (7.1, 15.7), (7, 17.7)):
        pair = [(x, y + s * x * .08 + k * 2.9, z) for k in (-1, 1)]
        for i, (a, v, h) in enumerate(pair):
            g.rod('steel', (a - 1.6, v, h - 1.3), (a, v, h), .48, n=8)
            if last:
                g.rod('glove', last[1 - i], pair[i], .19, n=6)
        last = pair


def _leg(g, s, side, modern):
    y = 11 * s
    cloth = 'twill' if modern else 'wool'
    thigh, calf = 'thigh_' + side, 'calf_' + side

    def leg_weights(x, v, z):
        if z > 80:
            return _transition(z, [(81, thigh), (98, 'pelvis')])
        return _transition(z, [(44, calf), (58, thigh)])

    def trouser(x, v, z, a):
        wave = _drape(a, z, s) + .42 * sin(a * 2 + z * 1.24) * exp(-((z - 51) / 13) ** 2)
        h = sin(a * 2 + z * .08 + s) + .4 * cos(3 * a + s)
        return x + wave * cos(a), v + wave * sin(a), z + h

    g.part('Body', leg_weights)
    # Off-axis folds at the boot top and either side of the knee.
    profile = [
        (17, 0, 5.4, 5), (19.8, 0, 6.4, 5.9), (21.5, -.8, 8, 7.4),
        (23.2, -.6, 8.3, 7.6), (24.4, -.4, 7.4, 6.7), (26.3, -.7, 8.2, 7.1),
        (27.8, -.5, 7.4, 6.9), (31, -.4, 8.2, 7), (36, -.1, 8.6, 7.3),
        (39, .2, 8.3, 7.2), (42, .6, 7.4, 6.8), (44, 1, 8, 7.4),
        (46, 1.2, 7.6, 6.8), (48, 1.8, 8.2, 7.3), (51, 2, 8, 7.4),
        (54, 2.1, 8.2, 7.4), (56, 1.7, 7.6, 7.2), (57.6, 1.4, 8.4, 7.7),
        (59, 1, 8.1, 7.4), (61, .8, 9, 8), (65, .6, 9.3, 8.4),
        (70, .4, 10.3, 8.9), (77, .2, 11.1, 9.3), (80, 0, 11.6, 9.6),
        (82.5, -.3, 11, 9.3), (85, -.6, 12, 9.8), (89, -.8, 12.5, 9.7),
        (93, -.8, 12, 9), (97, -.5, 10, 7.5)
    ]
    _shell(g, cloth, [(z, x, s * (12.7 - z * .032), dx, dy) for z, x, dx, dy in profile],
           trouser, n=22)
    # Raised outer seams follow the same fold function as the cloth.
    for run in (profile[2:10], profile[11:22], profile[22:]):
        _welt(g, cloth, [trouser(x, s * (12.7 - z * .032 + dy), z, s * tau / 4)
                         for z, x, dx, dy in run], .22)
    if modern:
        for z, x in ((43, .9), (58.5, 1.2)):
            g.loft('canvas', 'z', [(z + h, x, y, 8.7, 7.9) for h in (-1.6, 1.6)], n=16)
        g.loft('canvas', 'x', [(6, y, 51, 6.7, 9.8), (8, y, 51, 7, 10.7),
                               (10.4, y, 51, 5.6, 8.1), (11.8, y, 51, 3, 4)], power=.57)
        g.loft('tan', 'x', [(9.3, y, 51, 5.5, 7.5), (11.3, y, 51, 5.6, 6.5),
                            (12.5, y, 51, 4.1, 4.7), (13, y, 51, 2, 2.8)], power=.67)
        for z in (48.5, 51, 53.5):
            g.box('polymer', (12.8 - abs(z - 51) * .07, y, z), (.5, 5, .76), .14)
    if modern or s > 0:
        g.part('Body', thigh)
        pocket = 'canvas' if modern else 'wool'
        y_out = s * 20.5
        g.loft(pocket, 'z', [(63.5, .7, y_out, 5.8, 1.8), (65, .7, y_out, 6.8, 2.4),
                             (75.5, 1, y_out, 7.5, 2.2), (78, 1, y_out, 7, 1.7)], power=.42)
        g.box(cloth, (1, s * 22.65, 75.4), (14.2, 1.4, 5.4), .55)
        for x in (-2.4, 4.4):
            g.box(pocket, (x, s * 22.68, 69), (1.7, 1, 8.5), .32)
        g.box(pocket, (1, s * 23.45, 74.4), (3, .48, 3.6), .18)
        g.rod('black', (1, s * 23.4, 74.7), (1, s * 23.95, 74.7), .65)
    _boot(g, s, side, modern)


def _backbone(x, y, z):
    return _transition(z, [(97, 'pelvis'), (106, 'spine_01'), (121, 'spine_02'), (136, 'spine_03')])


def _jacket(g, modern):
    g.part('Body', _backbone)
    cloth = 'twill' if modern else 'wool'

    def field_coat(x, y, z, a):
        r = _drape(a, z, 0)
        return x + r * cos(a), y + r * sin(a), z + .7 * sin(2 * a + z * .15)

    profile = [
        (84, -1.4, 10.6, 16), (87, -1.3, 12.5, 18), (92, -1.2, 13, 18.4),
        (95, -.8, 12.5, 18), (98, -.2, 11.5, 16.8), (103, 0, 11.2, 16.1),
        (105, 0, 12, 16.8), (107, 0, 12.5, 17.4), (109, 0, 11, 16.8),
        (112, -.3, 11.8, 17), (117, -.5, 11.7, 17.4), (124, -.5, 12.2, 18),
        (131, -.1, 12.6, 18.7), (136, .1, 12.6, 19.5), (140, 0, 11.7, 21.1),
        (143, 0, 10.2, 20.2), (145, -.1, 9.4, 16.6), (147, -.4, 8.7, 12.8),
        (149, -.6, 7.8, 9)
    ]
    _shell(g, cloth, [(z, x, 0, dx, dy) for z, x, dx, dy in profile], field_coat, n=28)
    g.loft(cloth, 'z', [(z, x + dx, 0, .7, 1.9) for z, x, dx, dy in profile[5:]],
           n=8, power=.52)
    for z in (111, 121, 131, 141):
        x = 12 if z == 131 else 11.3
        g.rod('black', (x, 0, z), (x + 1.6, 0, z), .75, n=10)
    if not modern:
        for s in (-1, 1):
            g.loft('wool', 'z', [(117, 10.74, s * 8.6, 1.5, 4.67),
                                 (119, 10.84, s * 8.6, 1.91, 6.04),
                                 (128, 11.4, s * 8.6, 1.55, 6.1)], n=14, power=.41)
            g.box('wool', (12.84, s * 8.6, 126.67), (1.47, 11.96, 3.92), .54)
            g.rod('brass', (13.19, s * 8.6, 126), (13.82, s * 8.6, 126), .66, n=10)

    g.part('Body', 'pelvis')
    belt = 'canvas' if modern else 'leather'
    g.loft(belt, 'z', [(97, -.4, 0, 13.3, 18.1), (103, -.3, 0, 12.7, 17.6)],
           n=28, power=.77)
    for a in (.6, 1.35, 2.4, 3.88, 4.93, 5.68):
        g.box(cloth, (13 * cos(a), 18 * sin(a), 100), (1.8, 2.8, 7.4), .4,
              rot=(0, 0, a * 360 / tau))
    g.box('steel' if modern else 'brass', (13.1, 0, 100), (1.2, 8, 5.4), .48)
    g.box('rubber' if modern else 'leather', (13.7, 0, 100), (.6, 5.9, 3.6), .22)
    g.box('edge', (14, -1.5, 100), (.45, 3.3, 1), .16)

    # Neck gaiter with a dipped front edge.
    g.part('Body', lambda x, y, z: _transition(z, [(144, 'spine_03'), (150, 'neck_01'), (157, 'head')]))
    _shell(g, 'canvas' if modern else 'wool', [
        (144, 0, 0, 9.4, 11), (146.5, 0, 0, 10, 11.6), (148, 0, 0, 9.2, 10.8),
        (149.2, .4, 0, 9.8, 11.2), (151, .3, 0, 8.8, 10), (152.8, .6, 0, 9.1, 9.8),
        (155, 0, 0, 7.7, 8.3), (157, 0, 0, 7.5, 7.8)
    ], lambda x, y, z, a: (x, y, z - 1.8 * cos(a) + .7 * sin(a * 3 + z * .2)))


def _mask(g, modern):
    g.part('Body', 'head')

    def hood(x, y, z, a):
        # Fabric breaks over the nose and pulls from the cheek to the chin.
        nose = max(0, cos(a)) ** 16 * exp(-((z - 160.7) / 2.4) ** 2)
        return x + 2.2 * nose, y, z - max(0, 159 - z) * .17 * cos(a)

    _shell(g, 'glove' if modern else 'canvas', [
        (150, .5, 0, 6.7, 6.7), (152, 1, 0, 7.3, 7), (154, 1.4, 0, 8.3, 7.3),
        (155, 1, 0, 8.9, 7.4), (157, .8, 0, 9.5, 7.9), (159.5, .5, 0, 9.8, 8.3),
        (161, .3, 0, 10.1, 8.5), (162, .1, 0, 10, 8.6), (164, -.4, 0, 10.3, 8.6),
        (167, -.4, 0, 10.8, 8.7), (170, -.4, 0, 10.4, 8.2), (174, -.6, 0, 8.1, 6.8),
        (176.7, -.5, 0, 4.3, 3.6), (177.2, -.5, 0, 1.2, 1.1)
    ], hood, n=32)
    for s in (-1, 1):
        for i in range(3):
            y = s * (1.3 + i * 1.28)
            for z in (155, 156.3, 157.6):
                x = 10.1 - .055 * y * y + .14 * (z - 155)
                g.rod('rubber', (x - 1, y, z), (x + .25, y, z), .33, n=6)
        g.rod('rubber', (9.5, s * 4.6, 157), (5, s * 6.9, 153), .14, n=6)

    # A wrapped one-piece visor on the modern kit and twin leather cups on the older kit.
    g.loft('rubber' if modern else 'leather', 'z', [
        (162.4, -.4, 0, 10.8, 9.3), (166.4, -.4, 0, 11.2, 9.3)
    ], n=24)
    if modern:
        for mat, w, h, start, end in (
            ('rubber', 10.2, 4.15, 9, 13.2), ('tan', 10.05, 3.85, 12.7, 13.7),
            ('black', 9.54, 3.32, 13.5, 13.9), ('lens', 9.25, 3.07, 13.6, 14.35)
        ):
            def visor(x, y, z, a):
                # The bottom rim lifts to form the nose bridge.
                return z - .061 * x * x - .03 * y * y, x, 164.55 + y + max(-y, 0) * .7 * exp(-.25 * x * x)
            _shell(g, mat, [(start, 0, 0, w * .97, h), (end - .2, 0, 0, w, h),
                            (end, 0, 0, w * .95, h * .95), (end, 0, 0, w * .72, h * .72),
                            (end, 0, 0, w * .43, h * .43), (end, 0, 0, w * .22, h * .22)],
                   visor, n=36, power=.6)
    else:
        g.box('leather', (12.2, 0, 165), (1.5, 5, 2), .4)
        for s in (-1, 1):
            for mat, a, b, w, h in (
                ('leather', 6, 11.7, 5.2, 4.1), ('brass', 11.4, 12.1, 4.6, 3.65),
                ('rubber', 11.9, 12.35, 4.35, 3.48), ('lens', 12.2, 12.85, 4.05, 3.2)
            ):
                g.loft(mat, 'x', [(a, s * 4.86, 164.5, w, h), (b, s * 4.72, 164.5, w, h),
                                  (b + .18, s * 4.72, 164.5, w * .95, h * .94)], power=.78, n=20)


def _helmet(g, modern):
    g.part('Helmet', 'head')

    def cut(x, y, z, a):
        ear = max(0, 1 - abs(cos(a)) * 1.8) if modern else 0
        drop = 3.65 * cos(a) + 1.45 * cos(2 * a) + ear * 4
        return x, y, z + drop * max(0, 1 - (z - 164) / 12)

    brim = 11.7 if modern else 13.8
    _shell(g, 'canvas' if modern else 'steel', [
        (164, -.85, 0, brim + 1.3, brim), (164.5, -.8, 0, brim + 1.55, brim + .18),
        (166, -.8, 0, 12.8, 11.6), (169, -.8, 0, 12.5, 11.3),
        (173, -.8, 0, 11.6, 10.5), (176.5, -.8, 0, 9, 8.3),
        (178.7, -.9, 0, 5.8, 5.4), (179.5, -.9, 0, 2.4, 2.4)
    ], cut, n=32)
    _shell(g, 'rubber' if modern else 'black', [
        (163.8, -.85, 0, brim + 1.6, brim + .13), (164.4, -.85, 0, brim + 1.8, brim + .34),
        (164.9, -.85, 0, brim + 1.6, brim + .15)
    ], cut, n=32)
    if modern:
        g.box('tan', (11.4, 0, 171.5), (1.6, 6, 5.3), .61, rot=(0, -18, 0))
        g.box('black', (12.16, 0, 171.5), (.7, 4, 3.4), .26, rot=(0, -18, 0))
        g.box('steel', (12.5, 0, 171.6), (.5, 2.5, 1.1), .16, rot=(0, -18, 0))
        for s in (-1, 1):
            _welt(g, 'wool', [
                (11.4, s * 3.8, 169.1), (10.25, s * 3.96, 174), (7.66, s * 4, 176.53),
                (3.92, s * 3.39, 178.71), (-.9, s * 2.44, 179.56), (-5.76, s * 3.32, 178.71),
                (-9.1, s * 3.9, 176.53), (-11.96, s * 4, 172.6), (-13, s * 4, 167.7)
            ], .27)
            g.box('webbing', (-1, s * 11.15, 169.6), (10.4, 1.2, 3.6), .46, rot=(s * -10, -5, 0))
            g.box('polymer', (-1, s * 11.78, 169.6), (8.5, .68, 1.9), .25, rot=(0, -5, 0))
            for x in (-4.2, 2.2):
                g.rod('steel', (x, s * 12, 169.65), (x, s * 12.4, 169.65), .56, n=10)
            # Padded communications cups and sprung yokes.
            g.oval('rubber', (-.5, s * 9.36, 161), (5.4, 2.8, 6.6), n=16, rings=8)
            g.oval('tan', (-.6, s * 11.35, 161), (4.72, 2.63, 5.62), n=16, rings=8)
            for x in (-3.7, 2.7):
                g.rod('steel', (x * .45, s * 12, 169.5), (x, s * 13.2, 161), .33, n=8)
                g.rod('black', (x, s * 12.4, 161), (x, s * 13.9, 161), .73, n=10)
            g.box('polymer', (-.6, s * 13.75, 161), (3.4, 1, 4.9), .44)
        g.rod('black', (1, 13.1, 160), (9, 9, 155.3), .34, n=8)
        g.rod('black', (9, 9, 155.3), (12, 3, 155), .34, n=8)
        g.oval('glove', (12, 2.8, 155), (1.36, 2.23, 1.27), n=12, rings=6)
    else:
        _shell(g, 'leather', [(167, -.8, 0, 13, 11.9), (169.4, -.8, 0, 12.8, 11.7)], cut, n=32)
        for s in (-1, 1):
            g.box('leather', (2, s * 8.7, 158), (3, .92, 11.4), .28, rot=(-s * 18, -12, 0))
            g.rod('brass', (-1, s * 11, 167), (-1, s * 12, 167), .73, n=12)
            g.rod('black', (-1, s * 10, 171), (-1, s * 11.4, 171), .86, n=16)
            g.rod('rubber', (-1, s * 11.3, 171), (-1, s * 11.54, 171), .59, n=12)


def _carrier(g, modern):
    g.part('Vest', _backbone)
    strap = 'webbing' if modern else 'leather'
    hardware = 'polymer' if modern else 'brass'
    if modern:
        # Side wrap and shaped inserts over chest and back.
        g.loft('canvas', 'z', [(109, 0, 0, 13.2, 19.2), (112, 0, 0, 13.8, 19.8),
                               (124, 0, 0, 14, 20.2), (126, 0, 0, 13, 19.8)],
               n=24, power=.76)
        for z in (113, 118, 123):
            g.loft('webbing', 'z', [(z - 1.1, 0, 0, 14, 20.5), (z + 1.1, 0, 0, 14, 20.5)],
                   n=24, power=.76)
        for sign in (-1, 1):
            g.loft('canvas', 'z', [
                (109, sign * 11, 0, 3.9, 14), (111, sign * 11, 0, 4.7, 15.6),
                (127, sign * 11, 0, 5, 15.7), (134, sign * 11, 0, 4.6, 12.7),
                (139, sign * 10, 0, 4.1, 10.7)
            ], n=20, power=.49)
            for i, z in enumerate((113, 117, 121, 125, 129)):
                g.box('wool', (sign * 15.75, 0, z), (.76, 26 - i * .53, 2.4), .22)
            for y in range(-10, 11, 5):
                g.box('canvas', (sign * 16.09, y, 120.5), (.36, .86, 19.4), .11)
        g.box('glove', (15.25, 0, 134), (1.55, 17.8, 5.3), .66, rot=(0, -8, 0))
        g.box('webbing', (16.15, 2.8, 134), (.54, 9.8, 3.5), .21, rot=(0, -8, 0))
        g.box('rubber', (16.1, -6.25, 134), (.58, 2.75, 3.41), .22)
        g.rod('steel', (16, -6.25, 134), (16.6, -6.25, 134), .68, n=10)

    for s in (-1, 1):
        for front in (-1, 1):
            # Follow the shoulder from the chest panel over the deltoid.
            g.loft(strap, 'z', [
                (101, front * 10, s * 10, 1.4, 2.5), (113, front * 10.9, s * 10, 1.3, 2.4),
                (127, front * 11, s * 10, 1.3, 2.6), (137, front * 11, s * 10.2, 1.5, 2.65),
                (143, front * 9.2, s * 11.6, 1.64, 2.76), (146, front * 6.4, s * 12, 2, 2.76),
                (148, front * 3.5, s * 12, 3.75, 2.72), (148.7, front * 1.4, s * 12, 1.8, 2.4)
            ], n=10, power=.47)
        x, z = (11.4, 141) if modern else (12.55, 130)
        g.box(hardware, (x, s * 11, z), (1.56, 6.1, 5.44), .56, rot=(0, -15 if modern else 0, 0))
        g.box(strap, (x + .85, s * 11, z), (.69, 4.46, 2.87), .28)
        if not modern:
            for h in (121, 124, 127):
                g.rod('black', (12, s * 10, h), (12.52, s * 10, h), .32, n=8)


def _pouch(g, x, y, z, width, height, modern):
    mat = 'wool' if modern else 'leather'
    flap = 'webbing' if modern else 'leather'
    s = 1 if x > 0 else -1
    half = width / 2
    g.loft(mat, 'z', [
        (z, x, y, 2.7, half - .45), (z + .9, x, y, 3.6, half),
        (z + height - .9, x, y, 3.5, half), (z + height, x, y, 2.96, half - .3)
    ], n=12, power=.42)
    g.box(flap, (x + 3.4 * s, y, z + height - 2), (1.43, width - .14, 5.3), .55)
    g.box(mat, (x + 4.03 * s, y, z + height - 5), (1, 2.66, 4.15), .29)
    if modern:
        g.box('polymer', (x + 4.54 * s, y, z + height - 5.4), (.68, 3.2, 2.2), .21)
    else:
        g.rod('brass', (x + 4 * s, y, z + height - 5.6),
              (x + 4.84 * s, y, z + height - 5.6), .6, n=10)


def _gear(g, modern):
    g.part('Gear', _backbone)
    if modern:
        for i in (-1, 0, 1):
            _pouch(g, 18.4, i * 8.82, 109.9, 8.58, 16.4 + i * .52, True)
        _pouch(g, -17.9, 7, 111.5, 12.35, 18.6, True)
        _pouch(g, -17.9, -6.5, 111.5, 12.35, 18.6, True)
        g.box('polymer', (-8, 18, 123), (7.4, 6.2, 16), .75)
        g.box('canvas', (-8, 18, 118.4), (8.5, 7.3, 11), .93)
        g.rod('black', (-8, 18, 130), (-8, 18, 134), 1.45)
        g.rod('rubber', (-8, 18, 133), (-11, 19, 151), .6, n=8, end_radius=.31)
    else:
        g.part('Gear', 'pelvis')
        for s in (-1, 1):
            for i in (0, 1):
                _pouch(g, 14 - 3.9 * i, s * (6.6 + 7.4 * i), 96, 7.2, 12.7, False)
        _pouch(g, -15.1, 0, 93, 19.7, 14.8, False)
        g.part('Gear', 'spine_03')
        g.loft('wool', 'y', [(-17, -16.8, 132, 4.2, 4), (-15.5, -16.8, 132, 6, 5.9),
                             (0, -16.8, 132, 5.8, 5.6), (15.5, -16.8, 132, 6, 5.9),
                             (17, -16.8, 132, 4.2, 4)], n=20)
        for s in (-1, 1):
            g.rod('leather', (-16.8, s * 8, 132), (-16.8, s * 11, 132), 6.21, n=20)
            g.rod('canvas', (-16.8, s * 16, 132), (-16.8, s * 17.24, 132), 2.64, n=16)


def build(g, modern: bool):
    for s, side in ((1, 'l'), (-1, 'r')):
        _leg(g, s, side, modern)
    _jacket(g, modern)
    _mask(g, modern)
    _helmet(g, modern)
    _carrier(g, modern)
    _gear(g, modern)

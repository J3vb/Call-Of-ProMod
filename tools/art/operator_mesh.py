"""Field operator in centimetres. The mask, jacket and trousers deform independently
of the detachable load carrier, helmet and field gear.
"""

from math import copysign, cos, exp, sin, tau

from headgear import _mask, _helmet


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
    """Run continuous piping along the longest axis without interior caps."""
    axis = max(range(3), key=lambda k: abs(points[-1][k] - points[0][k]))
    sections = [(p[axis], *(v for i, v in enumerate(p) if i != axis), radius, radius)
                for p in points]
    g.loft(mat, 'xyz'[axis], sections, n=5 if radius < .4 else 6)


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
        g.loft('rubber', 'z', [(z, x, y + s * x * .085, 1.36, 5 if x < 1 else 6)
                              for z in (0, 1.44)], n=8, power=.31)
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
                       (20.6, -.3, y, 7.2, 6.1), (21, -.3, y, 6.8, 5.7)], n=12)
    g.loft('canvas' if modern else 'leather', 'z', [
        (7.4, 13, y + s, 2.2, 3.4), (10, 9.8, y + s, 1.6, 3.6),
        (13, 6.2, y + s * .55, 1.26, 3.4), (19, 5.8, y, 1.1, 3)
    ], n=10, power=.56)
    # Reinforced heel and contrasting lip at the top of the outsole.
    g.loft(base, 'z', [(4.2, -4.7, y, 3.24, 4.93), (8.4, -4.2, y, 2.94, 4.2),
                       (11.4, -4.1, y, 2.63, 3.9)], n=10, power=.61)
    _shell(g, 'rubber' if modern else 'webbing', [
        (3.5, 7, 0, 15.26, 6.42), (3.97, 7, 0, 15.19, 6.46)
    ], mold, 20, .58)
    for k in (-1, 1):
        _welt(g, base, [(-6, y + k * 3 - s * .45, 5), (1, y + k * 4.93, 7.8),
                        (6, y + k * 4.15 + s * .5, 11), (8, y + k * 3.25 + s * .6, 12.5)], .39)
    last = []
    for x, z in ((15.1, 8.2), (12.27, 10), (9.4, 11.8), (7.95, 13.7), (7.66, 15.7), (7.5, 17.7)):
        pair = [(x, y + s * x * .08 + k * 2.57, z) for k in (-1, 1)]
        for i, (a, v, h) in enumerate(pair):
            g.rod('steel' if modern else 'brass', (a - 1.65, v, h - 1.3), (a, v, h), .49, n=6)
            if last:
                g.rod('webbing' if modern else 'black', last[1 - i], pair[i], .25, n=5)
        last = pair
    g.loft('webbing' if modern else 'leather', 'z', [
        (17.95, 0, y, 7.57, 6.45), (20.3, 0, y, 7.57, 6.45)
    ], n=16, power=.81)
    g.box(base if modern else 'brass', (6.34, y + s * 4, 19.1),
          (1.22, 3.28, 2.76), .28, rot=(0, 0, 38 * s))


def _cargo(g, s, modern):
    """Shape the bellows and fastening around the outer quad."""
    flap = 'twill' if modern else 'wool'
    fabric = 'canvas' if modern else 'wool'
    strap = 'webbing' if modern else 'leather'

    def wrap(x, depth, z, angle):
        radius = depth - .044 * x * x + .21 * cos(2 * angle + z)
        return (.6 + .93 * x + .37 * radius, s * (10.4 + .93 * radius - .37 * x),
                z + .095 * x + .29 * sin(.55 * x))

    _shell(g, fabric, [
        (63.8, 0, 9.2, 6, 1.68), (64.9, 0, 9.45, 7.3, 2.85),
        (67, 0, 9.3, 7.6, 2.53), (71, 0, 9.2, 7.3, 2.47),
        (77.8, 0, 9.1, 7.7, 2.42), (79.6, 0, 9.05, 7.4, 1.72)
    ], wrap, n=12, power=.46)
    _shell(g, flap, [
        (73.3, 0, 12.1, 6.3, .7), (74.7, 0, 12, 7.56, .9),
        (78.6, 0, 11.6, 7.8, .83), (79.8, 0, 10.1, 7.2, 1.5)
    ], wrap, n=12, power=.42)
    for x in (-3.82, 3.82):
        _shell(g, strap, [
            (65, x, 12, .94, .51), (71, x, 11.84, .89, .6), (74, x, 11.7, .91, .54)
        ], wrap, n=8, power=.37)
        g.rod('black' if modern else 'brass', wrap(x, 12, 75.1, 0),
              wrap(x, 13.42, 75.1, 0), .61, n=6)
    _welt(g, fabric, [wrap(i, 12.93, 73.96, 0) for i in (-6, -4, -2, 0, 2, 4, 6)], .14)


def _leg(g, s, side, modern):
    y = 11 * s
    cloth = 'twill' if modern else 'wool'
    thigh, calf = 'thigh_' + side, 'calf_' + side

    def leg_weights(x, v, z):
        if z > 80:
            return _transition(z, [(81, thigh), (98, 'pelvis')])
        return _transition(z, [(44, calf), (58, thigh)])

    def trouser(x, v, z, a):
        # Tension runs diagonally from the fly and alternates across the bent knee.
        fold = cos(.79 * z + 2.4 * cos(a + s) + 1.7 * sin(2 * a + s))
        bunch = exp(-((z - 52) / 14) ** 2) + .83 * exp(-((z - 25) / 7) ** 2)
        wave = 1.19 * _drape(a, z, s) + (.44 + .65 * bunch) * fold
        h = (1.45 * sin(a * 2 + z * .08 + s) + .53 * cos(3 * a + s)
             + 1.9 * sin(a + s * .6) * exp(-((z - 77) / 13) ** 2))
        if modern and 43 < z < 59:
            wave *= .37
        return x + wave * cos(a), v + wave * sin(a), z + h

    g.part('Body', leg_weights)
    # Off-axis folds at the boot top and either side of the knee.
    profile = [
        (17, 0, 5.4, 5), (19.8, 0, 6.4, 5.9), (21.5, -.8, 8, 7.4),
        (23.2, -.6, 8.3, 7.6), (24.4, -.4, 7.4, 6.7), (26.3, -.7, 8.2, 7.1),
        (27.8, -.5, 7.3, 6.75), (31, -.4, 7.8, 7), (34, -.4, 7.94, 7.4),
        (36, -.1, 8.6, 7.3), (39, .2, 8.3, 7.2), (42, .6, 7.4, 6.8), (44, 1, 8, 7.4),
        (46, 1.2, 7.6, 6.8), (48, 1.8, 8.2, 7.3), (51, 2, 8, 7.4),
        (54, 2.1, 8.2, 7.4), (56, 1.7, 7.6, 7.2), (57.6, 1.4, 8.4, 7.7),
        (59, 1, 8.1, 7.4), (61, .8, 9.6, 8.3), (63, .7, 8.85, 7.98),
        (65, .6, 9.3, 8.4), (68, .4, 9.86, 8.5), (70, .4, 10.3, 8.9),
        (73, .3, 10.7, 9.1), (75, .1, 10.4, 9), (77, .2, 11.1, 9.3), (80, 0, 11.6, 9.6),
        (82.5, -.3, 11, 9.3), (85, -.6, 12, 9.8), (89, -.8, 12.5, 9.7),
        (93, -.8, 12, 9), (97, -.5, 10, 7.5)
    ]
    _shell(g, cloth, [(z, x, s * (12.7 - z * .032), dx, dy) for z, x, dx, dy in profile],
           trouser, n=22)
    # Raised outer seams follow the same fold function as the cloth.
    _welt(g, cloth, [trouser(x, s * (12.7 - z * .032 + dy), z, s * tau / 4)
                     for z, x, dx, dy in profile[2:]], .22)
    if modern:
        for z, x in ((43, .9), (58.5, 1.2)):
            g.loft('canvas', 'z', [(z + h, x, y, 9.32, 8.38) for h in (-1.6, 1.6)], n=16)
            g.box('polymer', (3.5, y + s * 7.93, z), (4.1, 1.17, 3.53), .32, rot=(0, 0, -s * 16))
            g.box('webbing', (3.5, y + s * 8.47, z), (2, .54, 2.83), rot=(0, 0, -s * 16))
        g.loft('canvas', 'x', [(6, y, 51, 6.7, 9.8), (8, y, 51, 7, 10.7),
                               (10.4, y, 51, 5.6, 8.1), (11.8, y, 51, 3, 4)], power=.57)
        g.loft('tan', 'x', [(9.3, y, 51, 5.5, 7.5), (11.3, y, 51, 5.6, 6.5),
                            (12.5, y, 51, 4.1, 4.7), (13, y, 51, 2, 2.8)], power=.67)
        for z in (48.5, 51, 53.5):
            g.box('polymer', (13.01 - abs(z - 51) * .07, y, z), (.72, 5.26, .86), .24)
        for k in (-1, 1):
            for h in (-1, 1):
                g.rod('steel', (11, y + k * 3.7, 51 + 4.23 * h),
                      (12.5, y + k * 3.7, 51 + 4.23 * h), .41, n=6)
    else:
        # The older cut gathers over a canvas gaiter with two leather keepers.
        g.loft('canvas', 'z', [(18.9, -.24, y, 7.72, 7.2), (22, -.24, y, 8.84, 8.23),
                               (26, -.4, y, 8.76, 8.12), (31, -.32, y, 8.76, 8.15)], n=18)
        for z in (22.5, 29):
            g.loft('leather', 'z', [(z + h, -.3, y, 9.14, 8.54) for h in (-.91, .91)])
            g.box('brass', (5, y + s * 6.91, z), (2.54, .74, 2.24), .18, rot=(0, 0, -42 * s))
            g.box('leather', (5.3, y + s * 7.19, z), (1.45, .51, 1.66), rot=(0, 0, -42 * s))
    if modern or s > 0:
        g.part('Body', thigh)
        _cargo(g, s, modern)
    _boot(g, s, side, modern)


def _backbone(x, y, z):
    return _transition(z, [(97, 'pelvis'), (106, 'spine_01'), (121, 'spine_02'), (136, 'spine_03')])


def _jacket(g, modern):
    g.part('Body', _backbone)
    cloth = 'twill' if modern else 'wool'

    def field_coat(x, y, z, a):
        r = 1.32 * _drape(a, z, 0) + .47 * sin(9 * a + z * .46)
        skirt = max(0, (96 - z) / 12)
        hem = skirt * (3.15 * cos(a) + 1.28 * sin(4 * a) + (2 if modern else -1.6))
        return x + r * cos(a), y + r * sin(a), z + .7 * sin(2 * a + z * .15) + hem

    profile = [
        (84, -1.4, 12.65, 18.67), (85.6, -1.4, 13.37, 19.54),
        (88, -1.3, 13.2, 19.3), (92, -1.2, 13, 18.4),
        (95, -.8, 12.5, 18), (98, -.2, 11.5, 16.8), (103, 0, 11.2, 16.1),
        (105, 0, 12, 16.8), (107, 0, 12.5, 17.4), (109, 0, 11, 16.8),
        (112, -.3, 11.8, 17), (117, -.5, 11.7, 17.4), (124, -.5, 12.2, 18),
        (131, -.1, 12.6, 18.7), (136, .1, 12.6, 19.5), (140, 0, 11.7, 21.1),
        (143, 0, 10.2, 20.2), (145, -.1, 9.4, 16.6), (147, -.4, 8.7, 12.8),
        (149, -.6, 7.8, 9)
    ]
    _shell(g, cloth, [(z, x, 0, dx, dy) for z, x, dx, dy in profile], field_coat, n=24)
    g.loft(cloth, 'z', [(z, x + dx, 0, .7, 1.9) for z, x, dx, dy in profile[6:]],
           n=8, power=.52)
    for z in (111, 121, 131, 141):
        x = 12 if z == 131 else 11.3
        g.rod('black', (x, 0, z), (x + 1.6, 0, z), .75, n=8)
    if not modern:
        for s in (-1, 1):
            g.loft('wool', 'z', [(117, 10.74, s * 8.6, 1.5, 4.67),
                                 (119, 10.84, s * 8.6, 1.91, 6.04),
                                 (128, 11.4, s * 8.6, 1.55, 6.1)], n=14, power=.41)
            g.loft('wool', 'z', [(123.45, 12.88, s * 8.6, .76, 1.57),
                                 (125.1, 12.87, s * 8.6, .9, 6),
                                 (128.72, 12.39, s * 8.6, .92, 6)], n=12, power=.46)
            g.box('wool', (12.68, s * 8.6, 121.4), (.82, 2.92, 6.93), .26)
            g.rod('brass', (13.19, s * 8.6, 126), (13.82, s * 8.6, 126), .66, n=8)

    g.part('Body', 'pelvis')
    belt = 'canvas' if modern else 'leather'
    g.loft(belt, 'z', [(97, -.4, 0, 13.3, 18.1), (103, -.3, 0, 12.7, 17.6)],
           n=24, power=.77)
    for a in (.6, 1.35, 2.4, 3.88, 4.93, 5.68):
        g.box(cloth, (13 * cos(a), 18 * sin(a), 100), (1.8, 2.8, 7.4), .4,
              rot=(0, 0, a * 360 / tau))
    g.box('steel' if modern else 'brass', (13.1, 0, 100), (1.2, 8, 5.4), .48)
    g.box('rubber' if modern else 'leather', (13.7, 0, 100), (.6, 5.9, 3.6), .22)
    g.box('edge', (14, -1.5, 100), (.45, 3.3, 1))
    if modern:
        for s in (-1, 1):
            _welt(g, 'webbing', [(12.78, s * 3, 98.1), (12, s * 9.39, 98.1),
                                 (7.7, s * 15.9, 98.1), (0, s * 18.09, 98.1)], .31)
            g.box('canvas', (.5, s * 18.4, 98.24), (10.61, 5.86, 11.46), .97)
            g.box('webbing', (.5, s * 20.94, 101.11), (10.83, 1.82, 6.46), .62)
            g.box('polymer', (.5, s * 21.76, 98.25), (3.4, 1.68, 4.36), .37)
            g.box('canvas', (.5, s * 22.34, 96.56), (2.37, .98, 3.72), .21)

    # Neck gaiter with a dipped front edge.
    g.part('Body', lambda x, y, z: _transition(z, [(144, 'spine_03'), (150, 'neck_01'), (157, 'head')]))
    _shell(g, 'canvas' if modern else 'wool', [
        (144, 0, 0, 9.4, 11), (146.5, 0, 0, 10, 11.6), (148, 0, 0, 9.2, 10.8),
        (149.2, .4, 0, 9.8, 11.2), (151, .3, 0, 8.8, 10), (152.8, .6, 0, 9.1, 9.8),
        (155, 0, 0, 7.7, 8.3), (157, 0, 0, 7.5, 7.8)
    ], lambda x, y, z, a: (x, y, z - 1.8 * cos(a) + .7 * sin(a * 3 + z * .2)))


def _carrier(g, modern):
    g.part('Vest', _backbone)
    strap = 'webbing' if modern else 'leather'
    hardware = 'polymer' if modern else 'brass'
    if modern:
        # Side wrap and shaped inserts over chest and back.
        g.loft('canvas', 'z', [(109, 0, 0, 13.2, 19.2), (112, 0, 0, 13.8, 19.8),
                               (124, 0, 0, 14, 20.2), (126, 0, 0, 13, 19.8)],
               n=20, power=.76)
        for z in (113, 118, 123):
            g.loft('webbing', 'z', [(z - 1.1, 0, 0, 14, 20.5), (z + 1.1, 0, 0, 14, 20.5)],
                   n=20, power=.76)
        for sign in (-1, 1):
            g.loft('canvas', 'z', [
                (109, sign * 11, 0, 3.9, 14), (111, sign * 11, 0, 4.7, 15.6),
                (127, sign * 11, 0, 5, 15.7), (134, sign * 11, 0, 4.6, 12.7),
                (139, sign * 10, 0, 4.1, 10.7)
            ], n=16, power=.49)
            for i, z in enumerate((113, 117, 121, 125, 129)):
                g.box('wool', (sign * 15.75, 0, z), (.76, 26 - i * .53, 2.4), .22)
            for y in range(-10, 11, 5):
                g.box('canvas', (sign * 16.09, y, 120.5), (.36, .86, 19.4))
        g.box('glove', (15.25, 0, 134), (1.55, 17.8, 5.3), .66, rot=(0, -8, 0))
        g.box('webbing', (16.15, 2.8, 134), (.54, 9.8, 3.5), .21, rot=(0, -8, 0))
        g.box('rubber', (16.1, -6.25, 134), (.58, 2.75, 3.41), .22)
        g.rod('steel', (16, -6.25, 134), (16.6, -6.25, 134), .68, n=10)
        # A grab loop follows the shoulder yoke, between the back plate and collar.
        _welt(g, 'webbing', [(-14, -7, 136), (-16.45, -5, 140), (-16.75, 0, 140.6),
                             (-16.45, 5, 140), (-14, 7, 136)], 1.01)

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
        g.rod('steel' if modern else 'brass', (x + .68, s * 11, z - .47),
              (x + 1.36, s * 11, z - .47), .53, n=8)
        if not modern:
            g.box('leather', (13.51, s * 10.4, 121.22), (1.25, 3.53, 14.32), .49)
            for h in (118, 121, 124):
                g.rod('black', (13.79, s * 10.4, h), (14.31, s * 10.4, h), .32, n=6)


def _pouch(g, x, y, z, width, height, modern):
    mat = 'wool' if modern else 'leather'
    flap = 'webbing' if modern else 'leather'
    s = 1 if x > 0 else -1
    half = width / 2
    top = z + height

    def crease(u, v, h, a):
        rise = .24 * sin(2 * a + y * .2)
        return u + .16 * sin(a * 3 + h), v + .14 * sin(a + h * .53), h + rise

    _shell(g, mat, [
        (z, x, y, 2.7, half - .45), (z + .9, x, y, 3.6, half),
        (z + 3.3, x, y, 3.37, half - .18), (top - 4.2, x, y, 3.51, half - .17),
        (top - .9, x, y, 3.5, half), (top, x, y, 2.96, half - .3)
    ], crease, n=10, power=.42)
    _shell(g, flap, [
        (top - 5.25, x + 3.67 * s, y, .61, half * (.72 if modern else .46)),
        (top - 4, x + 3.59 * s, y, .74, half - .13),
        (top - .65, x + 3.39 * s, y, .91, half - .11),
        (top + .52, x + 1.59 * s, y, 2.05, half - .35)
    ], crease, n=8, power=.39)
    g.box(mat, (x + 4.03 * s, y, top - 5.21), (1, 2.66, 5.61))
    if modern:
        g.box('polymer', (x + 4.54 * s, y, top - 5.4), (.86, 3.37, 2.87), .29)
        g.box('webbing', (x + 3.92 * s, y, top - 8.95), (.78, 2.33, 5.22), .24,
              rot=(0, 10 * s, 0))
        g.box('glove', (x + 4.95 * s, y, top - 5.16), (.26, 2.21, 1.43))
    else:
        g.rod('brass', (x + 4 * s, y, top - 5.6), (x + 4.84 * s, y, top - 5.6), .6, n=8)
        _welt(g, 'leather', [(x + 4.19 * s, y - half + .77, top - 3.54),
                             (x + 4.21 * s, y, top - 5.18),
                             (x + 4.18 * s, y + half - .77, top - 3.54)], .17)


def _gear(g, modern):
    g.part('Gear', _backbone)
    if modern:
        for i in (-1, 0, 1):
            _pouch(g, 18.4, i * 8.82, 109.9, 8.58, 16.4 + i * .52, True)
        _pouch(g, -17.9, 7, 111.5, 12.35, 18.6, True)
        _pouch(g, -17.9, -6.5, 111.5, 12.35, 18.6, True)
        g.box('polymer', (-8, 18, 123), (7.4, 6.2, 16), .75)
        g.box('canvas', (-8, 18, 118.4), (8.5, 7.3, 11), .93)
        g.box('webbing', (-8, 21.64, 120.5), (8.68, .89, 2.45), .26)
        for z in (125.6, 126.9, 128.2):
            g.box('black', (-8.4, 21.11, z), (4.72, .46, .52))
        g.rod('steel', (-10, 19.52, 130.13), (-10, 19.52, 132.1), .86, n=8)
        g.rod('black', (-8, 18, 130), (-8, 18, 134), 1.45, n=8)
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
                             (17, -16.8, 132, 4.2, 4)], n=16)
        for s in (-1, 1):
            g.rod('leather', (-16.8, s * 8, 132), (-16.8, s * 11, 132), 6.21, n=16)
            g.rod('canvas', (-16.8, s * 16, 132), (-16.8, s * 17.24, 132), 2.64, n=12)
            g.rod('wool', (-16.8, s * 17, 132), (-16.8, s * 17.39, 132), 1.76, n=10)
            g.box('brass', (-23.04, s * 9.5, 131), (.79, 3.74, 3.44), .28,
                  rot=(0, 10, 0))
            g.box('leather', (-23.44, s * 9.5, 130.9), (.54, 2.43, 2.25),
                  rot=(0, 10, 0))
            g.loft('leather', 'z', [
                (126, -19.2, s * 9.5, .52, 1.24), (128, -21.64, s * 9.5, .49, 1.26),
                (130.5, -23.23, s * 9.5, .45, 1.24)
            ], n=8, power=.46)


def build(g, modern: bool):
    for s, side in ((1, 'l'), (-1, 'r')):
        _leg(g, s, side, modern)
    _jacket(g, modern)
    _mask(g, modern)
    _helmet(g, modern)
    _carrier(g, modern)
    _gear(g, modern)

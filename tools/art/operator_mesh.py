"""Field operators in centimetres. The mask, jacket and trousers deform independently
of the detachable load carrier, helmet and field gear.
"""

from math import copysign, cos, exp, sin, tau

from headgear import _mask, _helmet
import wardrobe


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
    g.mesh(mat, verts, faces, smooth=True, ring_size=n)


def _boot(g, s, side, modern):
    y = 12 * s
    upper = 'webbing' if modern else 'leather'
    base = 'polymer' if modern else 'rubber'
    # Keep the sole rigid and let the leather shaft bend up into the trouser cuff.
    g.part('Body', lambda x, v, z: _transition(z, [(8, 'foot_' + side), (17, 'calf_' + side)]))

    def mold(x, v, z, angle):
        # A waist under the arch, a curved toe spring and a beveled heel.
        arch = exp(-((x - 3.2) / 4.65) ** 2)
        width = .77 + .17 * min(1, max(0, (x + 5) / 15)) - .08 * arch
        lift = max(0, x - 16.4) ** 1.55 * .145 + .62 * arch * max(0, 1 - z / 5)
        return x, y + v * width + s * x * .069, z + lift

    _shell(g, 'rubber', [
        (.46, 6.5, 0, 14.16, 5.85), (1.1, 6.5, 0, 14.6, 6.24),
        (2.65, 6.5, 0, 14.7, 6.22), (3.15, 6.5, 0, 14.5, 5.89)
    ], mold, 20, .64)
    for x in (-5.1, -2.25, 7, 10.1, 13.2, 16.3):
        g.loft('rubber', 'z', [(z, x, y + s * x * .069, 1.14, 4.43 if x < 1 else 5.25)
                               for z in (0, 1.45)], n=8, power=.31)
    _shell(g, upper, [
        (2.93, 6.5, 0, 14.38, 6), (4.38, 6.45, 0, 14.21, 5.99),
        (5.66, 6.21, 0, 13.85, 5.91), (6.67, 5.42, 0, 12.57, 5.63),
        (7.66, 4.1, 0, 11.1, 5.42), (8.45, 3.24, 0, 10.15, 5.47),
        (10.4, 1.7, 0, 8.29, 5.63), (12, .5, 0, 6.91, 5.89),
        (14.5, 0, 0, 6.21, 6.22), (16.1, -.4, 0, 6.57, 6.56),
        (17.65, -.51, 0, 6.31, 6.28), (20, 0, 0, 6.64, 6.53)
    ], mold, 20, .72)
    _shell(g, base, [
        (2.87, 6.5, 0, 14.55, 6.23), (3.5, 6.5, 0, 14.56, 6.29),
        (3.9, 6.5, 0, 14.43, 6.11)
    ], lambda x, v, z, a: mold(x, v, z + max(0, z - 3.5) * max(x - 12, 0) * .53, a), 20, .64)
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
        (2.76, 6.5, 0, 14.72, 6.26), (3.03, 6.5, 0, 14.74, 6.34)
    ], mold, 20, .58)
    for k in (-1, 1):
        _welt(g, base, [(-6, y + k * 3 - s * .45, 4.5), (1, y + k * 4.35, 7.6),
                        (6, y + k * 4.15 + s * .5, 11), (8, y + k * 3.25 + s * .6, 12.5)], .39)
    last = []
    for x, z in ((14.52, 7.9), (12.12, 9.5), (9.56, 11.02), (7.46, 12.79),
                 (6.71, 14.51), (6.49, 16.3), (6.39, 18.1)):
        pair = [(x, y + s * x * .08 + k * 2.57, z) for k in (-1, 1)]
        for i, (a, v, h) in enumerate(pair):
            g.rod('steel' if modern else 'brass', (a - 1.65, v, h - 1.3), (a, v, h), .39, n=6)
            if last:
                start = last[1 - i]
                mid = tuple((u + w) * .5 for u, w in zip(start, pair[i]))
                # The upper crossing stands proud of its mate and the tongue.
                crest = (mid[0] + .59 + .39 * i, mid[1], mid[2] + .3 + .24 * i)
                _welt(g, 'wool' if modern else 'black', [start, crest, pair[i]], .205)
        last = pair
    g.loft('webbing' if modern else 'leather', 'z', [
        (17.95, 0, y, 7.57, 6.45), (20.3, 0, y, 7.57, 6.45)
    ], n=16, power=.81)
    g.box(base if modern else 'brass', (6.34, y + s * 4, 19.1),
          (1.22, 3.28, 2.76), .28, rot=(0, 0, 38 * s))


def _cargo(g, s, modern):
    """Shape the bellows and fastening around the outer quad."""
    flap = g.cloth
    fabric = 'canvas' if modern else 'wool'
    strap = 'webbing' if modern else 'leather'

    def wrap(x, depth, z, angle):
        # Soften the bellows and tuck the corners where the straps carry weight.
        depth -= .54 + .23 * cos(.74 * x + .53 * s) * cos(z * .7)
        radius = depth - .042 * x * x + .21 * cos(2 * angle + z)
        return (.6 + .93 * x + .37 * radius, s * (10.4 + .93 * radius - .37 * x),
                z + (.085 + .07 * s) * x + .29 * sin(.55 * x) + .61 * s)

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
    cloth = g.cloth
    thigh, calf = 'thigh_' + side, 'calf_' + side

    def leg_weights(x, v, z):
        if z > 80:
            return _transition(z, [(81, thigh), (98, 'pelvis')])
        return _transition(z, [(44, calf), (58, thigh)])

    # Oblique creases develop on the compressed side of the leg. Each line
    # has a height, direction around the body, bias, half-width and amplitude.
    folds = [
        (22.5, .47, 2.45, 1.18, 1.01), (25.6, -.43, -3.1, 1.37, 1.23),
        (28.8, 2.03, -3.48, 1.87, .92), (30.4, -.21, 4.36, 1.12, .73),
        (36.2, -.94, -4.81, 1.82, .76), (39.5, 1.41, 5.12, 1.65, .87),
        (42.9, -.3, 3.09, 1.27, .93), (45.7, 2.79, 3.37, 1.15, 1.08),
        (48.2, -2.67, -3.65, 1.15, 1.17), (51, 3.03, 2.19, 1.45, 1.12),
        (56, -2.57, -3.2, 1.79, .95), (59.5, -.11, -3.84, 1.32, .94),
        (62.4, 1.62, 4.12, 1.52, 1.07), (65.4, -.72, -4.47, 1.26, .83),
        (72.8, 2.67, 4.19, 2.04, .71), (76.4, -.81, -6.33, 1.45, 1.02),
        (80.2, -.36, -4.56, 1.39, .87), (84.4, 2.78, -4.1, 1.74, .88)
    ]

    def trouser(x, v, z, a):
        # The two sides have different fold lengths and twist under load.
        angle = s * a + .15 * s + .22 * sin(.096 * z + 1.35 * s)
        wave = .77 * _drape(a, z, s) + .19 * sin(5 * angle + .085 * z)
        for h, direction, slope, width, amount in folds:
            if abs(z - h) > 11:
                continue
            arc = angle - direction
            bias = slope * sin(arc) + .69 * sin(2 * arc + s)
            dist = (z - h - bias + s * cos(.4 * h)) / width
            peak = exp(-dist * dist)
            valley = exp(-((dist + 1.03) / .77) ** 2)
            wave += amount * (.5 + .5 * cos(arc)) ** 3 * (peak - .76 * valley)
        if modern:
            wave *= 1 - .67 * exp(-((z - 51) / 8.6) ** 4) * max(cos(a), 0)
        elif z < 31:
            wave *= .19
        relief = .59 * sin(2 * a + .17 * z) + .52 * sin(a + .063 * z + s)
        return x + wave * cos(a), v + wave * sin(a), z + relief

    g.part('Body', leg_weights)
    # Contour the Achilles, gastrocnemius, patella and upper thigh separately.
    # A continuous taper leaves the compression and tension lines to the cloth.
    profile = [
        (17, 0, 5.43, 5.18), (19.8, 0, 6.4, 5.9), (21, -.4, 7.31, 6.79),
        (22, -.53, 7.75, 7.04), (23, -.45, 7.71, 6.98), (24, -.36, 7.48, 6.7),
        (26, -.43, 7.43, 6.69), (27, -.57, 7.27, 6.53),
        (28, -.66, 7.23, 6.5), (29, -.74, 7.14, 6.48), (30.5, -.81, 7.18, 6.5),
        (32, -.88, 7.26, 6.56), (34, -.86, 7.54, 6.76), (36, -.72, 7.72, 6.86),
        (38, -.41, 7.69, 6.92), (40, .05, 7.54, 6.85), (41.5, .46, 7.48, 6.78),
        (43, .83, 7.39, 6.69), (44.5, 1.08, 7.25, 6.55), (46, 1.38, 7.01, 6.36),
        (47.5, 1.68, 6.88, 6.43), (49, 1.97, 7.06, 6.49), (50.5, 2, 7.15, 6.53),
        (52, 2, 7.18, 6.51), (54, 2.09, 7.23, 6.5), (56, 1.98, 7.48, 6.66),
        (57.5, 1.63, 7.74, 6.83), (59, 1.44, 8.02, 7.22), (60, 1.31, 8.16, 7.42),
        (62, 1.11, 8.54, 7.63), (63, 1.04, 8.69, 7.76),
        (64.5, .96, 8.86, 7.88), (66, .84, 8.98, 7.95), (68, .68, 9.22, 8.15),
        (70, .52, 9.41, 8.36), (72, .46, 9.72, 8.54), (74, .39, 10.03, 8.72),
        (75.5, .3, 10.22, 8.94), (77, .05, 10.49, 9.06), (78.5, -.17, 10.64, 9.27),
        (80, -.31, 10.84, 9.45), (81.5, -.64, 11.03, 9.62), (83, -.99, 11.22, 9.79),
        (85, -1.27, 11.54, 9.93), (87, -1.54, 11.72, 9.97),
        (93, -1.25, 11.56, 8.67), (97, -.5, 9.47, 7.35)
    ]

    def center(z):
        return s * (12.44 - z * .029 - .93 * exp(-((z - 87) / 10.5) ** 2))

    _shell(g, cloth, [(z, x, center(z), dx, dy) for z, x, dx, dy in profile],
           trouser, n=24, power=.92)
    _welt(g, cloth, [trouser(x, center(z) + s * dy, z, s * tau / 4)
                     for z, x, dx, dy in profile[2:]], .155)
    # The militia wears a single pad on the forward knee.
    if modern and (g.kit != 'militia' or s > 0):
        for z, x in ((43, .9), (58.5, 1.2)):
            g.loft('canvas', 'z', [(z + h, x, y, 8.39, 7.48) for h in (-1.38, 1.38)], n=16)
            g.box('polymer', (3.5, y + s * 7.05, z), (4.1, 1.17, 3.53), .32, rot=(0, 0, -s * 16))
            g.box('webbing', (3.5, y + s * 7.52, z), (2, .54, 2.83), rot=(0, 0, -s * 16))
        g.loft('canvas', 'x', [(5.5, y, 51, 6.39, 9.78), (7.51, y, 51, 6.49, 10.34),
                               (10.4, y, 51, 5.6, 8.1), (11.8, y, 51, 3, 4)], power=.57)
        g.loft('polymer', 'x', [(9.3, y, 51, 5.5, 7.5), (11.3, y, 51, 5.6, 6.5),
                            (12.5, y, 51, 4.1, 4.7), (13, y, 51, 2, 2.8)], power=.67)
        for z in (48.5, 51, 53.5):
            g.box('rubber', (13.01 - abs(z - 51) * .07, y, z), (.58, 4.74, .53), .18)
        for k in (-1, 1):
            for h in (-1, 1):
                g.rod('steel', (11, y + k * 3.7, 51 + 4.23 * h),
                      (12.5, y + k * 3.7, 51 + 4.23 * h), .41, n=6)
    elif not modern:
        # The older cut gathers over a canvas gaiter with two leather keepers.
        g.loft('canvas', 'z', [(18.9, -.24, y, 7.16, 6.58), (22, -.24, y, 7.94, 7.31),
                               (26, -.4, y, 7.89, 7.3), (31, -.32, y, 7.77, 7.15)], n=18)
        for z in (22.5, 29):
            g.loft('leather', 'z', [(z + h, -.3, y, 8.13, 7.55) for h in (-.91, .91)])
            g.box('brass', (5, y + s * 5.95, z), (2.54, .74, 2.24), .18, rot=(0, 0, -42 * s))
            g.box('leather', (5.3, y + s * 6.28, z), (1.45, .51, 1.66), rot=(0, 0, -42 * s))
    if modern or s > 0:
        g.part('Body', thigh)
        _cargo(g, s, modern)
    _boot(g, s, side, modern and g.kit != 'militia')


def _backbone(x, y, z):
    return _transition(z, [(97, 'pelvis'), (106, 'spine_01'), (121, 'spine_02'), (136, 'spine_03')])


def _jacket(g, modern):
    def coat_weights(x, y, z):
        if z >= 94:
            return _backbone(x, y, z)
        pull = min(.91, (94 - z) / 18) * min(1, abs(y) / 7)
        if pull < .001:
            return {'pelvis': 1}
        return {'pelvis': 1 - pull, 'thigh_l' if y > 0 else 'thigh_r': pull}

    g.part('Body', coat_weights)
    cloth = g.cloth

    def field_coat(x, y, z, a):
        # Shape the vent at the fly and spread into deep folds over the hips.
        skirt = min(1, max(0, (98 - z) / 15))
        slit = max(cos(a), 0) ** 36
        hem = skirt * (2.43 * cos(a) + 1.24 * sin(4 * a) + 4 * slit)
        gather = exp(-((z - 106) / 8.3) ** 2)
        shoulder = exp(-((z - 137) / 9.2) ** 2)
        r = 1.11 * _drape(a, z, 0) + .21 * sin(9 * a + z * .46)
        r += skirt * (.63 * sin(8 * a + .09 * z) - .82 * slit)
        r += gather * (.49 * sin(10 * a - z * .25) + .49 * sin(.94 * z - 4.12 * sin(a)))
        r += shoulder * .42 * sin(.84 * z - 7 * sin(a)) * sin(a) ** 2
        return x + r * cos(a), y + r * sin(a), z + .59 * sin(2 * a + z * .15) + hem

    skirt = ([(85.3, -1.78, 13.23, 18.91), (86.1, -1.59, 13.56, 19.43),
              (88, -1.43, 13.47, 19.47)] if modern else
             [(77.3, -1.12, 14.14, 20.94), (78.1, -1.2, 14.57, 21.34),
              (80.4, -1.26, 14.47, 21.13), (83, -1.56, 14.19, 20.68),
              (85.6, -1.68, 13.96, 20.2), (88, -1.61, 13.59, 19.78)])
    profile = skirt + [
        (90, -1.34, 13.19, 19.19), (93, -1.12, 12.95, 18.58),
        (95, -.8, 12.67, 18), (98, -.2, 11.5, 16.8), (103, 0, 11.2, 16.1),
        (104.5, -.11, 12.18, 16.81), (106, -.2, 12.54, 17.63), (107.5, -.21, 12.12, 17.3),
        (109, -.24, 11.72, 17.19), (111, -.32, 11.96, 17.36), (114, -.28, 12.13, 17.74),
        (117, -.27, 12.23, 18.21), (121, -.18, 12.32, 18.63), (125, -.18, 12.49, 19.07),
        (129, -.1, 12.76, 19.64), (132, -.23, 12.91, 20.22), (135, -.31, 12.82, 20.78),
        (138, -.51, 12.44, 21.47), (140, -.5, 11.99, 22.09), (142, -.44, 11.42, 21.8),
        (144, -.31, 10.77, 20.3), (145.5, -.31, 10.26, 18.15), (147, -.33, 9.77, 14.58),
        (149, -.63, 8.19, 10.76), (150, -.59, 7.61, 9.13)
    ]
    _shell(g, cloth, [(z, x, 0, dx, dy) for z, x, dx, dy in profile], field_coat, n=24)
    # Lap the front seam and continue it under the pouch belt.
    g.loft(cloth, 'z', [(z, x + dx, 0, .66, 1.69) for z, x, dx, dy in profile if z >= 88],
           n=6, power=.52)
    if not modern:
        for sign in (-1, 1):
            _welt(g, 'wool', [field_coat(x + dx * _curve(cos(a), .86),
                                         dy * _curve(sin(a), .86), z, a)
                               for z, x, dx, dy in skirt[:1]
                               for a in (sign * j * tau / 28 for j in range(7))], .18)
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

    _collar(g, modern)


def _collar(g, modern):
    """Fold a snug inner collar under a heavier diagonal outer wrap."""
    g.part('Body', lambda x, y, z: _transition(z, [(146, 'spine_03'), (152, 'neck_01'), (158, 'head')]))
    mat = g.neck

    def gathered(x, y, z, a):
        front, side = cos(a), sin(a)
        dip = -1.91 * front - 1.41 * side + .65 * sin(3 * a + .28 * z)
        roll = .41 * sin(5 * a + .41 * z) + .23 * cos(8 * a - z)
        return x + roll * front, y + roll * side, z + dip

    _shell(g, mat, [
        (144, -.27, 0, 10.2, 11.9), (146.6, -.33, 0, 11.91, 12.74),
        (148, -.46, 0, 10.81, 11.96), (149.6, -.65, 0, 11.34, 12.45),
        (150.8, -.61, 0, 10.49, 11.53), (151.6, -.48, 0, 10.82, 11.65),
        (152.77, -.41, 0, 10.46, 10.84), (153.88, -.16, 0, 9.56, 9.98),
        (155, 0, 0, 9.67, 9.75), (156.2, .14, 0, 8.11, 8.36), (157.2, .18, 0, 7.48, 7.8)
    ], gathered, n=24)

    def wrap(x, y, z, a):
        front, side = cos(a), sin(a)
        fall = -3.4 * max(0, front) ** 3 + 2.63 * side + .88 * sin(a * 2 + 1.13)
        bias = .54 * cos(4 * a + z * .36) + .24 * sin(7 * a + z * .57)
        # Keep the right shoulder pocket clear for the butt pad.
        tuck = max(0, -side) ** 2 * max(0, front)
        return (x + bias * front - 3.2 * tuck, y + bias * side + 2.85 * tuck,
                z + fall + .44 * cos(5 * a - z * .43))

    if g.kit == 'marine':
        return
    if modern:
        _shell(g, mat, [
            (144, -1.86, 1.18, 12.95, 13.61), (144.6, -1.47, 1.24, 15.33, 15.44),
            (145.47, -1.36, 1.21, 15.91, 16.22), (146.51, -1.39, 1.17, 15.58, 15.76),
            (147.69, -1.36, 1.09, 14.34, 14.28), (148.71, -1.24, .93, 14.94, 14.87),
            (149.6, -1.33, .85, 14.77, 14.63), (150.79, -1.42, .69, 13.36, 13.29),
            (151.44, -1.22, .58, 13.57, 13.54), (152.31, -.97, .44, 12.54, 12.16),
            (153, -.61, .22, 10.43, 10.34), (153.61, -.48, 0, 9.23, 9.19)
        ], wrap, n=28)
        _scarf_tail(g, 1)
        _scarf_tail(g, -1)
    else:
        _shell(g, 'wool', [
            (144, -.47, 0, 11.3, 14.23), (145.27, -.68, 0, 12.53, 14.61),
            (146.56, -.73, 0, 12.14, 14.49), (148.51, -.81, 0, 11.62, 13.67),
            (149.43, -.64, 0, 10.75, 12.23)
        ], wrap)


def _scarf_tail(g, side):
    # Drape each end over the grab loop, then let the lower corner hang free.
    g.part("Body", _backbone)
    short = side < 0
    tip = 132.1 if short else 125.8
    stations = [
        (tip, -22.22 if not short else -18.76, 6.32, .29, 5.85),
        (tip + 1.2, -22.07 if not short else -18.30, 6.21, .53, 6.72),
        (tip + 2.2, -21.88 if not short else -18.08, 5.88, .61, 7.13),
        (135.6, -17.48, 5.29, .75, 7.79),
        (137.32, -16.84, 4.74, .94, 8.13), (140.32, -16.03, 4.48, 1.13, 8.39),
        (143.61, -13.1, 4.21, 1.32, 8.18), (146.1, -12.64, 4.14, 1.39, 7.89),
        (148.2, -12.98, 3.91, 1.66, 7.37), (150, -10.87, 3.79, 1.54, 6.32)
    ]

    def drape(x, y, z, a):
        free = max(0, (141 - z) / (141 - tip))
        u = y * side
        pleat = .68 * sin(.85 * u + .16 * z) + .28 * sin(1.38 * u - .2 * z)
        cut = (.76 * cos(u * 3.5) + .51 * sin(u * 1.7)) * free ** 3
        # Mirror the depth so the fabric seam runs down the hidden face.
        return (-x + pleat + .015 * u * u - (.42 if short else 0),
                y + .44 * sin(z * .21 + side), z + free * (.42 * (u - 5)) + cut)

    _shell(g, g.neck, [(z, -x, side * y, dx, dy) for z, x, y, dx, dy in stations],
           drape, n=20, power=.76)
    # Start each bundle on a hem vertex so the fringe follows the folds.
    _, cx, cy, dx, dy = stations[0]
    for i in (-4, -3, -2, -1, 0, 1, 2, 4):
        a = i * tau / 20
        x, v, h = drape(-cx + dx * _curve(cos(a), .76),
                        side * cy + dy * _curve(sin(a), .76), tip, a)
        length = 1.47 + 1.06 * (1 + sin(9.54 * i + side))
        _welt(g, g.neck, [(x + .06, v, h + .12), (x - .34, v + .31 * sin(i), h - .74),
                           (x + .19 * sin(3 * i), v + .36 * cos(i), h - length)], .145)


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
        # A shaped shoulder yoke supports the cloth behind the collar.
        g.loft('canvas', 'z', [
            (125, -14.81, 0, 3.32, 14.2), (128.7, -15.68, 0, 4.56, 14.3),
            (131.4, -14.31, 0, 3.64, 14.47), (136.8, -13, 0, 3.1, 13.41),
            (141.7, -10.6, 0, 2.91, 13.21), (144.6, -9.1, 0, 1.97, 11.6)
        ], n=16, power=.51)
        for side in (-1, 1):
            g.loft('webbing', 'z', [
                (126, -16.1, 12.35 * side, 1.36, 1.16),
                (133, -15.36, 12.35 * side, 1.1, 1.27),
                (140, -12.21, 12.35 * side, 1.15, 1.16),
                (146, -7.78, 11.92 * side, 1.22, 1.21),
            ], n=8, power=.48)
        # Lay the grab loop flat against the yoke, clear of the scarf pleats.
        _welt(g, 'webbing', [(-14, -7, 136), (-14.12, -5, 140), (-14.38, 0, 140.6),
                             (-14.12, 5, 140), (-14, 7, 136)], .84)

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
        for i in (-1, 0, 1):
            _pouch(g, -18.15 + .8 * abs(i), i * 9.02, 107.5 + .43 * i,
                   8.92, 17.5 - .81 * i, True)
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


def _chest_rig(g):
    """Low canvas magazine rig with crossed straps over the militia shirt."""
    g.part('Vest', _backbone)
    # The panel only covers the front. Two bands close it around the back.
    g.loft('canvas', 'z', [(107.6, 6.2, 0, 6.9, 17), (108.8, 6.2, 0, 7.5, 18.3),
                           (118, 6.3, 0, 7.6, 18.8), (124.6, 6.4, 0, 7.7, 18.9),
                           (125.6, 6.2, 0, 7.1, 17.8)], n=24, power=.62)
    for z in (111, 122.4):
        g.loft('webbing', 'z', [(z - 1.3, -.1, 0, 13.9, 20.2), (z + 1.3, -.1, 0, 13.9, 20.2)],
               n=24, power=.79)
    for s in (-1, 1):
        g.loft('webbing', 'z', [
            (122, 13.2, s * 9.4, 1.15, 2.3), (130, 12.7, s * 9.7, 1.15, 2.35),
            (137, 11.9, s * 10.3, 1.35, 2.45), (143, 9.7, s * 11.4, 1.6, 2.6),
            (146.2, 6.4, s * 12, 2, 2.6), (148.2, 3.3, s * 12, 3.6, 2.5),
            (148.9, 1, s * 12, 1.8, 2.3)
        ], n=10, power=.47)
        # The rear straps cross between the shoulder blades.
        g.loft('webbing', 'z', [
            (122, -13.4, -s * 6.2, 1.1, 2.6), (130, -13.5, -s * .8, 1.25 + .3 * s, 2.8),
            (138, -12.7, s * 6, 1.3, 2.7), (143.6, -9.9, s * 10.4, 1.5, 2.6),
            (147, -5.4, s * 12, 2.2, 2.5), (148.7, -1, s * 12, 2.5, 2.3)
        ], n=10, power=.47)
        g.box('black', (13.6, s * 9.8, 129), (1.5, 5.4, 3.6), .42, rot=(0, -4, 0))
        g.box('webbing', (14.3, s * 9.8, 129), (.6, 3.9, 1.6), .2, rot=(0, -4, 0))


def _militia_gear(g):
    g.dye = wardrobe.MILITIA_GEAR
    g.part('Gear', _backbone)
    for i in (-1, 0, 1):
        _pouch(g, 17.1 - .55 * abs(i), i * 9.1, 107.2, 8.5, 18.4, True)
    for s in (-1, 1):
        # Rounded grenade pouches fill the gap below the arms.
        g.oval('canvas', (8.2, s * 19.8, 114.5), (3.8, 3.3, 5.2), n=12, rings=8)
        g.box('webbing', (8.2, s * 22.2, 116.4), (2.4, 1.9, 5.6), .4)
    g.part('Gear', 'pelvis')
    _pouch(g, -15.1, 0, 92, 19.7, 15.2, True)


def build(g, modern: bool):
    g.kit = g.kit or ('marine' if modern else 'militia')
    if g.kit == 'militia':
        g.cloth, g.neck = 'wool', 'scarf'
        g.dye = wardrobe.MILITIA_TROUSERS
        for s, side in ((1, 'l'), (-1, 'r')):
            _leg(g, s, side, True)
        g.dye = wardrobe.MILITIA
        _jacket(g, True)
        _mask(g, True)
        _helmet(g, True)
        _chest_rig(g)
        _militia_gear(g)
        g.dye = wardrobe.MILITIA
        return
    g.cloth = 'twill' if modern else 'wool'
    g.neck = 'twill' if modern else 'scarf'
    g.dye = wardrobe.MARINE if modern else wardrobe.HERITAGE
    for s, side in ((1, 'l'), (-1, 'r')):
        _leg(g, s, side, modern)
    _jacket(g, modern)
    _mask(g, modern)
    _helmet(g, modern)
    _carrier(g, modern)
    _gear(g, modern)

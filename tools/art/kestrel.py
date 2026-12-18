"""Kestrel exterior game mesh. The open truss and swept panels repeat the same rake."""

from math import cos, sin, tau

MUZZLE = (54, 0, 7)


def _panel(g, material, points, width, y=0, lip=0):
    """Sweep a side silhouette across Y, optionally turning in the outer edges."""
    n = len(points)
    cx = sum(p[0] for p in points) / n
    cz = sum(p[1] for p in points) / n
    rings = [(-width / 2, 1), (width / 2, 1)]
    if lip:
        rings = [(-width / 2, .95), (-width / 2 + lip, 1),
                 (width / 2 - lip, 1), (width / 2, .95)]
    vertices = [(cx + (x - cx) * factor, y + depth, cz + (z - cz) * factor)
                for depth, factor in rings for x, z in points]
    faces = [list(range(n)), list(reversed(range(len(vertices) - n, len(vertices))))]
    for offset in range(0, len(vertices) - n, n):
        for i in range(n):
            a = offset + i
            b = offset + (i + 1) % n
            faces.append((b, a, a + n, b + n))
    g.mesh(material, vertices, faces)


def _rim(g, material, start, end, z, outer, inner, count=24):
    """Open sight and muzzle rims with a narrow highlight along the inside edge."""
    profile = [(start, inner + .04), (start, outer - .04),
               (start + .04, outer), (end - .04, outer),
               (end, outer - .04), (end, inner + .04),
               (end - .04, inner), (start + .04, inner)]
    vertices = [(x, radius * sin(tau * i / count), z + radius * cos(tau * i / count))
                for x, radius in profile for i in range(count)]
    faces = []
    for row in range(len(profile)):
        a = row * count
        b = (row + 1) % len(profile) * count
        for i in range(count):
            j = (i + 1) % count
            faces.append((a + i, a + j, b + j, b + i))
    g.mesh(material, vertices, faces, smooth=True)


def _pin(g, x, y, z, radius=.27):
    s = 1 if y > 0 else -1
    for metal, offset, depth, r, count in [
            ('black', -.07, .04, radius * 1.15, 12),
            ('steel', .03, .10, radius, 12),
            ('black', .09, .11, radius * .55, 6)]:
        g.rod(metal, (x, y + s * offset, z), (x, y + s * depth, z), r, n=count)


def _stock(g):
    g.loft('rubber', 'z', [
        (-3.15, -25.6, 0, .38, 1.56), (-2.72, -25.7, 0, .85, 2.12),
        (2.1, -25.26, 0, .94, 2.25), (7.53, -26, 0, 1, 2.13),
        (7.9, -26, 0, .67, 1.89)], power=.49)
    for i in range(14):
        z = -2.35 + i * .725
        x = -26.12 - abs(z - 2.1) * (.135 if z > 2.1 else .08)
        g.box('polymer', (x, 0, z), (.31, 3.78, .315), .073)
    _panel(g, 'polymer', [(-25.5, 7.72), (-21.8, 6.6), (-21.25, 4.1),
                          (-22.6, 1.7), (-22.71, -1.65), (-25.24, -2.83),
                          (-24.92, 2.4)], 4.02, lip=.18)
    _panel(g, 'tan', [(-24.4, -2.04), (-20.03, -1.78), (-9.3, 3.82),
                      (-8.25, 5.63), (-11.6, 5.37), (-20.61, .1),
                      (-24.4, -.4)], 2.49, lip=.17)
    g.rod('steel', (-24.3, 0, 5.85), (-4, 0, 5.85), 1.59, n=20)
    g.loft('tan', 'x', [
        (-25.21, 0, 5.77, 2.05, 2), (-24.78, 0, 5.76, 2.31, 2.26),
        (-16.45, 0, 5.83, 2.31, 2.21), (-12.7, 0, 6.34, 2.14, 1.68),
        (-12.34, 0, 6.37, 1.93, 1.56)], power=.52)
    g.box('polymer', (-19.72, 0, 7.89), (10.91, 4.15, .81), .32)
    g.box('black', (-10.37, 0, 4.42), (5.17, 1.5, 1.08), .29)
    for x in (-7.86, -6.77, -5.79):
        g.rod('black', (x, 0, 5.85), (x + .69, 0, 5.85), 1.85, n=16)
    for side in (-1, 1):
        _panel(g, 'polymer', [(-23.81, 4.39), (-16.81, 4.49),
                              (-14.34, 5.93), (-23.81, 5.75)], .13, side * 2.27)
        _pin(g, -22.81, side * 2.335, 5.08, .36)
        _pin(g, -23.76, side * 2, 1.88, .53)
        _pin(g, -21.53, side * 1.243, -.86)
        _panel(g, 'polymer', [(-19.69, .04), (-17.74, .07), (-11.89, 3.17),
                              (-13.67, 3.21)], .15, side * 1.234, .04)
        for i in range(5):
            g.box('black', (-11.52 + i * .65, side * 1.555, 5.78),
                  (.23, .13, .57), .058)
        for i in range(4):
            g.box('black', (-19.69 + i * .71, side * 2.344, 5.16),
                  (.24, .061, .7), .026, rot=(0, 32, 0))


def _grip(g):
    g.loft('polymer', 'z', [
        (z, .28 * z, 0, rx, ry) for z, rx, ry in [
            (-8.1, 2.33, 1.47), (-7.8, 2.51, 1.79), (-7.37, 2.35, 1.78),
            (-6.14, 2.19, 1.66), (-3.2, 2.32, 1.73), (-.5, 2.1, 1.63),
            (1, 2.03, 1.52), (2, 2.47, 1.61), (3.69, 3.05, 1.68)]], power=.55)
    g.box('rubber', (-2.29, 0, -8.13), (4.39, 2.78, .42), .19)
    for side in (-1, 1):
        _panel(g, 'rubber', [(-3.64, -7.24), (-1.10, -7.21), (.69, -.77),
                             (-1.4, -.63)], .37, side * 1.54, .08)
        for i in range(9):
            z = -6.78 + i * .66
            g.box('polymer', (.28 * z - .19, side * 1.716, z),
                  (1.69, .13, .22), .06, rot=(0, 10, 0))
    _panel(g, 'black', [(1.52, -.29), (5.83, -.29), (7.68, .47),
                        (7.47, 2.45), (6.59, 2.72), (6.83, .91),
                        (5.65, .35), (1.49, .35)], 1.96, lip=.12)
    g.part('Kestrel', 'trigger')
    _panel(g, 'steel', [(4.18, 3.21), (5.52, 3.18), (4.57, 1.77),
                        (4.62, 1.23), (4.97, .77), (4.21, 1),
                        (3.92, 1.75)], .74, lip=.12)
    g.part('Kestrel', 'root')


def _magazine(g):
    g.part('Kestrel', 'magazine')
    g.loft('polymer', 'z', [
        (-13.6, 13.42, 0, 3.93, 1.71), (-13.04, 13.12, 0, 3.96, 1.72),
        (-10, 11.84, 0, 3.81, 1.72), (-6, 10.77, 0, 3.76, 1.72),
        (-2, 10.16, 0, 3.58, 1.72), (3, 10.1, 0, 3.54, 1.72)], power=.32)
    for side in (-1, 1):
        for i in range(4):
            x = 7.77 + 1.4 * i
            _panel(g, 'black', [(x, -2), (x + 1.01, -2), (x + 1.49, -6.3),
                                (x + 2.62, -10.21), (x + 3.71, -12.56),
                                (x + 2.74, -12.56), (x + 1.63, -10.21),
                                (x + .51, -6.3)], .16, side * 1.72, .045)
        for i in range(3):
            g.box('steel', (8.18, side * 1.815, -3.49 - i * .62),
                  (.52, .083, .17), .035)
    for x, z, w in [(10.29, -2.45, 7.57), (11.01, -7.18, 7.91),
                    (12, -10.51, 8.19)]:
        g.box('polymer', (x, 0, z), (w, 3.86, .51), .17)
    g.box('rubber', (13.38, 0, -13.49), (8.44, 4.07, 1.46), .32)
    g.box('steel', (13.38, 0, -14.13), (7.78, 3.68, .42), .16)
    g.part('Kestrel', 'root')


def _housing(g):
    _panel(g, 'polymer', [(-6.07, 7.63), (-6.04, 4.32), (-3.1, 3.83),
                          (-1.71, 2.51), (5.97, 2.52), (7.07, .17),
                          (13.81, -.84), (14.84, -.32), (14.15, 2.62),
                          (16.15, 4.69), (15.9, 7.62)], 4.33, lip=.25)
    g.box('tan', (-5.85, 0, 6.18), (1.37, 4.6, 4.53), .51)
    g.box('tan', (4.94, 0, 6.84), (21.75, 4.97, 4.38), .57)
    g.box('black', (4.58, 0, 4.8), (20.88, 4.85, .27), .09)
    g.box('black', (-6.39, 0, 7.79), (1.43, 5.65, .86), .24)
    _panel(g, 'black', [(6.33, .71), (14.64, -.42), (15.07, -1.45),
                        (6.56, -.31)], 4.63, lip=.18)
    for side in (-1, 1):
        for i in range(4):
            g.box('steel', (-7.11, (1.09 + i * .39) * side, 7.8),
                  (.16, .15, .47), .055)
        _panel(g, 'steel', [(-5.4, 5.27), (-1.97, 5.27), (.49, 7.79),
                            (-5.17, 7.79)], .16, side * 2.46, .06)
        _pin(g, -4.43, side * 2.54, 6.33)
        for x, z in ((1.44, 3.76), (5.02, 3.68), (13.71, 3.61)):
            _pin(g, x, side * 2.165, z)
        _pin(g, 14.51, side * 2.483, 6.46, .39)
        _pin(g, -2.96, side * 2.17, 4.27, .33)
        g.rod('black', (-.35, side * 2.09, 3.64), (-.35, side * 2.36, 3.64), .67, n=20)
        _panel(g, 'steel', [(-2.39, 2.18), (-1.99, 1.73), (-.08, 3.27),
                            (-.60, 3.87)], .41, side * 2.43, .087)
        _pin(g, -.35, side * 2.36, 3.64, .29)
        for i in range(3):
            g.box('black', (-1.96 + .32 * i, side * 2.64, 2.29 + .27 * i),
                  (.17, .09, .43), .04, rot=(0, -40, 0))
        g.box('steel', (6.59, side * 2.25, 3.1), (1.08, .36, 1.41), .146)
        for i in range(3):
            g.box('black', (6.59, side * 2.439, 2.74 + .35 * i),
                  (.71, .105, .17), .05)
        for i in range(3):
            g.box('black', (11.07 + .73 * i, side * 2.48, 6.61),
                  (.29, .12, 2.05), .055, rot=(0, 30, 0))
        g.box('black', (9.67, side * 2.17, 1.76), (4.91, .21, 1.82), .095)
        for i in range(2):
            g.box('tan', (8.21 + .6 * i, side * 2.29, 1.76),
                  (.24, .08, .91), .036, rot=(0, 31, 0))
    _panel(g, 'black', [(-.68, 5.59), (8.99, 5.59), (10.07, 7.91),
                        (1.73, 7.91)], .16, -2.49)
    g.box('black', (4.92, 2.48, 6.52), (10.4, .25, 1.09), .12)
    g.part('Kestrel', 'bolt')
    g.box('steel', (5.29, -2.58, 6.78), (6.22, .21, 1.69), .103)
    g.box('edge', (5.28, -2.69, 7.22), (5.1, .07, .11), .03)
    g.rod('steel', (7.93, 2.44, 6.51), (7.93, 3.64, 6.51), .42)
    g.box('black', (7.63, 3.68, 6.55), (2.25, .92, 1.24), .21)
    for i in range(4):
        g.box('steel', (6.89 + .49 * i, 4.17, 6.55), (.14, .12, .75), .043)
    g.part('Kestrel', 'root')


def _fore_end(g):
    g.rod('black', (14.2, 0, 7), (50.2, 0, 7), 1.07, n=24)
    g.box('black', (15.82, 0, 6), (1.3, 5.22, 6.35), .41)
    g.box('tan', (28.21, 0, 8.44), (24.44, 4.84, 1.37), .42)
    g.box('tan', (28.21, 0, 4.29), (24.44, 4.97, 2.45), .52)
    # The shroud has open windows on each side, separated by diagonal braces.
    for side in (-1, 1):
        for i in range(8):
            x = 16.85 + 2.86 * i
            _panel(g, 'tan', [(x - .93, 5.18), (x + .09, 5.18),
                              (x + 1.81, 8.32), (x + .77, 8.32)],
                   .84, side * 2.02, .10)
        _panel(g, 'polymer', [(15.91, 4.55), (16.71, 2.86), (25.19, 2.86),
                              (26.78, 4.55)], .28, side * 2.36, .12)
        for i in range(12):
            g.box('rubber', (16.94 + i * .73, side * 2.5, 3.77),
                  (.32, .14, 1.23), .064, rot=(0, 29, 0))
        for i in range(5):
            x = 27.01 + i * 2.56
            g.box('black', (x, side * 2.45, 4.23), (2.03, .17, .72), .079)
            g.rod('steel', (x + .58, side * 2.52, 4.23),
                  (x + .58, side * 2.565, 4.23), .22)
        _pin(g, 15.88, side * 2.61, 4.53)
        _pin(g, 40.37, side * 2.49, 5.33)
        _pin(g, 40.37, side * 2.49, 7.15)
    g.box('polymer', (21.01, 0, 3.04), (10.4, 4.75, 1.34), .45)
    for i in range(12):
        g.box('rubber', (16.96 + .731 * i, 0, 2.42), (.39, 3.75, .44), .14)
    g.box('polymer', (33.09, 0, 3.05), (12.93, 2.76, .78), .22)
    for i in range(10):
        g.box('black', (27.53 + 1.23 * i, 0, 2.65), (.76, 2.41, .47), .18)
    g.box('steel', (40.16, 0, 6.32), (1.57, 4.99, 5.72), .47)
    g.rod('steel', (40.91, 0, 7), (42.54, 0, 7), 1.72, n=12, end_radius=1.42)
    g.rod('black', (42.38, 0, 7), (43, 0, 7), 1.52, n=20)
    g.rod('steel', (43, 0, 7), (44.21, 0, 7), 1.19, n=24)
    g.rod('steel', (47.41, 0, 7), (49.1, 0, 7), 1.34, n=8)
    for i in range(3):
        x = 48.82 + .41 * i
        g.rod('black', (x, 0, 7), (x + .3, 0, 7), 1.54, n=20)
    _rim(g, 'steel', 49.81, 50.63, 7, 1.55, .91)
    for i in range(8):
        angle = tau * i / 8
        g.box('black', (51.79, 1.34 * sin(angle), 7 + 1.34 * cos(angle)),
              (2.74, .66, .41), .11, rot=(-i * 45, 0, 0))
    _rim(g, 'steel', 52.96, MUZZLE[0], 7, 1.58, .92)


def _sights(g):
    g.box('black', (17.08, 0, 9.12), (46.65, 2.54, .58), .1)
    for i in range(39):
        x = -5.84 + i * 1.2
        g.box('steel', (x, 0, 9.57), (.78, 3.02, .59), .135)
    for x in (-3.81, 38.71):
        g.box('black', (x, 0, 9.93), (3.87, 3.69, .78), .21)
        for side in (-1, 1):
            _pin(g, x, side * 1.845, 9.9)
            _panel(g, 'black', [(x - 1.42, 10.1), (x + 1.37, 10.1),
                                (x + .63, 12.63), (x - .46, 12.63)],
                   .42, side * 1.51, .1)
    g.box('steel', (-3.81, 0, 10.68), (1.55, 2.81, 1.24), .18)
    _rim(g, 'black', -4.31, -3.27, 12, 1.04, .69, 32)
    _rim(g, 'steel', -4.39, -4.1, 12, .98, .87, 32)
    for side in (-1, 1):
        g.rod('steel', (-3.81, 1.63 * side, 11.31), (-3.81, 2.32 * side, 11.31),
              .86, n=20)
        for i in range(14):
            angle = tau * i / 14
            g.box('black', (-3.81 + .86 * sin(angle), 2.01 * side, 11.31 + .86 * cos(angle)),
                  (.15, .55, .16), .04, rot=(0, i * 360 / 14, 0))
        g.rod('black', (-3.81, 2.32 * side, 11.31), (-3.81, 2.39 * side, 11.31),
              .62, n=20)
        g.rod('brass', (-4.65, .71 * side, 10.73), (-4.57, .71 * side, 10.73),
              .117, n=12)
    g.rod('steel', (38.71, 0, 10.28), (38.71, 0, 10.93), .64, n=8)
    g.rod('black', (38.71, 0, 10.83), (38.71, 0, 12), .22, end_radius=.11)
    g.box('brass', (38.58, 0, 11.81), (.11, .13, .27), .03)


def build(g):
    g.part('Kestrel', 'root')
    _stock(g)
    _grip(g)
    _magazine(g)
    _housing(g)
    _fore_end(g)
    _sights(g)

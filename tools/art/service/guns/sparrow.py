"""Sparrow. Tube-receiver submachine gun: dark resin frame, straight magazine, folding strut stock."""

from math import cos, radians, sin

from solid import Sheet

S = Sheet([(0, -410 / 15), (1264, 854 / 15)], [(14, 12), (434, -16)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
BORE = Z(66)
BONES = {"bolt": (0, 0, BORE), "magazine": (29.7, 0, 3), "muzzle": (56.93, 0, BORE)}


def build(g):
    # Tube receiver with a domed end cap; the port is on the right.
    tube = g.lathe([(X(400), 1.84), (X(962), 1.84)], (0, 0, BORE), 40)
    g.cut(tube, g.box(((X(812) + X(892)) / 2, RIGHT * 1.3, BORE + .75), (X(892) - X(812), 1.9, 1.5)),
          g.box(((X(470) + X(690)) / 2, 1.7, BORE + .1), (X(690) - X(470), 1.0, .5)))
    g.add(tube, "blued", bevel=.04)
    g.add(g.lathe([(X(470), 1.55), (X(935), 1.55)], (0, 0, BORE), 32), "worn", "bolt", bevel=0)
    cap = g.lathe([(X(350), .8), (X(354), 1.25), (X(366), 1.6), (X(384), 1.86), (X(400), 1.95), (X(462), 1.95), (X(465), 1.88)], (0, 0, BORE), 40)
    g.add(cap, "blued", bevel=.03)
    for u in (440, 780, 808, 898, 930):
        g.add(g.lathe([(X(u), 1.9), (X(u) + .08, 1.98), (X(u + 13), 1.98), (X(u + 13) + .08, 1.9)], (0, 0, BORE), 40), "blued", bevel=0)
    # Back plate that carries the stock hinge.
    g.add(g.plate(L((347, 92, .3), (352, 72, .4), (376, 52, .6), (420, 52), (420, 150), (392, 158, .3), (356, 140, .5)), 2.5), "blued", bevel=.15, segments=3)
    for s in (-1, 1):
        wheel = g.lathe([(0, 1.85), (.55, 1.85), (.7, 1.72), (.7, 1.2), (.62, 1.15), (.62, .5), (.8, .45), (.82, 0)], (X(381), 1.2 * s, Z(128)), 36, (0, 0, 90 * s))
        g.add(wheel, "blued", bevel=.03)
    # Cocking handle on the left.
    knob = g.lathe([(0, .33), (1.3, .33), (1.35, .5), (1.6, .58), (2.0, .5), (2.1, .3)], (X(676), 1.4, BORE + .1), 20, (0, 0, 90))
    g.add(knob, "worn", "bolt", bevel=0)
    # Resin frame.
    frame = g.plate(L((410, 78, .1), (772, 78, .1), (772, 128, .4), (752, 156, 1.0), (716, 164, .6), (560, 158, .4), (452, 160, .4), (396, 160, .5), (392, 120)), 3.7)
    for s in (-1, 1):
        g.cut(frame, g.plate(L((416, 82), (680, 82), (690, 104, .1), (640, 122, .1), (416, 122)), .24, 1.85 * s))
        for i in range(6):
            g.cut(frame, g.plate(L((628 - i * 4, 126 + i * 5), (764, 126 + i * 5), (764, 127.8 + i * 5), (628 - i * 4, 127.8 + i * 5)), .14, 1.85 * s))
    g.add(frame, "resin", bevel=.22, segments=3)
    for s in (-1, 1):
        g.add(g.plate(L((698, 104, .1), (764, 104, .1), (764, 118, .1), (690, 118, .1)), .2, 1.86 * s), "blued", bevel=.04)
        for u, v in ((456, 106), (736, 111)):
            g.pin(X(u), Z(v), s, 1.75 if u < 700 else 1.95, .34, "worn", slot=True)
    g.add(g.lathe([(0, .95), (.45, .95), (.55, .8)], (X(718), 0, Z(158)), 24, (0, 90, 0)), "blued", bevel=0)
    # Grip with horizontal ribs.
    grip = g.plate(L((386, 150), (462, 150), (456, 184, .4), (440, 216, .8), (398, 292, .5), (380, 306, .4), (336, 290, .4), (331, 270, .4), (352, 226, 1), (378, 184, 1)), 6)
    lean = [(150, 424, 2.9, 1.45), (200, 408, 2.7, 1.5), (250, 382, 2.7, 1.55), (310, 356, 2.9, 1.62)]
    g.meet(grip, g.loft([g.pill(Z(v), X(u), 0, a, b, 3, 36) for v, u, a, b in lean], "z"))
    g.add(grip, "resin", bevel=.08)
    for s in (-1, 1):
        field = g.plate(L((396, 178, .3), (438, 180, .3), (424, 214, .4), (386, 284, .3), (350, 272, .3), (366, 230, .5)), 2, 2.2 * s)
        g.meet(field, g.loft([g.pill(Z(v), X(u), 0, a + .03, b + .07, 3, 36) for v, u, a, b in lean], "z"))
        for i in range(13):
            g.cut(field, g.box((X(394), 1.6 * s, Z(184 + i * 7.6)), (9, 1.0, .16)))
        g.add(field, "resin", bevel=0)
        g.pin(X(397), Z(226), s, 1.6, .42, "worn", slot=True)
    g.add(g.bar(L((452, 160), (460, 206, 1.7), (546, 207, 1.7), (550, 156)), 1.5, .34), "resin", bevel=.1)
    g.add(g.bar(L((490, 152), (496, 168, .5), (488, 182, .5), (500, 196)), .8, .36), "worn", "trigger", bevel=.08)
    # Magazine housing with pressed ribs, and the magazine.
    house = g.plate(L((776, 88, .1), (908, 88, .1), (906, 99, .2), (890, 104, .3), (884, 132), (892, 166, .1), (828, 170, .1), (824, 134, .3), (800, 126, .5), (780, 110, .4)), 3.0)
    g.add(house, "blued", bevel=.12)
    for s in (-1, 1):
        for v in (100, 113, 128, 142, 155):
            w = 26 if v < 120 else 36
            c = 862 if v < 120 else 857
            g.add(g.plate(L((c - w / 2, v - 2.5, .14), (c + w / 2, v - 2.5, .14), (c + w / 2, v + 2.5, .14), (c - w / 2, v + 2.5, .14)), .16, 1.52 * s), "blued", bevel=.04)
        g.pin(X(800), Z(110), s, 1.5, .24, "worn")
    g.add(g.lathe([(0, .8), (.5, .8), (.62, .66)], (X(842), RIGHT * 1.45, Z(112)), 20, (0, 0, -90)), "blued", bevel=0)
    mag = g.plate(L((832, 120), (881, 120), (879, 428, .08), (830, 428, .08)), 2.25)
    for s in (-1, 1):
        for u in (846, 864):
            g.cut(mag, g.plate(L((u - 2.5, 182, .1), (u + 2.5, 182, .1), (u + 2.5, 392, .1), (u - 2.5, 392, .1)), .16, 1.12 * s))
    g.add(mag, "blued", "magazine", bevel=.12)
    g.add(g.plate(L((827, 425, .1), (882, 425, .1), (882, 434, .1), (827, 434, .1)), 2.5), "blued", "magazine", bevel=.07)
    # Barrel nut, barrel, resting bar.
    nut = g.extrude([(1.72 * cos(radians(a)), BORE + 1.72 * sin(radians(a)), .2) for a in range(0, 360, 60)], X(958), X(997), "x")
    g.add(nut, "blued", bevel=.1)
    barrel = g.lathe([(X(990), 1.12), (X(1010), 1.05), (X(1202), .78), (X(1204), .92), (X(1238), .92), (X(1240), .8), (X(1244), 1.02), (X(1260), 1.02), (X(1264), .9)], (0, 0, BORE), 32)
    g.cut(barrel, g.lathe([(X(1230), .46), (X(1270), .46)], (0, 0, BORE), 20))
    for u in (1249, 1255):
        g.cut(barrel, g.pipe([(X(u), 1.3), (X(u + 3), 1.3)], .92, (0, 0, BORE), 32))
    g.add(barrel, "blued", bevel=.03)
    g.add(g.lathe([(X(1232), .44), (X(1234), .44)], (0, 0, BORE), 14), "void", bevel=0)
    bar = g.plate(L((1000, 80), (1146, 80), (1172, 86, .2), (1164, 104, .2), (1152, 110, .2), (1142, 100, .3), (1138, 91, .2), (1000, 88)), .75)
    g.add(bar, "resin", bevel=.12)
    # Sights at Z 12: notch behind, hooded post ahead.
    g.add(g.plate(L((596, 42), (606, 32, .2), (648, 32, .2), (656, 42)), 1.9), "blued", bevel=.08)
    leaf = g.plate(L((612, 36), (614, 13, .15), (624, 13, .15), (630, 36)), 1.5)
    g.cut(leaf, g.box((X(620), 0, 12.05), (3, .34, .75)))
    g.add(leaf, "blued", bevel=.04)
    g.add(g.plate(L((1198, 58), (1212, 38, .3), (1234, 38, .2), (1240, 58)), 1.1), "blued", bevel=.1)
    hood = g.lathe([(X(1211), 1.0), (X(1233), 1.0)], (0, 0, 11.75), 32)
    g.cut(hood, g.lathe([(X(1200), .82), (X(1245), .82)], (0, 0, 11.75), 32))
    g.add(hood, "blued", bevel=.03)
    g.add(g.rod((X(1222), 0, 10.4), (X(1222), 0, 12), .17, 12, .11), "black", bevel=0)
    # Stock, unfolded: two struts and a curved butt plate.
    for s in (-1, 1):
        g.add(g.plate(L((372, 118, .4), (376, 138, .4), (46, 194, .2), (42, 180, .2)), .5, 1.45 * s), "blued", bevel=.14, segments=3)
    g.add(g.rod((X(48), -1.5, Z(187)), (X(48), 1.5, Z(187)), .55, 20), "blued", bevel=.08)
    g.add(g.bar(L((16, 110), (26, 150, 2), (42, 190, 2.5), (41, 236, 3), (33, 284)), 3.9, .36), "blued", bevel=.12)
    for s in (-1, 1):
        g.add(g.bar(L((24, 128), (33, 152, 2), (48, 190, 2.5), (47, 230, 3), (41, 262)), .3, .5, 1.8 * s), "blued", bevel=.06)

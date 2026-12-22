"""Sparrow. Tube-receiver submachine gun: dark resin frame, straight magazine, folding strut stock."""

from math import cos, radians, sin

from solid import Sheet, curve

S = Sheet([(0, -410 / 15), (1264, 854 / 15)], [(14, 12), (434, -16)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
BORE = Z(66)
BONES = {"bolt": (0, 0, BORE), "magazine": (29.7, 0, 3), "muzzle": (56.93, 0, BORE)}


def build(g):
    # Tube receiver with a domed end cap; the port is on the right.
    tube = g.lathe([(X(400), 1.84), (X(962), 1.84)], (0, 0, BORE), 40)
    g.cut(tube, g.plate([(X(799), BORE + .75, .2), (X(876), BORE + .75, .2), (X(876), BORE + 1.75, .1), (X(799), BORE + 1.75, .1)], 1.9, RIGHT * 1.3),
          g.box(((X(470) + X(690)) / 2, 1.7, BORE + .1), (X(690) - X(470), 1.0, .5)))
    g.add(tube, "steel", bevel=.04)
    g.add(g.lathe([(X(470), 1.55), (X(935), 1.55)], (0, 0, BORE), 32), "worn", "bolt", bevel=0)
    cap = g.lathe([(X(392), 1.7), (X(396), 1.92), (X(462), 1.92), (X(465), 1.86)], (0, 0, BORE), 40)
    g.add(cap, "steel", bevel=.03)
    for a, b in ((428, 447), (775, 791), (892, 906), (940, 950)):
        g.add(g.lathe([(X(a), 1.88), (X(a) + .08, 1.99), (X(b), 1.99), (X(b) + .08, 1.88)], (0, 0, BORE), 40), "blued", bevel=0)
    # Rounded back plate with a slanted slot, and the stock hinge in it.
    arc = [(411 + 60 * cos(radians(t)), 103 - 60 * sin(radians(t))) for t in range(96, 200, 8)]
    back = g.plate(L((420, 42), *arc, (356, 140, .5), (392, 162, .3), (424, 162), (424, 80)), 3.0)
    g.cut(back, g.plate(L((361, 92, .12), (375, 65, .12), (381, 68, .12), (367, 95, .12)), 5))
    g.add(back, "black", bevel=.25, segments=4)
    for s in (-1, 1):
        wheel = g.lathe([(0, 1.8), (.4, 1.8), (.62, 1.6), (.72, 1.2), (.74, .4), (.84, .36), (.86, 0)], (X(389), 1.35 * s, Z(127)), 40, (0, 0, 90 * s))
        g.add(wheel, "black", bevel=.03)
    # Cocking handle on the left.
    knob = g.lathe([(0, .33), (1.3, .33), (1.35, .5), (1.6, .58), (2.0, .5), (2.1, .3)], (X(676), 1.4, BORE + .1), 20, (0, 0, 90))
    g.add(knob, "worn", "bolt", bevel=0)
    # Resin frame: a raised upper panel, fine grooves below it and a round nose.
    frame = g.plate(L((410, 78, .1), (771, 78, .1), (772, 112, .8), (766, 138, 1.4), (740, 162, 1.2), (560, 158, .4), (548, 155, .3), (452, 160, .4), (396, 162, .5), (392, 120)), 3.5)
    for s in (-1, 1):
        g.cut(frame, g.plate(L((428, 118.5), (640, 118.5), (640, 120), (428, 120)), .14, 1.75 * s))
    g.add(frame, "resin", bevel=.3, segments=4)
    for s in (-1, 1):
        for i in range(8):
            v = 123 + i * 2.7
            rib = g.plate(L((640 - i * 2, v), (758 - i * 2.6, v), (757 - i * 2.6, v + 1.5), (639 - i * 2, v + 1.5)), .12, 1.76 * s)
            g.add(rib, "resin", bevel=.03, segments=1)
        g.add(g.plate(L((416, 78, .5), (770, 78, .1), (770, 109, .2), (742, 111, .3), (696, 106, .3), (684, 116, .3), (418, 115, .5)), .5, 1.72 * s), "resin", bevel=.14, segments=3)
        g.add(g.plate(L((698, 110, .1), (764, 113, .1), (764, 119, .1), (694, 119, .1)), .24, 1.76 * s), "blued", bevel=.04)
        g.pin(X(460), Z(106), s, 1.96, .32, "worn", slot=True)
        g.pin(X(739), Z(114), s, 1.86, .26, "worn", slot=True)
    boss = g.lathe([(0, .98), (.7, .98), (.8, .85), (.8, .5), (.3, .45), (.3, 0)], (X(722), 0, Z(152)), 28, (0, 90, 0))
    g.add(boss, "resin", bevel=0)
    # Grip with horizontal ribs.
    grip = g.plate(L((388, 150), (464, 150), (463, 200, .3), (449, 211, 1), (404, 280, 1), (399, 295, .5), (383, 301, .5), (351, 294, .5), (336, 281, .5),
                     (337, 259, .8), (390, 178, 1), (389, 160)), 6)
    lean = [(150, 426, 2.9, 1.45), (200, 412, 2.7, 1.5), (250, 380, 2.8, 1.58), (310, 352, 3.1, 1.68)]
    g.meet(grip, g.loft([g.pill(Z(v), X(u), 0, a, b, 2.8, 36) for v, u, a, b in lean], "z"))
    g.add(g.soften(grip, .22, 2600, .11), "resin")
    for s in (-1, 1):
        field = g.plate(L((398, 172, .3), (440, 172, .3), (438, 200, .6), (396, 272, .5), (386, 286, .3), (352, 280, .3), (354, 262, .5), (398, 200, .8)), 2, 2.2 * s)
        g.meet(field, g.loft([g.pill(Z(v), X(u), 0, a + .02, b + .05, 2.8, 36) for v, u, a, b in lean], "z"))
        for i in range(24):
            g.cut(field, g.box((X(396), 1.62 * s, Z(176 + i * 4.5)), (9, .5, .13)))
        g.add(field, "resin", bevel=0)
        g.pin(X(400), Z(222), s, 1.6, .34, "worn")
    guard = g.plate(L((446, 150), (556, 150), (549, 162, .4), (544, 192, 1), (528, 205, .9), (480, 205, .9), (456, 200, .6)), 1.5)
    g.cut(guard, g.plate(L((467, 154, .8), (541, 154, .8), (541, 197, 1.3), (467, 197, 1.3)), 4))
    g.add(g.soften(guard, .1, 1500, .07), "resin")
    g.add(g.plate(L((486, 150), (500, 150), (497, 176, 1), (508, 196, .1), (500, 194, .5), (486, 176, 1)), .75), "steel", "trigger", bevel=.1)
    # Magazine housing with pressed ribs, and the magazine.
    house = g.plate(L((776, 88, .1), (903, 88, .1), (889, 101, .5), (887, 135, .8), (892, 166, .1), (827, 166, .1), (831, 141, .4), (826, 129, .4), (797, 127, .8), (777, 111, .8)), 3.0)
    g.add(house, "steel", bevel=.14, segments=3)
    for s in (-1, 1):
        for a, b, v in ((853, 876, 96), (853, 876, 112), (837, 877, 129), (837, 877, 147)):
            g.add(g.plate(L((a, v - 3, .17), (b, v - 3, .17), (b, v + 3, .17), (a, v + 3, .17)), .2, 1.5 * s), "steel", bevel=.07)
        g.add(g.plate(L((806, 97, .5), (844, 97, .5), (844, 114, .5), (806, 114, .5)), .14, 1.5 * s), "steel", bevel=.05)
        g.pin(X(803), Z(107), s, 1.54, .2, "worn")
        g.pin(X(819), Z(119), s, 1.48, .17, "worn")
    mag = g.plate(L((832, 120), (881, 120), (879, 428, .08), (830, 428, .08)), 2.25)
    for s in (-1, 1):
        for u in (845, 861):
            g.cut(mag, g.plate(L((u - 2, 182, .08), (u + 2, 182, .08), (u + 2, 386, .08), (u - 2, 386, .08)), .16, 1.12 * s))
    g.add(mag, "steel", "magazine", bevel=.12)
    g.add(g.plate(L((827, 425, .1), (882, 425, .1), (882, 434, .1), (827, 434, .1)), 2.5), "steel", "magazine", bevel=.07)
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
        g.add(g.plate(L((372, 118, .4), (376, 138, .4), (46, 194, .2), (42, 180, .2)), .75, 1.35 * s), "steel", bevel=.25, segments=4)
    g.add(g.rod((X(48), -1.5, Z(187)), (X(48), 1.5, Z(187)), .55, 20), "blued", bevel=.08)
    g.add(g.bar(L((16, 110), (26, 150, 2), (42, 190, 2.5), (41, 236, 3), (33, 284)), 3.9, .36), "steel", bevel=.12)
    for s in (-1, 1):
        g.add(g.bar(L((24, 128), (33, 152, 2), (48, 190, 2.5), (47, 230, 3), (41, 262)), .3, .5, 1.8 * s), "blued", bevel=.06)

"""Kestrel. Short gas-operated carbine: carry handle, railed fore-end, four-position stock."""

from math import atan2, degrees

from solid import Sheet, ring

S = Sheet([(0, 54 - 1250 / 15.4), (1250, 54)], [(16, 12), (75, 9.14), (108, 7), (400, 7 - 292 / 15.4)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
# The game hides the foregrip bone when a launcher is mounted.
BONES = {"muzzle": (54, 0, 7), "foregrip": (29.9, 0, 4)}


def build(g):
    # Upper receiver with a rounded back and a flat top.
    upper = g.plate(L((372, 90, .2), (396, 78, .3), (662, 74, .1), (666, 82, .1), (666, 132), (540, 132), (372, 126, .2)), 8)
    g.meet(upper, g.extrude([(-1.5, 4), (-1.55, 7.4, .5), (-1.2, 9.3, .4), (1.2, 9.3, .4), (1.55, 7.4, .5), (1.5, 4)], -30, 60, "x"))
    g.cut(upper, g.plate(L((526, 96, .3), (642, 96, .3), (642, 119, .1), (526, 119, .1)), 1.6, RIGHT * 1.5))
    g.add(upper, "alloy", bevel=.07)
    # Bolt carrier in the port, with the gas vents.
    carrier = g.lathe([(X(500), 1.12), (X(650), 1.12)], (0, 0, 7.1), 32)
    g.cut(carrier, g.box((X(610), RIGHT * 1.15, 7.3), (1.3, .25, .7)), g.lathe([(X(583), 1.02), (X(586), 1.02), (X(586), 2), (X(583), 2)], (0, 0, 7.1), 32))
    g.add(carrier, "satin", "bolt", bevel=.02)
    for z in (7.5, 6.9):
        g.add(g.lathe([(0, .13), (.05, .13)], (X(596), RIGHT * 1.09, z), 12, (0, 0, -90)), "void", "bolt", bevel=0)
    # Dust cover, hanging open on its hinge.
    cover = g.plate(L((524, 125, .1), (643, 125, .1), (643, 144, .3), (636, 150, .3), (531, 150, .3), (524, 144, .3)), .2, RIGHT * 1.7)
    for a, b in ((530, 571), (597, 638)):
        g.cut(cover, g.plate(L((a, 127, .15), (b, 127, .15), (b, 145, .3), (a, 145, .3)), .12, RIGHT * 1.82))
    g.add(cover, "alloy", bevel=.04)
    latch = g.plate(L((577, 130, .1), (590, 130, .1), (590, 146, .1), (585, 149, .1), (577, 146, .1)), .34, RIGHT * 1.74)
    g.cut(latch, *[g.box((X(583.5), RIGHT * 1.95, Z(133 + i * 4)), (2, .14, .09)) for i in range(4)])
    g.add(latch, "black", bevel=.04)
    g.add(g.rod((X(521), RIGHT * 1.66, Z(121)), (X(664), RIGHT * 1.66, Z(121)), .15, 12), "black", bevel=0)
    for u in (524, 646):
        g.add(g.rod((X(u), RIGHT * 1.6, Z(121)), (X(u + 7), RIGHT * 1.6, Z(121)), .27, 14), "alloy", bevel=.04)
    # Case deflector: a faceted wedge behind the port.
    wedge = g.extrude([(X(488), RIGHT * 1.3), (X(503), RIGHT * 2.15, .15), (X(516), RIGHT * 2.2, .15), (X(527), RIGHT * 1.55), (X(527), RIGHT * 1.2), (X(488), RIGHT * 1.2)],
                      Z(108), Z(79), "z")
    g.meet(wedge, g.plate(L((497, 79, .2), (527, 79, .1), (527, 94, .1), (515, 109, .2), (490, 104, .2)), 8))
    g.add(wedge, "alloy", bevel=.12, segments=3)
    # Forward assist: fat housing, sliced at the front, with a ribbed button.
    tube = g.lathe([(0, .92), (X(474) - X(396), .92)], n=28)
    g.cut(tube, g.box((X(474) - X(396) + .15, -1.05, 0), (3.2, 1.2, 4), (0, 0, 28)))
    g.add(g.move(tube, (X(396), RIGHT * 1.22, Z(102)), (0, 2, 5)), "alloy", bevel=.08)
    knob = g.lathe([(-.95, .5), (-.9, .72), (-.2, .74), (-.12, .6), (.2, .6)], n=24)
    g.cut(knob, *[g.box((-.55, .74 * a, .74 * b), (.5, .1, .1)) for a, b in ring(14, 1)])
    g.add(g.move(knob, (X(396), RIGHT * 1.22, Z(102)), (0, 2, 5)), "black", bevel=0)
    # Charging handle.
    g.add(g.extrude([(X(376), -2.0, .25), (X(389), -2.0, .3), (X(394), -.75, .2), (X(424), -.6), (X(424), .6), (X(394), .75, .2),
                     (X(389), 2.0, .3), (X(376), 2.0, .25)], Z(87), Z(77), "z"), "black", bevel=.07)
    # Lower receiver, magazine well, fence.
    g.add(g.plate(L((366, 122, .2), (560, 124), (560, 190), (458, 190, .2), (404, 188, .8), (394, 172, 1), (368, 160, .5)), 2.35), "alloy", bevel=.12)
    well = g.plate(L((536, 126), (664, 126, .1), (664, 150, .1), (652, 160, .2), (650, 204, .1), (654, 212, .1), (546, 229, .1),
                     (547, 212, .2)), 2.95)
    for s in (-1, 1):
        g.cut(well, g.plate(L((560, 168, .15), (640, 168, .15), (638, 198, .15), (562, 208, .15)), .12, 1.475 * s))
    g.add(well, "alloy", bevel=.13)
    g.add(g.plate(L((526, 152, .2), (558, 152, .2), (558, 186, .3), (530, 186, .3)), .5, RIGHT * 1.35), "alloy", bevel=.08)
    g.add(g.box((X(543), RIGHT * 1.62, Z(168)), (.85, .2, .85)), "black", bevel=.05)
    for u, v, r in ((443, 161, .4), (488, 168, .14), (521, 157, .16), (412, 143, .42), (655, 143, .4)):
        for s in (-1, 1):
            g.pin(X(u), Z(v), s, 1.18 if u < 600 else 1.4, r, "black")
    # Selector and bolt catch on the left.
    g.add(g.lathe([(-.1, .5), (.28, .5), (.32, .42)], (X(455), 1.2, Z(150)), 20, (0, 0, 90)), "black", bevel=0)
    g.add(g.plate(L((452, 145, .1), (486, 147, .1), (486, 154, .1), (452, 156, .1)), .24, 1.56), "black", bevel=.04)
    g.add(g.plate(L((528, 134, .1), (548, 134, .1), (544, 176, .1), (531, 176, .1)), .35, 1.5), "black", bevel=.06)
    # Carry handle with the rear sight. Everything stays under the sight line.
    handle = g.plate(L((405, 72), (414, 40, .2), (430, 25, .3), (478, 24, .3), (636, 37, .9), (656, 50, .4), (661, 72)), 1.7)
    g.cut(handle, g.plate(L((481, 45, .7), (628, 47, .6), (643, 56, .5), (643, 67, .1), (481, 67, .1)), 5))
    g.cut(handle, g.box((X(560), 0, Z(27)), (X(650) - X(480), .75, .9)))
    g.add(handle, "alloy", bevel=.1)
    g.add(g.rail(X(404), X(664), 2.66, width=2.1, height=.7), "alloy", bevel=0)
    for u in (520, 612):
        g.add(g.lathe([(0, .62), (.55, .62), (.65, .5)], (X(u), 1.2, Z(69)), 20, (0, 0, 90)), "black", bevel=0)
    for a, b in ((458, 496), (622, 662)):
        for s in (-1, 1):
            g.add(g.plate(L((a, 57, .1), (b, 57, .1), (b, 73, .15), (a, 73, .15)), .45, 1.15 * s), "alloy", bevel=.1)
    base = g.plate(L((407, 66), (416, 40, .2), (480, 40, .2), (490, 66)), 2.6)
    for s in (-1, 1):
        g.cut(base, g.plate(L((424, 40, .1), (462, 40, .1), (462, 52, .1), (424, 52, .1)), .9, 1.3 * s))
    drum = g.lathe([(10.0, 1.12), (10.45, 1.12)], n=30, rot=(0, -90, 0), centre=(X(443), 0, 0))
    g.add(drum, "black", bevel=.05)
    g.add(base, "alloy", bevel=.1)
    for s in (-1, 1):
        g.add(g.plate(L((424, 50), (430, 8, .35), (452, -4, .5), (466, 8, .35), (476, 50)), .38, 1.3 * s), "alloy", bevel=.07)
    sight = g.lathe([(0, .82), (.3, .82)], (X(446), 0, 12), 36)
    g.join(sight, g.box((X(446) + .15, 0, 10.9), (.3, 1.5, 1.3)))
    g.cut(sight, g.lathe([(-1, .5), (1, .5)], (X(446), 0, 12), 32))
    g.add(sight, "black", bevel=.05)
    wind = g.lathe([(0, .62), (.1, .92), (.62, .92), (.7, .8), (.7, .45), (.55, .4), (.55, 0)], n=30)
    g.cut(wind, *[g.box((.4, .92 * a, .92 * b), (.5, .09, .09)) for a, b in ring(18, 1)])
    g.add(g.move(wind, (X(440), RIGHT * 1.48, 11.25), (0, 0, -90)), "black", bevel=0)
    # Buffer tube, castle nut, stock.
    g.add(g.lathe([(X(150), 1.45), (X(362), 1.45)], (0, 0, 7), 32), "alloy", bevel=0)
    nut = g.lathe([(X(350), 1.75), (X(366), 1.75)], (0, 0, 7), 32)
    g.cut(nut, *[g.box((X(350), 1.75 * a, 7 + 1.75 * b), (.5, .5, .5)) for a, b in ring(6, 1)])
    g.add(nut, "black", bevel=.04)
    g.add(g.plate(L((364, 78, .3), (374, 78, .3), (374, 142, .3), (364, 142, .3)), 2.9), "black", bevel=.1)
    body = g.plate(L((4, 70, .2), (72, 70, .2), (80, 80, .3), (232, 83, .4), (239, 92, .3), (239, 128, .3), (230, 136, .4), (4, 150)), 8)
    g.meet(body, g.extrude([(-1.5, -4), (-1.95, 5.6, .6), (-1.95, 7.8, .8), (-1.1, 9.8, .6), (1.1, 9.8, .6), (1.95, 7.8, .8),
                            (1.95, 5.6, .6), (1.5, -4)], -40, 0, "x"))
    g.cut(body, g.plate(L((18, 74, .1), (66, 74, .1), (66, 80, .1), (18, 80, .1)), 9))
    for s in (-1, 1):
        g.cut(body, g.plate(L((92, 98, .2), (226, 98, .2), (226, 118, .2), (92, 118, .2)), .25, 1.95 * s))
    g.add(body, "polymer", bevel=.12)
    # Slanted toe behind, hooked release lever in front of it.
    g.cut(body, g.plate(L((20, 137, .15), (60, 137, .15), (60, 146, .15), (20, 146, .15)), 9))
    toe = g.plate(L((3, 138), (110, 138), (104, 154, .3), (66, 157, .4), (16, 222, .3), (3, 222, .2)), 2.7)
    for s in (-1, 1):
        g.cut(toe, g.plate(L((20, 160, .2), (52, 158, .3), (20, 198, .3)), .5, 1.35 * s))
    g.cut(toe, g.plate(L((18, 135, .15), (60, 135, .15), (60, 146, .15), (18, 146, .15)), 9))
    g.add(toe, "polymer", bevel=.12)
    lever = g.plate(L((60, 140), (190, 138), (186, 170, .3), (118, 177, .4), (80, 213, .12), (76, 208, .12), (78, 186, .3), (102, 162, .4), (60, 156)), 1.7)
    g.add(lever, "polymer", bevel=.14, segments=3)
    g.add(g.lathe([(Z(186), .3), (Z(184), .42), (Z(170), .42)], (X(147), 0, 0), 20, (0, -90, 0)), "black", bevel=.03)
    pad = g.plate(L((-2, 72, .3), (8, 70, .1), (8, 222, .1), (-1, 222, .3)), 3.0)
    g.cut(pad, *[g.box((X(-2), 0, Z(86 + i * 12)), (.3, 5, .28)) for i in range(11)])
    g.add(pad, "rubber", bevel=.06)
    # Grip.
    grip = g.plate(L((392, 168), (462, 172), (458, 206, .3), (451, 228, .3), (449, 244, .2), (451, 258, .3), (440, 268, .4),
                     (424, 312, .3), (412, 324, .3), (336, 306, .3), (333, 298, .2), (352, 262, 1), (372, 222, 1), (388, 194, .5)), 6)
    lean = [(168, 428, 3.0, 1.3), (215, 414, 2.75, 1.38), (262, 398, 2.9, 1.45), (326, 376, 3.2, 1.5)]
    g.meet(grip, g.loft([g.pill(Z(v), X(u), 0, a, b, 3, 36) for v, u, a, b in lean], "z"))
    g.join(grip, g.rod((X(445), -1.0, Z(246)), (X(445), 1.0, Z(246)), .62, 20))
    g.add(g.soften(grip, .3, 2200, .12), "polymer")
    for s in (-1, 1):
        field = g.plate(L((386, 212, .3), (438, 218, .3), (430, 262, .4), (412, 304, .3), (352, 290, .3), (366, 254, .5)), 2, 2.2 * s)
        g.meet(field, g.loft([g.pill(Z(v), X(u), 0, a + .04, b + .05, 3, 36) for v, u, a, b in lean], "z"))
        g.add(field, "pebble", bevel=.03)
    guard = g.plate(L((450, 184), (556, 184), (556, 230, .2), (530, 231, .2), (478, 231, .2), (458, 229, .3)), 1.3)
    g.cut(guard, g.plate(L((468, 170), (542, 170), (542, 214, 1), (532, 227.5, .7), (480, 227.5, .7), (468, 214, 1)), 4))
    g.add(guard, "alloy", bevel=.08)
    for u in (474, 538):
        for s in (-1, 1):
            g.pin(X(u), Z(226), s, .64, .15, "worn")
    g.add(g.plate(L((483, 180), (494, 180), (489, 198, .8), (497, 224, .1), (491, 220, .3), (482, 200, .8)), .75), "black", "trigger", bevel=.1)
    # Curved magazine with pressed ribs.
    def follow(a, b):
        # Straight in the well, then an even curve forward.
        run = lambda u, end: [P(u + 27 * max(0, (v - 218) / 146) ** 2, v) for v in range(206, end + 1, 11)]
        return run(b, 360), run(a, 376)[::-1]
    f, b = follow(550, 640)
    mag = g.plate(f + b, 2.2)
    for s in (-1, 1):
        for a, c in ((566, 577), (590, 601), (614, 625)):
            f, b = follow(a, c)
            g.cut(mag, g.plate(f + b, .18, 1.1 * s))
    g.add(mag, "gunmetal", "magazine", bevel=.13)
    g.add(g.plate(L((572, 376, .1), (668, 356, .1), (671, 366, .1), (576, 386, .1)), 2.45), "black", "magazine", bevel=.07)
    # Barrel nut, railed fore-end, vertical grip.
    g.add(g.lathe([(X(664), 1.6), (X(672), 2.0), (X(690), 2.35), (X(697), 2.35)], (0, 0, 7), 40), "black", bevel=.06)
    a, b = X(697), X(928)
    core = g.extrude([(2.05 * c, 7 + 2.05 * d, .35) for c, d in ring(8, 1.06, turn=.5)], a, b, "x")
    for i in range(6):
        x = a + 1.7 + i * 2.35
        for turn in (45, 135):
            g.cut(core, g.move(g.extrude([(x - .75, -.42, .4), (x + .75, -.42, .4), (x + .75, .42, .4), (x - .75, .42, .4)], -5, 5, "z"),
                               (0, 0, 7), (turn, 0, 0)))
    g.cut(core, g.lathe([(a - 1, 1.6), (b + 1, 1.6)], (0, 0, 7), 32))
    g.add(core, "alloy", bevel=.06)
    for turn in (0, 90, 180, 270):
        g.add(g.rail(a + .1, b - .1, 2.85, turn=turn), "alloy", bevel=0)
    x = X(884)
    foregrip = g.lathe([(0, 1.15), (.25, 1.3), (1.2, 1.3), (2.0, 1.12), (3.2, 1.1), (4.4, 1.22), (7.0, 1.3), (7.5, 1.22), (7.7, 1.0)],
                       n=32, squash=1)
    g.cut(foregrip, *[g.pipe([(2.4 + i * .8, 2), (2.65 + i * .8, 2)], 1.1 + .02 * i, n=32) for i in range(6)])
    g.add(g.move(foregrip, (x, 0, 4.1), (0, 90, 0)), "polymer", "foregrip", bevel=.04, segments=1)
    g.add(g.box((x, 0, 4.0), (3.4, 2.5, .55)), "polymer", "foregrip", bevel=.1)
    # Barrel, gas block and triangular front sight.
    g.add(g.lathe([(X(660), .95), (X(1040), .95), (X(1042), .82), (X(1098), .82), (X(1100), .95), (X(1186), .95)], (0, 0, 7), 32),
          "black", bevel=0)
    tower = g.plate(L((936, 100), (944, 82, .3), (975, 30, .3), (984, 24, .1), (1000, 24, .2), (1006, 84, .2), (1006, 100)), 1.3)
    g.cut(tower, g.plate(L((956, 86, .2), (984, 42, .3), (993, 86, .2)), 5))
    g.add(tower, "black", bevel=.09)
    for s in (-1, 1):
        g.add(g.plate(L((974, 34), (980, 5, .3), (998, 5, .3), (1003, 34)), .24, .62 * s), "black", bevel=.05)
    g.add(g.rod((X(990), 0, 10.6), (X(990), 0, 12), .14, 12, .1), "black", bevel=0)
    for u in (938, 984):
        g.add(g.lathe([(X(u), 1.3), (X(u + 22), 1.3)], (0, 0, 7), 32), "black", bevel=.06)
    g.add(g.plate(L((940, 118), (1006, 118), (1002, 134, .2), (944, 134, .2)), 1.0), "black", bevel=.07)
    ringlet = g.bar(L((966, 132), (966, 146, .3), (992, 146, .3), (992, 132)), .28, .22)
    g.add(ringlet, "black", bevel=.03)
    cage = g.lathe([(X(1184), 1.0), (X(1187), 1.12), (X(1246), 1.12), (X(1250), 1.0)], (0, 0, 7), 32)
    g.cut(cage, g.lathe([(X(1200), .62), (X(1260), .62)], (0, 0, 7), 24))
    for a, b in ring(5, 1, turn=.25):
        slot = g.extrude([(X(1206), -.17, .15), (X(1238), -.17, .15), (X(1238), .17, .15), (X(1206), .17, .15)], .4, 2, "z")
        g.cut(cage, g.move(slot, (0, 0, 7), (degrees(atan2(b, a)) - 90, 0, 0)))
    g.add(cage, "black", bevel=.04)
    g.add(g.lathe([(X(1196), .6), (X(1203), .6)], (0, 0, 7), 20), "void", bevel=0)

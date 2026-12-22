"""Kestrel. Short gas-operated carbine: carry handle, railed fore-end, four-position stock."""

from math import atan2, degrees

from solid import Sheet, ring

S = Sheet([(0, 54 - 1250 / 15.4), (1250, 54)], [(16, 12), (75, 9.14), (108, 7), (400, 7 - 292 / 15.4)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
BONES = {"muzzle": (54, 0, 7)}


def build(g):
    # Upper receiver with a rounded back and a flat top.
    upper = g.plate(L((372, 90, .2), (396, 78, .3), (662, 74, .1), (666, 82, .1), (666, 132), (540, 132), (372, 126, .2)), 8)
    g.meet(upper, g.extrude([(-1.5, 4), (-1.55, 7.4, .5), (-1.2, 9.3, .4), (1.2, 9.3, .4), (1.55, 7.4, .5), (1.5, 4)], -30, 60, "x"))
    g.cut(upper, g.box(((X(524) + X(642)) / 2, RIGHT * 1.6, 7.25), (X(642) - X(524), 1.0, 1.55)))
    g.add(upper, "alloy", bevel=.07)
    g.add(g.lathe([(X(500), .95), (X(650), .95)], (0, 0, 7.2), 28), "worn", "bolt", bevel=0)
    cover = g.plate(L((526, 126, .1), (640, 126, .1), (640, 147, .1), (526, 147, .1)), .16, RIGHT * 1.68)
    g.cut(cover, g.plate(L((548, 131), (572, 131), (572, 143), (548, 143)), .1, RIGHT * 1.78),
          g.plate(L((598, 131), (622, 131), (622, 143), (598, 143)), .1, RIGHT * 1.78))
    g.add(cover, "black", bevel=.03)
    g.add(g.rod((X(522), RIGHT * 1.62, Z(124)), (X(646), RIGHT * 1.62, Z(124)), .12, 10), "black", bevel=0)
    g.add(g.plate(L((500, 84, .1), (524, 88, .1), (524, 120, .1), (508, 118, .3)), .7, RIGHT * 1.6), "alloy", bevel=.1)
    # Forward assist and charging handle.
    g.add(g.rod((X(384), RIGHT * 2.0, Z(103)), (X(470), RIGHT * 1.45, Z(99)), .52, 20), "alloy", bevel=.06)
    knob = g.lathe([(0, .5), (.08, .62), (.75, .62), (.85, .52)], n=20)
    g.cut(knob, *[g.box((.45, y * .62, 0), (.5, .1, 2)) for y in (-1, 1)])
    g.add(g.move(knob, (X(372), RIGHT * 2.08, Z(103.5)), (0, 0, 6)), "black", bevel=0)
    g.add(g.extrude([(X(366), -1.9, .2), (X(378), -1.9, .2), (X(384), -.75, .2), (X(420), -.6), (X(420), .6), (X(384), .75, .2),
                     (X(378), 1.9, .2), (X(366), 1.9, .2)], Z(88), Z(78), "z"), "black", bevel=.06)
    # Lower receiver, magazine well, fence.
    g.add(g.plate(L((366, 122, .2), (560, 124), (560, 190), (458, 190, .2), (400, 182, .3), (368, 152, .4)), 2.35), "alloy", bevel=.12)
    well = g.plate(L((536, 126), (664, 126, .1), (664, 150, .1), (652, 160, .2), (650, 212, .1), (655, 224, .1), (544, 224, .1),
                     (547, 212, .2)), 2.95)
    for s in (-1, 1):
        g.cut(well, g.plate(L((560, 168, .15), (640, 168, .15), (638, 208, .15), (562, 208, .15)), .12, 1.475 * s))
    g.add(well, "alloy", bevel=.13)
    g.add(g.plate(L((526, 152, .2), (558, 152, .2), (558, 186, .3), (530, 186, .3)), .5, RIGHT * 1.35), "alloy", bevel=.08)
    g.add(g.box((X(543), RIGHT * 1.62, Z(168)), (.85, .2, .85)), "black", bevel=.05)
    for u, v, r in ((455, 158, .25), (505, 160, .25), (400, 136, .36), (648, 140, .36)):
        for s in (-1, 1):
            g.pin(X(u), Z(v), s, 1.18 if u < 600 else 1.47, r, "black")
    # Selector and bolt catch on the left.
    g.add(g.lathe([(-.1, .5), (.28, .5), (.32, .42)], (X(455), 1.2, Z(150)), 20, (0, 0, 90)), "black", bevel=0)
    g.add(g.plate(L((452, 145, .1), (486, 147, .1), (486, 154, .1), (452, 156, .1)), .24, 1.56), "black", bevel=.04)
    g.add(g.plate(L((528, 134, .1), (548, 134, .1), (544, 176, .1), (531, 176, .1)), .35, 1.5), "black", bevel=.06)
    # Carry handle with the rear sight. Everything stays under the sight line.
    handle = g.plate(L((420, 74), (430, 36, .2), (478, 33, .2), (626, 35, .5), (656, 48, .4), (664, 74)), 1.5)
    g.cut(handle, g.plate(L((484, 47, .25), (616, 48, .3), (640, 58, .2), (644, 67, .1), (484, 67, .1)), 5))
    g.cut(handle, g.box((X(560), 0, Z(33)), (X(640) - X(480), .7, .35)))
    g.add(handle, "alloy", bevel=.14, segments=3)
    g.add(g.rail(X(404), X(664), 2.66, width=2.1, height=.7), "alloy", bevel=0)
    for u in (520, 612):
        g.add(g.lathe([(0, .62), (.55, .62), (.65, .5)], (X(u), 1.2, Z(69)), 20, (0, 0, 90)), "black", bevel=0)
    base = g.plate(L((416, 60), (424, 40, .2), (480, 40, .2), (488, 60)), 2.6)
    g.add(base, "alloy", bevel=.1)
    for s in (-1, 1):
        g.add(g.plate(L((424, 50), (430, 8, .35), (452, -4, .5), (466, 8, .35), (476, 50)), .38, 1.3 * s), "alloy", bevel=.07)
    sight = g.lathe([(0, .82), (.3, .82)], (X(446), 0, 12), 36)
    g.join(sight, g.box((X(446) + .15, 0, 10.9), (.3, 1.5, 1.3)))
    g.cut(sight, g.lathe([(-1, .5), (1, .5)], (X(446), 0, 12), 32))
    g.add(sight, "black", bevel=.05)
    g.add(g.lathe([(0, .72), (.5, .72), (.55, .62)], (X(450), -1.5, 11.3), 24, (0, 0, -90)), "black", bevel=0)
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
    toe = g.plate(L((4, 140), (188, 130), (188, 176, .25), (150, 180, .2), (140, 164, .4), (122, 158, .5), (104, 170, .4), (78, 212, .2),
                    (70, 200, .3), (60, 204, .3), (16, 222, .3), (5, 222, .2)), 2.7)
    g.cut(toe, g.plate(L((20, 158, .15), (92, 152, .3), (62, 186, .4), (20, 204, .2)), 1.5, 1.6),
          g.plate(L((20, 158, .15), (92, 152, .3), (62, 186, .4), (20, 204, .2)), 1.5, -1.6))
    g.add(toe, "polymer", bevel=.12)
    pad = g.plate(L((-2, 72, .3), (8, 70, .1), (8, 222, .1), (-1, 222, .3)), 3.0)
    g.cut(pad, *[g.box((X(-2), 0, Z(86 + i * 12)), (.3, 5, .28)) for i in range(11)])
    g.add(pad, "rubber", bevel=.06)
    # Grip.
    grip = g.plate(L((392, 168), (462, 172), (458, 206, .3), (451, 228, .3), (449, 244, .2), (451, 258, .3), (440, 268, .4),
                     (424, 312, .3), (412, 324, .3), (336, 306, .3), (333, 298, .2), (352, 262, 1), (372, 222, 1), (388, 194, .5)), 6)
    lean = [(168, 428, 3.0, 1.3), (215, 414, 2.75, 1.38), (262, 398, 2.9, 1.45), (326, 376, 3.2, 1.5)]
    g.meet(grip, g.loft([g.pill(Z(v), X(u), 0, a, b, 3, 36) for v, u, a, b in lean], "z"))
    g.add(grip, "polymer", bevel=.07)
    for s in (-1, 1):
        field = g.plate(L((386, 212, .3), (438, 218, .3), (430, 262, .4), (412, 304, .3), (352, 290, .3), (366, 254, .5)), 2, 2.2 * s)
        g.meet(field, g.loft([g.pill(Z(v), X(u), 0, a + .04, b + .05, 3, 36) for v, u, a, b in lean], "z"))
        g.add(field, "pebble", bevel=.03)
    g.add(g.bar(L((452, 184), (470, 214, .6), (482, 221, .5), (550, 221)), 1.25, .3), "alloy", bevel=.06)
    g.add(g.bar(L((488, 178), (494, 192, .6), (488, 206, .5), (494, 214)), .8, .32), "black", "trigger", bevel=.07)
    # Curved magazine with pressed ribs.
    def follow(a, b):
        front = [(b, 206), (b + 3, 270), (b + 13, 320), (b + 26, 360)]
        back = [(a + 28, 376), (a + 13, 330), (a + 3, 274), (a, 206)]
        return [P(*p) for p in front], [P(*p) for p in back]
    f, b = follow(550, 640)
    mag = g.plate(f + b, 2.2)
    for s in (-1, 1):
        for a, c in ((566, 577), (590, 601), (614, 625)):
            f, b = follow(a, c)
            g.cut(mag, g.plate(f + b, .14, 1.1 * s))
    g.add(mag, "alloy", "magazine", bevel=.13)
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
    g.add(g.move(foregrip, (x, 0, 4.1), (0, 90, 0)), "polymer", bevel=.04, segments=1)
    g.add(g.box((x, 0, 4.0), (3.4, 2.5, .55)), "polymer", bevel=.1)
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

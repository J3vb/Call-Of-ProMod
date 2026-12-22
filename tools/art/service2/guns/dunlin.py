"""Dunlin. Folding-stock submachine gun from bent sheet steel: drilled jacket, curved box magazine.

Proportions follow a public side view of the real PPS, 907 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.75
EYE = -18
CARRY = (-20, 10, 22)
BONES = {"sight": (0, 0, SIGHT), "bolt": (20.4, -1, 6.4), "magazine": (26.3, 0, 1), "trigger": (5, 0, 2), "support_l": (26, 0, -1), "muzzle": (59.4, 0, 7)}


def build(g):
    d = Draft(g, 301, 40)
    # Upper cover: one bent sheet with a round top and flared lower edge.
    cover = d.plate([(262, 23.8, 3), (640, 24.5), (640, 60), (300, 60), (262, 60)], 60)
    g.meet(cover, d.body([(255, 23.8, 84, 17.6, 2.35), (650, 24.5, 84, 17.6, 2.35)], step=400, n=52))
    g.cut(cover, d.box(345, 530, 47, 52, -30, -10), d.box(500, 519, 43.5, 52, -30, -10))
    g.cut(cover, d.plate([(531, 10), (592, 10), (592, 32, 2), (580, 34, 2), (531, 34, 2)], 30, -15))
    g.add(cover, "soot", bevel=.05)
    g.add(d.turn([(330, 14.6), (584, 14.6), (586, 12)], 41, 32), "worn", "bolt", bevel=.04)
    # Charging handle: a flat round-ended lever on the right.
    lever = g.extrude([(d.X(499), -1.3), (d.X(500), -2.6, .5), (d.X(496), -4.2, .7), (d.X(512), -4.6, .7), (d.X(517), -2.4, .5), (d.X(517), -1.3)], d.Z(50), d.Z(45.4), "z")
    g.add(lever, "worn", "bolt", bevel=.15, segments=4)
    # Rear cap: steep plate with folded lips.
    cap = d.plate([(263, 23.6, 2), (266, 23.6), (272, 62), (262, 70, 2), (249, 63, 3), (246, 54, 4)], 60)
    g.meet(cap, d.body([(240, 23.6, 84, 17.8, 2.35), (280, 23.6, 84, 17.8, 2.35)], step=100, n=52))
    g.add(cap, "soot", bevel=.1, segments=3)
    g.add(d.plate([(246, 57, 2), (252, 52, 2), (276, 52), (276, 69, 2), (256, 73, 4), (242.6, 66, 3), (243.6, 53.6, 1.4)][2:] + [(247, 51.6, 1)], 37.4), "soot", bevel=.12, segments=3)
    # Lower housing.
    low = d.plate([(276, 55), (648, 55), (648, 71, 1), (596, 71, 1), (596, 72), (300, 71.5, 2), (276, 68, 3)], 35.4)
    g.add(low, "soot", bevel=.12, segments=3)
    for s in (-1, 1):
        g.add(d.plate([(304, 57, 1), (520, 56, 1), (520, 70, 1), (304, 70, 2)], 2, 17.8 * s), "soot", bevel=.07)
        for u, v, r in ((499, 61, .26), (596, 64, .34), (631, 65, .28), (645, 65, .28)):
            g.pin(d.X(u), d.Z(v), s, 1.8, r, "worn", slot=r > .3)
    latch = d.plate([(283, 36, 2), (292, 36, 1), (292, 44, 1), (318, 44.5, 3), (326, 49, 4), (318, 54, 3), (284, 55, 1)], 2, -17.8)
    g.add(latch, "soot", bevel=.06)
    # Stock pivot with eye bolts, two pressed arms and the swinging shoulder plate.
    for s in (-1, 1):
        g.add(d.cross(268, 49, s * 17, s * 20.6, 15.6, 40), "soot", bevel=.09, segments=3)
        g.add(d.cross(268, 49, s * 20, s * 23.4, 6, 28), "worn", bevel=.08)
        g.add(d.cross(268, 49, s * 23, s * 23.6, 3, 20), "void", bevel=0)
        arm = d.plate([(22, 124, 5), (266, 57, 3), (283, 57, 3), (286, 60, 2), (270, 73, 3), (28, 137, 5)], 4.2, 21 * s)
        g.cut(arm, d.plate([(48, 122.5, 2), (252, 66.6, 2), (252, 70, 2), (48, 126, 2)], 3, 23.4 * s))
        g.add(arm, "soot", bevel=.09, segments=3)
    g.add(g.bar(d.L((270, 41), (262, 34, 3), (254, 36, 3), (252, 47, 3), (256, 53)), .28, .28, 2.45), "worn", bevel=.07)
    g.add(d.cross(28, 130, -24, 24, 3.4, 20), "worn", bevel=.05)
    butt = g.bar(d.L((1, 63), (17, 84, 30), (29, 120, 50), (31, 150, 40), (35, 178)), 3.9, .28, step=.8)
    slot = [g.rod((d.X(30) - 4, 0, d.Z(v)), (d.X(30) + 4, 0, d.Z(v)), .95, 24) for v in (158, 104)]
    g.cut(butt, *slot, d.box(-20, 80, 104, 158, -9.5, 9.5))
    g.add(butt, "soot", bevel=.08, segments=3)
    # Grip panels over a steel core.
    out = d.curve((286, 71), (287, 98), (283, 126), (275, 156), (274, 168), (281, 176), (297, 179), (313, 178), (319, 168), (322, 145), (328, 112), (333, 71), count=3)
    grip = d.plate(out, 60)
    g.meet(grip, g.loft([g.pill(d.Z(v), d.X(u), 0, 4.2, w / 10, 2.8, 40) for v, u, w in ((190, 297, 14.6), (160, 299, 15.6), (120, 305, 15), (66, 310, 14.4))], "z"))
    g.add(grip, "oiled", bevel=.28, segments=4)
    for u, v in ((302, 103), (295, 148)):
        for s in (-1, 1):
            g.add(d.cross(u, v, s * 13, s * 15.8, 6.4, 32), "satin", bevel=.05)
            g.add(d.cross(u, v, s * 15, s * 16.2, 2.4, 20), "gunblue", bevel=.03)
    # Guard, trigger and safety blade.
    g.add(g.bar(d.L((338, 70), (333, 84, 9), (334, 99, 9), (348, 108, 10), (386, 109, 10), (398, 98, 9), (396, 70)), 1.35, .2), "soot", bevel=.05)
    g.add(g.bar(d.L((352, 70), (346, 80, 8), (345, 88, 8), (351, 97)), .8, .38), "worn", "trigger", bevel=.09, segments=3)
    g.add(d.plate([(383, 80, 1), (390, 80, 2), (393, 84, 2), (400, 77, 3), (408, 70), (421, 70, 1), (417, 78, 4), (408, 86, 4), (404, 95, 3), (400, 99, 2), (384, 97, 2), (387, 90, 2)], 3), "worn", bevel=.07)
    # Magazine well with ribs and oval window, catch in front of the guard.
    well = d.plate([(533, 66), (591, 66), (593, 119, 2), (554, 121, 2), (546, 92, 6), (533, 84, 2)], 32)
    g.cut(well, d.plate([(554, 90), (590, 90), (592, 140), (557, 140)], 25))
    for s in (-1, 1):
        g.cut(well, d.plate([(557, 84, 9), (577, 84, 9), (577, 114, 9), (557, 114, 9)], 3, 16.4 * s))
        g.join(well, d.plate([(548, 72, 1), (551, 72, 1), (555, 116, 1), (552, 116, 1)], 2, 16 * s), d.plate([(583, 72, 1), (586, 72, 1), (588, 114, 1), (585, 114, 1)], 2, 16 * s))
    g.add(well, "soot", bevel=.09, segments=3)
    g.add(d.plate([(533, 88, 2), (545, 92, 2), (551, 104, 4), (559, 112, 3), (575, 112, 3), (577, 117, 3), (571, 120, 2), (556, 119, 3), (546, 126, 4), (536, 124, 5), (531, 112, 6), (535, 102, 4)], 35.5), "worn", bevel=.09, segments=3)
    a = d.curve((555, 90), (560, 125), (572, 170), (590, 222), (614, 272), count=4)
    b = d.curve((653, 247), (632, 205), (614, 165), (603, 125), (594, 90), count=4)
    mag = d.plate(a + b, 24.6)
    for s in (-1, 1):
        g.cut(mag, d.plate(d.curve((571, 128), (584, 170), (602, 215), (622, 256)) + d.curve((626, 254), (606, 213), (588, 169), (575, 128)), 2, 12.6 * s))
    g.add(mag, "gunblue", "magazine", bevel=.12, segments=3)
    g.add(d.plate([(611, 270), (654, 243.5), (657, 248, 1), (614, 275, 1)], 27), "gunblue", "magazine", bevel=.07)
    # Barrel jacket: narrow drilled sheet that sweeps up from the hinge.
    jacket = d.plate([(640, 25.5), (876, 30), (876, 55), (860, 54.5), (700, 51.5, 20), (676, 54, 20), (660, 62, 20), (649, 71), (640, 71)], 60)
    g.meet(jacket, d.body([(630, 25.5, 90, 17, 2.5), (690, 26.5, 56, 15.4, 2.8), (880, 30, 55, 14.6, 2.8)], step=30, n=36))
    g.cut(jacket, d.body([(620, 27, 88, 15.2, 2.5), (690, 28, 54.4, 13.8, 2.8), (874.4, 31.6, 53.4, 13, 2.8)], step=30, n=32))
    for i, u in enumerate((673, 701.5, 730, 758.5, 787, 815.5, 844)):
        g.cut(jacket, d.cross(u, 39.4 + i * .5, -30, 30, 6.4, 24))
    for u in (690, 726, 762, 798):
        g.cut(jacket, g.rod((d.X(u), 0, d.Z(36)), (d.X(u), 0, d.Z(10)), .42, 18))
    g.cut(jacket, d.turn([(860, 7), (890, 7)], 41, 28))
    g.add(jacket, "soot", bevel=.03, segments=1)
    for s in (-1, 1):
        g.add(d.plate([(646, 28, 1), (649, 28, 1), (649, 46, 1), (646, 46, 1)], 2, 16.6 * s), "soot", bevel=.05)
    g.add(d.drill(d.turn([(590, 9), (872, 8), (878, 8)], 41, 28), 878, 3.9, 41), "worn", bevel=.02)
    # Muzzle brake: bent strap in front of the bore.
    strap = g.bar(d.L((868, 31), (893, 31.5, 6), (905, 37, 7), (906, 49, 7), (895, 58, 6), (868, 55)), 2.4, .22)
    g.cut(strap, d.turn([(890, 5.2), (920, 5.2)], 42, 24))
    g.add(strap, "soot", bevel=.06)
    # Sights: hooded post in front, flip notch behind between two ears.
    g.add(d.plate([(833, 32), (834, 26.5, 1), (872, 27, 1), (873, 33)], 15), "soot", bevel=.07)
    for s in (-1, 1):
        ear = d.plate([(835, 29), (836, 19, 3), (845, 11.5, 4), (853, 9.6, 3), (863, 13, 4), (872, 22, 3), (872, 29)], 1.9, 6.2 * s)
        g.add(ear, "soot", bevel=.05)
        g.pin(d.X(853), d.Z(21), s, .73, .32, "worn")
    g.add(g.lathe([(0, .24), (.6, .22), (.7, .13), (1.5, .11)], (d.X(853), 0, d.Z(27)), 14, (0, -90, 0)), "black", bevel=0)
    g.add(d.plate([(437, 27), (438, 21.4, 1), (475, 21.4, 1), (476, 27)], 18), "soot", bevel=.08)
    for s in (-1, 1):
        g.add(d.plate([(440, 23), (448, 17, 4), (452, 9.5, 3), (460, 9.5, 3), (464, 17, 4), (474, 23)], 2.2, 7.6 * s), "soot", bevel=.06)
        g.pin(d.X(456), d.Z(16), s, .84, .24, "worn")
    leaf = d.plate([(454, 23), (454, 11, 1), (457, 11, 1), (457, 23)], 12)
    g.cut(leaf, d.box(450, 460, 5, 14.5, -1.4, 1.4))
    g.add(leaf, "black", bevel=.03)

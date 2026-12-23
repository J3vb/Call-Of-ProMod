"""Curlew. Semi-automatic rifle: round steel cover, drilled front jacket, looped bolt handle, muzzle brake.

Proportions follow a public side view of the real SVT-40, 1226 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 10.5
EYE = -16
CARRY = (-18, 11, 23)
BONES = {"sight": (0, 0, SIGHT), "bolt": (22, -1, 8), "magazine": (19, 0, 1), "trigger": (4.8, 0, 2), "support_l": (38, 0, 3), "muzzle": (91.8, 0, 7)}


def build(g):
    d = Draft(g, 297, 37)
    stock = d.butt([(-8, 48, 160, 18, 2.7), (16, 48, 157, 20.5, 2.6), (60, 48, 147, 21.6, 2.5), (110, 48.5, 135.5, 21.6, 2.4), (150, 49, 125.5, 20.6, 2.3), (180, 50.5, 118, 19.4, 2.2), (196, 54, 119, 18.8, 2.2),
                    (210, 57.5, 121.5, 18.4, 2.2), (221, 59.5, 119.5, 18.2, 2.2), (232, 59, 109.5, 18.4, 2.3), (246, 55.5, 97.5, 19, 2.4), (264, 48.5, 88, 20, 2.6), (286, 40, 81, 21.2, 2.9),
                    (304, 35.5, 78.5, 22, 3.1), (380, 35, 78, 22.6, 3.2), (460, 34.5, 78, 23, 3.2), (530, 34, 77.5, 23, 3.1), (566, 33.5, 75, 22.6, 3), (610, 33, 69, 21.8, 2.8), (660, 33, 64.5, 21, 2.7), (760, 33, 59.5, 20, 2.6), (886, 33.5, 57, 19, 2.5)],
                   (3, 49), (17, 157), 5, "redwood", "gunblue", step=12, soften=1)
    g.cut(stock, d.box(300, 566, 0, 62, -17.4, 17.4), d.box(446, 528, 60, 90, -12.5, 12.5), d.box(316, 440, 66, 90, -7, 7))
    for s in (-1, 1):
        g.cut(stock, g.lathe([(d.X(564), .02), (d.X(576), .55), (d.X(655), .55), (d.X(676), .02)], (0, s * 2.42, d.Z(45)), 16))
        g.add(d.cross(538, 54, 18 * s, 23 * s, 4.6, 28), "gunblue", bevel=.05)
        g.pin(d.X(538), d.Z(54), s, 2.28, .3, "worn", slot=True)
    g.add(stock, "redwood", bevel=.05)
    g.add(d.plate([(108, 134), (124, 130), (122, 139, 2), (113, 141, 2)], 7), "gunblue", bevel=.07)
    # Receiver rails with the long round cover and its domed end.
    g.add(d.body([(307, 24, 66, 15.5, 3), (312, 22, 66, 17, 3.2), (566, 21, 66, 17.2, 3.4)], step=300, n=36), "gunblue", bevel=.06)
    for s in (-1, 1):
        g.add(d.slot(308, 440, 25, 31.5, 16 * s, 18.6 * s), "gunblue", bevel=.09)
    cover = d.turn([(299, 0), (299.6, 6), (302, 10), (306, 12.6), (312, 13.6), (330, 13.8), (331, 13.2), (463, 13.2)], 18, 44)
    g.add(cover, "gunblue", bevel=.03)
    g.add(d.turn([(301, 0), (301.6, 4), (304, 7), (308, 8.2), (326, 8.2)], 33, 32), "gunblue", bevel=.03)
    # Bolt carrier in the open action, looped handle on the right.
    carrier = d.body([(424, 6.5, 40, 11.6, 2.5), (558, 7, 40, 11.6, 2.5)], step=200, n=36)
    g.cut(carrier, d.slot(470, 536, 0, 16, -4, 4))
    g.add(carrier, "armory", "bolt", bevel=.05)
    arm = d.plate([(526, 21, 4), (541, 21, 4), (541, 31, 4), (526, 31, 4)], 12, -17)
    g.add(arm, "gunblue", "bolt", bevel=.12, segments=3)
    loop = g.lathe([(-.45, 1.2), (-.3, 1.42), (.3, 1.42), (.45, 1.2)], n=36, rot=(0, 90, 0))
    g.cut(loop, g.rod((0, 0, -1), (0, 0, 1), .92, 32))
    g.move(loop, (d.X(533.5), -3.5, d.Z(25)))
    g.add(loop, "gunblue", "bolt", bevel=.08, segments=3)
    # Receiver ring, charger guide and the rear sight with wide side tabs.
    ring = d.plate([(545, 9, 2), (570, 9, 2), (570, 46), (545, 46)], 60)
    g.meet(ring, d.body([(540, 8.6, 70, 17.4, 2.8), (575, 8.6, 70, 17.4, 2.8)], step=60, n=40))
    g.cut(ring, d.body([(530, 14, 50, 9.6, 2.4), (556, 14, 50, 9.6, 2.4)], step=60, n=32))
    g.add(ring, "gunblue", bevel=.08)
    g.add(d.plate([(556, 12), (557, 5, 1), (566, 5, 1), (567, 12)], 10), "gunblue", bevel=.06)
    g.add(d.plate([(568, 12), (572, 4.5, 3), (636, 9, 2), (642, 14)], 19), "gunblue", bevel=.08)
    g.add(d.plate([(570, 1.5, 1), (640, 7.5, 1), (640, 10.5, 1), (570, 5.5, 1)], 12), "gunblue", bevel=.05)
    for s in (-1, 1):
        g.add(d.plate([(570, 0, 2), (584, 0, 2), (584, 9, 2), (570, 9, 2)], 5, 12.6 * s), "gunblue", bevel=.09)
        g.add(d.cross(577, 4.5, 9 * s, 10.4 * s, 3.2, 16), "gunblue", bevel=.03)
        g.add(d.cross(577, 4.5, 15 * s, 17 * s, 3.4, 20), "worn", bevel=.05)
    notch = d.plate([(570, 9), (570, -1, .8), (574, -1, .8), (575, 9)], 21)
    g.cut(notch, d.plate([(560, -5), (580, -5), (580, 3), (560, 3)], 3))
    g.add(notch, "black", bevel=.03)
    # Wooden upper guard with vent slots.
    guard = d.body([(570, 9.5, 34, 19.6, 2.5), (640, 9.8, 34, 19.4, 2.5), (770, 10, 34, 18.8, 2.4), (886, 11.5, 34, 18, 2.4)], step=60, n=36)
    for u0, u1 in ((730, 752), (767, 790), (804, 826), (840, 862)):
        for s in (-1, 1):
            g.cut(guard, d.slot(u0, u1, 19, 25.5, 12 * s, 40 * s))
    g.add(guard, "redwood", bevel=.05)
    g.add(d.turn([(572, 13.5), (880, 12.5)], 29, 28), "void", bevel=0)
    # Band, drilled upper jacket and the ribbed lower cage.
    g.add(d.body([(885, 10, 59, 19.6, 2.5), (889, 9.4, 59.5, 20, 2.5), (901, 9.4, 58.5, 19.6, 2.5)], step=6, n=36), "gunblue", bevel=.06)
    top = d.body([(900, 12, 33, 16.6, 2.6), (1052, 13.5, 33, 15.4, 2.6), (1060, 16, 33, 14.4, 2.6)], step=80, n=36)
    g.cut(top, d.body([(895, 14, 60, 14.6, 2.6), (1050, 15.5, 60, 13.4, 2.6)], step=200, n=32))
    low = d.body([(900, 32, 48.5, 16.2, 2.8), (1046, 32, 46, 14.8, 2.8)], step=200, n=36)
    g.cut(low, d.body([(895, 10, 46, 14.2, 2.8), (1040, 10, 43.6, 12.8, 2.8)], step=200, n=32))
    for i in range(8):
        u = 917 + i * 16.7
        g.cut(top, d.cross(u, 24, -30, 30, 3.3, 20))
        if i < 7:
            g.cut(low, d.slot(u + 2, u + 12, 38, 43, -30, 30))
    g.add(top, "gunblue", bevel=.04, segments=1)
    g.add(low, "gunblue", bevel=.04, segments=1)
    g.add(d.turn([(1050, 9), (1052, 11), (1068, 11), (1070, 9), (1086, 9), (1087, 7)], 35, 28), "gunblue", bevel=.05)
    g.add(d.turn([(1040, 6), (1064, 6), (1065, 3.4), (1071, 3.4)], 23, 20), "gunblue", bevel=.05)
    # Barrel, slotted brake, hooded sight, cleaning rod.
    g.add(d.turn([(570, 12), (880, 9.5), (1085, 6.6), (1168, 6.4)], n=28), "gunblue", bevel=.02)
    brake = d.turn([(1165, 7), (1168, 8.2), (1213, 8.2), (1215, 7.2)], n=32)
    for i in range(6):
        for s in (-1, 1):
            g.cut(brake, d.box(1172 + i * 6.6, 1175.4 + i * 6.6, 28.6, 41, 4 * s, 12 * s))
    g.add(d.drill(brake, 1215, 4.4), "gunblue", bevel=.03)
    collar = d.turn([(1138, 8), (1139, 8.8), (1156, 8.8), (1157, 8)], n=28)
    g.join(collar, d.plate([(1140, 34), (1141, 12), (1154, 12), (1155, 34)], 8))
    g.add(collar, "gunblue", bevel=.05)
    hood = d.turn([(1139, 7.4), (1155, 7.4)], 6.5, 32)
    g.cut(hood, d.turn([(1100, 6), (1200, 6)], 6.5, 32))
    g.add(hood, "gunblue", bevel=.03)
    g.add(g.extrude([(-.12, d.Z(13)), (-.04, d.Z(2)), (.04, d.Z(2)), (.12, d.Z(13))], d.X(1145), d.X(1149), "x"), "black", bevel=0)
    g.add(d.turn([(895, 2.3), (1196, 2.3), (1197, 3.2), (1205, 3.2)], 53, 14), "worn", bevel=.02)
    g.add(d.plate([(1118, 42), (1134, 42), (1134, 60, 2), (1120, 60, 2), (1118, 54, 1)], 8), "gunblue", bevel=.08)
    # Trigger group, magazine and its catch.
    g.add(d.plate([(316, 74), (442, 74), (442, 80, 1), (316, 80, 1)], 15), "gunblue", bevel=.05)
    g.add(d.plate([(317, 78), (332, 78), (330, 86, 2), (324, 86, 3), (320, 84)], 9), "gunblue", bevel=.06)
    g.add(g.bar(d.L((319, 79), (319, 98, 7), (330, 107, 14), (356, 107.5, 13), (373, 98, 12), (375, 88, 8), (372, 79)), 1.3, .26), "gunblue", bevel=.06)
    g.add(g.bar(d.L((350, 78), (343, 90, 12), (343, 96, 8), (349, 104)), .8, .38), "worn", "trigger", bevel=.08, segments=3)
    g.add(g.bar(d.L((438, 78), (434, 88, 12), (424, 102)), 1.0, .34), "gunblue", bevel=.08)
    mag = d.plate([(446, 66), (526, 66), (524.5, 104, 60), (528, 136), (453, 147.5), (449, 110, 60)], 23.5)
    for s in (-1, 1):
        g.cut(mag, d.plate([(458, 84, 3), (516, 84, 3), (517, 126, 3), (461, 134, 3)], 1, 11.8 * s))
    g.add(mag, "phosphate", "magazine", bevel=.12, segments=3)
    g.add(d.plate([(451, 146, 1), (529.5, 134, 1), (530, 137.5, 1), (452, 150, 1)], 25.5), "phosphate", "magazine", bevel=.05)

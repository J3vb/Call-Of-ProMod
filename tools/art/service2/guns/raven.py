"""Raven. Stamped assault rifle: ribbed curved magazine, sheet hand guard, wooden butt.

Proportions follow a public side view of the real StG 44, 940 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 13.3
EYE = -20
CARRY = (-26, 11, 26)
BONES = {"sight": (0, 0, SIGHT), "bolt": (12, 1, 10), "magazine": (17, 0, 1), "trigger": (5, 0, 1.5), "support_l": (32, 0, 5), "muzzle": (62.2, 0, 7)}


def build(g):
    d = Draft(g, 622, 78.5, flip=True)
    # Barrel with thread cap and hooded front sight.
    g.add(d.drill(d.turn([(400, 9), (150, 8), (148, 7.4), (100, 7.2), (98, 6.4), (46, 6.4), (1, 6.4)], n=28), 1, 4), "gunblue", bevel=.02)
    cap = d.turn([(15.5, 9), (14.5, 9.6), (3, 9.6), (1.5, 8.6)], n=32)
    g.cut(cap, d.turn([(30, 6.2), (-5, 6.2)], n=20))
    for i in range(12):
        g.cut(cap, g.move(g.box((d.X(8.5), 0, .98), (.95, .13, .12)), (0, 0, 7), (i * 30, 0, 0)))
    g.add(cap, "gunblue", bevel=.015, segments=1)
    tower = d.plate([(17, 86, 1), (17, 27), (36, 27), (39, 40, 5), (46, 64, 5), (46, 86, 1)], 17)
    g.cut(tower, d.plate([(22, 34, 2), (32, 34, 2), (37, 60, 2), (22, 60, 2)], 30))
    g.join(tower, d.plate([(22, 33), (33, 33), (38, 61), (22, 61)], 8))
    g.add(tower, "phosphate", bevel=.06)
    hood = d.turn([(17, 10.6), (38, 10.6)], 18.5, 32)
    g.cut(hood, d.turn([(0, 9), (60, 9)], 18.5, 32))
    g.add(hood, "phosphate", bevel=.04)
    g.add(d.plate([(24, 28), (26, 15.5), (29, 15.5), (32, 28)], 1.8), "black", bevel=.02)
    # Gas tube, plug rod and gas block.
    g.add(d.turn([(398, 8), (315, 8), (312, 7), (299, 7), (297, 8), (264, 8), (262, 7), (252, 7), (250, 8), (190, 8), (150, 8)], 51, 28), "gunblue", bevel=.03)
    g.add(d.turn([(152, 5.8), (142, 5.8), (141, 2.3), (106, 2.3), (104, 4), (99, 4), (97, 2.4)], 53, 20), "worn", bevel=.04)
    block = d.plate([(151, 43, 3), (191, 43, 1), (191, 87, 2), (151, 87, 3)], 24)
    for s in (-1, 1):
        g.cut(block, d.slot(160, 185, 58, 72, s * 9.5, s * 20))
    g.add(block, "phosphate", bevel=.12, segments=3)
    # Pressed hand guard with a step, vent holes and a rounded belly.
    guard = d.body([(194, 60, 88, 14, 2.8), (204, 59.5, 89.5, 17.5, 2.8), (216, 59, 91, 19.5, 2.9), (338, 58, 93.5, 20.5, 2.9), (352, 58, 95, 21, 3), (371, 58, 101, 21, 3.2)], step=20, n=32)
    for s in (-1, 1):
        g.cut(guard, d.slot(222, 342, 76, 87, s * 19.6, s * 30))
        for u in (236, 262, 287, 311):
            g.cut(guard, d.cross(u, 81.5, s * 12, s * 25, 2.3, 14))
    g.add(guard, "phosphate", bevel=.05, segments=1)
    # Upper receiver: rounded spine, stamped shoulder and ribs.
    spine = d.body([(371, 42.5, 72, 13.5, 2.4), (650, 42, 72, 13.5, 2.4)], step=300, n=32)
    g.cut(spine, d.slot(508, 648, 50.5, 57, 8, 30))
    # Two pressed grooves leave a round rib along the top.
    for s in (-1, 1):
        g.cut(spine, g.rod((d.X(655), s * .47, d.Z(41.8)), (d.X(476), s * .47, d.Z(42.3)), .11, 12))
    g.add(spine, "gunblue", bevel=.04)
    g.add(d.body([(371, 41.6, 60, 14.2, 2.4), (468, 41.4, 60, 14.2, 2.4)], step=200, n=32), "gunblue", bevel=.05)
    g.add(d.box(510, 646, 51, 56.5, 7, 9.4), "void", bevel=0)
    shell = d.plate([(371, 60, 3), (518, 60, 2), (520, 66, 2), (650, 66), (650, 106), (516, 106), (516, 148, 3), (499, 149, 6), (486, 140, 5), (418, 139, 1), (424, 128, 6), (424, 112, 5), (408, 102, 5), (371, 101, 2)], 40)
    g.cut(shell, d.box(429, 474, 100, 160, -13, 13))
    for s in (-1, 1):
        for u0, u1, v in ((408, 512, 84), (427, 474, 119.5), (427, 476, 131.5)):
            g.cut(shell, d.slot(u0, u1, v - 2, v + 2, s * 19.2, s * 25))
        g.cut(shell, d.slot(524, 646, 76, 82, s * 19, s * 25))
        for u in (379, 395):
            g.cut(shell, d.plate([(u - 2.6, 75, 2), (u + 2.6, 75, 2), (u + 2.6, 91, 2), (u - 2.6, 91, 2)], 4, s * 21))
    g.add(shell, "phosphate", bevel=.07, segments=1)
    # Ejection port with its hinged cover on the right, cocking handle on the left.
    g.add(d.plate([(420, 46, 2), (498, 46, 2), (498, 61, 1), (420, 61, 1)], 3, -12.8), "void", bevel=0)
    g.add(d.plate([(418, 61, 1), (500, 61, 1), (500, 75, 3), (418, 75, 3)], 2.2, -20.6), "gunblue", bevel=.05)
    g.add(d.plate([(424, 48), (494, 48), (494, 59), (424, 59)], 2, -13.8), "worn", "bolt", bevel=.05)
    g.add(d.cross(478, 52, 8, 27, 4.2), "worn", "bolt", bevel=.05)
    g.add(d.cross(478, 52, 25, 33, 6), "worn", "bolt", bevel=.15, segments=3)
    # Rear cap and its cross pin.
    g.add(d.body([(649, 41.5, 109, 19, 3.2), (652, 41, 110, 20.6, 3.4), (688, 41, 110, 20.6, 3.4), (690, 42.5, 109, 19.6, 3.4), (709, 42.5, 109, 19.6, 3.4)], step=60, n=36), "phosphate", bevel=.05)
    g.add(d.cross(668, 97, -22.5, 22.5, 3.6), "worn", bevel=.05)
    for s in (-1, 1):
        g.add(d.cross(490, 122, s * 19, s * 21.5, 7.5), "gunblue", bevel=.06)
        g.pin(d.X(497), d.Z(98), s, 1.98, .34, "worn")
        g.pin(d.X(499), d.Z(140), s, 1.98, .28, "worn")
    # Rear sight ramp.
    g.add(d.plate([(397, 45), (404, 31, 2), (458, 31, 2), (466, 45)], 19), "phosphate", bevel=.07)
    g.add(d.plate([(403, 24, 1), (463, 20, 1), (463, 27, 1), (403, 32)], 13), "gunblue", bevel=.05)
    g.add(d.cross(410, 24, -8, 8, 5.4), "gunblue", bevel=.05)
    g.add(d.plate([(444, 27), (463, 26, 1), (464, 33), (444, 33)], 17), "phosphate", bevel=.06)
    block = d.plate([(445, 13.4, 5), (459, 13.4, 1.5), (461, 25.6, 2), (445, 25.6, 5)], 25)
    g.cut(block, d.box(430, 480, 5, 18, -2.3, 2.3))
    g.add(block, "gunblue", bevel=.06)
    for s in (-1, 1):
        g.add(d.cross(452.5, 19.5, 12 * s, 14.4 * s, 4.4, 28), "gunblue", bevel=.03)
        g.add(d.gear(452.5, 19.5, 14 * s, 17.6 * s, 5.4, 22, .5), "worn", bevel=0)
    # Trigger housing with guard and grip core in one stamping.
    frame = d.plate([(515, 84), (650, 84), (650, 108), (640, 110, 6), (633, 122, 8), (640, 137), (684, 196, 5), (684, 206, 8), (653, 226, 10), (641, 222, 5), (641, 211, 3),
                     (613, 167, 6), (601, 163, 5), (591, 174, 10), (578, 177, 5), (556, 177, 8), (541, 168, 10), (530, 151, 6), (515, 149)], 30)
    g.cut(frame, d.plate([(560, 137, 10), (588, 137, 10), (594, 152, 10), (588, 167, 9), (574, 172.5, 8), (561, 171, 9), (556, 154, 10)], 80))
    for s in (-1, 1):
        g.cut(frame, d.plate([(550, 128), (604, 128), (604, 190), (532, 190), (524, 150)], 12, s * 14))
    g.add(frame, "phosphate", bevel=.08)
    for s in (-1, 1):
        g.add(d.plate([(524, 86, 3), (556, 86, 3), (557, 104, 3), (548, 114, 4), (524, 114, 3)], 2.4, 15.4 * s), "phosphate", bevel=.06)
        for u, v, r in ((533, 110, .42), (582, 114, .3), (548, 111, .46)):
            g.pin(d.X(u), d.Z(v), s, 1.5 if u > 560 else 1.62, r, "worn")
        g.add(d.cross(614, 102, s * 14, s * 18, 5.4), "worn", bevel=.05)
    g.add(d.plate([(588, 120, 4), (597, 118, 4), (603, 134, 2), (601, 147, 2), (597, 147, 2), (595, 132, 3)], 2.6, 16), "worn", bevel=.05)
    g.add(g.bar(d.L((570, 134), (576, 146, 14), (575, 158, 9), (570, 165)), .85, .42), "worn", "trigger", bevel=.09, segments=3)
    # Ribbed grip panels.
    for s in (-1, 1):
        panel = d.plate([(622, 135, 2), (636, 136.5, 2), (678, 194, 6), (677, 206, 6), (653, 219.5, 7), (645, 213, 3), (608, 158, 4)], 5.5, 16.2 * s)
        for i in range(11):
            v = 146 + i * 6.2
            g.cut(panel, d.box(600, 690, v, v + 1.6, s * 18.2, s * 22))
        g.add(panel, "umber", bevel=.06)
        g.pin(d.X(645), d.Z(178), s, 1.88, .34, "worn", slot=True)
    # Curved magazine with three pressed ribs per side.
    front = [(424, 138), (424, 170), (420, 203), (413, 236), (402, 270), (380, 318)]
    rear = [(477, 138), (476, 172), (471, 213), (463, 251), (451, 290), (430, 341)]
    f, r = Draft.curve(*front, count=3), Draft.curve(*rear, count=3)
    g.add(d.plate([*f, *reversed(r)], 24), "gunblue", "magazine", bevel=.12, segments=3)
    blend = lambda t: [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(f, r)][3:-1]
    for s in (-1, 1):
        for t in (.2, .42, .64):
            g.add(d.plate([*blend(t), *reversed(blend(t + .1))], 2.2, 12 * s), "gunblue", "magazine", bevel=.06)
    g.add(d.plate([(378, 316.5, 1), (432, 341, 1), (430, 345, 1), (376.5, 321, 1)], 26), "phosphate", "magazine", bevel=.06)
    # Butt stock with trap plate and sling slot.
    stock = d.body([(708, 43.5, 108.5, 19, 3), (724, 44, 109, 19.4, 2.9), (736, 48, 110.5, 19.4, 2.8), (750, 55, 115.5, 19, 2.7), (770, 62, 124.5, 18.8, 2.6), (800, 65, 137.5, 19, 2.6),
                    (850, 65.5, 160, 19.6, 2.6), (880, 66.5, 174, 19.8, 2.7), (902, 68, 184.5, 19.8, 2.8), (916, 69, 192, 19.4, 2.8), (927, 71, 193, 18.6, 2.8), (933.5, 76, 186, 16.5, 2.7)], step=12, soften=1)
    g.cut(stock, d.plate([(839, 111, 1.5), (845, 113, 1.5), (840, 135, 1.5), (834, 133, 1.5)], 80))
    for s in (-1, 1):
        g.cut(stock, d.plate([(824, 110, 8), (856, 108, 12), (868, 124, 12), (858, 139, 10), (832, 135, 10)], 8, 21 * s))
    g.add(stock, "oiled", bevel=.05)
    g.add(d.plate([(856, 64.5, 1), (922, 67, 3), (934, 70, 6), (941.5, 84, 5), (937, 97, 2), (931, 97), (929, 82, 4), (918, 72), (856, 70)], 22), "phosphate", bevel=.08)
    butt = d.plate([(929, 160), (935, 160, 1), (934, 184, 7), (918, 196, 8), (884, 182, 1), (886, 177), (916, 188, 6), (928, 180, 4)], 20)
    g.add(butt, "phosphate", bevel=.07)

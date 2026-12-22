"""Magpie. Semi-automatic service rifle: walnut stock, phosphate action, eight-round clip.

Proportions follow a public side view of the real M1 rifle, 1105 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.9
EYE = -14
BONES = {"sight": (0, 0, SIGHT), "bolt": (17, -1, 7), "magazine": (13, 0, 6), "trigger": (4.8, 0, 2), "support_l": (34, 0, 3), "muzzle": (81.1, 0, 7)}


def build(g):
    d = Draft(g, 297, 57)
    # Stock: butt, semi grip, action bed and fore-end in one loft.
    stock = d.body([
        (9, 92, 216, 19, 2.6), (30, 90.5, 211, 21.5, 2.5), (80, 88, 194, 22.5, 2.4), (140, 86.5, 174, 21.5, 2.3),
        (195, 85, 157, 20, 2.2), (220, 85.5, 159, 19, 2.2), (234, 88.5, 161.5, 18.5, 2.2), (247, 91.5, 161, 18.5, 2.2),
        (256, 90, 149, 19, 2.3), (268, 84, 137, 19.8, 2.4), (283, 74, 125, 21.5, 2.7), (298, 65.5, 116.5, 23.5, 3.2),
        (312, 65, 113.5, 24.5, 3.6), (395, 64, 115.5, 25.5, 3.6), (477, 63, 119, 26, 3.4), (520, 62, 115, 25.5, 3.2),
        (560, 61.5, 110, 24.5, 3), (650, 61, 103, 22.8, 2.8), (720, 61, 96, 21.5, 2.6), (751, 61, 92, 20.8, 2.6)], soften=2)
    g.cut(stock, d.box(306, 512, 40, 80, -17.5, 17.5), d.box(312, 398, 100, 130, -8, 8), d.box(398, 477, 100, 130, -12.5, 12.5))
    g.cut(stock, d.slot(500, 660, 45, 66, -40, -19.5))
    g.add(stock, "oiled", bevel=.05)
    g.add(d.body([(2.5, 91, 214, 18.5, 2.6), (6, 90.5, 217.5, 20, 2.6), (9.6, 91, 217.5, 20, 2.6)], step=4), "phosphate", bevel=.05)
    for v in (112, 190):
        g.add(g.lathe([(d.X(1.6), .42), (d.X(4), .42)], (0, 0, d.Z(v)), 16), "worn", bevel=.02)
    # Receiver: tapered heel, rear sight base, open action and barrel ring.
    receiver = d.plate([(302.5, 70), (304.5, 50.5, 2), (338, 46.5, 6), (348, 41, 3), (357, 36, 5), (384, 36, 5), (394, 43.5, 4), (497, 47, 2),
                        (499, 39, 3), (518, 38.5, 1), (519, 72), (519, 78), (302.5, 78)], 38)
    g.meet(receiver, d.body([(290, 33, 100, 16, 3), (330, 34, 100, 18.5, 3.4), (530, 34, 100, 18.8, 3.4)], step=60, n=40))
    g.cut(receiver, d.slot(385, 494, 30, 72, -9.5, 9.5))
    g.cut(receiver, d.box(392, 470, 36, 52, -30, -9))
    g.add(receiver, "phosphate", bevel=.07)
    g.add(d.box(384, 494, 71, 73, -10, 10), "void", bevel=0)
    # Bolt, its lug and the charging handle on the right.
    bolt = d.turn([(383, 8.4), (478, 8.4), (480, 9.2), (496, 9.2)], 48.5, 28)
    g.cut(bolt, d.box(398, 446, 36, 42.5, -4, 4))
    g.add(bolt, "worn", "bolt", bevel=.04)
    g.add(d.plate([(474, 40, 2), (493, 40, 2), (493, 52, 2), (474, 52, 2)], 14, -11), "worn", "bolt", bevel=.08)
    rod = d.plate([(456, 53, 1), (478, 53, 2), (640, 53, 1), (655, 60.5, 1), (640, 63, 1), (456, 63, 1)], 5, -22.8)
    g.add(rod, "phosphate", "bolt", bevel=.06)
    handle = d.body([(470, 44, 62, 5, 2.4), (476, 41.5, 63, 7, 2.6), (485, 42, 63, 7, 2.6), (497, 46, 63, 5, 2.4)], step=4)
    g.move(handle, (0, -2.75, 0))
    g.add(handle, "phosphate", "bolt", bevel=0)
    # Rear sight: ears, two knurled drums, aperture.
    for s in (-1, 1):
        g.add(d.plate([(352, 46), (353, 30, 5), (362, 23, 6), (372, 30, 5), (378, 44)], 4.2, 13.5 * s), "phosphate", bevel=.07)
        drum = g.lathe([(0, .5), (.1, .84), (.62, .84), (.72, .7)], n=36)
        for i in range(12):
            g.cut(drum, g.move(g.box((.4, 0, .87), (.9, .14, .14)), (0, 0, 0), (i * 30, 0, 0)))
        g.move(drum, (d.X(362), s * 1.56, d.Z(37)), (0, 0, 90 * s))
        g.add(drum, "gunblue", bevel=.015, segments=1)
        g.pin(d.X(362), d.Z(37), s, 2.27, .3, "worn", slot=True)
    leaf = d.plate([(356, 42), (357, 20.5, 5), (363, 19.5, 3), (365.5, 42)], 13)
    g.cut(leaf, d.turn([(340, 2.3), (380, 2.3)], 28, 16), d.turn([(355, 4.8), (360, 2.3)], 28, 20))
    g.add(leaf, "phosphate", bevel=.12, segments=3)
    # Barrel, gas cylinder and front sight.
    g.add(d.drill(d.turn([(500, 13), (540, 13), (760, 9.4), (950, 7.8), (1090, 7.2), (1091, 5.7), (1108, 5.6)], n=32), 1108, 3.8), "phosphate", bevel=.02)
    gas = d.turn([(958, 6.6), (962, 7.6), (1060, 7.6), (1062, 8.6), (1084, 8.6), (1086, 7.2), (1092, 7.2)], 72, 28)
    g.join(gas, d.plate([(1061, 46, 4), (1084, 46, 4), (1084, 76), (1061, 76)], 21))
    g.cut(gas, d.turn([(950, 7.0), (1100, 7.0)], 57, 28))
    g.add(gas, "phosphate", bevel=.06)
    g.add(d.box(1090, 1093, 71, 73, -6, 6), "void", bevel=0)
    for s in (-1, 1):
        ear = d.plate([(1060, 48), (1061, 34, 6), (1064, 26, 5), (1075, 26, 5), (1080, 36, 6), (1081, 48)], 2.6, 6.6 * s)
        g.add(ear, "phosphate", bevel=.05)
    g.add(d.box(1060, 1081, 43, 48.5, -8, 8), "phosphate", bevel=.05)
    g.add(d.plate([(1066, 46), (1067, 28), (1073, 28), (1076, 46)], 1.9), "black", bevel=.02)
    stack = d.plate([(1006, 77), (1020, 77), (1020, 82), (1022, 86, 1), (1003, 86, 1), (1006, 82)], 6)
    g.add(stack, "phosphate", bevel=.05)
    # Handguards wrap the barrel.
    rear = d.body([(519, 37, 64, 19.5, 2.4), (600, 38, 64, 19, 2.3), (700, 40, 64, 18.6, 2.2), (751, 41, 64, 18.4, 2.2)], step=40)
    g.cut(rear, d.box(500, 668, 50, 70, -40, -17))
    g.add(rear, "oiled", bevel=.05)
    front = d.body([(767, 42, 86, 18.8, 2.1), (860, 42.8, 84.5, 18, 2.1), (946, 44, 83, 17.2, 2.1)], step=40, n=32)
    g.cut(front, d.box(760, 950, 60.5, 61.5, -30, -14), d.box(760, 950, 60.5, 61.5, 14, 30))
    g.add(front, "oiled", bevel=.05)
    # Bands, ferrule and swivels.
    g.add(d.body([(751, 40, 93, 21.6, 2.5), (760, 40, 90, 21.4, 2.5), (761, 40, 87.5, 20, 2.2), (768, 40.5, 87, 19.8, 2.2)], step=9, n=32), "phosphate", bevel=.05)
    g.add(d.body([(946, 42.5, 84.5, 18.4, 2.1), (954, 43, 84.5, 18.2, 2.1), (956, 46, 82, 14, 2.1), (962, 47, 81, 13, 2.1)], step=8, n=32), "phosphate", bevel=.05)
    for u, v in ((752, 95), (84, 196)):
        g.add(d.plate([(u - 9, v - 6), (u + 9, v - 6), (u + 6, v + 5, 2), (u - 6, v + 5, 2)], 8), "phosphate", bevel=.08)
        for s in (-1, 1):
            g.add(g.rod((d.X(u), s * .4, d.Z(v)), (d.X(u + 8), s * 1.7, d.Z(v + 9)), .13, 10), "worn", bevel=0)
        g.add(g.rod((d.X(u + 8), -1.75, d.Z(v + 9)), (d.X(u + 8), 1.75, d.Z(v + 9)), .13, 10), "worn", bevel=0)
    # Trigger group, guard and floor plate.
    g.add(d.plate([(309, 111), (398, 111), (398, 117, 1), (309, 116, 1)], 15), "phosphate", bevel=.06)
    g.add(g.bar(d.L((310, 114), (312, 127, 8), (330, 142, 14), (356, 142, 12), (368, 128, 8), (370, 114)), 1.35, .24), "phosphate", bevel=.05)
    g.add(g.bar(d.L((346, 112), (341, 124, 9), (337, 134, 8), (345, 140)), .8, .34), "worn", "trigger", bevel=.07)
    safety = d.plate([(368, 116), (384, 116), (384, 134, 3), (370, 134, 3)], 4)
    g.cut(safety, d.cross(376.5, 127, -9, 9, 3.6, 16))
    g.add(safety, "phosphate", bevel=.06)
    floor = d.plate([(399, 111), (476, 111), (476, 121.5, 1.5), (399, 117.5, 1.5)], 24)
    g.cut(floor, d.plate([(404, 119, 1), (470, 122, 1), (470, 130), (404, 130)], 15))
    g.add(floor, "phosphate", bevel=.06)
    # The clip sits under the bolt and only shows during the reload.
    clip = d.plate([(404, 62, 2), (464, 62, 2), (464, 94, 3), (404, 94, 3)], 16)
    g.cut(clip, d.box(408, 470, 55, 90, -6.5, 6.5))
    g.add(clip, "worn", "magazine", bevel=.05)
    for i in range(4):
        for s in (-1, 1):
            v = 64 + i * 6.5 + (3 if s > 0 else 0)
            g.add(d.turn([(406, 5.2), (448, 5), (453, 3.9), (460, 3.6)], v, 12, 3.4 * s), "brass", "magazine", bevel=0)

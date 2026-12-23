"""Bustard. Automatic rifle: tall milled receiver, dark hand guard, flat notch sight between two wings.

Proportions follow a public side view of the real M1918A2, 1215 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.8
EYE = -20
CARRY = (-20, 11, 23)
BONES = {"sight": (0, 0, SIGHT), "bolt": (17, 1, 6), "magazine": (17, 0, 0), "trigger": (4.8, 0, 1), "support_l": (34, 0, 2), "muzzle": (89.3, 0, 7), "handle": (13.7, 1.8, 6.55)}


def build(g):
    d = Draft(g, 274, 41)
    # Butt with its hinged shoulder rest.
    stock = d.body([(9, 88, 160, 17, 2.8), (20, 80, 179, 20, 2.8), (32, 76.5, 185.5, 21, 2.7), (60, 72, 177, 21.5, 2.6), (100, 67.5, 162, 21.5, 2.5), (150, 62, 144, 21, 2.4),
                    (190, 57.5, 122, 20, 2.4), (205, 56, 118.5, 19.6, 2.4), (228, 53.5, 124, 19, 2.5), (238, 60, 124, 18, 2.6), (248, 72, 111, 17, 2.6), (258, 80, 100, 16, 2.6)], step=10, soften=1)
    g.add(stock, "ebonite", bevel=.05)
    g.add(d.plate([(2, 72, 4), (6, 58, 6), (20, 58, 7), (24, 72, 6), (10, 90, 3), (3, 88, 2)], 18), "phosphate", bevel=.08)
    g.add(d.plate([(20, 63, 4), (36, 62, 3), (37, 77), (12, 84)], 13), "phosphate", bevel=.08)
    g.add(d.plate([(4, 88, 1), (8, 88, 1), (15, 141, 2), (11, 141, 2)], 28), "phosphate", bevel=.08)
    g.add(d.cross(13, 71, -10, 10, 3.4), "worn", bevel=.05)
    # Receiver block: contour from the side, chamfered shoulders from the front.
    block = d.plate([(229, 53, 1), (240, 51.5, 8), (264, 42, 16), (281, 28, 6), (364, 28, 5), (373, 25, 5), (384, 14, 4), (408, 13.5, 6), (424, 19, 14), (499, 21, 3), (509, 25, 3),
                     (509, 93.5, 1), (497, 93.5, 1), (494, 88.5), (302, 89.5, 8), (262, 93, 6), (246, 95.5, 3), (229, 94, 1)], 60)
    g.meet(block, g.extrude([(-.95, d.Z(12), .15), (.95, d.Z(12), .15), (1.68, d.Z(30), .3), (1.68, d.Z(97), .1), (-1.68, d.Z(97), .1), (-1.68, d.Z(30), .3)], -8, 26, "x"))
    g.cut(block, d.plate([(412, 27, 3), (430, 26, 1), (490, 26, 3), (490, 40, 3), (450, 41, 2), (416, 40, 4)], 30, -20))
    # Left side: charging handle track and bolt stop plate.
    g.cut(block, d.slot(300, 424, 43, 48, 14.6, 30))
    for s in (-1, 1):
        g.cut(block, d.plate([(268, 60, 3), (292, 50, 3), (400, 50, 3), (400, 51.2), (293, 51.2), (270, 60.6)], 1.2, 16.8 * s))
    # Shallow groove along the top, so that the front blade shows in the notch.
    g.cut(block, d.box(376, 430, 5, 16.6, -4, 4))
    g.add(block, "gunblue", bevel=.08, segments=3)
    g.add(d.box(300, 424, 43.5, 47.5, 10, 13.8), "void", bevel=0)
    g.add(d.plate([(424, 28), (486, 28), (486, 39), (418, 39)], 8, -8), "worn", "bolt", bevel=.06)
    g.add(d.plate([(410, 33, 2), (436, 28, 1), (450, 32, 2), (450, 38, 2), (430, 39, 1)], 3, -13), "worn", "bolt", bevel=.06)
    g.add(d.cross(443, 35, -16, -13, 2.4), "gunblue", "bolt", bevel=.03)
    g.add(d.plate([(398, 40, 2), (424, 40, 2), (424, 51, 2), (398, 51, 2)], 4, 18), "worn", "handle", bevel=.08)
    g.add(d.plate([(410, 30, 3), (418, 30, 3), (420, 50, 2), (408, 50, 2)], 5, 21.5), "worn", "handle", bevel=.1)
    for u, v, r in ((373, 60, .42), (384, 82, .28), (490, 88, .3), (440, 62, .24)):
        for s in (-1, 1):
            g.pin(d.X(u), d.Z(v), s, 1.68, r, "worn", slot=r > .4)
    g.add(d.plate([(350, 62, 2), (386, 62, 2), (386, 67, 2), (356, 71, 3), (350, 71, 2)], 3, 17.4), "gunblue", bevel=.07)
    # Rear sight between two wings: hinge roll, two nuts, notched slide, big thumb wheel on the right.
    g.add(d.plate([(281, 24.5, 1), (349, 24.5, 1), (349, 29), (281, 29)], 34), "phosphate", bevel=.06)
    for s in (-1, 1):
        g.add(d.plate([(281, 28), (281, 15, 5), (287, 9, 4), (344, 13, 2), (349, 18, 2), (349, 28)], 2.8, 15.6 * s), "gunblue", bevel=.07)
    g.add(d.plate([(285, 25), (285, 19, 5), (293, 15, 4), (300, 19, 2), (300, 25)], 26), "worn", bevel=.05)
    g.add(d.cross(288, 17.5, 16.6, 19.4, 6, 32), "worn", bevel=.05)
    g.pin(d.X(288), d.Z(17.5), 1, 1.94, .3, "gunblue", slot=True)
    g.add(d.cross(288, 17.5, -21, -16.6, 3, 20), "worn", bevel=.03)
    g.add(d.gear(288, 17.5, -27, -20.6, 7.4, 26, .7), "worn", bevel=0)
    leaf = d.plate([(300, 19.4), (340, 19.4, 1), (340, 23), (300, 23)], 22)
    g.cut(leaf, g.rod((d.X(303), 0, 6), (d.X(303), 0, 12), .45, 28))
    g.add(leaf, "gunblue", bevel=.04)
    for s in (-1, 1):
        g.add(g.move(g.lathe([(0, .30), (.16, .30)], n=6), (d.X(308), s * .78, d.Z(19.6)), (0, -90, 0)), "worn", bevel=.03)
    notch = d.plate([(322, 21), (322, 12.8, .8), (330, 12.8, .8), (332, 21)], 19)
    g.cut(notch, d.box(310, 340, 5, 16.6, -1.7, 1.7))
    g.add(notch, "gunblue", bevel=.05)
    # Trigger housing in one milled piece with the guard.
    frame = d.plate([(258, 101, 2), (262, 95, 2), (300, 91, 6), (300, 88), (402, 88), (402, 94, 1), (419, 94, 3), (421, 98, 3), (421, 119, 3), (417, 122.5, 2), (330, 122.5, 8),
                     (313, 113, 10), (305, 99, 6), (296, 96, 6)], 21)
    g.cut(frame, d.plate([(318, 97, 4), (330, 94, 4), (350, 94, 11), (362, 102, 9), (362, 114, 8), (350, 120.5, 9), (328, 120.5, 5), (320, 110, 6)], 60))
    for s in (-1, 1):
        g.cut(frame, d.plate([(372, 97, 3), (396, 97, 3), (396, 118, 3), (372, 118, 3)], 2, 10.8 * s))
        g.pin(d.X(310), d.Z(93), s, 1.05, .36, "worn")
    g.add(frame, "phosphate", bevel=.09, segments=3)
    g.add(g.bar(d.L((330, 90), (323, 102, 14), (322, 112, 8), (326, 119)), .8, .42), "worn", "trigger", bevel=.09, segments=3)
    g.add(d.plate([(404, 95, 4), (419, 95, 3), (419, 112, 3), (412, 119, 4), (404, 116, 3)], 25), "phosphate", bevel=.12, segments=3)
    # Straight magazine with a slanted floor.
    mag = d.plate([(403, 86), (488, 86), (488, 183.5), (403, 196.5)], 23)
    for s in (-1, 1):
        g.cut(mag, d.box(410, 460, 90, 210, 11 * s, 14 * s), d.box(467, 471, 90, 210, 10.8 * s, 14 * s), d.box(476, 479, 90, 210, 10.8 * s, 14 * s))
    g.add(mag, "phosphate", "magazine", bevel=.09)
    g.add(d.plate([(401.5, 195.5, 1), (489.5, 182, 1), (489.5, 185, 1), (401.5, 198.5, 1)], 25), "phosphate", "magazine", bevel=.05)
    # Hand guard with scooped ends.
    fore = d.plate([(510, 51, 1), (706, 51, 5), (712, 57, 3), (712, 78, 3), (697, 101, 5), (690, 103, 3), (533, 103, 3), (526, 98, 4), (512, 95, 2)], 60)
    g.meet(fore, d.body([(505, 40, 104, 23.5, 3.4), (720, 40, 104, 22.5, 3.2)], step=300, n=40))
    for s in (-1, 1):
        g.cut(fore, g.move(g.box((0, 0, 0), (4, 1, 12)), (d.X(704), s * 2.62, d.Z(76)), (0, 0, -16 * s)), g.move(g.box((0, 0, 0), (3.2, 1, 12)), (d.X(515), s * 2.66, d.Z(76)), (0, 0, 13 * s)))
    g.add(fore, "dusk", bevel=.07)
    for s in (-1, 1):
        g.add(d.cross(648, 77, 20 * s, 23.4 * s, 5.4, 28), "worn", bevel=.05)
        g.pin(d.X(648), d.Z(77), s, 2.32, .2, "gunblue")
    # Barrel, gas cylinder and their brackets.
    g.add(d.turn([(505, 12.5), (512, 12), (600, 11.6), (622, 9.4), (1040, 8.8), (1070, 8.8)], n=32), "gunblue", bevel=.03)
    g.add(d.turn([(700, 9), (716, 9), (717, 11), (728, 11), (729, 9), (935, 9), (936, 9.8), (946, 9.8), (947, 8.4), (957, 8.4), (959, 9.8), (972, 9.8), (975, 8)], 68, 28), "gunblue", bevel=.03)
    for i in range(6):
        g.add(d.turn([(886 + i * 5.4, 10.1), (888.6 + i * 5.4, 10.1)], 68, 24), "worn", bevel=.02)
    bracket = d.turn([(918, 11.4), (942, 11.4)], n=32)
    g.join(bracket, d.plate([(918, 44), (942, 44), (942, 66), (920, 66)], 17))
    g.add(bracket, "gunblue", bevel=.08)
    g.pin(d.X(925), d.Z(56), -1, .85, .2, "worn")
    g.add(d.plate([(716, 77), (728, 77), (727, 85, 3), (718, 85, 3)], 6), "gunblue", bevel=.07)
    for s in (-1, 1):
        g.add(g.rod((d.X(722), s * .25, d.Z(82)), (d.X(714), s * .9, d.Z(98)), .17, 10), "worn", bevel=0)
    g.add(g.rod((d.X(714), -.95, d.Z(98)), (d.X(714), .95, d.Z(98)), .17, 10), "worn", bevel=0)
    # Front sight: tower with a hooded blade.
    tower = d.turn([(1037, 11), (1038, 11.6), (1065, 11.6), (1066, 11)], n=32)
    g.join(tower, d.plate([(1037, 36), (1040, 20, 3), (1044, 18, 1), (1062, 18, 2), (1064, 36)], 11))
    g.add(tower, "gunblue", bevel=.07)
    hood = g.extrude([(-.62, d.Z(20)), (-.62, d.Z(5), .6), (.62, d.Z(5), .6), (.62, d.Z(20))], d.X(1045), d.X(1059), "x")
    g.cut(hood, g.extrude([(-.44, d.Z(17)), (-.44, d.Z(6.8), .43), (.44, d.Z(6.8), .43), (.44, d.Z(17))], d.X(1000), d.X(1100), "x"))
    g.add(hood, "gunblue", bevel=.03)
    g.add(g.extrude([(-.16, d.Z(18)), (-.09, d.Z(13)), (.09, d.Z(13)), (.16, d.Z(18))], d.X(1050), d.X(1054), "x"), "black", bevel=0)
    # Flash hider with the clamp and wing nuts of the removed bipod.
    hider = d.turn([(1068, 13), (1070, 14), (1165, 14), (1167, 13)], n=40)
    g.cut(hider, d.turn([(1108, 11.6), (1180, 11.6)], n=32))
    for a in (0, 60, -60, 180):
        g.cut(hider, g.move(g.move(d.box(1132, 1140, 20, 41, -2, 2), (0, 0, -7)), (0, 0, 7), (a, 0, 0)))
    g.add(hider, "phosphate", bevel=.04)
    g.add(d.turn([(1106, 7), (1109, 7)], n=20), "void", bevel=0)
    g.add(d.turn([(1072, 15.6), (1073, 16.6), (1098, 16.6), (1099, 15.6)], n=36), "gunblue", bevel=.04)
    for s in (-1, 1):
        g.add(d.cross(1086, 52, 6 * s, 19 * s, 4, 20), "gunblue", bevel=.05)
        g.add(d.plate([(1078, 46, 4), (1094, 46, 4), (1091, 52), (1094, 60, 4), (1078, 60, 4), (1081, 52)], 3, 19 * s), "worn", bevel=.09)
    g.add(d.plate([(1076, 50), (1096, 50), (1094, 63, 4), (1078, 63, 4)], 15), "gunblue", bevel=.1)

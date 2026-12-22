"""Plover. Short bolt-action carbine: ball-ended straight bolt handle, reddish stock, hooded post.

Proportions follow a public side view of the real M38 carbine, 1013 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.4
EYE = -14
CARRY = (-16, 10, 21)
BONES = {"sight": (0, 0, SIGHT), "bolt": (10, -1, 7), "magazine": (14, 0, 1), "trigger": (5, 0, 1.5), "support_l": (34, 0, 4), "muzzle": (71.8, 0, 7), "clip": (10.2, 0, 9.2), "rounds": (10.2, 0, 9.2), "round": (10.2, 0, 6.9)}
LOOSE = {"clip": (-36, 0, -14.5), "rounds": (-36, 0, -14.5), "round": (-35, 0, -9.5)}


def build(g):
    d = Draft(g, 295, 35)
    stock = d.butt([(-6, 95, 193, 18, 2.6), (16, 85.5, 188.5, 20.5, 2.5), (48, 77, 186, 21.2, 2.4), (80, 72.5, 178, 21, 2.4), (120, 69, 165, 20.2, 2.3), (160, 67, 152.5, 19.2, 2.2),
                    (180, 67, 146, 18.6, 2.2), (206, 68.5, 138, 17.8, 2.2), (232, 74.5, 129.5, 17.2, 2.2), (248, 77.5, 124, 17, 2.2), (264, 74.5, 118.5, 17.4, 2.2), (290, 62, 110, 18.6, 2.3),
                    (318, 48.5, 101.5, 20, 2.6), (342, 38.5, 95, 21.4, 2.9), (400, 37.5, 89, 22, 3), (480, 38, 87, 22, 3), (560, 38, 84, 21.4, 2.9), (620, 37.5, 77.5, 20.2, 2.7),
                    (660, 37, 71, 19, 2.6), (699, 37, 65.5, 18, 2.5)], (2, 93), (17, 189), 3.5, "redwood", "gunblue", soften=1)
    g.cut(stock, d.box(345, 600, 20, 56, -12.5, 12.5), d.box(392, 495, 70, 100, -8, 8), d.box(328, 392, 84, 110, -6.5, 6.5))
    g.cut(stock, d.plate([(162, 122, 3), (179, 116, 3), (181, 121, 3), (164, 128, 3)], 80))
    for s in (-1, 1):
        g.cut(stock, g.lathe([(d.X(492), .02), (d.X(506), .55), (d.X(590), .55), (d.X(622), .02)], (0, s * 2.36, d.Z(53)), 16))
    g.add(stock, "redwood", bevel=.05)
    # Steel eyelet around the sling slot.
    eye = d.plate([(154, 118, 6), (185, 107.5, 6), (189, 125.5, 6), (158, 136, 6)], 38.6)
    g.cut(eye, d.plate([(162, 122, 3), (179, 116, 3), (181, 121, 3), (164, 128, 3)], 80))
    g.add(eye, "worn", bevel=.05)
    for s in (-1, 1):
        g.add(d.cross(507, 57, s * 17, s * 20.6, 5), "gunblue", bevel=.05)
    front = d.body([(706, 37, 62.5, 16.8, 2.4), (800, 37, 61, 16, 2.4), (906, 38, 59.5, 15.2, 2.4)], step=60, n=28)
    for s in (-1, 1):
        g.cut(front, d.slot(709, 748, 46, 50, s * 14.6, s * 30), d.slot(854, 893, 46, 50, s * 13.6, s * 30))
    g.cut(front, d.slot(792, 812, 46, 55, -40, 40))
    g.add(front, "redwood", bevel=.05)
    g.add(d.slot(790, 814, 44.5, 56.5, -15, 15), "worn", bevel=.05)
    top = d.body([(660, 23.5, 39, 15, 2.2), (780, 24, 39, 14.6, 2.2), (906, 25, 40, 14, 2.2)], step=60, n=28)
    g.add(top, "honey", bevel=.05)
    # Receiver, split rear bridge and barrel.
    body = d.turn([(346, 10), (356, 12.8), (575, 13.2), (582, 11.4), (592, 10.6)], 35, 36)
    # Flat-sided receiver ring.
    flat = [(.58, 1.36), (1.38, .56), (1.38, -.9), (-1.38, -.9), (-1.38, .56), (-.58, 1.36)]
    g.join(body, g.extrude([(y, d.Z(35) + z) for y, z in flat], d.X(468), d.X(576), "x"))
    g.join(body, d.plate([(330, 42), (352, 31, 4), (395, 31), (395, 46), (336, 46)], 17))
    g.cut(body, d.turn([(320, 9), (480, 9)], 33.5, 28), d.box(400, 468, 5, 40, -11, 20), d.box(396, 470, 5, 36, -20, 0), d.box(340, 400, 5, 32, -5.5, 5.5))
    g.cut(body, d.box(394, 402, 24, 45, -20, -4))
    g.add(body, "gunblue", bevel=.05)
    g.add(d.drill(d.turn([(570, 11.4), (640, 10.2), (900, 7.9), (1013, 7.4)], n=28), 1013, 3.8), "gunblue", bevel=.02)
    # Bolt with guide rib, straight handle and ball, cocking knob.
    g.add(d.turn([(338, 6), (346, 8.4), (470, 8.4), (474, 7)], 33.5, 28), "worn", "bolt", bevel=.03)
    g.add(d.plate([(350, 21, 2), (468, 21, 2), (472, 26, 2), (472, 30), (350, 30)], 8), "worn", "bolt", bevel=.08)
    knob = d.turn([(320.6, 2.6), (321, 5.2), (322.4, 8), (324.6, 9.7), (331, 9.9), (332.4, 9.2), (333.4, 6.6), (337, 6.2), (344, 7)], 34.5, 40)
    g.cut(knob, d.turn([(315, 2.6), (325, 2.6)], 34.5, 24))
    g.add(knob, "worn", "bolt", bevel=.02)
    pin = d.turn([(322.6, 2.2), (327, 2.2)], 34.5, 20)
    g.cut(pin, d.box(320, 324, 30, 40, -.6, .6))
    g.add(pin, "gunblue", "bolt", bevel=0)
    g.add(g.rod((d.X(414), -.5, d.Z(33)), (d.X(414), -3.7, d.Z(34)), .48, 20, .36), "worn", "bolt", bevel=0)
    ball = g.lathe([(-.98, 0), (-.88, .42), (-.6, .77), (-.2, .96), (.2, .96), (.6, .77), (.88, .42), (.98, 0)], n=28)
    g.move(ball, (d.X(414), -4.4, d.Z(34)), (0, 0, 90))
    g.add(ball, "worn", "bolt", bevel=0)
    # Tangent rear sight: notch at the back, slider in front.
    g.add(d.plate([(592, 34), (594, 25, 2), (640, 21, 1), (646, 23, 1), (646, 34)], 17), "gunblue", bevel=.06)
    leaf = d.plate([(586, 15.5, 1), (596, 16, 1), (642, 18.5, 1), (642, 22), (594, 20), (585, 19.5, 1)], 11)
    g.add(leaf, "gunblue", bevel=.04)
    notch = d.plate([(584, 19), (582.5, 10.5, 1), (586, 10.5, 1), (590, 19)], 11)
    g.cut(notch, d.box(570, 600, 5, 13.4, -1.1, 1.1))
    g.add(notch, "black", bevel=.03)
    g.add(d.plate([(600, 13.5, 1), (608, 13.5, 1), (608, 23, 1), (600, 23, 1)], 15), "worn", bevel=.06)
    # Magazine housing in one piece with the guard.
    box = d.plate([(389, 84), (514, 84), (502, 92, 6), (488, 98, 6), (392, 121.5, 3), (389, 116)], 17)
    for s in (-1, 1):
        g.cut(box, d.plate([(404, 90, 1), (441, 90, 1), (441, 107, 1), (404, 115.5, 1)], 1.4, 8.5 * s))
    g.add(box, "gunblue", bevel=.08)
    g.add(d.plate([(396, 119, 1), (484, 97.5, 1), (485, 100, 1), (397, 122.5, 1)], 14), "gunblue", "magazine", bevel=.06)
    g.pin(d.X(486), d.Z(92), -1, .86, .3, "worn", slot=True)
    g.add(d.plate([(324, 100), (394, 87), (394, 93), (340, 97), (328, 105, 2)], 14), "gunblue", bevel=.06)
    g.add(g.bar(d.L((330, 99), (331, 115, 8), (346, 123, 10), (376, 121, 14), (388, 108, 10), (388, 92)), 1.3, .28), "gunblue", bevel=.06)
    g.add(g.bar(d.L((354, 93), (345, 101, 10), (342, 108, 8), (346, 117)), .75, .36), "worn", "trigger", bevel=.08, segments=3)
    # Bands, nose cap, cleaning rod and globe sight.
    for u, low in ((704, 64), (849, 62.5)):
        g.add(d.body([(u - 3.5, 21, low, 18, 2.3), (u + 3.5, 21, low, 18, 2.3)], step=10, n=32), "gunblue", bevel=.05)
        g.add(d.plate([(u - 9, 46, 2), (u - 3, 46), (u - 3, 53), (u - 9, 53, 2)], 6, -17), "gunblue", bevel=.05)
    g.add(d.body([(903, 24, 60.5, 15.6, 2.4), (913, 25, 60, 15.2, 2.4)], step=20, n=28), "worn", bevel=.05)
    g.add(d.plate([(912, 42), (931, 42, 2), (931, 54, 2), (912, 58)], 15), "gunblue", bevel=.08)
    g.add(d.turn([(905, 2.4), (972, 2.4), (973, 3.6), (981, 3.6), (982, 2.6)], 56.5, 14), "worn", bevel=.02)
    g.add(d.turn([(991, 8.4), (1008, 8.4)], n=28), "gunblue", bevel=.04)
    hood = d.turn([(993, 6.6), (1004, 6.6)], 11, 28)
    g.join(hood, d.plate([(992, 30), (994, 15), (1003, 15), (1006, 30)], 8))
    g.cut(hood, d.turn([(980, 5.3), (1020, 5.3)], 11, 28))
    g.add(hood, "gunblue", bevel=.03)
    g.add(d.plate([(997, 17), (997.6, 11), (1000, 11), (1001, 17)], 1.7), "black", bevel=.015)
    # Reload parts above the open action.
    d.charger("7.62x54", 397, 13, 14.6, .32)
    d.single("7.62x54", 397, 36)

"""Tern. Light carbine: slim walnut stock, wide aperture on the receiver heel, straight fifteen-round magazine.

Proportions follow a public side view of the real M1 carbine, 904 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.1
EYE = -14
CARRY = (-16, 10, 21)
BONES = {"sight": (0, 0, SIGHT), "bolt": (13, -1, 7), "magazine": (13, 0, 2), "trigger": (4.8, 0, 2), "support_l": (30, 0, 4), "muzzle": (61.5, 0, 7)}


def build(g):
    d = Draft(g, 289, 29)
    stock = d.body([(6, 69, 173, 17, 2.7), (14, 67, 172.5, 19, 2.6), (50, 64, 163, 20, 2.5), (100, 61, 149, 20, 2.4), (150, 59, 136.5, 19.4, 2.3), (185, 58, 127, 18.6, 2.2), (204, 57.5, 122.5, 18, 2.2),
                    (216, 57, 122, 17.6, 2.2), (232, 54.5, 125, 17.4, 2.2), (243, 50.5, 125.5, 17.2, 2.2), (252, 46, 114, 17.4, 2.3), (264, 39.5, 95, 18, 2.4), (278, 31, 82.5, 19, 2.7), (292, 24.5, 75, 20, 3),
                    (308, 24, 71.5, 20.6, 3.3), (330, 25, 70, 21, 3.4), (395, 26, 70, 21.6, 3.4), (450, 28.5, 70.5, 21.6, 3.2), (540, 30, 67.5, 20.4, 2.9), (600, 30, 64, 19.4, 2.7), (640, 30, 59.8, 18.6, 2.6), (674, 30, 53, 17.4, 2.5)],
                   step=10, soften=1)
    g.cut(stock, d.box(306, 470, 10, 48, -15.5, 15.5), d.box(396, 444, 60, 80, -11, 11), d.box(322, 396, 64, 80, -7.5, 7.5))
    g.cut(stock, d.slot(460, 556, 20, 34.5, -40, -15.5))
    for s in (-1, 1):
        g.cut(stock, d.plate([(27, 76, 9), (43, 76, 9), (47, 146, 9), (31, 146, 9)], 10, 21 * s))
    g.add(stock, "oiled", bevel=.05)
    g.add(g.rod((d.X(35), 0, d.Z(80)), (d.X(39), 0, d.Z(142)), 1.62, 20), "phosphate", bevel=.05)
    g.add(d.body([(0, 72, 171, 16.5, 2.7), (3.4, 69.5, 174, 18.6, 2.7), (6.5, 69, 174, 18.8, 2.7)], step=3), "phosphate", bevel=.05)
    for v in (88, 156):
        g.add(g.lathe([(d.X(-.8), .36), (d.X(3), .36)], (0, 0, d.Z(v)), 14), "worn", bevel=.02)
    tip = d.body([(674, 31, 53, 14.2, 2.5), (706, 31, 50.5, 13.4, 2.5), (713, 32, 48.5, 12, 2.3), (716.5, 35, 45, 7.5, 2)], step=8, n=28)
    g.cut(tip, d.turn([(660, 7.4), (740, 7.4)], n=24))
    g.add(tip, "oiled", bevel=.05)
    # Hand guard with a flat top channel, lighter wood.
    guard = d.body([(464, 10.8, 40, 17.8, 2.3), (560, 11.2, 40, 17.4, 2.3), (662, 12.8, 40, 16.4, 2.3), (669, 14, 40, 15.6, 2.3)], step=40, n=32)
    g.cut(guard, d.box(455, 680, 30, 60, -40, 40))
    g.cut(guard, d.turn([(440, 12), (700, 12)], 5, 28))
    g.cut(guard, d.slot(440, 556, 20.5, 40, -40, -14))
    for s in (-1, 1):
        g.cut(guard, g.rod((d.X(486), s * .85, 7), (d.X(486), s * .85, 12), .18, 12))
    g.add(guard, "honey", bevel=.05)
    # Receiver: flared heel, open action, ring that rises to the hand guard.
    receiver = d.plate([(300, 26), (302, 21.5, 2), (314, 19.5, 4), (330, 18, 4), (352, 18, 3), (372, 20.5, 2), (374, 24, 2), (430, 24, 6), (447, 11.5, 4), (463, 10.6, 1), (463, 40), (300, 40)], 60)
    g.meet(receiver, d.body([(296, 14, 70, 18.5, 2.3), (316, 13, 70, 18, 2.3), (336, 12, 70, 15.5, 2.5), (470, 10, 64, 15.5, 2.7)], step=8, n=40))
    g.cut(receiver, d.slot(376, 446, 0, 38, -8.6, 8.6))
    g.cut(receiver, d.box(376, 432, 0, 29, -30, 0))
    g.cut(receiver, d.turn([(428, 9), (452, 9)], 13, 28))
    g.add(receiver, "phosphate", bevel=.07)
    apron = d.body([(281, 27.6, 62, 18.4, 2.6), (290, 23.6, 62, 19.6, 2.6), (300, 19.8, 62, 19.4, 2.5), (312, 17.6, 62, 17.6, 2.4), (324, 16.8, 62, 15.6, 2.4)], step=4, n=40)
    g.cut(apron, d.box(270, 330, 40, 70, -30, 30))
    g.add(apron, "phosphate", bevel=.06)
    tang = g.extrude([(d.X(272), -.72, .3), (d.X(309), -.86, .1), (d.X(309), .86, .1), (d.X(272), .72, .3)], 7.0, 7.32, "z")
    g.move(tang, (-d.X(309), 0, -7.3))
    g.move(tang, (d.X(309), 0, d.Z(16.6)), (0, -22, 0))
    g.add(tang, "phosphate", bevel=.05)
    screw = g.lathe([(-.1, .5), (.1, .5), (.17, .4)], n=28, rot=(0, -90, 0))
    g.cut(screw, g.box((0, 0, .17), (1.4, .13, .16)))
    g.move(screw, (-1.7, 0, 0))
    g.add(g.move(screw, (d.X(309), 0, d.Z(16.6)), (0, -22, 0)), "worn", bevel=.015)
    # Bolt, slide and hooked handle.
    g.add(d.turn([(374, 7), (376, 7.8), (440, 7.8), (446, 6.5)], 27.5, 28), "worn", "bolt", bevel=.04)
    g.add(d.plate([(418, 20, 2), (440, 20, 2), (440, 30, 2), (418, 30, 2)], 11, -8), "worn", "bolt", bevel=.08)
    slide = d.plate([(322, 27, 2), (416, 26, 1), (428, 25, 1), (463, 23.5, 1), (538, 23.5, 1), (550, 30, 1), (538, 34, 1), (463, 34, 1), (430, 32), (322, 32, 2)], 4, -17.6)
    g.add(slide, "phosphate", "bolt", bevel=.08, segments=3)
    hook = g.extrude([(d.X(416), -1.6), (d.X(416), -3.5, .2), (d.X(413), -4.3, .3), (d.X(420), -4.5, .3), (d.X(428), -3.6, .5), (d.X(430), -1.6)], d.Z(30), d.Z(21), "z")
    g.add(hook, "phosphate", "bolt", bevel=.12, segments=3)
    # Rear sight: arched aperture between two ramps.
    g.add(d.plate([(323, 21), (324, 13.5, 2), (346, 13.5, 2), (352, 20)], 22), "phosphate", bevel=.07)
    for s in (-1, 1):
        g.add(d.plate([(322, 21), (323, 12, 2), (330, 8, 2), (337, 9, 2), (347, 16), (347, 21)], 3, 9.3 * s), "phosphate", bevel=.06)
    leaf = g.extrude([(-.62, d.Z(17)), (-.62, d.Z(1.4), .6), (.62, d.Z(1.4), .6), (.62, d.Z(17))], d.X(330), d.X(333.6), "x")
    g.cut(leaf, d.turn([(320, 4), (350, 4)], 8, 32), d.turn([(329, 5), (331.4, 4)], 8, 32))
    g.add(leaf, "phosphate", bevel=.05)
    # Barrel, band, front sight.
    g.add(d.drill(d.turn([(455, 11), (500, 10.4), (680, 7.4), (879, 6.6), (904, 6.4)], n=28), 904, 3.8), "phosphate", bevel=.02)
    g.add(d.body([(677, 19, 53, 15.8, 2.4), (689, 19, 52.5, 15.4, 2.4)], step=20, n=32), "phosphate", bevel=.06)
    g.add(d.plate([(645, 40, 2), (680, 38), (680, 43), (645, 43, 2)], 3, -18), "worn", bevel=.07)
    for u, v in ((683, 55),):
        g.add(d.plate([(u - 6, v - 4), (u + 6, v - 4), (u + 5, v + 5, 3), (u - 5, v + 5, 3)], 7), "phosphate", bevel=.07)
    foot = d.turn([(879, 9), (880, 9.6), (899, 9.6), (900, 9)], n=30)
    g.join(foot, d.plate([(880, 26), (881, 20), (898, 20), (899, 26)], 13))
    g.add(foot, "phosphate", bevel=.05)
    for s in (-1, 1):
        ear = d.plate([(881, 22), (882, 8, 5), (896, 8, 5), (898, 22)], 1.9, 5.8 * s)
        g.cut(ear, d.cross(889, 13.5, -12, 12, 2.4, 16))
        g.add(ear, "phosphate", bevel=.04)
    g.add(d.plate([(885, 21), (886, 8.6), (890, 8.6), (892, 21)], 1.7), "black", bevel=.02)
    # Trigger group and magazine.
    g.add(d.plate([(322, 66), (395, 66), (395, 78, 2), (366, 78, 3), (362, 73), (322, 74)], 14), "phosphate", bevel=.07)
    g.add(d.cross(385, 72.5, -9, 9, 4, 24), "worn", bevel=.05)
    g.add(g.bar(d.L((325, 70), (324, 84, 9), (332, 97, 12), (350, 98, 13), (362, 86, 9), (366, 74)), 1.2, .28), "phosphate", bevel=.06)
    g.add(g.bar(d.L((340, 70), (333, 80, 9), (331, 88, 8), (336, 95)), .75, .36), "worn", "trigger", bevel=.08, segments=3)
    mag = d.plate([(396, 60), (443, 60), (444, 131), (399, 132)], 17)
    for s in (-1, 1):
        g.cut(mag, d.box(403, 424, 66, 140, 7.6 * s, 11 * s), d.box(428, 430.5, 66, 140, 7.6 * s, 11 * s), d.box(434, 438, 66, 140, 7.6 * s, 11 * s))
    g.add(mag, "gunblue", "magazine", bevel=.08)
    g.add(d.plate([(397.5, 131), (445.5, 130), (445.5, 133.5, 1), (397.5, 134.5, 1)], 18.6), "gunblue", "magazine", bevel=.05)

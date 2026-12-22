"""Rook. Heavy submachine gun: milled receiver, walnut furniture, 30-round box magazine.

Proportions follow a public side view of the real M1A1 submachine gun, 811 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.5
EYE = -26
BONES = {"sight": (0, 0, SIGHT), "bolt": (6, -1, 7), "magazine": (10.4, 0, 2), "trigger": (4.8, 0, 2), "support_l": (29, 0, 4), "muzzle": (45.4, 0, 7)}


def build(g):
    d = Draft(g, 355, 44.5)
    # Receiver: one long milled block with chamfered top edges.
    receiver = d.plate([(204, 32, 1), (532, 32.5, 1), (532, 70, 1), (485, 70, 1), (484, 60, 4), (478, 56.5, 1), (442, 56.5), (441, 70.5), (210, 70.5, 1),
                        (209, 66), (204, 66, 1)], 60)
    section = [(d.Z(v), w / 10) for v, w in ((32, 13.5), (37, 19), (54, 19), (56, 17.5), (58, 17.5), (60, 19), (71, 19))]
    g.meet(receiver, g.extrude([(w, z) for z, w in section] + [(-w, z) for z, w in reversed(section)], -30, 30, "x"))
    # The rear corners are planed off, so the back shows three faces.
    x0 = d.X(204)
    g.meet(receiver, g.extrude([(x0, -1.12), (x0 + .75, -1.9), (40, -1.9), (40, 1.9), (x0 + .75, 1.9), (x0, 1.12)], -9, 14, "z"))
    for s in (-1, 1):
        g.add(d.plate([(213, 58, 1), (440, 58), (440, 70.4), (213, 70.4, 1)], 3.4, 20.2 * s), "gunblue", bevel=.08)
    g.cut(receiver, d.slot(325, 424, 39.5, 48.5, -30, -10))
    g.cut(receiver, d.box(447, 493, 25, 42, -30, 6))
    g.cut(receiver, d.box(445, 477, 50, 80, -11.5, 11.5))
    g.cut(receiver, d.turn([(528, 12.5), (540, 12.5)]))
    g.add(receiver, "gunblue", bevel=.06)
    g.add(d.box(326, 423, 40, 48, -12, -9), "void", bevel=0)
    g.add(d.turn([(300, 10.5), (447, 10.5), (449, 9)], n=28), "worn", "bolt", bevel=.03)
    g.add(d.turn([(490, 8), (494, 8)], n=20), "void", bevel=0)
    knob = g.rod((d.X(416), -1.2, d.Z(44)), (d.X(416), -3.7, d.Z(44)), .72, 28)
    g.cut(knob, g.rod((d.X(416), -3.3, d.Z(44)), (d.X(416), -4, d.Z(44)), .5, 24))
    g.add(knob, "worn", "bolt", bevel=.07)
    for u, v in ((516, 39), (516, 62)):
        g.pin(d.X(u), d.Z(v), -1, 1.86, .26, "worn")
    # Rear cap with the domed buffer pin on its washer.
    g.add(d.turn([(202.6, 6.4), (205, 6.8)], 45, 36), "gunblue", bevel=.03)
    g.add(d.turn([(198.4, 0), (198.8, 3.2), (200.2, 4.9), (202, 5.6), (206, 5.6)], 45, 32), "worn", bevel=.02)
    # Rear sight: bent base plate with two flared wings, rivets and a notched leaf.
    g.add(d.plate([(227, 29.4, .5), (284, 29.4, .5), (284, 33), (227, 33)], 25), "gunblue", bevel=.05)
    for s in (-1, 1):
        wing = d.plate([(227, 32), (227, 25.5, 2), (238.5, 6.5, 3), (244, 6.5, 2), (284, 27, 2), (284, 32)], 1.9)
        g.move(wing, (0, 0, -d.Z(31)))
        g.move(wing, (0, s * 1.16, d.Z(31)), (-7 * s, 0, 0))
        g.add(wing, "gunblue", bevel=.05)
        g.add(g.lathe([(0, .19), (.05, .17), (.09, .08)], (d.X(236), s * .72, d.Z(29.4)), 14, (0, -90, 0)), "worn", bevel=0)
    leaf = d.plate([(262, 31), (262, 12.6, .6), (264.4, 12.6, .6), (264.4, 31)], 13)
    g.cut(leaf, d.turn([(250, 2.1), (280, 2.1)], 19.5, 20), d.turn([(261, 3), (262.9, 2.1)], 19.5, 20))
    g.cut(leaf, g.move(g.box((0, 0, 0), (3, .2, .2)), (d.X(263), 0, d.Z(12.4)), (45, 0, 0)))
    g.add(leaf, "gunblue", bevel=.04)
    foot = d.plate([(261, 30), (265, 22.5, 1), (281, 28), (281, 30)], 60)
    g.meet(foot, g.extrude([(-1.1, d.Z(30)), (-.68, d.Z(22)), (.68, d.Z(22)), (1.1, d.Z(30))], -40, 40, "x"))
    g.cut(foot, d.turn([(250, 2.6), (290, 2.6)], 19.5, 20))
    g.add(foot, "gunblue", bevel=.05)
    # Lower frame: stock tang, trigger housing and magazine catch.
    frame = d.plate([(209, 70), (442, 70), (442, 121, 2), (386, 121, 2), (386, 108, 6), (380, 97, 5), (346, 96, 3), (338, 95, 3), (330, 85, 12), (300, 82, 4), (222, 82, 3)], 30)
    g.cut(frame, d.plate([(396, 95, 8), (418, 89, 12), (435, 98, 8), (435, 113, 6), (424, 118.5, 8), (404, 118.5, 8), (392, 110, 8)], 60))
    for s in (-1, 1):
        g.cut(frame, d.plate([(386, 91), (446, 91), (446, 130), (386, 130)], 9.5, 14 * s))
    g.add(frame, "gunblue", bevel=.06)
    g.add(g.bar(d.L((409, 89), (408, 100, 9), (404, 110, 8), (411, 116)), .8, .36), "worn", "trigger", bevel=.07)
    for u, v, r in ((340, 76, .45), (376, 81, .28), (357, 76, .28)):
        g.pin(d.X(u), d.Z(v), -1, 1.5, r, "worn", slot=r > .4)
    # Safety, selector and magazine catch on the left.
    g.add(d.plate([(352, 73, 2), (424, 73, 2), (428, 79, 2), (420, 84, 2), (352, 84, 2)], 2.6, 16), "gunblue", bevel=.05)
    for u, tilt in ((362, -1), (396, 1)):
        g.add(d.cross(u, 78, 14, 20.5, 4.4), "worn", bevel=.04)
        g.add(d.plate([(u - 3, 76, 2), (u + 16 * tilt, 86, 2), (u + 13 * tilt, 91, 2), (u - 2, 82, 2)], 2.6, 19), "worn", bevel=.05)
    g.add(d.plate([(424, 76, 3), (440, 76, 3), (442, 96, 3), (434, 108, 4), (428, 104, 3), (431, 92, 4)], 3, 16.5), "worn", bevel=.06)
    # Pistol grip, a rounded section swept along the slant.
    grip = []
    for v, back, front, half in ((92, 337, 377, 13.5), (99, 334, 380, 14.5), (110, 331, 384, 15.2), (120, 325, 381, 16), (131, 316, 374, 16.6),
                                 (142, 307, 368, 17), (152, 302, 363, 17), (161, 303, 359, 16.8), (169, 307, 352, 16.4), (177, 314, 347, 15.6),
                                 (184, 324, 346.5, 14), (188, 334, 345, 11)):
        grip.append(g.pill(d.Z(v), d.X((back + front) / 2), 0, (front - back) / 20, half / 10, 2.3, 32))
    g.add(g.loft(list(reversed(grip)), "z"), "oiled", bevel=0)
    # Butt stock.
    stock = d.body([(2, 124, 186, 15, 2.6), (5, 115, 199, 18.5, 2.7), (12, 111, 211, 20.5, 2.7), (24, 109, 219.5, 21.5, 2.6), (40, 105.5, 218.5, 21.8, 2.5),
                    (62, 101, 211, 21.8, 2.4), (100, 92.5, 193, 21.3, 2.3), (140, 83, 166, 20, 2.2), (165, 77, 152, 19, 2.2), (176, 75, 147, 18.6, 2.2),
                    (186, 79.5, 142, 18.2, 2.2), (198, 86, 137, 17.8, 2.3), (210, 87.5, 132, 17.6, 2.4), (219, 82, 128.5, 17.6, 2.6), (225, 74, 126, 17.6, 2.8),
                    (232, 71, 123.5, 17.6, 3), (258, 70.7, 118.5, 17.4, 3), (274, 70.7, 110.5, 17, 3), (286, 70.7, 102, 16.6, 3), (293, 70.8, 94, 16.2, 3), (297, 71.5, 86, 15.6, 3)], step=11, soften=1)
    g.add(stock, "oiled", bevel=.05)
    g.add(d.body([(-.5, 128, 180, 13, 2.4), (2.6, 121, 189, 16.5, 2.5)], step=3), "gunblue", bevel=.03)
    for s in (-1, 1):
        g.add(d.cross(245, 90, s * 16, s * 18.6, 10), "gunblue", bevel=.06)
        g.pin(d.X(245), d.Z(90), s, 1.86, .42, "worn", slot=True)
    g.add(d.plate([(72, 206), (92, 196), (94, 203, 1), (76, 211, 1)], 9), "gunblue", bevel=.06)
    g.add(g.bar(d.L((74, 210), (90, 207), (106, 202)), 1.9, .2), "worn", bevel=.04)
    # Magazine: wide tube, rear spine, witness holes and floor plate.
    mag = d.plate([(443, 60), (476.5, 60), (477.5, 260, 1), (444, 260, 1)], 22)
    g.join(mag, d.plate([(436, 80), (444, 80), (445, 258.5), (437, 258.5)], 9))
    for i in range(6):
        g.cut(mag, d.cross(470, 120 + i * 24, -11.6, -10, 2, 12), d.cross(470, 120 + i * 24, 10, 11.6, 2, 12))
    g.add(mag, "gunblue", "magazine", bevel=.1)
    g.add(d.plate([(443, 259), (478.5, 259), (478.5, 262.5, 1), (443, 262.5, 1)], 23.5), "gunblue", "magazine", bevel=.05)
    # Barrel, front sight and fore-end.
    g.add(d.drill(d.turn([(528, 11.5), (560, 11), (640, 8.8), (720, 7.6), (806, 7.4)]), 806, 5.6), "gunblue", bevel=.02)
    sight = d.turn([(789.5, 8), (791, 9), (807.5, 9), (809, 7.8)], 45, 32)
    g.join(sight, d.plate([(791, 42), (793, 32, 3), (795, 20, 1), (802, 21.5, 2), (806, 36, 3), (806, 42)], 5))
    g.cut(sight, d.turn([(780, 6.6), (820, 6.6)], n=24))
    g.add(sight, "gunblue", bevel=.05)
    g.add(d.plate([(794, 24), (794.5, 19.5), (799, 19.5), (802, 24)], 2), "black", bevel=.02)
    fore = d.body([(532, 46, 86.5, 19.5, 2.9), (600, 45.5, 86, 20.5, 2.7), (690, 45, 83, 20, 2.6), (764, 44.5, 80, 18.6, 2.6), (771.5, 47, 76, 16.5, 2.5)], step=20, n=32)
    for s in (-1, 1):
        g.cut(fore, g.lathe([(d.X(577), .02), (d.X(590), .6), (d.X(610), .84), (d.X(700), .84), (d.X(718), .6), (d.X(732), .02)], (0, s * 2.32, d.Z(59.5)), 20))
    g.cut(fore, d.turn([(520, 9.5), (780, 9.5)], n=24))
    g.add(fore, "oiled", bevel=.05)
    g.add(d.plate([(714, 80), (726, 80), (724, 88, 2), (716, 88, 2)], 7), "worn", bevel=.05)
    for s in (-1, 1):
        g.add(g.rod((d.X(720), s * .35, d.Z(86)), (d.X(732), s * 1.5, d.Z(97)), .12, 10), "worn", bevel=0)
    g.add(g.rod((d.X(732), -1.55, d.Z(97)), (d.X(732), 1.55, d.Z(97)), .12, 10), "worn", bevel=0)

"""Lark. Bolt-action service rifle in honey-coloured wood with a ten-round box magazine.

Proportions follow a public side view of the real No. 4 rifle, 1129 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.64
EYE = -16
CARRY = (-18, 10, 21)
BONES = {"sight": (0, 0, SIGHT), "bolt": (6, -1, 7), "magazine": (13.5, 0, 0), "trigger": (5, 0, 1.5), "support_l": (36, 0, 4), "muzzle": (84.7, 0, 7), "clip": (12.35, 0, 9.6), "rounds": (12.35, 0, 9.6), "round": (12.35, 0, 7.3)}
LOOSE = {"clip": (-37, 0, -15), "rounds": (-37, 0, -15), "round": (-33.6, 0, -10.15)}


def build(g):
    d = Draft(g, 282, 38)
    # Butt, socket and fore-end.
    butt = d.butt([(-6, 92, 218, 20.5, 2.6), (20, 88.5, 206.5, 21.8, 2.5), (60, 86, 191, 21.8, 2.4), (100, 84, 176, 21.2, 2.4), (140, 81.5, 160, 20, 2.3), (170, 80, 149, 19, 2.2),
                   (190, 79.5, 143, 18, 2.2), (214, 79, 139, 17.2, 2.2), (228, 78.5, 136, 17, 2.2), (234, 77.5, 128, 17, 2.2), (240, 76, 120, 17, 2.2), (250, 73, 114.5, 17, 2.2),
                   (266, 68, 109, 17.2, 2.2), (290, 59.5, 101, 17.8, 2.2), (314, 51, 93.5, 18.4, 2.3)], (5, 91), (20, 207), 5, "honey", "brass", soften=1)
    g.add(butt, "honey", bevel=.05)
    socket = d.body([(311, 50, 95.5, 19.2, 2.3), (316, 47, 95.5, 19.6, 2.4), (329, 42, 95.5, 19.8, 3)], step=6, n=32)
    g.add(socket, "gunblue", bevel=.06)
    fore = d.body([(329, 45, 94, 20.5, 3.4), (372, 45, 93.5, 21.5, 3.4), (420, 45, 90, 21.8, 3.2), (470, 44, 87, 21.8, 3), (520, 43, 82, 21.4, 2.8), (600, 42, 77, 20.4, 2.6), (700, 42, 74.5, 19.6, 2.5),
                   (772, 42, 72, 19, 2.4)], step=30)
    g.cut(fore, d.box(320, 500, 30, 62, -13.5, 13.5), d.box(372, 464, 70, 110, -11.5, 11.5), d.box(322, 372, 84, 110, -7, 7))
    g.cut(fore, d.plate([(330, 40), (492, 40), (492, 47), (330, 47)], 30, -28))
    g.add(fore, "honey", bevel=.05)
    guard = d.body([(504, 18, 48, 18.6, 2.3), (640, 19, 48, 18.4, 2.2), (772, 21.5, 48, 18, 2.2)], step=60)
    for i in range(5):
        for s in (-1, 1):
            g.cut(guard, g.rod((d.X(508), s * (.55 + i * .28), d.Z(18.4 + i * i * .85)), (d.X(740), s * (.55 + i * .28), d.Z(18.6 + i * i * .85)), .07, 8))
    g.add(guard, "honey", bevel=.04)
    front = d.body([(786, 21.5, 70.5, 18, 2.2), (900, 21.8, 67, 17.2, 2.2), (1004, 22.5, 64.5, 16.4, 2.2)], step=60, n=32)
    for s in (-1, 1):
        g.cut(front, d.box(780, 1010, 42.6, 43.6, s * 13, s * 30))
    g.add(front, "honey", bevel=.05)
    # Receiver: walls, charger bridge and barrel ring.
    body = d.plate([(329, 62), (329, 24, 3), (347, 19, 2), (381, 19, 2), (404, 18, 2), (408, 28, 4), (428, 28, 4), (440, 24, 4), (503, 23, 3), (503, 62)], 60)
    g.meet(body, d.body([(320, 16.5, 80, 17, 2.7), (510, 16.5, 80, 17, 2.7)], step=300, n=40))
    g.cut(body, d.box(334, 378, 5, 40, -11, 11), d.box(404, 446, 5, 40, -11, 11), d.turn([(320, 10), (450, 10)], 33.5, 28))
    g.cut(body, d.box(406, 446, 5, 37, -30, 0))
    g.add(body, "gunblue", bevel=.06)
    # Bolt, turned-down handle and cocking piece.
    g.add(d.turn([(319, 7.5), (330, 9), (442, 9), (444, 7.6), (470, 7.6)], 33.5, 28), "worn", "bolt", bevel=.03)
    g.add(d.plate([(336, 25, 2), (440, 25, 2), (440, 31), (336, 31)], 7, -8.5), "worn", "bolt", bevel=.07)
    cock = g.extrude([(-.72, d.Z(56), .15), (-.72, d.Z(29), .7), (.72, d.Z(29), .7), (.72, d.Z(56), .15)], d.X(298), d.X(313), "x")
    g.add(cock, "gunblue", "bolt", bevel=.09, segments=3)
    g.add(d.turn([(312, 6), (331, 6)], 38, 28), "gunblue", "bolt", bevel=.03)
    screw = d.turn([(296.2, 0), (296.4, 2.4), (297.4, 4.3), (299, 4.5)], 43, 28)
    g.cut(screw, g.box((d.X(296.4), 0, d.Z(43)), (.24, 1.2, .11), (32, 0, 0)))
    g.add(screw, "worn", "bolt", bevel=0)
    g.add(g.rod((d.X(327), -.8, d.Z(36)), (d.X(321), -2.35, d.Z(50)), .42, 20, .36), "worn", "bolt", bevel=0)
    g.add(g.rod((d.X(321), -2.3, d.Z(49)), (d.X(317), -2.7, d.Z(66)), .36, 20, .40), "worn", "bolt", bevel=0)
    knob = g.lathe([(-.88, 0), (-.8, .36), (-.55, .65), (-.2, .84), (.1, .88), (.45, .76), (.72, .5), (.88, 0)], n=24)
    g.move(knob, (d.X(316), -2.75, d.Z(70)), (0, 90, 0))
    g.add(knob, "worn", "bolt", bevel=0)
    for s in (-1, 1):
        g.pin(d.X(338), d.Z(69), s, 2.02, .56, "brass", slot=True)
    # Aperture leaf in its block between two guard plates.
    g.add(d.plate([(329, 34), (330, 18.5, 1), (345, 18.5, 2), (349, 34)], 19), "gunblue", bevel=.06)
    for s in (-1, 1):
        g.add(d.plate([(328, 40), (328, 17 if s > 0 else 19, 3), (346, 17 if s > 0 else 19, 5), (354, 40)], 2.6, 11.6 * s), "gunblue", bevel=.06)
    g.add(d.gear(338, 24.5, -17, -12.6, 4.8, 24, .5), "worn", bevel=0)
    leaf = g.extrude([(-.56, d.Z(21)), (-.56, d.Z(5.6), .52), (.56, d.Z(5.6), .52), (.56, d.Z(21))], d.X(331.5), d.X(334.5), "x")
    g.cut(leaf, d.turn([(320, 3.3), (350, 3.3)], 11.6, 32), d.turn([(330.5, 4.1), (332.4, 3.3)], 11.6, 32))
    g.add(leaf, "gunblue", bevel=.05)
    # Safety lever on the left of the socket.
    g.add(d.cross(322, 42, 17, 21, 6.4, 28), "gunblue", bevel=.05)
    g.add(d.plate([(317, 28, 3), (326, 28, 3), (328, 44, 3), (316, 44, 3)], 3.2, 21), "worn", bevel=.07)
    # Trigger group and magazine.
    g.add(g.bar(d.L((318, 92), (317, 112, 10), (328, 129, 14), (347, 133, 14), (366, 128, 12), (375, 112, 8), (376, 92)), 1.35, .24), "gunblue", bevel=.05)
    g.add(d.plate([(314, 91), (380, 90), (380, 95, 1), (314, 97, 1)], 15), "gunblue", bevel=.05)
    g.add(g.bar(d.L((347, 93), (335, 104, 10), (330, 114, 8), (333, 123)), .8, .38), "worn", "trigger", bevel=.08, segments=3)
    mag = d.plate([(376, 80), (462, 78), (461, 104, 4), (398, 131, 6), (381, 131, 4), (378, 108, 3)], 22)
    for s in (-1, 1):
        for u in (392, 432):
            g.join(mag, d.plate([(u, 94, 1), (u + 4.5, 94, 1), (u + 4.5, 110 if u > 400 else 124, 1), (u, 112 if u > 400 else 126, 1)], 3, 11 * s))
        g.cut(mag, d.plate([(401, 96, 2), (427, 95, 2), (427, 110, 2), (401, 121, 2)], 1.2, 11 * s))
    g.add(mag, "gunblue", "magazine", bevel=.09, segments=3)
    # Bands, nose cap, front sight protector, swivels.
    g.add(d.body([(771, 20.5, 73.5, 19.8, 2.3), (787, 20.5, 73, 19.4, 2.3)], step=20, n=32), "gunblue", bevel=.06)
    cap = d.body([(1002, 21.5, 65.5, 17.2, 2.3), (1056, 22, 63, 16.4, 2.4)], step=60, n=32)
    for s in (-1, 1):
        g.cut(cap, d.box(1041, 1060, 38, 40.5, s * 8, s * 30))
    g.cut(cap, d.box(1018, 1019.5, 10, 80, -40, 40))
    g.add(cap, "gunblue", bevel=.06)
    g.add(d.drill(d.turn([(480, 13), (520, 12), (700, 9), (1050, 7.2), (1129, 6.4)], n=28), 1129, 3.8), "gunblue", bevel=.02)
    ring = d.turn([(1061, 10.5), (1085, 10.5)], n=32)
    for s in (-1, 1):
        g.join(ring, d.plate([(1060, 40), (1060, 12, 6), (1067, 5.5, 6), (1078, 5.5, 6), (1085, 12, 6), (1085, 40)], 3, 8.4 * s))
    g.cut(ring, d.turn([(1050, 6.6), (1100, 6.6)], n=24))
    for s in (-1, 1):
        g.cut(ring, d.cross(1072, 15, s * 3, s * 15, 4.4, 20))
    g.add(ring, "gunblue", bevel=.05)
    g.add(d.plate([(1066, 30), (1068, 12), (1073, 12), (1077, 30)], 1.8), "black", bevel=.02)
    for u, v in ((779, 74), (1027, 66), (76, 186)):
        g.add(d.plate([(u - 6, v - 4), (u + 6, v - 4), (u + 5, v + 6, 3), (u - 5, v + 6, 3)], 6), "gunblue", bevel=.07)
        if u != 1027:
            g.add(g.bar(d.L((u, v + 2), (u + 9, v + 8), (u + 14, v + 15)), 3.4, .25), "worn", bevel=.08)
    # Reload parts above the open action.
    d.charger("303", 405.5, 12, 13.9, .75)
    d.single("303", 405.5, 35)

"""Goshawk. Semi-automatic rifle: fluted steel cover, handle on the left, ribbed box magazine.

Proportions follow a public side view of the real Gewehr 43, 1115 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 10.9
EYE = -16
CARRY = (-18, 11, 23)
BONES = {"sight": (0, 0, SIGHT), "bolt": (12, 1, 8), "magazine": (20, 0, 2), "trigger": (4.8, 0, 2), "support_l": (38, 0, 3), "muzzle": (82, 0, 7)}


def build(g):
    d = Draft(g, 295, 46.5)
    wood = [(4, 78, 186, 18, 2.8), (14, 75, 187, 20.5, 2.7), (34, 73, 185, 21.5, 2.6), (70, 70.5, 174.5, 22, 2.5), (110, 67.5, 161.5, 21.8, 2.4), (160, 63.5, 144, 20.6, 2.3), (200, 60.5, 130, 19.4, 2.2),
            (214, 60, 128, 19, 2.2), (226, 62, 130, 18.6, 2.2), (240, 68.5, 135.5, 18.2, 2.2), (250, 71, 137, 18.2, 2.2), (259, 70.5, 133, 18.4, 2.3), (270, 66.5, 120, 19, 2.4), (285, 58, 106.5, 20.4, 2.7),
            (298, 53.5, 99.5, 21.4, 3), (320, 53.5, 97.5, 22, 3.2), (406, 53.5, 96.5, 22.4, 3.3), (414, 43, 96, 22.6, 3.3), (456, 42.5, 95, 23, 3.3), (480, 42.5, 88, 23, 3.2), (560, 42.5, 85, 22.6, 3), (640, 43, 83.5, 21.8, 2.8),
            (740, 44, 79.5, 20.6, 2.6), (830, 44.5, 74.5, 19.6, 2.5), (906, 45, 69.5, 18.6, 2.5)]
    stock = d.body(wood, step=12, soften=1)
    g.cut(stock, d.plate([(-20, 0), (17, 60), (20, 148), (33, 200), (-20, 200)], 80))
    g.cut(stock, d.box(300, 456, 20, 74, -16.5, 16.5), d.box(456, 636, 20, 74, -17.6, 17.6), d.box(454, 550, 70, 110, -11.5, 11.5), d.box(326, 396, 80, 110, -7, 7))
    for s in (-1, 1):
        g.cut(stock, d.plate([(158, 81, 4), (185, 81, 6), (196, 84, 8), (212, 92, 8), (208, 104, 10), (180, 113, 10), (160, 115, 4)], 9, 20.5 * s))
    g.cut(stock, d.slot(840, 906, 57, 61.5, -40, -17.6))
    g.add(stock, "beech", bevel=.05)
    g.add(d.plate([(168, 87, 2.5), (173, 87, 2.5), (174, 111, 2.5), (169, 111, 2.5)], 33), "void", bevel=0)
    cap = d.body(wood[:3], step=6, soften=1)
    g.meet(cap, d.plate([(-20, 60), (17, 60), (20, 148), (33, 200), (-20, 200)], 80))
    g.add(cap, "worn", bevel=.10, segments=3)
    for v in (106, 164):
        g.pin(d.X(7), d.Z(v), -1, 1.95, .24, "gunblue")
    # Rear receiver: lower rails, fluted cover with a stamped end cap and its button.
    rail = d.plate([(302, 43, 2), (411, 43, 1), (411, 54), (302, 54, 2)], 40)
    g.cut(rail, d.box(280, 420, 40, 60, -17.4, 17.4), d.box(350, 363, 40, 56, 19.6, 30), d.box(350, 363, 40, 56, -30, -19.6))
    g.add(rail, "greened", bevel=.09)
    base = d.box(300, 456, 40, 72, -16, 16)
    g.add(base, "greened", bevel=.05)
    cover = d.body([(299, 30, 46, 14.5, 3), (303, 27, 47, 16.5, 3), (312, 26.4, 47, 17, 3), (456, 26.4, 47, 17, 3)], step=300, n=40)
    g.cut(cover, d.box(352, 460, 10, 42, -7.6, 7.6))
    for s in (-1, 1):
        g.cut(cover, d.slot(322, 480, 31.5, 34.5, 15.6 * s, 30 * s), d.slot(322, 480, 38, 41, 15.8 * s, 30 * s))
        g.cut(cover, g.rod((d.X(318), s * 1.12, d.Z(26)), (d.X(460), s * 1.12, d.Z(26)), .14, 10))
    g.add(cover, "greened", bevel=.06)
    # The bolt slides over a fixed rear half, so nothing comes out of the end cap.
    g.add(d.turn([(318, 8.1), (400, 8.1)], 37.5, 28), "greened", bevel=.05)
    g.add(d.turn([(380, 8.4), (445, 8.4)], 37.5, 28), "greened", "bolt", bevel=.05)
    for i in range(4):
        v = 29 + i * 4
        g.add(d.box(297.2, 302, v, v + 1.8, -12.6, 12.6), "greened", bevel=.06)
    g.add(d.turn([(292.4, 0), (292.8, 3), (294.6, 4.4), (298, 4.6), (300, 3.2), (304, 3.2)], 40, 28), "greened", bevel=.02)
    g.add(g.box((d.X(306), 0, d.Z(26)), (.9, 1.0, .3)), "greened", bevel=.09)
    g.add(d.cross(296, 50, -12, 12, 2.8, 20), "gunblue", bevel=.05)
    # Sight block: a tall wall with planed corners, clip serrations on its edge.
    block = d.plate([(452, 46), (452, 17.5, 1), (470, 17.5, 3), (478, 20.5, 6), (524, 21, 6), (534, 17, 4), (548, 17, 4), (556, 22, 4), (612, 24, 3), (618, 18, 3), (628, 18, 2), (628, 46)], 60)
    g.meet(block, g.extrude([(-1.98, d.Z(46)), (-1.98, d.Z(24), .1), (-1.2, d.Z(15), .1), (1.0, d.Z(15), .1), (1.98, d.Z(28), .1), (1.98, d.Z(46))], 10, 40, "x"))
    g.cut(block, d.turn([(440, 9.4), (456, 9.4)], 37.5, 28), d.box(440, 462, 30, 48, -7.6, 7.6))
    for i in range(4):
        g.cut(block, d.box(450, 472, 15, 19.4, -4 - i * 3.6, -5.6 - i * 3.6))
    g.add(block, "greened", bevel=.08)
    for s in (-1, 1):
        g.add(d.gear(460, 32, 19 * s, 21.4 * s, 6, 20, .6), "gunblue", bevel=0)
        g.add(d.plate([(480, 26, 3), (520, 26, 3), (520, 41, 2), (480, 41, 2)], 1.4, 19.8 * s), "greened", bevel=.06)
    # Flared handle on the left, tilted up.
    handle = g.lathe([(1.4, .62), (2.6, .62), (3.4, .66), (4.3, .92), (4.9, 1.08), (5.02, 1.08), (5.1, .95)], n=32)
    g.move(handle, (d.X(440), 0, d.Z(42)), (0, 0, 90))
    g.move(handle, (0, 0, -d.Z(42)))
    g.move(handle, (0, 0, d.Z(42)), (38, 0, 0))
    g.add(handle, "greened", "bolt", bevel=.02)
    g.add(d.box(428, 451, 34, 46, 10, 20), "greened", "bolt", bevel=.1)
    # Tangent sight with side buttons and a U notch.
    g.add(d.plate([(546, 20), (549, 12, 2), (606, 14.5, 2), (610, 24)], 21), "greened", bevel=.08)
    g.add(d.plate([(553, 9.5, 1), (608, 13, 1), (608, 16, 1), (553, 14, 1)], 13), "greened", bevel=.05)
    notch = d.plate([(549, 16), (549, 4.2, 1.2), (554, 4.2, 1.2), (558, 16)], 15)
    g.cut(notch, d.box(530, 570, 0, 7.6, -1.4, 1.4), d.turn([(530, 1.4), (570, 1.4)], 7.6, 16))
    g.add(notch, "greened", bevel=.06)
    for s in (-1, 1):
        g.add(d.gear(561, 12, 6 * s, 14 * s, 4.6, 18, .5), "greened", bevel=0)
    # Upper hand guard.
    guard = d.body([(628, 15, 45, 20, 2.4), (740, 16.4, 45, 19, 2.3), (892, 18.4, 45, 17.8, 2.3), (904, 20.5, 45, 17, 2.3)], step=60, n=36)
    for u in (833, 870):
        for s in (-1, 1):
            g.cut(guard, d.plate([(u - 7, 45.5), (u - 6, 41.5, 1.5), (u + 6, 41.5, 1.5), (u + 7, 45.5)], 6, 18.6 * s))
    g.add(guard, "beech", bevel=.05)
    # Nose cap, barrel, cleaning rod, hooded sight.
    nose = d.body([(905, 23.5, 69, 18.6, 2.6), (921, 24, 68.5, 18.2, 2.6)], step=30, n=36)
    g.join(nose, d.body([(918, 33, 68, 14, 2.6), (942, 33.5, 67.5, 13.4, 2.6)], step=30, n=32))
    g.add(nose, "greened", bevel=.12, segments=3)
    g.add(d.drill(d.turn([(620, 12), (900, 8), (1069, 7), (1115, 6.8)], n=28), 1115, 4), "greened", bevel=.02)
    g.add(d.turn([(940, 2.2), (985, 2.2), (986, 3), (1005, 3), (1006, 2.2)], 63, 14), "worn", bevel=.02)
    collar = d.turn([(1070, 8), (1071, 8.6), (1103, 8.6), (1104, 8)], n=28)
    g.join(collar, d.plate([(1072, 42), (1084, 24), (1103, 24), (1103, 42)], 9))
    g.add(collar, "greened", bevel=.06)
    hood = d.turn([(1079, 10.4), (1080, 11), (1104, 11), (1105, 10.4)], 13, 32)
    g.cut(hood, d.turn([(1000, 9), (1200, 9)], 13, 32))
    g.add(hood, "gunblue", bevel=.03)
    g.add(d.plate([(1086, 25), (1088, 7.5), (1091, 7.5), (1095, 25)], 1.9), "black", bevel=.02)
    # Trigger group and magazine.
    g.add(d.plate([(322, 92), (404, 92), (404, 98.5, 1), (322, 99, 1)], 15), "gunblue", bevel=.05)
    g.add(g.bar(d.L((331, 97), (329, 112, 8), (338, 128, 14), (352, 132, 14), (376, 132, 12), (391, 122, 12), (392, 110, 9), (389, 97)), 1.4, .30), "gunblue", bevel=.06)
    g.add(g.bar(d.L((350, 97), (342, 108, 12), (341, 117, 8), (346, 127)), .8, .38), "worn", "trigger", bevel=.08, segments=3)
    mag = d.plate([(455, 80), (547, 78), (551, 130), (458, 141)], 22.5)
    for s in (-1, 1):
        for i in range(4):
            g.join(mag, d.plate([(471 + i * 17, 84), (474 + i * 17, 84), (477 + i * 17, 133 - i * 2), (474 + i * 17, 133.4 - i * 2)], 2.4, 11.2 * s))
    g.add(mag, "gunblue", "magazine", bevel=.09)
    g.add(d.plate([(457, 139, 1), (552, 128, 1), (553, 131, 1), (458, 143, 1)], 24.5), "gunblue", "magazine", bevel=.05)
    g.add(d.plate([(438, 94), (450, 94), (449, 100, 2), (440, 100, 2)], 12), "gunblue", bevel=.06)
    for s in (-1, 1):
        g.add(d.cross(571, 62, 18 * s, 22.6 * s, 7, 32), "gunblue", bevel=.05)
        g.pin(d.X(571), d.Z(62), s, 2.24, .34, "worn")

"""Lapwing. Bolt-action marksman rifle: dark walnut, slim telescope with a long rubber eyecup.

Proportions follow a public side view of the real M1903A4, 1097 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 11.1
EYE = -10
CARRY = (-14, 10, 23)
BONES = {"sight": (0, 0, SIGHT), "bolt": (6, -1, 7), "magazine": (14, 0, 2), "trigger": (5, 0, 1.5), "support_l": (33, 0, 4), "muzzle": (80.4, 0, 7)}


def build(g):
    d = Draft(g, 293, 74.5)
    # Stock with the shallow curve under the wrist.
    stock = d.butt([(-8, 120, 238, 20.5, 2.6), (20, 113, 231, 21.6, 2.5), (45, 110, 225.5, 21.8, 2.5), (100, 107, 212, 21.4, 2.4), (150, 105.8, 200, 20.6, 2.3), (200, 105, 185.5, 19.4, 2.2),
                    (228, 105.5, 177.5, 18.8, 2.2), (245, 108.5, 172, 18.2, 2.2), (268, 109, 165, 17.6, 2.2), (285, 103.5, 155.5, 17.6, 2.2), (300, 97, 146, 18, 2.2), (320, 88.5, 137, 19, 2.3), (335, 82, 133, 20.4, 2.5),
                    (350, 77.5, 131.5, 21.6, 2.8), (372, 74.5, 130.5, 22.6, 3), (490, 74, 125, 22.8, 3), (560, 75, 120.5, 21.8, 2.7), (620, 76, 117, 21, 2.6), (738, 77, 111, 19.4, 2.5)],
                   (3, 119), (28, 226), 5, "oiled", "gunblue", step=14, soften=1)
    g.cut(stock, d.box(340, 520, 40, 98, -14.6, 14.6), d.box(396, 474, 100, 140, -12, 12), d.box(330, 396, 104, 140, -8, 8))
    # Long finger groove on both sides of the fore-end.
    for s in (-1, 1):
        g.cut(stock, g.lathe([(d.X(536), .02), (d.X(552), .36), (d.X(690), .36), (d.X(706), .02)], (0, s * 2.28, d.Z(90)), 20))
    g.add(stock, "oiled", bevel=.05)
    guard = d.body([(515, 55.5, 77.4, 20.4, 2.3), (560, 54.6, 77.4, 20.2, 2.2), (650, 56, 77.4, 19.4, 2.2), (738, 60, 77.4, 18.4, 2.2)], step=30, n=32)
    g.add(guard, "oiled", bevel=.04)
    front = d.body([(750, 61.5, 107, 18.6, 2.3), (860, 62, 104.5, 18, 2.3), (970, 63, 101.5, 17.2, 2.3)], step=40, n=32)
    for s in (-1, 1):
        g.cut(front, d.box(745, 975, 77.2, 78.2, s * 14, s * 30))
    g.add(front, "oiled", bevel=.04)
    # Receiver: bridge, right-hand cut-out and ring.
    body = d.plate([(366, 100), (366, 60, 5), (374, 57, 2), (402, 57, 3), (407, 68, 4), (470, 68, 4), (476, 57, 3), (513, 57, 1), (513, 100)], 60)
    g.meet(body, d.body([(355, 57, 104, 17.4, 2.35), (520, 57, 104, 17.4, 2.35)], step=300, n=44))
    g.cut(body, d.box(404, 474, 40, 82, -11.4, 11.4), d.turn([(350, 10), (480, 10)], n=28))
    g.cut(body, d.box(404, 474, 40, 77, -30, 0))
    g.add(body, "gunblue", bevel=.06)
    g.add(d.turn([(508, 18), (516, 18)], n=40), "gunblue", bevel=.04)
    # Bolt, extractor, cocking piece and safety wing.
    g.add(d.turn([(352, 11), (364, 11.4), (368, 9), (476, 9), (480, 8)], n=28), "worn", "bolt", bevel=.04)
    g.add(d.plate([(380, 68, 2), (478, 68, 2), (478, 74), (380, 74)], 5, -8.2), "worn", "bolt", bevel=.07)
    g.add(d.turn([(330, 9), (333, 12), (350, 12.4), (353, 10.5)], n=32), "gunblue", "bolt", bevel=.03)
    g.add(d.turn([(310.5, 0), (311, 4), (312.4, 7), (314, 8), (319, 8), (321, 5.6), (324, 5.6), (332, 7)], n=32), "worn", "bolt", bevel=0)
    wing = d.plate([(329, 66), (330, 59, 2), (337, 57, 3), (350, 60, 2), (351, 66)], 4.4, 6)
    g.add(wing, "gunblue", "bolt", bevel=.1, segments=3)
    g.add(d.cross(341, 63.5, 7, 13, 4, 24), "knurled", "bolt", bevel=.06)
    arm = g.rod((d.X(361), -.8, d.Z(76)), (d.X(358), -2.5, d.Z(89)), .5, 20, .42)
    g.join(arm, g.rod((d.X(358), -2.45, d.Z(88)), (d.X(353), -3.1, d.Z(106)), .42, 20, .40))
    g.add(arm, "worn", "bolt", bevel=0)
    ball = g.lathe([(-1.0, 0), (-.92, .38), (-.65, .74), (-.25, .96), (.15, 1.0), (.55, .82), (.82, .54), (1.0, 0)], n=26)
    g.add(g.move(ball, (d.X(352), -3.2, d.Z(111)), (0, 90, 0)), "worn", "bolt", bevel=0)
    # Telescope mount: one long base with two split rings.
    base = d.plate([(372, 62), (372, 53, 2), (404, 51, 2), (412, 53.5, 2), (474, 53.5, 2), (482, 51, 2), (512, 51, 2), (514, 62)], 15)
    g.add(base, "gunblue", bevel=.1, segments=3)
    for u in (381, 505):
        g.add(g.lathe([(0, .34), (.07, .34), (.1, .26)], (d.X(u), 0, d.Z(53.4)), 18, (0, -90, 0)), "worn", bevel=0)
    telescope(g, d, 33.5)
    for u0, u1 in ((394, 407), (491, 510)):
        ring = d.turn([(u0, 14), (u1, 14)], 33.5, 40)
        g.join(ring, d.box(u0, u1, 30.8, 36.2, -19, 19), d.box(u0, u1, 44, 52.5, -7, 7))
        g.cut(ring, d.turn([(u0 - 5, 11.3), (u1 + 5, 11.3)], 33.5, 40), d.box(u0 - 2, u1 + 2, 33.1, 33.9, -30, 30))
        g.add(ring, "gunblue", bevel=.05)
        for s in (-1, 1):
            for u in ((u0 + u1) / 2,) if u1 - u0 < 15 else (u0 + 5, u1 - 5):
                g.add(g.lathe([(0, .24), (.08, .24), (.12, .16)], (d.X(u), s * 1.62, d.Z(30.9)), 16, (0, -90, 0)), "worn", bevel=0)
    # Big windage screws of the rear ring.
    for s in (-1, 1):
        screw = d.cross(400, 50, s * 6, s * 12, 5.2, 28)
        g.cut(screw, d.box(394, 406, 49.2, 50.8, s * 11, s * 13))
        g.add(screw, "worn", bevel=.06)
    # Bands, nose cap, barrel.
    band = d.body([(740, 59, 114, 20.8, 2.35), (752, 59.5, 113.5, 20.4, 2.35)], step=20, n=36)
    g.add(band, "gunblue", bevel=.06)
    g.add(g.bar(d.L((746, 112), (742, 120, 4), (758, 125, 5), (776, 120, 5), (772, 110)), 3.2, .3), "gunblue", bevel=.08)
    g.add(d.plate([(752, 89, 1), (804, 89.5, 2), (804, 93, 2), (752, 93, 1)], 3, -18), "gunblue", bevel=.06)
    cap = d.body([(969, 61.5, 102.5, 18.6, 2.4), (1000, 62.4, 101, 18, 2.4), (1019, 63.5, 99, 17.4, 2.4)], step=12, n=36)
    g.cut(cap, d.box(960, 1030, 83.2, 84.2, 12, 30), d.box(960, 1030, 83.2, 84.2, -30, -12))
    g.add(cap, "gunblue", bevel=.09, segments=3)
    for s in (-1, 1):
        g.pin(d.X(996), d.Z(88), s, 1.84, .36, "worn", slot=True)
        g.pin(d.X(369), d.Z(111), s, 2.28, .42, "worn", slot=True)
        g.pin(d.X(487), d.Z(100), s, 2.3, .42, "worn", slot=True)
    g.add(g.bar(d.L((992, 99), (990, 110, 4), (1002, 114, 5), (1014, 109, 4), (1012, 97)), 3, .28), "gunblue", bevel=.08)
    g.add(d.drill(d.turn([(500, 14), (560, 12), (700, 9.4), (1090, 7.8), (1097, 7)], n=32), 1097, 3.9), "gunblue", bevel=.03)
    # Bottom metal: floor plate, guard, trigger.
    g.add(d.plate([(392, 121), (476, 119), (476, 125.8, 1), (470, 128.4, 2), (401, 131.5, 2), (392, 131, 1)], 25), "gunblue", "magazine", bevel=.09, segments=3)
    g.add(g.bar(d.L((322, 135.5), (329, 141, 5), (333, 151, 7), (345, 157, 8), (360, 156, 8), (372, 147, 6), (380, 132), (394, 129)), 1.55, .26), "gunblue", bevel=.07)
    g.add(g.bar(d.L((348, 126), (343, 135, 9), (340, 144, 8), (345, 152)), .8, .38), "worn", "trigger", bevel=.08, segments=3)
    for u, v in ((92, 214),):
        g.add(d.plate([(u - 12, v - 4), (u + 14, v - 9), (u + 13, v - 2, 2), (u - 11, v + 4, 2)], 9), "gunblue", bevel=.07)
        g.add(g.bar(d.L((u - 8, v + 1), (u - 6, v + 14, 5), (u + 10, v + 10, 5), (u + 9, v - 4)), 3, .28), "gunblue", bevel=.08)


def telescope(g, d, v):
    """Slim 2.5 power telescope with a slanted rubber eyecup."""
    tube = d.turn([(355, 11.6), (358, 11.9), (386, 11.9), (389, 11), (545, 11), (563, 14.8), (566, 15.2), (614, 15.2), (617, 14.2)], v, 44)
    g.cut(tube, d.turn([(600, 12.8), (616, 12.8), (620, 13.8)], v, 36), d.turn([(340, 9.6), (372, 9.6)], v, 32))
    g.add(tube, "gunblue", bevel=.03)
    g.add(d.turn([(600, 12.7), (600.5, 13), (602, 13)], v, 32), "void", bevel=0)
    g.add(d.turn([(341, 0), (341.6, 6), (343.4, 11.9), (348, 11.9)], v, 32), "glass", bevel=0)
    for u in (360, 364, 368, 372, 376, 380):
        g.add(d.turn([(u, 11.7), (u + .4, 12.4), (u + 1.8, 12.4), (u + 2.2, 11.7)], v, 36), "gunblue", bevel=0)
    cup = d.turn([(296, 21.4), (299, 22.4), (312, 22), (326, 20.8), (334, 18.6), (337, 15.2), (346, 14.2), (357, 13.8), (359, 12.4)], v, 48)
    g.cut(cup, d.turn([(290, 19.2), (300, 18.8), (322, 17.4), (330, 14), (340, 11.8), (365, 11.8)], v, 44))
    g.cut(cup, d.plate([(270, -20), (293, -20), (319, 90), (270, 90)], 80))
    g.add(cup, "rubber", bevel=.04)
    # Turret block with a knurled cap on top and one on the left.
    block = d.box(512, 544, v - 12.6, v + 14, -12.6, 12.6)
    g.add(block, "gunblue", bevel=.32, segments=4)
    cap = lambda k: g.extrude([(.82 * c, .82 * s) for c, s in teeth(30)], 0, k, "z")
    g.add(g.move(cap(.85), (d.X(528), 0, d.Z(v - 12.4))), "gunblue", bevel=.03, segments=1)
    g.add(g.lathe([(0, .6), (.1, .5)], (d.X(528), 0, d.Z(v - 20.8)), 24, (0, -90, 0)), "worn", bevel=0)
    g.add(g.move(cap(.85), (d.X(528), 1.24, d.Z(v)), (-90, 0, 0)), "gunblue", bevel=.03, segments=1)


def teeth(n):
    from math import cos, sin, tau
    return [((1 if j else .94) * cos(tau * (i + j / 2) / n), (1 if j else .94) * sin(tau * (i + j / 2) / n)) for i in range(n) for j in (0, 1)]

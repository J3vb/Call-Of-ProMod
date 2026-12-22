"""Pipit. Pressed-steel submachine gun: fat welded tube, crank handle, sliding wire stock.

Proportions follow a public side view of the real M3, 740 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 10.6
EYE = -16
CARRY = (-18, 10, 22)
BONES = {"sight": (0, 0, SIGHT), "bolt": (21.1, -1.5, 4), "magazine": (23.7, 0, 1), "trigger": (5, 0, 2), "support_l": (23.7, 0, -4), "muzzle": (47.4, 0, 7), "crank": (16.4, -1.86, 2.2)}


def build(g):
    d = Draft(g, 266, 49)
    # Receiver: two welded half shells with a domed back and a thick seam.
    shell = d.turn([(244.6, 0), (245, 9), (246.4, 15), (249, 19), (253, 21.2), (258, 22), (541, 22)], n=52)
    g.cut(shell, d.turn([(440, 18.6), (545, 18.6)], n=36))
    g.cut(shell, d.plate([(441, 0), (525, 0), (525, 50, 2), (441, 50, 2)], 46, -15))
    g.add(shell, "soot", bevel=.05)
    seam = d.turn([(242.2, 0), (242.6, 9), (244, 15.6), (247, 20.4), (251, 23), (257, 24), (262, 24), (264, 21)], n=52)
    g.meet(seam, d.box(230, 262, 10, 90, -2.4, 2.4))
    g.add(seam, "soot", bevel=.14, segments=4)
    g.add(d.box(256, 441, 26.2, 30, -1.2, 1.2), "soot", bevel=.05)
    # Rivet heads on the back and along the top.
    for y, v in ((1.32, 43), (-1.35, 56)):
        g.add(g.lathe([(-.34, .04), (-.30, .16), (-.18, .27), (0, .31), (.5, .31)], (d.X(247.6), y, d.Z(v)), 20), "worn", bevel=0)
    for u in (326, 384):
        g.add(g.lathe([(-.1, .26), (.04, .24), (.12, .14), (.14, 0)], (d.X(u), .42, d.Z(27.4)), 18, (11, -90, 0)), "worn", bevel=0)
    g.add(d.turn([(345, 18), (520, 18)], n=36), "worn", "bolt", bevel=.04)
    g.cut(g.parts[-1][0], d.slot(446, 470, 34, 42, -30, -8))
    # Ejection cover, open, hinged on the left. Its tooth locks the bolt.
    # The open lid curls up like the piece of tube it was cut from.
    outer, inner = [], []
    from math import cos, radians, sin
    for i in range(13):
        t = radians(-98 + i * 11)
        outer.append((2.3 * cos(t), 2.3 * sin(t)))
        inner.append((2.05 * cos(t), 2.05 * sin(t)))
    cover = g.extrude(outer + inner[::-1], d.X(443), d.X(524), "x")
    g.move(cover, (0, 1.1, 11.35), (-8, 0, 0))
    g.add(cover, "soot", bevel=.05)
    g.add(d.cross(452, 27.5, 5, 9, 2.4, 16), "worn", bevel=.03)
    g.add(g.rod((d.X(443), .72, 9.2), (d.X(536), .72, 9.2), .27, 18), "worn", bevel=.03)
    for u in (456, 506):
        g.add(d.plate([(u, 30), (u, 25.6, 1), (u + 9, 25.6, 1), (u + 9, 30)], 6, 6.5), "soot", bevel=.06)
    g.add(g.box((d.X(500), 1.75, 9.75), (1.6, .5, .7), (20, 0, 0)), "worn", bevel=.07)
    # Aperture sight, a bent plate welded on top.
    foot = d.plate([(262, 32), (264, 23, 3), (284, 24, 3), (296, 32)], 17)
    g.add(foot, "soot", bevel=.12, segments=3)
    leaf = g.extrude([(-.72, d.Z(27)), (-.72, d.Z(6.6), .3), (.72, d.Z(6.6), .3), (.72, d.Z(27))], d.X(266), d.X(273), "x")
    g.join(leaf, d.turn([(264.8, 5.0), (265.4, 5.6), (268, 5.6)], 13, 32))
    g.cut(leaf, d.turn([(255, 1.6), (290, 1.6)], 13, 24), d.turn([(264, 4.4), (265.6, 4.0), (265.9, 2.9), (266.6, 2.7), (267, 1.6)], 13, 28))
    g.add(leaf, "soot", bevel=.07, segments=3)
    for s in (-1, 1):
        g.add(d.plate([(270, 28), (271, 10, 3), (275, 10, 2), (291, 28)], 2, 7.4 * s), "soot", bevel=.06)
    # Lower housing and grip in one pressing.
    house = d.plate([(249, 66), (249, 73, 2), (254, 84, 6), (263, 93, 5), (264, 112, 10), (253, 146, 30), (243, 173, 5), (246, 183, 4), (286, 192, 5), (293, 184, 5), (299, 158, 30), (307, 132, 10),
                     (313, 121, 5), (362, 119), (440, 119, 2), (440, 100), (478, 96, 3), (478, 66)], 30)
    g.add(house, "soot", bevel=.52, segments=5)
    g.add(d.plate([(248.5, 80), (248.5, 74), (300, 71), (478, 71), (478, 75.4, 1), (300, 75.4, 1), (258, 78, 1)], 34), "soot", bevel=.08)
    for s in (-1, 1):
        g.add(d.plate([(271, 113, 8), (298, 122, 8), (287, 172, 10), (283, 182, 6), (254, 175, 8), (257, 160, 20)], 1.6, 15 * s), "chequer", bevel=.07)
        g.add(d.plate([(362, 78, 2), (438, 78, 2), (438, 116, 2), (362, 116, 2)], 2.4, 15.2 * s), "soot", bevel=.08)
        for u, v in ((372, 88), (428, 88), (372, 108)):
            g.pin(d.X(u), d.Z(v), s, 1.62, .25, "worn")
        g.pin(d.X(320), d.Z(98), s, 1.5, .3, "worn")
        g.pin(d.X(286), d.Z(95), s, 1.5, .24, "worn")
    # Crank handle on the right.
    g.add(d.cross(430, 97, -15, -20.4, 7.4, 32), "soot", bevel=.06)
    g.add(d.cross(430, 97, -20, -21.4, 3.6, 24), "worn", bevel=.04)
    crank = d.plate([(425, 99, 4), (434, 103, 4), (474, 76, 3), (482, 64, 3), (477, 60, 3), (466, 71, 4)], 3.2, -18.6)
    g.add(crank, "soot", "crank", bevel=.09, segments=3)
    g.add(d.cross(476, 66, -17, -33, 4.2, 24), "worn", "crank", bevel=.16, segments=3)
    # Magazine housing, catch and long box.
    well = d.plate([(481, 64), (526, 64), (526, 135, 2), (521, 138, 2), (484, 138, 2), (481, 134, 2)], 34)
    g.cut(well, d.box(486, 521, 110, 150, -12.5, 12.5))
    g.add(well, "soot", bevel=.18, segments=4)
    for s in (-1, 1):
        g.add(d.box(481, 526, 78, 81, s * 15, s * 17.7), "soot", bevel=.08)
    g.add(d.plate([(479, 128, 2), (510, 131, 2), (510, 137, 2), (483, 153, 4), (476, 151, 3)], 7, 18.5), "worn", bevel=.1)
    mag = d.box(486, 521, 90, 304, -12, 12)
    for s in (-1, 1):
        g.cut(mag, d.box(494, 497, 145, 298, s * 11.2, s * 14), d.box(510, 513, 145, 298, s * 11.2, s * 14))
    g.add(mag, "gunblue", "magazine", bevel=.14, segments=3)
    g.add(d.box(484.5, 522.5, 303, 308, -13, 13), "gunblue", "magazine", bevel=.07)
    # Trigger and thin wire guard.
    g.add(g.bar(d.L((313, 112), (311, 121, 8), (309, 129, 7), (315, 137)), .95, .42), "worn", "trigger", bevel=.09, segments=3)
    g.add(g.bar(d.L((304, 136), (306, 141, 4), (330, 145, 12), (352, 142, 12), (365, 132, 8), (370, 117)), .8, .24), "soot", bevel=.06)
    # Barrel nut with ratchet teeth, barrel, front blade.
    g.add(d.turn([(538, 23.4), (540, 25), (545, 25.6), (556, 25.6), (558, 23), (560, 21)], n=48), "soot", bevel=.03)
    g.add(ratchet(g, d, 545.5, 555.5, 27.2, 36), "soot", bevel=0)
    g.add(d.turn([(558, 21.6), (570, 20.4), (576, 15), (579, 12.4), (581, 10)], n=44), "soot", bevel=.04)
    g.add(d.drill(d.turn([(560, 8.6), (739, 8.4), (740, 7.8)], n=32), 740, 5.7), "gunblue", bevel=.03)
    g.add(d.plate([(526, 29), (528, 22, 2), (533, 12.6, 1), (536, 12.6, 1), (539, 29)], 2.6), "soot", bevel=.05)
    # Wire stock: two rods along the receiver and the bent shoulder loop.
    for s in (-1, 1):
        g.add(g.rod((d.X(20), s * 2.05, d.Z(72)), (d.X(462), s * 2.05, d.Z(78)), .34, 16), "worn", bevel=.03)
        g.add(g.rod((d.X(20.6), s * 2.05, d.Z(72)), (d.X(5), s * 2.05, d.Z(90)), .34, 16), "worn", bevel=0)
        g.add(ball(g, d.X(20.3), s * 2.05, d.Z(72.1), .34), "worn", bevel=0)
        g.add(ball(g, d.X(5), s * 2.05, d.Z(90), .34), "worn", bevel=0)
        g.add(g.rod((d.X(5), s * 2.05, d.Z(90)), (d.X(9), s * 2.05, d.Z(164)), .34, 16), "worn", bevel=0)
        g.add(ball(g, d.X(9), s * 2.05, d.Z(164), .34), "worn", bevel=0)
        for u in (268, 455):
            g.add(d.box(u, u + 12, 69 + (u > 300) * 4, 82 + (u > 300) * 1, s * 15.6, s * 22.8), "soot", bevel=.14, segments=3)
    g.add(g.rod((d.X(9), -2.05, d.Z(164)), (d.X(9), 2.05, d.Z(164)), .34, 16), "worn", bevel=0)
    # Sling loops on the left.
    for u in (253, 536):
        g.add(g.bar(d.L((u, 60), (u - 3, 72, 4), (u + 10, 74, 4), (u + 9, 60)), .34, .34, 2.55), "worn", bevel=.07)


def ball(g, x, y, z, r):
    return g.lathe([(-r, 0), (-r * .7, r * .71), (0, r), (r * .7, r * .71), (r, 0)], (x, y, z), 16)


def ratchet(g, d, u0, u1, r, n):
    from math import cos, sin, tau
    points = [((r - k) / 10 * cos(tau * (i + t) / n), 7 + (r - k) / 10 * sin(tau * (i + t) / n)) for i in range(n) for t, k in ((0, 0), (.45, 0), (.6, 1.6), (.85, 1.6))]
    return g.extrude(points, d.X(u0), d.X(u1), "x")

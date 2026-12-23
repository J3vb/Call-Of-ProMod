"""Rifle scope for Lapwing: slim tube, turret block and a deep slanted rubber hood. A separate static mesh."""

from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

NAME = "LapwingScope"
STATIC = True
SIGHT = 11.1


def teeth(n):
    return [((1 if j else .94) * cos(tau * (i + j / 2) / n), (1 if j else .94) * sin(tau * (i + j / 2) / n)) for i in range(n) for j in (0, 1)]


def build(g):
    d, v = Draft(g, 293, 74.5), 33.5
    tube = d.turn([(355, 11.6), (358, 11.9), (386, 11.9), (389, 11), (545, 11), (563, 14.8), (566, 15.2), (614, 15.2), (617, 14.2)], v, 44)
    g.cut(tube, d.turn([(600, 12.8), (616, 12.8), (620, 13.8)], v, 36))
    g.add(tube, "gunblue", bevel=.03)
    g.add(d.turn([(601, 12.9), (603, 12.9), (605, 6), (605.4, 0)], v, 32), "glass", bevel=0)
    for u in (360, 364, 368, 372, 376, 380):
        g.add(d.turn([(u, 11.7), (u + .4, 12.4), (u + 1.8, 12.4), (u + 2.2, 11.7)], v, 36), "gunblue", bevel=0)
    cup = d.turn([(290, 21.8), (299, 22.4), (314, 22), (328, 20.8), (335, 18.6), (338, 15.2), (346, 14.2), (357, 13.8), (359, 12.4)], v, 52)
    g.cut(cup, d.turn([(280, 19.4), (300, 18.8), (324, 17.4), (331, 14), (340, 11.8), (365, 11.8)], v, 44))
    g.cut(cup, d.plate([(270, -20), (291, -20), (316, 90), (270, 90)], 80))
    g.add(cup, "rubber", bevel=.05, segments=3)
    g.add(d.turn([(341, 0), (341.6, 6), (343.4, 11.9), (348, 11.9)], v, 32), "glass", bevel=0)
    # Turret block with knurled caps on top and on the left.
    g.add(d.box(512, 544, v - 12.6, v + 14, -12.6, 12.6), "gunblue", bevel=.32, segments=4)
    for place, turn in (((d.X(528), 0, d.Z(v - 12.4)), (0, 0, 0)), ((d.X(528), 1.24, d.Z(v)), (-90, 0, 0))):
        cap = g.extrude([(1.15 * x, 1.15 * y) for x, y in teeth(30)], .12, .95, "z")
        g.add(g.move(cap, place, turn), "gunblue", bevel=.03, segments=1)
        g.add(g.move(g.rod((0, 0, -.1), (0, 0, 1.05), .82, 28), place, turn), "gunblue", bevel=.05)
    for u0, u1 in ((394, 407), (491, 510)):
        d.split_ring(u0, u1, v, 11, 14, "gunblue", [d.box(u0, u1, 44, 53, -7, 7)])

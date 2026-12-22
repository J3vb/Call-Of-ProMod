"""Snipe. Barrel-shaped cast grenade with a segmented shell, side lever and screw base. A static mesh.

Body centre at the origin, +Z up, real size: 60 mm thick. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

STATIC = True
SIGHT, EYE = 2, -28
CARRY = (-14, 9, 12)


def build(g):
    d = Draft(g, 0, 0)
    body = d.cast([(-43, 17), (-41, 20), (-36, 23), (-32, 25), (-25, 27.4), (-18, 29), (-11, 30.1), (-4, 30.6), (3, 30.5), (10, 30), (16, 28.9), (22, 27.4), (28, 25.2), (33, 22.6), (37, 20.2), (40, 18), (42, 15)],
                  (-26, -10, 6, 21), 12, -32, 26)
    g.add(body, "varnished", bevel=0)
    # Screw base with a slot row.
    base = d.stand([(-50, 14), (-49, 16.6), (-43, 16.6), (-41, 15)], n=44)
    for i in range(20):
        g.cut(base, g.move(g.box((1.72, 0, -4.6), (.3, .16, .9)), (0, 0, 0), (0, 0, i * 18)))
    g.add(base, "brass", bevel=.03)
    # Striker post between two lugs.
    lug = g.extrude([(-2.3, 3.0), (1.4, 3.4), (1.6, 4.4, .4), (.9, 5.3, .4), (-2.0, 5.3, .5), (-2.8, 4.4, .5)], -1.05, 1.05)
    g.cut(lug, g.box((-1.2, 0, 4.9), (3.2, .95, 1.6)))
    g.add(lug, "varnished", bevel=.12, segments=3)
    g.add(d.stand([(36, 7.4), (55, 7.4), (56, 6.8), (57, 5)], n=30, u=4), "varnished", bevel=.05)
    g.add(d.stand([(55, 3.4), (60, 3.4), (60.6, 2.6)], n=20, u=4), "worn", bevel=.04)
    lever = g.bar([(.7, 5.72), (-1.9, 5.72, .5), (-2.9, 4.6, .8), (-3.35, 2.4, 2), (-3.7, .4, 4), (-3.35, -2.6)], 1.1, .16)
    g.add(lever, "varnished", bevel=.05)
    g.add(g.rod((-1.9, -1.35, 4.75), (-1.9, 1.35, 4.75), .15, 14), "worn", bevel=.03)
    ring = g.rod((0, -.1, 0), (0, .1, 0), 1.45, 40)
    g.cut(ring, g.rod((0, -1, 0), (0, 1, 0), 1.23, 36))
    g.add(g.move(ring, (-1.4, -1.5, 3.65), (24, 0, -20)), "worn", bevel=.07, segments=3)

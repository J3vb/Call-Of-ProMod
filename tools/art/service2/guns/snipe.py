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
    body = d.stand([(-43, 17), (-41, 20), (-32, 25), (-18, 29), (-4, 30.6), (10, 30), (22, 27.4), (33, 22.6), (40, 18), (42, 15)], n=48)
    cuts = []
    for h, r in ((-26, 26.8), (-10, 30.2), (6, 30.4), (21, 27.8)):
        cut = d.stand([(h - 2.6, 40), (h + 2.6, 40)], n=48)
        g.cut(cut, d.stand([(h - 3, r + 1.2), (h - 1.1, r - 2.4), (h + 1.1, r - 2.4), (h + 3, r + 1.2)], n=48))
        cuts.append(cut)
    g.cut(body, *cuts)
    path = [(-36, 20.6), (-26, 24.4), (-10, 28), (6, 28.2), (21, 25.6), (30, 22)]
    for i in range(12):
        groove = g.bar([((r + 4) / 10, h / 10) for h, r in path], .3, .8)
        g.cut(body, g.move(groove, (0, 0, 0), (0, 0, i * 30 + 15)))
    g.add(body, "varnished", bevel=.09, segments=3)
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

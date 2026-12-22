"""Quail. Cast fragmentation grenade with a square-cut body, zinc fuse and long lever. A static mesh.

Body centre at the origin, +Z up, real size: 58 mm thick. No marks or logos.
"""

from math import cos, radians, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

STATIC = True
SIGHT, EYE = 2, -28
CARRY = (-14, 9, 12)


def build(g):
    d = Draft(g, 0, 0)
    body = d.stand([(-44, 13), (-43, 16), (-36, 21), (-24, 26.4), (-10, 28.8), (2, 29), (14, 27.4), (26, 23), (36, 17), (41, 14.6), (43, 14)], n=48)
    cuts = []
    for h, r in ((-30, 24), (-15, 28.2), (0, 29), (15, 27.2), (29, 21.4)):
        cut = d.stand([(h - 2.6, 40), (h + 2.6, 40)], n=48)
        g.cut(cut, d.stand([(h - 3, r + 1.2), (h - 1.1, r - 2.4), (h + 1.1, r - 2.4), (h + 3, r + 1.2)], n=48))
        cuts.append(cut)
    g.cut(body, *cuts)
    path = [(-44, 13.6), (-36, 18.6), (-24, 24), (-10, 26.4), (2, 26.6), (14, 25), (26, 20.6), (34, 15.4)]
    for i in range(8):
        groove = g.bar([((r + 4) / 10, h / 10) for h, r in path], .36, .8)
        g.cut(body, g.move(groove, (0, 0, 0), (0, 0, i * 45 + 22.5)))
    g.add(body, "castiron", bevel=.09, segments=3)
    g.add(d.stand([(36, 15.8), (37, 16.8), (40.6, 15.6), (41.4, 14)], n=40), "straw", bevel=.03)
    d.fuse(41)

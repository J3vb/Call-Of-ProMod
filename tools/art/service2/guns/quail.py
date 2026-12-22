"""Quail. Cast fragmentation grenade with a square-cut body, zinc fuse and long lever. A static mesh.

Body centre at the origin, +Z up, real size: 58 mm thick. No marks or logos.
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
    body = d.cast([(-44, 13), (-43, 16), (-39.5, 19), (-36, 21), (-30, 24.2), (-24, 26.4), (-17, 28), (-10, 28.8), (-4, 29.1), (2, 29), (8, 28.4), (14, 27.4), (20, 25.6), (26, 23), (31, 20.2), (36, 17), (41, 14.6), (43, 14)],
                  (-30, -15, 0, 15, 29), 8, -41, 36)
    g.add(body, "castiron", bevel=0)
    g.add(d.stand([(36, 15.8), (37, 16.8), (40.6, 15.6), (41.4, 14)], n=40), "straw", bevel=.03)
    d.fuse(41)

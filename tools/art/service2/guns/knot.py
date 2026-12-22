"""Knot. Stick grenade with a diamond-cut sleeve and a ribbed steel handle. A static mesh.

Head and handle meet at the origin, +Z towards the head, real size: 191 mm long. No marks or logos.
"""

from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

STATIC = True
SIGHT, EYE = 2, -34
CARRY = (-16, 10, 13)


def build(g):
    d = Draft(g, 0, 0)
    g.add(d.stand([(6, 24), (7, 25), (76, 25), (79, 23), (80, 20)], n=44), "redlead", bevel=.04)
    # Sleeve: raised diamonds in a slanted lattice.
    n, rows = 40, 24
    sections = []
    for j in range(rows * 2 + 1):
        t = j / (rows * 2)
        points = []
        for i in range(n * 2):
            a = tau * i / (n * 2)
            p = abs(((i / 10 + t * 3) % 1) - .5) * 2
            q = abs(((i / 10 - t * 3) % 1) - .5) * 2
            r = 2.52 + .26 * min(1, 3.2 * min(1 - p, 1 - q))
            points.append((r * cos(a), r * sin(a)))
        sections.append((1.1 + 6.0 * t, points))
    g.add(g.loft(sections, "z"), "redlead", bevel=0)
    for h in (9, 71):
        g.add(d.stand([(h, 26), (h + .5, 28), (h + 2.6, 28), (h + 3.1, 26)], n=44), "redlead", bevel=0)
    g.add(d.stand([(1, 17), (2, 24.6), (3, 25.8), (6.4, 25.8), (7.4, 24)], n=44), "drab", bevel=.04)
    # Safety slide and spring catch on the shoulder.
    g.add(g.box((2.72, 0, 1.4), (.34, 1.3, 1.9)), "drab", bevel=.08)
    g.add(g.box((2.9, .1, 1.7), (.3, .6, .7)), "worn", bevel=.07)
    # Handle: rolled steel tube with four pressed rings.
    g.add(d.stand([(-4, 15.6), (-3, 17), (2, 17), (3, 15.6)], n=40), "drab", bevel=.03)
    handle = [(-111, 12), (-110, 14), (-106, 14.8)]
    for h in (-92, -72, -52, -32):
        handle += [(h - 2.2, 14.8), (h - 1.2, 16), (h + 1.2, 16), (h + 2.2, 14.8)]
    handle += [(-3, 14.8)]
    g.add(d.stand(handle, n=40), "redlead", bevel=0)
    g.add(d.stand([(-113, 11.6), (-112.4, 12.4), (-110, 12.4)], n=32), "drab", bevel=0)
    g.add(g.box((1.5, 0, -5.4), (.12, .5, 9.6)), "redlead", bevel=.04)

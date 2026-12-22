"""Rifle scope for Plover: short scope and fore-end, both wrapped in cloth strips. A separate static mesh."""

from math import sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

NAME = "PloverScope"
STATIC = True
AXIS = -16
SIGHT = 12.1


def crumple(i, k):
    return sin(i * 1.7 + k * 2.3) * .5 + sin(i * .63 - k * 1.1) * .5


def strip(g, d, rows, n=36):
    """Wound cloth: overlapping turns with an uneven surface. Rows are (u, v, half width, half height)."""
    sections = []
    for j, (u, v, w, h) in enumerate(rows):
        x, points = g.pill(d.X(u), 0, d.Z(v), w / 10, h / 10, 2.15, n)
        points = [(a * (1 + .028 * crumple(j, i * .7)), d.Z(v) + (b - d.Z(v)) * (1 + .028 * crumple(j + 4, i * .7))) for i, (a, b) in enumerate(points)]
        sections.append((x, points))
    return g.loft(sections)


def build(g):
    d, v = Draft(g, 295, 35), AXIS
    tube = d.turn([(303, 13.2), (304, 14), (471, 14), (472, 13.2)], v, 44)
    g.cut(tube, d.turn([(290, 12.6), (314, 12)], v, 36), d.turn([(462, 12), (480, 12.6)], v, 36))
    g.add(tube, "gunblue", bevel=.04)
    g.add(d.turn([(310, 0), (310.6, 7), (312.4, 12.1), (316, 12.1)], v, 36), "glass", bevel=0)
    g.add(d.turn([(458, 12.1), (463, 12.1), (465, 7), (465.6, 0)], v, 36), "glass", bevel=0)
    for r in (10.4, 8.4):
        ring = d.turn([(306.6, r), (309.6, r)], v, 36)
        g.add(g.cut(ring, d.turn([(300, r - 1), (320, r - 1)], v, 32)), "gunblue", bevel=.02)
    # Cloth on the scope: two loose rolls with a tight binding between them.
    rows = []
    for u0, u1, big in ((309, 384, 24), (384, 466, 23)):
        count = 14
        for i in range(count + (u1 == 466)):
            t = i / count
            edge = min(1, .80 + 1.1 * min(t, 1 - t))
            turns = 1 + .035 * ((i * 2) % 3 - 1)
            rows.append((u0 + (u1 - u0) * t, v, big * edge * turns, (big - 1.4) * edge * turns))
    cloth = strip(g, d, rows)
    g.cut(cloth, d.turn([(280, 16.4), (314, 14)], v, 32), d.turn([(462, 14), (490, 16)], v, 32))
    g.add(cloth, "wrap", bevel=0)
    for u in (382, 386):
        g.add(d.turn([(u, 19), (u + .8, 21), (u + 2.4, 21), (u + 3.2, 19)], v, 28), "wrap", bevel=0)
    # Curved side mount on the left of the receiver.
    d.split_ring(396, 412, v, 13.8, 16.6, "gunblue", [d.box(396, 412, v + 6, 8, 4, 16)])
    d.split_ring(434, 450, v, 13.8, 16.6, "gunblue", [d.box(434, 450, v + 6, 8, 4, 16)])
    mount = d.plate([(392, 4, 3), (454, 4, 3), (462, 40, 5), (384, 40, 5)], 6, 16.4)
    g.cut(mount, d.cross(423, 15, 8, 26, 8, 28))
    g.add(mount, "gunblue", bevel=.1, segments=3)
    for u in (397, 449):
        g.add(d.cross(u, 33, 19, 23, 4.4, 24), "worn", bevel=.06)
    # Cloth around the fore-end, with a loose tail.
    rows = []
    for i in range(29):
        u = 604 + i * 11
        t = i / 28
        swell = min(1, .93 + .5 * min(t, 1 - t)) + .03 * ((i % 4) - 1.5) / 1.5
        rows.append((u, 49 - 3 * t, (26 - 5 * t) * swell, (32 - 8.5 * t) * swell))
    g.add(strip(g, d, rows), "wrap", bevel=0)
    for u in (640, 716, 800, 872):
        t = (u - 604) / 308
        band = d.body([(u, 49 - 3 * t - 32.4 + 8 * t, 49 - 3 * t + 32.4 - 8 * t, 26.6 - 5 * t, 2.15), (u + 7, 49 - 3 * t - 32.2 + 8 * t, 49 - 3 * t + 32.2 - 8 * t, 26.4 - 5 * t, 2.15)], step=20, n=32)
        g.add(band, "wrap", bevel=.12)
    tail = g.bar(d.L((880, 70), (884, 84, 6), (879, 98, 8), (884, 112)), 1.5, .16, 1.5)
    g.add(tail, "wrap", bevel=.05)

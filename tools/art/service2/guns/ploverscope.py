"""Rifle scope for Plover: short scope and fore-end, both wrapped in cloth strips. A separate static mesh."""

from math import cos, sin, tau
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


def strip(g, d, rows, n=48):
    """Wound cloth: overlapping turns with an uneven surface. Rows are (u, v, half width, half height)."""
    sections = []
    for j, (u, v, w, h) in enumerate(rows):
        x, points = g.pill(d.X(u), 0, d.Z(v), w / 10, h / 10, 2.05, n)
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
    for u0, u1, big in ((299, 384, 25), (384, 474, 23.5)):
        count = 14
        for i in range(count + (u1 == 474)):
            t = i / count
            edge = min(1, .86 + 1.2 * min(t, 1 - t))
            turns = 1 + .035 * ((i * 2) % 3 - 1)
            rows.append((u0 + (u1 - u0) * t, v, big * edge * turns, (big - 1.4) * edge * turns))
    cloth = strip(g, d, rows)
    g.cut(cloth, d.turn([(280, 18), (304, 15.4), (316, 14)], v, 40), d.turn([(460, 14), (471, 15.4), (490, 18)], v, 40))
    g.add(cloth, "wrap", bevel=0)
    for u in (382, 386):
        g.add(d.turn([(u, 19), (u + .8, 21), (u + 2.4, 21), (u + 3.2, 19)], v, 28), "wrap", bevel=0)
    # Frayed threads around both ends and the binding.
    for u, r, way, count in ((300, 20.5, -1, 90), (473, 19.5, 1, 60), (380, 22.6, -1, 40)):
        for i in range(count):
            a = tau * (i + .5 * crumple(i, 3)) / count
            size = 1.4 + 2 * abs(crumple(i, 5))
            out, turn = r + size * (.55 + .4 * crumple(i, 7)), a + .16 * crumple(i, 9)
            g.add(g.rod((d.X(u - way), r / 10 * cos(a), d.Z(v) + r / 10 * sin(a)),
                        (d.X(u + way * size * .8), out / 10 * cos(turn), d.Z(v) + out / 10 * sin(turn)), .045, 4, .02), "wrap", bevel=0)
    # Curved side mount on the left of the receiver.
    d.split_ring(396, 412, v, 13.8, 16.6, "gunblue", [d.box(396, 412, v + 6, 8, 4, 16)])
    d.split_ring(434, 450, v, 13.8, 16.6, "gunblue", [d.box(434, 450, v + 6, 8, 4, 16)])
    mount = d.plate([(392, 4, 3), (454, 4, 3), (462, 40, 5), (384, 40, 5)], 6, 16.4)
    g.cut(mount, d.cross(423, 15, 8, 26, 8, 28))
    g.add(mount, "gunblue", bevel=.1, segments=3)
    for u in (397, 449):
        g.add(d.cross(u, 33, 19, 23, 4.4, 24), "worn", bevel=.06)
    # Loose canvas over the fore-end and the rear sight, with long folds and a slanted edge.
    rows = ((497, 15, 91, 25.5), (500, 12, 95, 28.5), (540, 10, 93, 28.5), (578, 5, 91, 27.5), (604, 6, 89, 26.5), (640, 13, 85, 25.5),
            (700, 17, 75, 24), (780, 18, 71, 23), (860, 19, 69.5, 22.5), (903, 20, 68, 19.5), (907, 23, 65, 17))
    sections, u, k = [], rows[0][0], 0
    while u <= rows[-1][0]:
        while k < len(rows) - 2 and u > rows[k + 1][0]:
            k += 1
        p, q = rows[k], rows[k + 1]
        top, low, half = (p[i] + (q[i] - p[i]) * (u - p[0]) / (q[0] - p[0]) for i in (1, 2, 3))
        x, points = g.pill(d.X(u), 0, d.Z((top + low) / 2), half / 10, (low - top) / 20, 2.3, 56)
        middle, folded = d.Z((top + low) / 2), []
        for i, (y, z) in enumerate(points):
            a = tau * i / len(points)
            fold = .028 * sin(5 * a + u * .011) + .022 * sin(9 * a - u * .017 + 1) + .016 * sin(3 * a + u * .045) + .010 * sin(a * 2 + u * .13)
            folded.append((y * (1 + fold), middle + (z - middle) * (1 + fold)))
        sections.append((x, folded))
        u += 3 if u < 500 or u > 896 else 9
    cloth = g.loft(sections)
    for vertex in cloth.data.vertices:
        x, y, z = vertex.co
        back, front = max(0, 1 - (x - d.X(497)) / 8), max(0, 1 - (d.X(907) - x) / 6)
        vertex.co.x += back * (.14 * (z - 4) + .10 * sin(y * 5 + z * 3)) + front * .12 * sin(y * 4 - z * 5)
    g.add(cloth, "canvas", bevel=0)

"""Shared helpers for the second set of modern service weapons.

The modelling tools and finishes come from tools/art/service. Drawings use picture units with v pointing down.
"""

from pathlib import Path
import sys

SERVICE = Path(__file__).resolve().parent.parent / "service"
sys.path[:0] = [str(SERVICE), str(SERVICE.parent)]
import surface

surface.FINISH.update({
    "cherry": dict(base=(.20, .040, .011), rough=.36, metal=0, edge=(.34, .12, .045), wear=.6, bump="wood", depth=.07),
    "gunmetal": dict(base=(.085, .092, .100), rough=.40, metal=1, edge=(.40, .41, .42), wear=1, bump="fine", depth=.08),
    "phosphate": dict(base=(.034, .036, .038), rough=.52, metal=.85, edge=(.27, .27, .28), wear=.9, bump="fine", depth=.14),
    "slate": dict(base=(.034, .041, .043), rough=.42, metal=.95, edge=(.30, .31, .31), wear=.8, bump="fine", depth=.06),
    "tape": dict(base=(.24, .185, .105), rough=.82, metal=0, edge=(.33, .27, .17), wear=.4, bump="mould", depth=.4),
    "tritium": dict(base=(.16, .55, .20), rough=.3, metal=0, edge=(.16, .55, .20), wear=0, bump=None, depth=0),
    "signal": dict(base=(.50, .018, .012), rough=.45, metal=0, edge=(.5, .018, .012), wear=0, bump=None, depth=0),
})


class Plan:
    """Maps a side drawing to gun space: u0, v0 lie at X 0 and bore height."""

    def __init__(self, u0, v0, scale, bore=7, muzzle=1):
        self.u0, self.v0, self.scale, self.bore, self.muzzle = u0, v0, scale, bore, muzzle

    def x(self, u):
        return self.muzzle * (u - self.u0) / self.scale

    def z(self, v):
        return self.bore + (self.v0 - v) / self.scale

    def p(self, u, v, r=0):
        point = self.x(u), self.z(v)
        return (*point, r) if r else point

    def path(self, *points):
        return [self.p(*q) for q in points]

    def skin(self, g, rows, power=2.8, n=32):
        """Loft from (u, top v, bottom v, half width) rows."""
        return g.loft([g.pill(self.x(u), 0, (self.z(a) + self.z(b)) / 2, w, (self.z(a) - self.z(b)) / 2, power, n)
                       for u, a, b, w in rows])


def smooth(points, steps=5):
    """Curve through the points (Catmull-Rom)."""
    out = []
    n = len(points)
    for i in range(n - 1):
        a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(n - 1, i + 2)]
        for k in range(steps):
            t = k / steps
            out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t
                                   + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return out + [tuple(points[-1])]


def between(rear, front, a, b):
    """Closed strip between two edge curves, at fractions a and b of the way across."""
    mix = lambda t: [tuple(p + (q - p) * t for p, q in zip(r, f)) for r, f in zip(rear, front)]
    return mix(a) + mix(b)[::-1]


def across(points):
    """Symmetric cross-section from (half width, z) pairs, top to bottom."""
    return list(points) + [(-w, z) for w, z in reversed(points)]


def port(g, x, y, z, r, length=2):
    """A dark plug for a hole through the side."""
    return g.add(g.rod((x, y - length / 2, z), (x, y + length / 2, z), r, 16), "void", bevel=0)


def rivet(g, x, z, side, y, r=.2, finish="gunmetal", bone="root"):
    """Small domed rivet head on one side."""
    obj = g.lathe([(-.1, r), (.03, r), (.08, r * .6)], n=10)
    g.move(obj, (x, side * y, z), (0, 0, 90 * side))
    return g.add(obj, finish, bone, bevel=0)


def comb(x0, x1, base, low, high, pitch=1.0, gap=.45):
    """Side contour of a toothed accessory rail along X."""
    points = [(x1, base), (x0, base)]
    count = max(1, round((x1 - x0) / pitch))
    step = (x1 - x0) / count
    for i in range(count):
        a = x0 + i * step
        points += [(a, high), (a + step * (1 - gap), high), (a + step * (1 - gap), low), (a + step, low)]
    return points

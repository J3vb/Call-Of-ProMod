"""Helpers for the older service weapons: drawing coordinates, lofted stocks and extra finishes.

Contours are measured in millimetres on a public side view of the real gun: u along the gun, v down.
"""

from math import radians, sin, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "service"), str(HERE.parent)]
import surface

# Phosphate steel, oiled dark walnut and red-brown birch next to the shared finishes.
surface.FINISH.update({
    "phosphate": dict(base=(.062, .066, .063), rough=.54, metal=.9, edge=(.30, .30, .30), wear=.75, bump="fine", depth=.12),
    "gunblue": dict(base=(.058, .064, .073), rough=.40, metal=1, edge=(.36, .37, .38), wear=.9, bump="brush", depth=.03),
    "straw": dict(base=(.30, .17, .06), rough=.30, metal=1, edge=(.5, .4, .25), wear=.3, bump="brush", depth=.02),
    "oiled": dict(base=(.105, .040, .016), rough=.48, metal=0, edge=(.23, .12, .06), wear=.6, bump="grain", depth=.2),
    "redwood": dict(base=(.215, .070, .020), rough=.42, metal=0, edge=(.36, .18, .08), wear=.6, bump="grain", depth=.2),
    "checkered": dict(base=(.100, .038, .015), rough=.50, metal=0, edge=(.28, .15, .08), wear=.6, bump="checker", depth=.9),
    "knurled": dict(base=(.030, .032, .037), rough=.38, metal=1, edge=(.34, .34, .35), wear=.9, bump="checker", depth=.8),
})
_wear = surface.wear_graph


def wear_graph(material, finish, edge_radius=.07):
    f = surface.FINISH[finish]
    g, colour, orm, normal, rough, metal = _wear(material, finish, edge_radius)
    if f["bump"] == "grain":
        # Long irregular figure along the gun, fine pores and a few darker oil patches.
        place = g.node("TexCoord").outputs["Object"]
        bend = g.node("TexNoise", inputs={"Vector": g.node("Mapping", inputs={"Vector": place, "Scale": (.05, .25, .25)}).outputs[0],
                                         "Scale": 1.0, "Detail": 2.0}).outputs["Color"]
        path = g.node("VectorMath", operation='MULTIPLY_ADD', inputs={0: bend, 1: (0, 3.2, 3.2), 2: place}).outputs[0]
        fibre = lambda x, y, scale, detail: g.noise(g.node("Mapping", inputs={"Vector": path, "Scale": (x, y, y)}).outputs[0], scale, detail, .6)
        broad, thin = g.ramp(fibre(.045, 1, .85, 4.0), .40, .62), g.ramp(fibre(.07, 5, 1.4, 4.0), .42, .66)
        pore = g.ramp(fibre(.25, 13, 2.4, 2.0), .56, .72)
        oil = g.ramp(g.noise(place, .16, 3.0), .48, .70)
        shade = g.math("SUBTRACT", 1.12, g.math("MULTIPLY", broad, .42))
        for mask, amount in ((thin, .26), (pore, .30), (oil, .28)):
            shade = g.math("MULTIPLY", shade, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", mask, amount)))
        tone = g.node("CombineColor", inputs={0: shade, 1: g.math("POWER", shade, 1.25), 2: g.math("POWER", shade, 1.4)}).outputs[0]
        mix = g.node("Mix", data_type='RGBA', blend_type='MULTIPLY')
        mix.inputs[0].default_value = 1
        g.tree.links.new(colour, mix.inputs[6])
        g.tree.links.new(tone, mix.inputs[7])
        colour = mix.outputs[2]
        normal = g.node("Bump", inputs={"Strength": f["depth"], "Distance": .04, "Height": g.math("SUBTRACT", 1.0, pore),
                                        "Normal": normal}).outputs[0]
    if f["bump"] == "checker":
        # Crossed grooves on the side faces, 1.3 mm apart.
        axes = g.node("SeparateXYZ", inputs={0: g.node("TexCoord").outputs["Object"]})
        x, z = axes.outputs[0], axes.outputs[2]
        waves = []
        for a, b in ((.62, 1), (.62, -1)):
            along = g.math("ADD", g.math("MULTIPLY", x, a * tau / .15), g.math("MULTIPLY", z, b * tau / .15))
            waves.append(g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", along, .5))))
        height = g.ramp(g.math("MINIMUM", *waves), .0, .6)
        normal = g.node("Bump", inputs={"Strength": f["depth"], "Distance": .05,
                                        "Height": height, "Normal": normal}).outputs[0]
        colour = g.blend(g.math("MULTIPLY", g.math("SUBTRACT", 1.0, height), .6), colour, (.012, .008, .005, 1))
    return g, colour, orm, normal, rough, metal


surface.wear_graph = wear_graph


class Draft:
    """Maps drawing millimetres to gun space. u0 lands on X 0 and bore on Z 7."""

    def __init__(self, gun, u0, bore):
        self.g, self.u0, self.bore = gun, u0, bore

    def X(self, u):
        return (u - self.u0) / 10

    def Z(self, v):
        return 7 - (v - self.bore) / 10

    def L(self, *points):
        return [(self.X(p[0]), self.Z(p[1]), *[r / 10 for r in p[2:]]) for p in points]

    def plate(self, points, width, y=0):
        """Side contour. Width, y and corner radii are millimetres too."""
        return self.g.plate(self.L(*points), width / 10, y / 10)

    @staticmethod
    def curve(*points, count=4):
        """Extra points on a smooth line through the given ones (Catmull-Rom). For organic outlines."""
        out = []
        for i in range(len(points) - 1):
            a, b, c, e = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
            for j in range(count):
                t = j / count
                out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - w) * t * t + (3 * q - p - 3 * r + w) * t ** 3)
                                 for p, q, r, w in zip(a, b, c, e)))
        return out + [points[-1]]

    def turn(self, profile, v=None, n=32, y=0):
        """Lathe around the length of the gun: (u, radius)."""
        return self.g.lathe([(self.X(u), r / 10) for u, r in profile], (0, y / 10, self.Z(self.bore if v is None else v)), n)

    def drill(self, obj, u, r, v=None, depth=18):
        """Drill the muzzle that ends at u."""
        self.g.add(self.turn([(u - depth, r), (u - depth + 1, r)], v, 20), "void", bevel=0)
        return self.g.cut(obj, self.turn([(u - depth + .5, r), (u - 1.2, r), (u + .1, r + 1.2), (u + 2, r + 1.2)], v, 20))

    def cross(self, u, v, y0, y1, r, n=24):
        """Cylinder across the gun."""
        return self.g.rod((self.X(u), y0 / 10, self.Z(v)), (self.X(u), y1 / 10, self.Z(v)), r / 10, n)

    def box(self, u0, u1, v0, v1, y0, y1):
        return self.g.box((self.X((u0 + u1) / 2), (y0 + y1) / 20, self.Z((v0 + v1) / 2)),
                          (abs(u1 - u0) / 10, abs(y1 - y0) / 10, abs(v1 - v0) / 10))

    def slot(self, u0, u1, v0, v1, y0, y1):
        """Box with round ends along the gun."""
        r = abs(v1 - v0) / 2 * .98
        return self.plate([(u0, v0, r), (u1, v0, r), (u1, v1, r), (u0, v1, r)], abs(y1 - y0), (y0 + y1) / 2)

    def body(self, stations, step=12, n=28, soften=0):
        """Loft from (u, top, bottom, half width, squareness). Smooth between stations."""
        rows = []
        for a, b in zip(range(len(stations) - 1), range(1, len(stations))):
            p, q = stations[a], stations[b]
            before, after = stations[max(a - 1, 0)], stations[min(b + 1, len(stations) - 1)]
            count = max(1, round((q[0] - p[0]) / step))
            for i in range(count):
                t = i / count
                rows.append([_ease(before, p, q, after, k, t) for k in range(5)])
        rows.append(list(stations[-1]))
        for _ in range(soften):
            rows = [rows[0]] + [[b[0]] + [(a[k] + 2 * b[k] + c[k]) / 4 for k in range(1, 5)]
                                for a, b, c in zip(rows, rows[1:], rows[2:])] + [rows[-1]]
        return self.g.loft([self.g.pill(self.X(u), 0, self.Z((top + low) / 2), half / 10, (low - top) / 20, power, n)
                            for u, top, low, half, power in rows])


def _ease(p0, p1, p2, p3, k, t):
    """Monotone cubic, so a stock line never overshoots a measured point."""
    if k == 0:
        return p1[0] + (p2[0] - p1[0]) * t
    h = p2[0] - p1[0]
    d = (p2[k] - p1[k]) / h

    def slope(a, b, c):
        left, right = (b[k] - a[k]) / max(b[0] - a[0], 1e-6), (c[k] - b[k]) / max(c[0] - b[0], 1e-6)
        return 0 if left * right <= 0 else 2 * left * right / (left + right)
    m1 = slope(p0, p1, p2) if p0 is not p1 else d
    m2 = slope(p1, p2, p3) if p3 is not p2 else d
    s, c = t * t, t * t * t
    return ((2 * c - 3 * s + 1) * p1[k] + (c - 2 * s + t) * h * m1 + (3 * s - 2 * c) * p2[k] + (c - s) * h * m2)

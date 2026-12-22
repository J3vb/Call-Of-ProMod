"""Shared helpers for the second set of modern service weapons.

The modelling tools and finishes come from tools/art/service. Drawings use picture units with v pointing down.
"""

from math import cos, sin, tau
from pathlib import Path
import sys

SERVICE = Path(__file__).resolve().parent.parent / "service"
sys.path[:0] = [str(SERVICE), str(SERVICE.parent)]
import surface

surface.FINISH.update({
    "scale": dict(base=(.020, .030, .032), rough=.50, metal=0, edge=(.085, .10, .10), wear=1.2, bump="pebble", depth=.3),
    "moss": dict(base=(.038, .042, .036), rough=.47, metal=.7, edge=(.38, .39, .35), wear=1.6, bump="fine", depth=.12),
    "steel": dict(base=(.17, .185, .195), rough=.36, metal=1, edge=(.52, .53, .54), wear=1.2, bump="brush", depth=.05),
    "cherry": dict(base=(.125, .046, .020), rough=.50, metal=0, edge=(.32, .17, .085), wear=.7, bump="wood", depth=.2),
    "teak": dict(base=(.135, .050, .021), rough=.46, metal=0, edge=(.26, .13, .065), wear=.5, bump="wood", depth=.13),
    "gunmetal": dict(base=(.082, .098, .110), rough=.40, metal=1, edge=(.46, .48, .49), wear=1.4, bump="fine", depth=.08),
    "phosphate": dict(base=(.058, .060, .062), rough=.46, metal=.9, edge=(.42, .42, .42), wear=1.6, bump="fine", depth=.12),
    "slate": dict(base=(.050, .066, .068), rough=.42, metal=.95, edge=(.36, .38, .38), wear=1.3, bump="fine", depth=.08),
    "spruce": dict(base=(.060, .064, .055), rough=.60, metal=0, edge=(.21, .22, .19), wear=1.3, bump="mould", depth=.2),
    "nickel": dict(base=(.30, .29, .27), rough=.38, metal=1, edge=(.58, .57, .55), wear=.8, bump="brush", depth=.06),
    "bare": dict(base=(.165, .150, .122), rough=.45, metal=.9, edge=(.48, .45, .39), wear=1.5, bump="fine", depth=.1),
    "pewter": dict(base=(.155, .152, .142), rough=.44, metal=.95, edge=(.50, .49, .45), wear=1.4, bump="fine", depth=.1),
    "padauk": dict(base=(.165, .040, .018), rough=.42, metal=0, edge=(.34, .13, .06), wear=.4, bump="wood", depth=.12),
    "hull": dict(base=(.19, .050, .040), rough=.45, metal=0, edge=(.30, .12, .10), wear=.5, bump="mould", depth=.1),
    "graphite": dict(base=(.082, .086, .088), rough=.43, metal=.95, edge=(.44, .45, .45), wear=1.5, bump="fine", depth=.1),
    "soot": dict(base=(.074, .078, .080), rough=.45, metal=.95, edge=(.30, .31, .31), wear=.8, bump="fine", depth=.08),
    "char": dict(base=(.044, .042, .038), rough=.64, metal=0, edge=(.13, .125, .115), wear=1.0, bump="pebble", depth=.22),
    "amber": dict(base=(.060, .029, .014), rough=.24, metal=0, edge=(.16, .09, .045), wear=.4, bump="swirl", depth=.03),
    "ash": dict(base=(.040, .044, .041), rough=.60, metal=0, edge=(.12, .125, .115), wear=.9, bump="mould", depth=.35),
    "tan": dict(base=(.36, .215, .105), rough=.62, metal=0, edge=(.56, .40, .23), wear=1.1, bump="mould", depth=.12),
    "tape": dict(base=(.105, .092, .058), rough=.78, metal=0, edge=(.20, .18, .12), wear=.6, bump="mould", depth=.4),
    "tritium": dict(base=(.16, .55, .20), rough=.3, metal=0, edge=(.16, .55, .20), wear=0, bump=None, depth=0),
    "fern": dict(base=(.030, .085, .052), rough=.62, metal=0, edge=(.12, .19, .14), wear=.9, bump="mould", depth=.2),
    "canvas": dict(base=(.050, .056, .036), rough=.85, metal=0, edge=(.13, .14, .10), wear=.8, bump="mould", depth=.2),
    "earth": dict(base=(.120, .104, .088), rough=.50, metal=.75, edge=(.40, .36, .31), wear=1.5, bump="fine", depth=.14),
    "copper": dict(base=(.42, .19, .085), rough=.34, metal=1, edge=(.6, .34, .18), wear=.3, bump="brush", depth=.02),
    "khaki": dict(base=(.150, .118, .058), rough=.60, metal=0, edge=(.30, .25, .15), wear=1.3, bump="paint", depth=.25),
    "putty": dict(base=(.185, .172, .110), rough=.62, metal=0, edge=(.32, .30, .22), wear=.9, bump="mould", depth=.12),
    "cloth": dict(base=(.022, .023, .025), rough=.88, metal=0, edge=(.075, .078, .08), wear=.9, bump="mould", depth=.2),
    "cord": dict(base=(.42, .20, .060), rough=.5, metal=0, edge=(.5, .3, .12), wear=.3, bump=None, depth=0),
    "signal": dict(base=(.50, .018, .012), rough=.45, metal=0, edge=(.5, .018, .012), wear=0, bump=None, depth=0),
})


def bake_apart(obj, *args, _bake=surface.bake, **options):
    """Bake loose parts away from the gun. Inside it they, and what they hide, would come out black."""
    names = {group.index: group.name for group in obj.vertex_groups}
    loose = {"cover": 60, "round": 120}
    if "round" in names.values():
        loose["bolt"] = 180
    lift = [(v, loose.get(names[v.groups[0].group], 0)) for v in obj.data.vertices]
    for v, up in lift:
        v.co.z += up
    try:
        return _bake(obj, *args, **options)
    finally:
        for v, up in lift:
            v.co.z -= up


if not getattr(surface.bake, "apart", False):
    bake_apart.apart = True
    surface.bake = bake_apart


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


def limb(g, plan, rows, step=.45, n=36):
    """Rounded stock through measured stations (u, top v, bottom v, half width, power). Slopes never overshoot."""
    def at(u):
        i = max(0, min(len(rows) - 2, sum(row[0] <= u for row in rows) - 1))
        a, b = rows[i], rows[i + 1]
        before, after = rows[max(0, i - 1)], rows[min(len(rows) - 1, i + 2)]
        span = b[0] - a[0]
        t = (u - a[0]) / span
        out = []
        for k in range(1, 5):
            mid = (b[k] - a[k]) / span
            left = (a[k] - before[k]) / (a[0] - before[0]) if i else mid
            right = (after[k] - b[k]) / (after[0] - b[0]) if i < len(rows) - 2 else mid
            near = 2 * left * mid / (left + mid) if left * mid > 0 else 0
            far = 2 * right * mid / (right + mid) if right * mid > 0 else 0
            out.append(a[k] * (1 + 2 * t) * (1 - t) ** 2 + near * span * t * (1 - t) ** 2
                       + b[k] * t * t * (3 - 2 * t) + far * span * t * t * (t - 1))
        return out
    stations = []
    for a, b in zip(rows, rows[1:]):
        count = max(1, round(abs(b[0] - a[0]) / plan.scale / (step * 6)))
        busy = max(abs(b[1] - a[1]), abs(b[2] - a[2])) / plan.scale
        count = max(count, min(5, round(busy / step)))
        stations += [a[0] + (b[0] - a[0]) * i / count for i in range(count)]
    stations.append(rows[-1][0])
    return g.loft([g.pill(plan.x(u), 0, (plan.z(a) + plan.z(b)) / 2, w, (plan.z(a) - plan.z(b)) / 2, k, n)
                   for u in stations for a, b, w, k in (at(u),)])


def knob(g, centre, r, h, rot=(0, 0, 0), teeth=20, depth=.07):
    """Knurled drum standing on centre along local Z."""
    points = []
    for i in range(teeth):
        for d, rr in ((0, r), (.5, r), (.55, r - depth), (.95, r - depth)):
            a = tau * (i + d) / teeth
            points.append((rr * cos(a), rr * sin(a)))
    return g.move(g.extrude(points, 0, h, "z", step=9), centre, rot)


def scope(g, z, body, turret, rings, base, finish="phosphate", ring=1.55, drum=1.15):
    """Rifle scope: body is (x, radius) from eyepiece to front lens. rings are X places, base the Z they stand on."""
    shell = g.lathe(body, (0, 0, z), 32)
    (x0, r0), (x1, r1) = body[0], body[-1]
    g.cut(shell, g.lathe([(x0 - 1, r0 - .22), (x0 + .9, r0 - .32)], (0, 0, z), 28), g.lathe([(x1 - 1.3, r1 - .34), (x1 + 1, r1 - .22)], (0, 0, z), 28))
    g.add(shell, finish, bevel=.03, segments=1)
    g.add(g.lathe([(x0 + .6, r0 - .3), (x0 + .75, .1)], (0, 0, z), 24), "glass", bevel=0)
    g.add(g.lathe([(x1 - 1.0, .1), (x1 - .85, r1 - .32)], (0, 0, z), 24), "glass", bevel=0)
    g.add(g.lathe([(turret - 1.7, ring), (turret - 1.3, ring + .32), (turret + 1.3, ring + .32), (turret + 1.7, ring)], (0, 0, z), 24), finish, bevel=.03, segments=1)
    for rot, out in (((0, 0, 0), (0, 0, 1)), ((-90, 0, 0), (0, 1, 0))):
        at = lambda d: (turret, out[1] * d, z + out[2] * d)
        g.add(g.move(g.extrude([(drum * .78 * cos(tau * i / 20), drum * .78 * sin(tau * i / 20)) for i in range(20)], 0, 1.4, "z", step=9), at(ring - .4), rot), finish, bevel=0)
        g.add(knob(g, at(ring + .75), drum, 1.05, rot), finish, bevel=0)
        g.add(g.move(g.extrude([(drum * .86 * cos(tau * i / 20), drum * .86 * sin(tau * i / 20)) for i in range(20)], 0, .16, "z", step=9), at(ring + 1.8), rot), finish, bevel=.05, segments=1)
    for x in rings:
        clamp = g.lathe([(x - .75, ring + .3), (x + .75, ring + .3)], (0, 0, z), 24)
        g.join(clamp, g.box((x, 0, (z + base) / 2 - .4), (1.5, 1.5, z - base - .8)), g.box((x, 0, base + .3), (1.7, 2.7, .8)),
               g.box((x, 0, z), (1.3, 2 * ring + 1.5, .55)))
        g.add(clamp, finish, bevel=.06, segments=1)
        for s in (-1, 1):
            g.pin(x, base + .3, s, 1.35, .32, "worn", slot=True)


def cartridge(g, tip, length, r, bone="root", link=True):
    """Belted round lying along X, bullet forward. The link is a dark band around the case."""
    x, y, z = tip
    turn = lambda points: g.lathe([(x - length + a * length, k * r) for a, k in points], (0, y, z), 12)
    g.add(turn([(0, .9), (.02, 1), (.05, 1), (.07, .84), (.09, 1), (.58, .94), (.66, .62), (.72, .6)]), "brass", bone, bevel=0)
    g.add(turn([(.71, .56), (.85, .46), (.95, .24), (1, .06)]), "copper", bone, bevel=0)
    if link:
        g.add(turn([(.24, 1.16), (.5, 1.14)]), "phosphate", bone, bevel=0)


def lever(g, rear, front, z):
    """Feed arm and claw on the underside of a top cover, seen when it swings open."""
    g.add(g.extrude([(rear, -.45, .3), (front - 1.6, .1), (front - .6, 1.1, .3), (front, .7, .3), (front - .8, -.6, .5), (rear, -1.0, .3)], z - .22, z + .1, "z"), "steel", "cover", bevel=.05)
    g.add(g.box((front - 1.6, 0, z - .1), (1.5, 2.7, .55)), "worn", "cover", bevel=.08)
    for y in (-.75, .75):
        g.add(g.box((front - 1.6, y, z - .42), (.9, .5, .5), (0, 18, 0)), "steel", "cover", bevel=.06)


def wire(g, path, r, n=12):
    """Round rod bent along a 3D path."""
    from mathutils import Vector
    pts = [Vector(p) for p in path]
    verts, up = [], None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if up is None:
            up = d.orthogonal().normalized()
        up = (up - d * up.dot(d)).normalized()
        side = d.cross(up)
        verts += [tuple(p + up * r * cos(tau * k / n) + side * r * sin(tau * k / n)) for k in range(n)]
    faces = [tuple(range(n)), tuple(range(len(verts) - n, len(verts)))]
    for i in range(len(pts) - 1):
        faces += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    return g._solid(verts, faces)

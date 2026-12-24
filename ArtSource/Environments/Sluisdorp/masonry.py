"""Walls, openings, roofs and small shapes for the village. Metres, front is -Y, ground is zero.

A wall or roof slope is one closed plate cut from a flat outline with holes, so doors,
windows and shell damage are real openings that can be seen and shot through."""
from math import atan2, ceil, cos, degrees, pi, radians, sin, sqrt, tau
from random import Random

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

BRICK, COURSE = .24, .16


class Frame:
    """Local axes u (across), v (up) and n (outward), with u x v = n."""

    def __init__(self, origin, u, v=(0, 0, 1)):
        self.o, self.u, self.v = Vector(origin), Vector(u).normalized(), Vector(v).normalized()
        self.n = self.u.cross(self.v)
        self.yaw = degrees(atan2(self.u.y, self.u.x))

    def at(self, u, v, n=0.):
        return tuple(self.o+self.u*u+self.v*v+self.n*n)


def area(points):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, [*points[1:], points[0]]))/2


def inside(points, x, y):
    hit = False
    for (a, b), (c, d) in zip(points, [*points[1:], points[0]]):
        if (b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a:
            hit = not hit
    return hit


def plate(g, frame, outline, holes=(), depth=.3, front="redbrick", back=None, edge=None, n=0., shift=(0, 0)):
    """Closed slab between n and n-depth."""
    back, edge = back or front, edge or front
    loops = [outline if area(outline) > 0 else outline[::-1]]
    loops += [h[::-1] if area(h) > 0 else h for h in holes]
    flat = [p for loop in loops for p in loop]
    old, g.solid = g.solid, True

    def add(mat, points):
        s = g.materials[mat][2]
        g.face(mat, [frame.at(*p[:3]) for p in points], [(p[3]/s+shift[0], p[4]/s+shift[1]) for p in points])

    for tri in tessellate_polygon([[Vector((u, v, 0)) for u, v in loop] for loop in loops]):
        pts = [flat[i] for i in tri]
        a = area(pts)
        if abs(a) < 1e-7:
            continue
        pts = pts if a > 0 else pts[::-1]
        add(front, [(u, v, n, u, v) for u, v in pts])
        add(back, [(u, v, n-depth, u, v) for u, v in pts[::-1]])
    west, east = min(p[0] for p in loops[0]), max(p[0] for p in loops[0])
    for loop in loops:
        for (a, b), (c, d) in zip(loop, [*loop[1:], loop[0]]):
            # The upright ends show at the house corners and keep the facing material.
            rim = front if a == c and a in (west, east) else edge
            flip = abs(c-a) > abs(d-b)
            uv = [(a, 0), (a, depth), (c, depth), (c, 0)] if flip else [(0, b), (depth, b), (depth, d), (0, d)]
            pts = [(a, b, n), (a, b, n-depth), (c, d, n-depth), (c, d, n)]
            add(rim, [(*p, *q) for p, q in zip(pts, uv)])
    g.solid = old


def hulls(g, frame, outline, holes=(), depth=.3, step=.6):
    """Cover an upright plate with few boxes. Openings keep their exact width."""
    xs, zs, sloped = set(), set(), False
    for a, b in zip(outline, [*outline[1:], outline[0]]):
        long = abs(a[0]-b[0])+abs(a[1]-b[1]) > .5
        if abs(a[0]-b[0]) < 1e-6 and long:
            xs.add(a[0])
        elif abs(a[1]-b[1]) < 1e-6 and long:
            zs.add(a[1])
        else:
            sloped = True
    for values, k in ((xs, 0), (zs, 1)):
        values.update((min(p[k] for p in outline), max(p[k] for p in outline)))
        for h in holes:
            values.update((min(p[k] for p in h), max(p[k] for p in h)))

    def cuts(values):
        out = []
        for v in sorted(values):
            if out and v-out[-1] < .04:
                continue
            if out and sloped and v-out[-1] > step:
                a, m = out[-1], ceil((v-out[-1])/step)
                out += [a+(v-a)*i/m for i in range(1, m)]
            out.append(v)
        return out
    xs, zs = cuts(xs), cuts(zs)
    rows = []
    for lo, hi in zip(zs, zs[1:]):
        runs, z = [], (lo+hi)/2
        for a, b in zip(xs, xs[1:]):
            x = (a+b)/2
            if inside(outline, x, z) and not any(inside(h, x, z) for h in holes):
                if runs and runs[-1][1] == a:
                    runs[-1][1] = b
                else:
                    runs.append([a, b])
        rows.append((lo, hi, runs))
    done = []
    for lo, hi, runs in rows:
        for a, b in runs:
            for box in done:
                if box[0] == a and box[1] == b and box[3] == lo:
                    box[3] = hi
                    break
            else:
                done.append([a, b, lo, hi])
    for a, b, lo, hi in done:
        g.collider(frame.at((a+b)/2, (lo+hi)/2, -depth/2), (b-a, depth, hi-lo), frame.yaw)


def rect(x, z, w, h):
    """Opening with sill height z, centred on x."""
    return [(x-w/2, z), (x+w/2, z), (x+w/2, z+h), (x-w/2, z+h)]


def arched(x, z, w, h, rise=None, n=10):
    """Rectangle with a round or flatter segmental head. Total height is h."""
    rise = w/2 if rise is None else rise
    top = z+h-rise
    return [(x-w/2, z), (x+w/2, z)]+[(x+w/2*cos(pi*i/n), top+rise*sin(pi*i/n)) for i in range(n+1)]


def shellhole(x, z, w, h, seed, course=COURSE):
    """Broken along the courses, wider in the middle."""
    r = Random(seed)
    rows = max(3, round(h/course))
    left, right = [], []
    for i in range(rows):
        q = sqrt(max(.05, 1-((i+.5)/rows*2-1)**2))*w/2
        a, b = -q*r.uniform(.72, 1.1), q*r.uniform(.72, 1.1)
        lo, hi = z-h/2+i*course, z-h/2+(i+1)*course
        right += [(x+b, lo), (x+b, hi)]
        left += [(x+a, lo), (x+a, hi)]
    return right+left[::-1]


def broken_top(w, heights, seed, openings=(), base=0., rough=.22):
    """Outline of a wall whose top follows (x, height) points in brick steps.
    An opening that loses its lintel is left open at the top."""
    r = Random(seed)
    count = max(2, round(w/BRICK))
    edges = [-w/2+w*i/count for i in range(count+1)]
    for x, z, ow, oh in openings:
        for side in (x-ow/2, x+ow/2):
            i = min(range(1, count), key=lambda k: abs(edges[k]-side))
            edges[i] = side
    top, kept = [], [True]*len(openings)
    for a, b in zip(edges, edges[1:]):
        x = (a+b)/2
        h = heights[-1][1]
        for (p, q), (s, t) in zip(heights, heights[1:]):
            if p <= x <= s:
                h = q+(t-q)*(x-p)/(s-p)
                break
        full = h >= max(q for _, q in heights)-.01
        h = h if full else round((h+r.uniform(-rough, rough))/COURSE)*COURSE
        top.append(max(base+COURSE, h))
    for i, (x, z, ow, oh) in enumerate(openings):
        span = [k for k, (a, b) in enumerate(zip(edges, edges[1:])) if abs((a+b)/2-x) < ow/2]
        if min(top[k] for k in span) < z+oh+.24:
            kept[i] = False
            for k in span:
                top[k] = min(top[k], max(z, base+.02))
    out = [(-w/2, base), (w/2, base)]
    for a, b, h in reversed(list(zip(edges, edges[1:], top))):
        for p in ((b, h), (a, h)):
            if out[-1] != p:
                out.append(p)
    clean = []
    for i, p in enumerate(out):
        a, b = out[i-1], out[(i+1) % len(out)]
        if not (a[1] == p[1] == b[1] or a[0] == p[0] == b[0]):
            clean.append(p)
    return clean, [o for o, k in zip(openings, kept) if k]


class Side:
    """One wall face. Coordinates are (across, outward, height), as in Crash."""

    def __init__(self, g, origin, axis, width, depth=.3):
        self.g, self.width, self.depth = g, width, depth
        self.f = Frame((*origin, 0), (*axis, 0))

    def box(self, mat, x, d, z, w, t, h):
        self.g.box(mat, self.f.at(x, z, d), (w, t, h), self.f.yaw)

    def bar(self, mat, a, b, r, n=6):
        self.g.cyl(mat, self.f.at(a[0], a[2], a[1]), self.f.at(b[0], b[2], b[1]), r, n)

    def wall(self, outline, holes=(), front="redbrick", back="limeplaster", edge=None, solid=True):
        plate(self.g, self.f, outline, holes, self.depth, front, back, edge or ("redbrick" if back == "limeplaster" else front))
        if solid:
            hulls(self.g, self.f, outline, holes, self.depth)

    def lintel(self, x, z, w, mat="darkbrick"):
        n = max(5, round((w+.24)/.085))
        for i in range(n):
            t = (i+.5)/n-.5
            self.box(mat, x+t*(w+.24), .012, z+.115, (w+.24)/n-.012, .05, .23)

    def sill(self, x, z, w):
        self.box("bluestone", x, -.03, z-.035, w+.16, .22, .09)

    def glazing(self, x, z, w, h, state="glass", paint="cream_paint", seed=0, sealed=False):
        r = Random(seed*31+round(x*13+z*7))
        d = -.12
        for s in (-1, 1):
            self.box(paint, x+s*(w/2-.03), d, z+h/2, .06, .09, h)
            self.box(paint, x, d, z+h/2+s*(h/2-.03), w-.12, .09, .06)
        self.box(paint, x, d+.012, z+h/2, .07, .08, h-.12)
        self.box(paint, x, d+.008, z+h*.68, w-.12, .075, .06)
        if state == "boards":
            k = max(4, round(h/.2))
            for i in range(k):
                if r.random() < .12:
                    continue
                self.g.box("silt" if i % 3 else "wood", self.f.at(x+r.uniform(-.03, .03), z+(i+.5)*h/k, d+.09),
                           (w+r.uniform(-.04, .1), .03, h/k-.03), self.f.yaw)
        for s in (-1, 1):
            for i in range(3):
                lo, hi = (z+.06+i*(h*.68-.09)/2, z+.06+(i+1)*(h*.68-.09)/2) if i < 2 else (z+h*.68+.03, z+h-.06)
                if i == 1:
                    self.box(paint, x+s*w*.25, d, lo, w/2-.1, .045, .03)
                gone = {"glass": .04, "broken": .6, "boards": .5, "gone": 1}[state]
                if r.random() >= gone:
                    self.box("dustyglass", x+s*(w/4-.008), d-.01, (lo+hi)/2, w/2-.09, .012, hi-lo)
                elif state == "broken" or state == "glass":
                    cx, u = x+s*(w/4-.008), w/4-.045
                    for (a, b), (c, e) in (((-u, lo), (r.uniform(0, u), lo)), ((u, hi), (r.uniform(-u*.5, u*.3), hi))):
                        k = r.uniform(.25, .7)*(hi-lo)*(1 if b == lo else -1)
                        p = [self.f.at(cx+a, b, d), self.f.at(cx+c, e, d), self.f.at(cx+a, b+k, d)]
                        self.g.face("dustyglass", p)
                        self.g.face("dustyglass", p[::-1])
        if sealed:
            self.box("black", x, -self.depth+.02, z+h/2, w, .03, h)

    def shutters(self, x, z, w, h, paint, angle=0):
        for s in (-1, 1):
            c = x+s*(w*.75+.05)
            for i in range(4):
                self.box(paint, c+(i-1.5)*w/8.4, .04, z+h/2, w/8.4-.008, .035, h)
            for t in (.14, .86):
                self.box(paint, c, .068, z+h*t, w/2-.04, .025, .11)
            self.bar("cream_paint", (c-w*.19, .072, z+h*.24), (c+w*.19, .072, z+h*.76), .02, 4)
            for t in (.14, .86):
                self.box("metal", c-s*w*.15, .085, z+h*t, w*.2, .012, .035)

    def window(self, x, z, w=1.05, h=1.5, state="glass", shut=None, paint="cream_paint", sealed=False, head="darkbrick"):
        self.sill(x, z, w)
        if head:
            self.lintel(x, z+h, w, head)
        self.glazing(x, z, w, h, state, paint, sealed=sealed)
        if shut:
            self.shutters(x, z, w, h, shut)

    def door(self, x, w=1.1, h=2.25, paint="bottle", leaf="shut", sealed=False, head=True, base=0.):
        if head:
            self.box("bluestone", x, .012, base+h+.126, w+.36, .06, .24)
        for s in (-1, 1):
            self.box("cream_paint", x+s*(w/2-.035), -.14, base+h/2, .07, .1, h)
        self.box("cream_paint", x, -.14, base+h-.035, w, .1, .07)
        if leaf is None:
            return
        g, hinge = self.g, self.f.at(x-w/2+.08, base, -.16)
        a = {"shut": 0, "open": 97, "ajar": 38}[leaf]
        f = Frame(hinge, (cos(radians(self.f.yaw+a)), sin(radians(self.f.yaw+a)), 0))
        width, tall = w-.16, h-.1

        def part(mat, u, v, n, size):
            g.box(mat, f.at(u, v, n), size, f.yaw)
        part(paint, width/2, tall/2+.02, 0, (width, .045, tall))
        for i in range(2):
            for v, t in ((.5, .72), (1.45, .86)):
                for s in (-1, 1):
                    part(paint, width*(.27+.46*i), v, s*.028, (width*.36, .014, t))
        for s in (-1, 1):
            part("metal", width-.09, 1.05, s*.035, (.05, .02, .2))
            g.cyl("brass", f.at(width-.09, 1.1, s*.04), f.at(width-.09, 1.1, s*.085), .022, 8)
        if sealed:
            self.box("black", x, -self.depth+.02, base+h/2, w, .03, h)

    def step(self, x, w=1.3):
        self.box("bluestone", x, .14, .05, w, .36, .14)

    def scars(self, x, z, spread, seed, count=14):
        """Bullet strikes: a pale chipped rim around a dark core."""
        r = Random(seed)
        for i in range(count):
            u, v = x+r.gauss(0, spread), z+r.gauss(0, spread*.6)
            q = r.uniform(.02, .07)
            rim = [(cos(j*tau/7)*q*r.uniform(.7, 1.4), sin(j*tau/7)*q*r.uniform(.7, 1.3)) for j in range(7)]
            for k, (mat, s) in enumerate((("cement", 1.05), ("silt", .72), ("wood_dark", .42))):
                self.g.face(mat, [self.f.at(u+a*s, v+b*s, .004+.002*k+.0003*i) for a, b in rim])

    def patch(self, x, z, w, h, seed, mat="redbrick"):
        """Plaster fallen off, brick below."""
        r = Random(seed)
        ring = [(cos(i*tau/26)*w/2*r.uniform(.72, 1.05), sin(i*tau/26)*h/2*r.uniform(.72, 1.05)) for i in range(26)]
        for q, m, s in ((.006, "cement", 1.06), (.011, mat, .97)):
            for a, b in zip(ring, [*ring[1:], ring[0]]):
                self.g.face(m, [self.f.at(x, z, q), self.f.at(x+a[0]*s, z+a[1]*s, q), self.f.at(x+b[0]*s, z+b[1]*s, q)])

    def drain(self, x, top):
        self.g.tube("zinc", [self.f.at(x, z, d) for d, z in ((.28, .1), (.09, .3), (.09, top-.35), (.24, top-.12))], .045, 8)
        for i in range(max(2, round(top/1.5))):
            self.box("rust", x, .06, .7+i*1.5, .14, .12, .035)


def sides(g, w, d, depth=.3):
    """Front, back, left, right. Side walls stand between the front and back walls."""
    return (Side(g, (0, -d/2), (1, 0), w, depth), Side(g, (0, d/2), (-1, 0), w, depth),
            Side(g, (-w/2, 0), (0, -1), d-2*depth, depth), Side(g, (w/2, 0), (0, 1), d-2*depth, depth))


def beam(g, mat, a, b, w, h):
    """Squared timber between two points, height measured across the vertical."""
    a, b = Vector(a), Vector(b)
    u = (b-a).normalized()
    side = u.cross(Vector((0, 0, 1)) if abs(u.z) < .98 else Vector((0, 1, 0))).normalized()
    up = side.cross(u)
    ring = [side*(x*w/2)+up*(y*h/2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    lo, hi = [tuple(a+p) for p in ring], [tuple(b+p) for p in ring]
    faces = [(mat, lo[::-1]), (mat, hi)]
    faces += [(mat, (lo[i-1], lo[i], hi[i], hi[i-1])) for i in range(4)]
    s = (127.1*a.x+311.7*a.y+74.7*a.z) % 1
    g.shift = (s, s*1.618 % 1)
    g.closed(faces)
    g.shift = (0, 0)


def roof(g, length, span, eaves, pitch, along="x", tile="pantile", over=.3, verge=.12, holes=((), ()), rafters=True,
         centre=(0, 0), gutter=True, ridge=True, seed=1, solid=True):
    """Two slopes with rafters, ridge tiles and gutters. Holes are outlines in slope metres."""
    r = Random(seed)
    p = radians(pitch)
    base = (Vector((1, 0, 0)), Vector((0, 1, 0))) if along == "x" else (Vector((0, 1, 0)), Vector((-1, 0, 0)))
    c = Vector((*centre, 0))
    L = length+2*verge
    slope = span/2/cos(p)
    for side, cuts in zip((-1, 1), holes):
        u, across = base[0]*-side, base[1]*-side
        # The plate starts at the wall line. The overhang runs below zero.
        f = Frame(c+base[1]*(side*span/2)+Vector((0, 0, eaves)), u, across*cos(p)+Vector((0, 0, sin(p))))
        plate(g, f, [(-L/2, -over), (L/2, -over), (L/2, slope), (-L/2, slope)], cuts, .05, tile, "silt", tile, n=.13)
        if rafters:
            count = max(2, round(length/.85))
            for i in range(count+1):
                q = -length/2+.06+(length-.12)*i/count
                torn = [h for h in cuts if min(x for x, _ in h) < q < max(x for x, _ in h)]
                spans = [(-over+.04, slope-.02)]
                if torn and r.random() < .55:
                    lo, hi = min(y for _, y in torn[0]), max(y for _, y in torn[0])
                    spans = [(-over+.04, lo+r.uniform(.05, .5)), (hi-r.uniform(.05, .5), slope-.02)]
                for a, b in spans:
                    if b-a > .15:
                        beam(g, "wood_dark", f.at(q, a, .01), f.at(q, b, .01), .075, .13)
            for hole in cuts:
                a, b = min(y for _, y in hole), max(y for _, y in hole)
                x0, x1 = min(x for x, _ in hole), max(x for x, _ in hole)
                for k in range(int((b-a)/.34)):
                    y = a+.15+k*.34
                    q0, q1 = x0-.1, x1+.1
                    if r.random() < .5:
                        q1 = x0+(x1-x0)*r.uniform(.15, .8)
                    beam(g, "silt", f.at(q0, y, .085), f.at(q1, y, .085), .045, .03)
        # Lower tile ends make the eaves scalloped.
        for i in range(int(L/.228)):
            x = -L/2+.114+i*.228
            g.cyl(tile, f.at(x, -over-.02, .115), f.at(x, -over+.3, .125), .062, 8) if tile == "pantile" else None
        if gutter:
            for k in range(6):
                a, b = pi+pi*k/6, pi+pi*(k+1)/6
                ring = [f.o+f.v*(-over-.05)+Vector((0, 0, .06))+across*(cos(t)*.07)+Vector((0, 0, sin(t)*.07)) for t in (a, b)]
                q = [tuple(ring[0]+u*(L/2)), tuple(ring[1]+u*(L/2)), tuple(ring[1]-u*(L/2)), tuple(ring[0]-u*(L/2))]
                g.face("zinc", q)
                g.face("zinc", q[::-1])
        if solid:
            steps = max(2, ceil(span/2/.9))
            for k in range(steps):
                y = slope*(k+.5)/steps
                a, b = slope*k/steps, slope*(k+1)/steps
                z = eaves+y*sin(p)
                pos = c+base[1]*(side*(span/2-y*cos(p)))
                size = (L, (b-a)*cos(p)) if along == "x" else ((b-a)*cos(p), L)
                blocked = any(min(v for _, v in h) < y < max(v for _, v in h) for h in cuts)
                if not blocked:
                    g.collider((pos.x, pos.y, z+.08), (*size, .22))
    top = eaves+span/2*sin(p)/cos(p)+.15
    if ridge:
        n = round(L/.4)
        gap = [(min(x for x, _ in h), max(x for x, _ in h)) for h in holes[0] if max(y for _, y in h) > slope-.35]
        gap += [(-max(x for x, _ in h), -min(x for x, _ in h)) for h in holes[1] if max(y for _, y in h) > slope-.35]
        for i in range(n):
            x = -L/2+L*(i+.5)/n
            if any(a < x < b for a, b in gap):
                continue
            q = c+base[0]*x
            a, b = q-base[0]*(L/n/2+.02), q+base[0]*(L/n/2-.01)
            g.cyl(tile, (a.x, a.y, top-.035), (b.x, b.y, top-.05), .135, 10, .12)
    return top


def chimney(g, x, y, z, top, mat="redbrick", size=(.72, .56), pots=2):
    g.box(mat, (x, y, (z+top)/2), (*size, top-z))
    g.box("darkbrick", (x, y, top-.22), (size[0]+.12, size[1]+.12, .14))
    g.box("bluestone", (x, y, top+.04), (size[0]+.16, size[1]+.16, .08))
    for i in range(pots):
        u = x+(i-(pots-1)/2)*.32
        g.cyl("terracotta", (u, y, top+.08), (u, y, top+.44), .12, 10, .095)
    g.collider((x, y, (z+top)/2), (*size, top-z))


def joists(g, w, d, z, along="y", pitch=.8, mat="wood_dark"):
    n = max(2, round((w if along == "y" else d)/pitch))
    for i in range(1, n):
        q = -.5+i/n
        if along == "y":
            g.box(mat, (q*w, 0, z-.09), (.1, d, .18))
        else:
            g.box(mat, (0, q*d, z-.09), (w, .1, .18))


def boards(g, x0, x1, y0, y1, z, seed=3, mat=("wood", "silt", "wood"), thick=.05, solid=True, below=None):
    """Plank floor, boards along y."""
    r = Random(seed)
    n = max(1, round((x1-x0)/.22))
    for i in range(n):
        a, b = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n
        g.box(r.choice(mat), ((a+b)/2, (y0+y1)/2, z-thick/2-r.uniform(0, .006)), (b-a-.008, y1-y0, thick))
    if solid:
        g.collider(((x0+x1)/2, (y0+y1)/2, z-.1), (x1-x0, y1-y0, .2))
    if below:
        g.box(below, ((x0+x1)/2, (y0+y1)/2, z-.21), (x1-x0, y1-y0, .02))


def stairs(g, x, y0, y1, z0, z1, width=1.2, rail=1):
    """Closed wooden flight climbing from y0 to y1."""
    n = round((z1-z0)/.18)
    run, rise = (y1-y0)/n, (z1-z0)/n
    for i in range(n):
        y, z = y0+run*(i+.5), z0+rise*(i+1)
        g.box("wood", (x, y-run*.06, z-.02), (width, abs(run)+.03, .04))
        g.box("silt", (x, y-run*.46, z-rise/2-.02), (width-.06, .02, rise-.03))
        g.collider((x, y, (z0+z)/2), (width, abs(run), z-z0))
    for s in (-1, 1):
        beam(g, "wood_dark", (x+s*(width/2+.02), y0-run*.4, z0+rise*.3), (x+s*(width/2+.02), y1, z1-rise*.55), .05, .27)
    if rail:
        u = x+rail*(width/2+.02)
        beam(g, "wood_dark", (u, y0, z0+.98), (u, y1, z1+.95), .06, .07)
        for i in range(0, n+1, 3):
            g.box("wood_dark", (u, y0+run*i, z0+rise*i+.47), (.042, .05, .96))


def loose_bricks(g, r, x, y, spread, count, z=0., mats=("redbrick", "redbrick", "darkbrick", "chalk")):
    for _ in range(count):
        a, q = r.uniform(0, tau), spread*r.random()**.7
        k = r.uniform(.6, 1)
        g.box(r.choice(mats), (x+q*cos(a), y+q*sin(a), z+r.uniform(.022, .042)), (.21*k, .1, .07), r.uniform(0, 180))


def chunk(g, r, mat, x, y, z, size):
    """Irregular broken lump."""
    n = r.choice((5, 6, 7))
    lo, hi = [], []
    for i in range(n):
        a = tau*i/n
        q = size*r.uniform(.7, 1.2)
        lo.append((x+cos(a)*q, y+sin(a)*q*.8, z-size*.4))
        hi.append((x+cos(a)*q*r.uniform(.55, .85), y+sin(a)*q*r.uniform(.5, .75), z+size*r.uniform(.25, .75)))
    g.face(mat, hi)
    for i in range(n):
        g.face(mat, (lo[i-1], lo[i], hi[i], hi[i-1]))


def lettering(g, frame, text, x, z, size, mat, n=.01, bold=.012):
    """Painted letters from Blender's own font, as flat faces."""
    import bpy
    curve = bpy.data.curves.new("sign", "FONT")
    curve.body, curve.size, curve.align_x, curve.offset = text, size, "CENTER", bold
    curve.resolution_u = 3
    obj = bpy.data.objects.new("sign", curve)
    mesh = obj.to_mesh()
    for poly in mesh.polygons:
        pts = [mesh.vertices[i].co for i in poly.vertices]
        pts = [(p.x, p.y) for p in pts]
        if area(pts) < 0:
            pts = pts[::-1]
        g.face(mat, [frame.at(x+a, z+b, n) for a, b in pts])
    obj.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)


def pillow(g, mat, center, radii, yaw=0, n=10, rings=6, square=.55, tilt=0):
    """Rounded cushion for sacks and bales."""
    x, y, z = center
    a, b, c = radii
    s, t = sin(radians(yaw)), cos(radians(yaw))

    def power(v):
        return abs(v)**square*(1 if v >= 0 else -1)

    def at(i, j):
        h, w = -pi/2+pi*j/rings, tau*i/n
        u, v, k = a*power(cos(h))*power(cos(w)), b*power(cos(h))*power(sin(w)), c*power(sin(h))
        k += u*tilt
        return x+u*t-v*s, y+u*s+v*t, z+k
    faces = []
    lo, hi = at(0, 0), at(0, rings)
    for j in range(rings):
        for i in range(n):
            if j == 0:
                faces.append((mat, (lo, at(i+1, 1), at(i, 1))))
            elif j == rings-1:
                faces.append((mat, (at(i, j), at(i+1, j), hi)))
            else:
                faces.append((mat, (at(i, j), at(i+1, j), at(i+1, j+1), at(i, j+1))))
    g.closed(faces)

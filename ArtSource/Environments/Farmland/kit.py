"""Shared builders of the Farmland set. Metres, ground at zero, front faces -Y.

Every asset gets the prefix Farmland_. An asset is a loose model with its pivot on the
ground. Parts of one building share a pivot, so placing them at one spot joins them.
"""
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt, tau
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"Wawa"))
import geometry
from geometry import cross, sub, unit

PREFIX = "Farmland_"

PALETTE = (
    # Walls
    ("lime", "cdc6b4", "plaster", 4), ("cream_wall", "c4b48f", "plaster", 4.4),
    ("blue_wall", "8ba0a3", "plaster", 4.2), ("inner_wall", "b7b3a0", "plaster", 3.6),
    ("green_wall", "8e9c84", "plaster", 3.6), ("concrete", "9b978c", "plaster", 3),
    ("red_brick", "95604b", "brick", 1.55), ("pale_brick", "b1a58f", "brick", 1.7),
    ("fieldstone", "8f8b7e", "stone", 2.6), ("grime", "8b8169", "plaster", 3), ("algae", "85836f", "plaster", 3),
    # Timber
    ("oldwood", "8b8172", "wood", 1.5), ("darkwood", "564738", "wood", 1.6),
    ("plank", "9c7c56", "wood", 1.4), ("redwood", "7f4536", "wood", 1.7),
    ("greenwood", "5f7565", "wood", 1.6), ("bluewood", "62828c", "wood", 1.6),
    ("whitewood", "bdb8a8", "wood", 1.6), ("cut", "b99565", "wood", .9),
    ("bark_oak", "5f5143", "bark", 1.3), ("deadwood", "8f8778", "bark", 1.3), ("bark_birch", "c9c5b8", "birch", 1.1),
    # Roofs and metal
    ("tile", "8d5340", "plaster", 1.6), ("tile_dark", "6f4a3d", "plaster", 1.6),
    ("zinc", "979c98", "metal", 1.9), ("zinc_dull", "7f8580", "metal", 1.9),
    ("rusty", "7d4f36", "metal", 1.6), ("steel", "64666a", "metal", 1.4),
    ("chalkglass", "a9b7ae", "film", 1.9), ("film", "bcc3b6", "film", 2.6),
    ("pane", "4a5553", "glass", 1.4),
    # Machines
    ("t_red", "9a3b2c", "paint", 1.5), ("t_blue", "3f6681", "paint", 1.5),
    ("t_green", "4d6a43", "paint", 1.5), ("t_yellow", "c79a37", "paint", 1.5),
    ("t_cream", "c5bda4", "paint", 1.5), ("t_grey", "7b7f7e", "paint", 1.5),
    ("tyre", "2d2b28", "plain", 1), ("dark", "201f1d", "plain", 1), ("grease", "3a3733", "metal", 1),
    ("lamp", "d9d5c2", "glass", 1), ("seat", "3c332b", "cloth", .8),
    # Ground and crops
    ("meadow", "6f6f42", "turf", 6), ("soil", "6d5842", "soil", 3.2), ("mud", "786850", "soil", 4),
    ("track", "8d7a5e", "soil", 4.4), ("gravel", "8f897b", "pebble", 1.8), ("rock", "85827a", "plaster", 1.7), ("rock_warm", "948770", "plaster", 1.7),
    ("hay", "bf9f58", "straw", 1.2), ("hay_dark", "9b8048", "straw", 1.2), ("twine", "5a7690", "cloth", 1),
    ("grass_a", "6d7a3b", "cloth", .9), ("grass_b", "85843f", "cloth", .9), ("grass_dry", "aa9a5c", "cloth", .9),
    ("leaf_a", "55683a", "cloth", .9), ("leaf_b", "6d7a40", "cloth", .9), ("leaf_c", "434f30", "cloth", .9),
    ("leaf_dry", "8d7844", "cloth", .9), ("birch_leaf", "869043", "cloth", .9),
    ("corn", "71813f", "cloth", .9), ("cob", "c9a344", "straw", .3), ("wheat", "c0a25a", "straw", .6),
    ("petal", "d2a52e", "cloth", .5), ("apple", "9d4231", "plain", 1), ("cabbage", "7f9668", "cloth", .5),
    ("pumpkin", "b9702d", "plain", 1), ("water", "4a5348", "glass", 3),
    # Cloth and household
    ("sack", "a08c66", "cloth", .5), ("white_cloth", "c9c5b8", "cloth", 1), ("red_cloth", "934c40", "cloth", .8),
    ("blue_cloth", "4f6b80", "cloth", .8), ("enamel", "cbc9bd", "paint", 1.2), ("lino", "8c7f66", "plaster", 1.4),
    ("brass", "a08547", "metal", .8), ("plastic_blue", "3f6f93", "plain", 1), ("clay", "9b6243", "plaster", .9),
)


def faded(color, wash=.3, dim=.95):
    """Crash is sun-bleached and dusty. Pull every colour the same way."""
    rgb = bytes.fromhex(color)
    grey = .3*rgb[0]+.59*rgb[1]+.11*rgb[2]
    return "#"+"".join(f"{round(dim*(c*(1-wash)+grey*wash)):02x}" for c in rgb)


def add(*vs):
    return tuple(sum(c) for c in zip(*vs))


def mul(v, k):
    return tuple(i*k for i in v)


class Frame:
    """Origin plus along (u), up (v) and outward (n) axes for walls, roofs and tilted parts."""
    def __init__(self, g, origin=(0, 0, 0), u=(1, 0, 0), v=(0, 0, 1)):
        self.g, self.o = g, tuple(origin)
        self.u, self.v = unit(u), unit(v)
        self.n = cross(self.u, self.v)

    def p(self, a, b, c=0):
        return add(self.o, mul(self.u, a), mul(self.v, b), mul(self.n, c))

    def box(self, mat, a, b, c, w, h, d, faces=None):
        self.g.obox(mat, self.p(a, b, c), (self.u, self.v, self.n), (w, h, d), faces)

    def bar(self, mat, a, b, r, n=7, r2=None):
        self.g.cyl(mat, self.p(*a), self.p(*b), r, n, r2)

    def face(self, mat, *pts):
        self.g.face(mat, [self.p(*p) for p in pts])

    def turn(self, a, b, c, angle):
        """A frame rotated in its own plane around a point."""
        t = radians(angle)
        u = add(mul(self.u, cos(t)), mul(self.v, sin(t)))
        v = add(mul(self.v, cos(t)), mul(self.u, -sin(t)))
        return Frame(self.g, self.p(a, b, c), u, v)

    def swing(self, a, b, c, angle):
        """A frame turned around its up axis, for doors and shutters."""
        t = radians(angle)
        return Frame(self.g, self.p(a, b, c), add(mul(self.u, cos(t)), mul(self.n, sin(t))), self.v)


class Farm(geometry.Kit):
    def __init__(self):
        super().__init__()
        self.layout.clear()
        self.order = []
        for name, color, kind, scale in PALETTE:
            self.materials[name] = (faded(color), kind, scale)

    def asset(self, name, group=None):
        if group:
            self.group = group
        super().asset(PREFIX+name)
        self.layout.clear()
        self.current["hulls"] = []
        self.order.append(PREFIX+name)
        return Frame(self)

    def hull(self, points):
        """Convex collision for slopes. Flat blocks use collider()."""
        self.current["hulls"].append([tuple(p) for p in points])

    def solid_box(self, mat, center, size, yaw=0):
        self.box(mat, center, size, yaw)
        self.collider(center, size, yaw)

    def obox(self, mat, c, axes, size, faces=None):
        """Oriented box. faces maps u-, u+, v-, v+, n-, n+ to another material. Grain follows the length."""
        u, v, n = axes
        a, b, d = (s/2 for s in size)
        def corner(i, j, k):
            return add(c, mul(u, i*a), mul(v, j*b), mul(n, k*d))
        def shape(i, j, k):
            return (i*a, j*b, k*d)
        order = (("n+", [(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]), ("n-", [(1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)]),
                 ("u+", [(1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)]), ("u-", [(-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)]),
                 ("v+", [(-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)]), ("v-", [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)]))
        long = max(range(3), key=lambda i: size[i])
        seed = 127.1*c[0]+311.7*c[1]+74.7*c[2]
        s, t = seed % 1, seed*1.618 % 1
        self.solid = True
        for key, pts in order:
            m = (faces or {}).get(key, mat)
            if m is None:
                continue
            kind, scale = self.materials[m][1:]
            uv = None
            if kind in ("wood", "bark", "birch", "straw"):
                axis = {"u": 0, "v": 1, "n": 2}[key[0]]
                rest = [i for i in range(3) if i != axis]
                along = long if long in rest else rest[0]
                other = [i for i in rest if i != along][0]
                uv = [(shape(*q)[other]/scale+s, shape(*q)[along]/scale+t) for q in pts]
            self.face(m, [corner(*q) for q in pts], uv)
        self.solid = False

    def box(self, mat, center, size, yaw=0):
        t = radians(yaw)
        self.obox(mat, center, ((cos(t), sin(t), 0), (-sin(t), cos(t), 0), (0, 0, 1)), size)

    def cyl(self, mat, start, end, radius, n=10, r2=None):
        """As in the base kit, with the texture wrapped around the length."""
        if tuple(start) == tuple(end):
            return
        r2 = radius if r2 is None else r2
        w = unit(sub(end, start))
        a = unit(cross((0, 0, 1) if abs(w[2]) < .98 else (0, 1, 0), w))
        b = cross(w, a)
        scale = self.materials[mat][2]
        size = sqrt(sum(i*i for i in sub(end, start)))
        lap = max(1, round(tau*max(radius, r2)/scale*2))/2 if tau*max(radius, r2)/scale > .4 else tau*max(radius, r2)/scale
        def ring(p, r):
            return [add(p, mul(a, r*cos(tau*i/n)), mul(b, r*sin(tau*i/n))) for i in range(n)]
        lo, hi = ring(start, radius), ring(end, r2)
        t = (start[0]*.37+start[1]*.61+start[2]) / scale
        self.solid = True
        if radius > 0:
            self.face(mat, lo[::-1])
        if r2 > 0:
            self.face(mat, hi)
        for i in range(n):
            j = (i+1) % n
            uv = [(lap*i/n, t), (lap*(i+1)/n, t), (lap*(i+1)/n, t+size/scale), (lap*i/n, t+size/scale)]
            if r2 == 0:
                self.face(mat, (lo[i], lo[j], hi[i]), uv[:3])
            elif radius == 0:
                self.face(mat, (lo[i], hi[j], hi[i]), (uv[0], uv[2], uv[3]))
            else:
                self.face(mat, (lo[i], lo[j], hi[j], hi[i]), uv)
        self.solid = False

    def lathe(self, mat, base, profile, n=24, axis=(0, 0, 1), closed=False):
        """Revolve (radius, height) pairs. Open shells stay two-sided."""
        w = unit(axis)
        a = unit(cross((0, 0, 1) if abs(w[2]) < .98 else (0, 1, 0), w))
        b = cross(w, a)
        rows = [[add(base, mul(w, h), mul(a, r*cos(tau*i/n)), mul(b, r*sin(tau*i/n))) for i in range(n)]
                for r, h in profile]
        scale = self.materials[mat][2]
        lap = max(1, round(tau*max(r for r, _ in profile)/scale))
        self.solid = closed
        length = 0
        for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
            step = hypot(profile[k+1][0]-profile[k][0], profile[k+1][1]-profile[k][1])/scale
            for i in range(n):
                j = (i+1) % n
                uv = [(lap*i/n, length), (lap*(i+1)/n, length), (lap*(i+1)/n, length+step), (lap*i/n, length+step)]
                pts = [lo[i], lo[j], hi[j], hi[i]]
                if profile[k+1][0] == 0:
                    pts, uv = pts[:3], uv[:3]
                elif profile[k][0] == 0:
                    pts, uv = [pts[0], pts[2], pts[3]], [uv[0], uv[2], uv[3]]
                self.face(mat, pts, uv)
            length += step
        self.solid = False

    def ring(self, mat, center, axis, radius, thick, n=20, m=6):
        """A torus, for tyres, hoops and steering wheels."""
        w = unit(axis)
        a = unit(cross((0, 0, 1) if abs(w[2]) < .98 else (0, 1, 0), w))
        b = cross(w, a)
        def pt(i, j):
            t, s = tau*i/n, tau*j/m
            r = radius+thick*cos(s)
            return add(center, mul(a, r*cos(t)), mul(b, r*sin(t)), mul(w, thick*sin(s)))
        self.solid = True
        for i in range(n):
            for j in range(m):
                self.face(mat, [pt(i, j), pt(i+1, j), pt(i+1, j+1), pt(i, j+1)] if i+1 < n else
                          [pt(i, j), pt(0, j), pt(0, j+1), pt(i, j+1)])
        self.solid = False

    def loft(self, mat, sections, caps=True, closed=True):
        """Skin between equal closed loops, ordered counter-clockwise seen from the end."""
        faces = []
        m = len(sections[0])
        for lo, hi in zip(sections, sections[1:]):
            for i in range(m):
                j = (i+1) % m
                faces.append((mat, (lo[i], lo[j], hi[j], hi[i])))
        if caps:
            faces += [(mat, tuple(sections[0][::-1])), (mat, tuple(sections[-1]))]
        if closed and caps:
            self.closed(faces)
        else:
            for f in faces:
                self.face(*f)


# ---- walls -------------------------------------------------------------------------------

def wall(g, a, b, z0, top, thick, outer, inner=None, cuts=(), edge=None, solid=True, lap=0):
    """Wall from a to b with the outside on the right hand. top is a height or a list of (u, z).

    cuts holds (centre, width, low, high) openings, given above z0. Returns the outer face frame,
    with u from a to b, up from z0 and n pointing out.
    """
    dx, dy = b[0]-a[0], b[1]-a[1]
    size = hypot(dx, dy)
    f = Frame(g, (a[0], a[1], z0), (dx/size, dy/size, 0))
    profile = [(0, top), (size, top)] if isinstance(top, (int, float)) else list(top)
    profile = [(u, z-z0) for u, z in profile]
    inner, edge = inner or outer, edge or inner or outer
    def height(u):
        for (p, z), (q, w) in zip(profile, profile[1:]):
            if u <= q+1e-6:
                return z+(w-z)*max(0, min(1, (u-p)/(q-p) if q > p else 0))
        return profile[-1][1]
    marks = sorted({round(v, 4) for v in [p[0] for p in profile]+[x+s*w/2 for x, w, *_ in cuts for s in (-1, 1)]
                    if -1e-6 <= v <= size+1e-6} | {0, round(size, 4)})
    for p, q in zip(marks, marks[1:]):
        if q-p < 1e-3:
            continue
        mid = (p+q)/2
        holes = sorted((lo, hi) for x, w, lo, hi in cuts if abs(mid-x) < w/2)
        level = 0
        spans = []
        for lo, hi in holes:
            if lo > level+1e-3:
                spans.append((level, level, lo, lo))
            level = hi
        spans.append((level, level, height(p), height(q)))
        for lp, lq, hp, hq in spans:
            if max(hp-lp, hq-lq) < 1e-3:
                continue
            hp, hq = max(hp, lp+1e-3), max(hq, lq+1e-3)
            o = [f.p(p, lp, 0), f.p(q, lq, 0), f.p(q, hq, 0), f.p(p, hp, 0)]
            i = [f.p(p, lp, -thick), f.p(q, lq, -thick), f.p(q, hq, -thick), f.p(p, hp, -thick)]
            g.solid = True
            for m, pts in ((outer, o), (inner, i[::-1]), (edge, (o[3], o[2], i[2], i[3])), (edge, (o[1], o[0], i[0], i[1])),
                           (edge, (o[0], o[3], i[3], i[0])), (edge, (o[2], o[1], i[1], i[2]))):
                g.face(m, pts)
            g.solid = False
            if solid and len(profile) < 12:
                if abs(hp-hq) < 1e-3:
                    yaw = degrees(atan2(dy, dx))
                    g.collider(f.p(mid, (lp+hp)/2, -thick/2), (q-p, thick, hp-lp), yaw)
                else:
                    g.hull(o+i)
    if solid and len(profile) >= 12:
        # Broken crowns get one block per half metre
        edges = sorted({0, size, *[x+s*w/2 for x, w, *_ in cuts for s in (-1, 1)]})
        for p, q in zip(edges, edges[1:]):
            n = max(1, round((q-p)/.6))
            for k in range(n):
                a, b = p+(q-p)*k/n, p+(q-p)*(k+1)/n
                m = (a+b)/2
                high = sum(height(a+(b-a)*j/8) for j in range(1, 8))/7
                level = 0
                for lo, hi in sorted((lo, hi) for x, w, lo, hi in cuts if abs(m-x) < w/2)+[(high, high)]:
                    if min(lo, high)-level > .05:
                        g.collider(f.p(m, (level+min(lo, high))/2, -thick/2), (b-a, thick, min(lo, high)-level), degrees(atan2(dy, dx)))
                    level = hi
    return f


def slab(g, mat, x0, y0, x1, y1, z, thick, holes=(), under=None):
    """Horizontal floor with rectangular holes (x0, y0, x1, y1). z is the top."""
    xs = sorted({x0, x1, *[h[0] for h in holes], *[h[2] for h in holes]})
    ys = sorted({y0, y1, *[h[1] for h in holes], *[h[3] for h in holes]})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            mx, my = (a+b)/2, (c+d)/2
            if any(h[0] < mx < h[2] and h[1] < my < h[3] for h in holes):
                continue
            g.obox(mat, (mx, my, z-thick/2), ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (b-a, d-c, thick), {"n-": under or mat})
            g.collider((mx, my, z-thick/2), (b-a, d-c, thick))


def floorboards(g, mat, x0, y0, x1, y1, z, rng, width=.17, holes=(), miss=0.0):
    """Loose boards along X on top of a slab."""
    count = max(1, round((y1-y0)/width))
    pitch = (y1-y0)/count
    for i in range(count):
        y = y0+(i+.5)*pitch
        spans = [(x0, x1)]
        for h in holes:
            if h[1] < y+pitch/2 and h[3] > y-pitch/2:
                spans = [s for a, b in spans for s in ((a, min(b, h[0])), (max(a, h[2]), b)) if s[1]-s[0] > .02]
        for a, b in spans:
            cut = a
            while cut < b-.01:
                end = min(b, cut+rng.uniform(1.6, 3.2))
                if b-end < .4:
                    end = b
                if rng.random() >= miss:
                    g.box(mat, ((cut+end)/2, y, z+.011+rng.uniform(-.003, .003)), (end-cut-.006, pitch-.009, .022))
                cut = end


def boards(f, mats, width, height, rng, d=.0, pitch=.19, thick=.028, cuts=(), top=None, miss=0.0, rise=0.0, cover=False):
    """Vertical cladding on a frame. top(u) gives a sloped edge. cuts are (centre, width, low, high)."""
    g = f.g
    u = 0
    while u < width-.03:
        w = min(rng.uniform(.82, 1.18)*pitch, width-u)
        mid = u+w/2
        hi = top(mid) if top else height
        spans = [(rise+rng.uniform(0, .05), hi-rng.uniform(0, .015))]
        for x, cw, lo, up in cuts:
            if abs(mid-x) < cw/2+w*.35:
                spans = [s for a, b in spans for s in ((a, min(b, lo)), (max(a, up), b)) if s[1]-s[0] > .04]
        if rng.random() >= miss:
            mat = mats if isinstance(mats, str) else rng.choice(mats)
            for a, b in spans:
                k = rng.uniform(-.004, .006)
                f.box(mat, mid, (a+b)/2, d+thick/2+k, w-.007, b-a, thick)
                if cover:
                    f.box(mat, u, (a+b)/2, d+thick+.012, .045, b-a, .022)
        u += w


def weatherboard(f, mats, width, height, rng, d=.0, pitch=.17, cuts=(), top=None, miss=0.0, rise=0.0):
    """Horizontal overlapping boards. Each board leans out at its lower edge."""
    rows = int((height-rise)/pitch)+1
    for i in range(rows):
        z = rise+i*pitch
        h = pitch
        if z+h > height:
            h = height-z
        if h < .03:
            continue
        a, b = 0, width
        if top:
            inside = [k*width/160 for k in range(161) if top(k*width/160) >= z+h*.6]
            if not inside:
                continue
            a, b = inside[0], inside[-1]
        spans = [(a, b)]
        for x, cw, lo, up in cuts:
            if lo < z+h*.6 and up > z+h*.4:
                spans = [s for p, q in spans for s in ((p, min(q, x-cw/2)), (max(p, x+cw/2), q)) if s[1]-s[0] > .03]
        for p, q in spans:
            cut = p
            while cut < q-.01:
                end = min(q, cut+rng.uniform(1.8, 3.6))
                if q-end < .5:
                    end = q
                if rng.random() >= miss:
                    mat = mats if isinstance(mats, str) else rng.choice(mats)
                    m = (cut+end)/2
                    s = f.turn(m, z+h/2, d+.022, rng.uniform(-.16, .16))
                    t = unit(add(s.v, mul(s.n, -.10)))
                    Frame(f.g, s.o, s.u, t).box(mat, 0, .006, 0, end-cut-.005, h+.022, .02)
                cut = end


# ---- roofs -------------------------------------------------------------------------------

def corrugated(f, w, h, rng, mats=("zinc", "zinc", "zinc_dull", "rusty"), d=0, sheet=.92, length=2.1, miss=0.0, pitch=.092):
    """Overlapping wavy sheets on a frame whose v axis runs up the slope."""
    cols, rows = max(1, round(w/sheet)), max(1, round(h/length))
    sw, sl = w/cols, h/rows
    waves = max(4, round(sw/pitch))
    n = waves*4
    for c in range(cols):
        for r in range(rows):
            if rng.random() < miss:
                continue
            mat = rng.choice(mats)
            skew, lift = rng.uniform(-.008, .008), rng.uniform(0, .012)
            lo, hi = r*sl-(.09 if r else .02)-rng.uniform(0, .03), (r+1)*sl
            pts = []
            for i in range(n+1):
                a = c*sw-.02+(sw+.04)*i/n
                k = .013*sin(tau*waves*i/n)
                pts.append((a+skew, lo, d+.034+k+lift, a-skew, hi, d+.016+k))
            for p, q in zip(pts, pts[1:]):
                f.face(mat, p[:3], q[:3], q[3:], p[3:])


def pantiles(f, w, h, rng, mats=("tile", "tile", "tile", "tile_dark"), d=0, miss=0.0, holes=(), pw=.235, ph=.33):
    """Curved clay tiles, one by one. holes are (u, v, radius) patches without tiles."""
    cols, rows = max(1, round(w/pw)), max(1, round(h/ph))
    tw, th = w/cols, h/rows
    shape = ((0, .035), (.10, .056), (.24, .056), (.36, .030), (.52, .008), (.74, .006), (.92, .022), (1.06, .040))
    for r in range(rows):
        for c in range(cols):
            u, v = c*tw, r*th
            if rng.random() < miss or any(hypot(u-x, v-y) < q*rng.uniform(.8, 1.15) for x, y, q in holes):
                continue
            mat = rng.choice(mats)
            s, k = rng.uniform(-.008, .008), rng.uniform(0, .006)
            lo, hi = v-.035+rng.uniform(-.008, .008), v+th
            row = [(u+a*tw, z+k) for a, z in shape]
            for (a, z), (b, y) in zip(row, row[1:]):
                f.face(mat, (a+s, lo, d+z+.03), (b+s, lo, d+y+.03), (b-s, hi, d+y), (a-s, hi, d+z))
                f.face(mat, (a+s, lo, d+z+.012), (b+s, lo, d+y+.012), (b+s, lo, d+y+.03), (a+s, lo, d+z+.03))


def gable(g, x0, x1, y0, y1, eave, ridge, kind, rng, over=.42, side=.32, deck="darkwood", thick=.12, rafters="darkwood",
          holes=((), ()), **opt):
    """Two slopes with the ridge along X. Returns the front and rear slope frames (v from eave to ridge)."""
    ym = (y0+y1)/2
    half = ym-y0
    slope = (ridge-eave)/half
    out = []
    for s, gaps in zip((-1, 1), holes):
        base = ym+s*(half+over)
        low = eave-over*slope
        run = sqrt((half+over)**2+(ridge-low)**2)
        length = x1-x0+2*side
        start = (x0-side, base, low) if s < 0 else (x1+side, base, low)
        f = Frame(g, start, (1, 0, 0) if s < 0 else (-1, 0, 0), (0, -s*(half+over), ridge-low))
        out.append(f)
        # The deck keeps light out. Gaps drop it cell by cell.
        nu, nv = max(1, round(length/.55)), max(1, round(run/.55))
        if gaps:
            for i in range(nu):
                for j in range(nv):
                    a, b = (i+.5)*length/nu, (j+.5)*run/nv
                    if any(hypot(a-x, b-y) < q for x, y, q in gaps):
                        continue
                    f.box(deck, a, b, -thick/2, length/nu, run/nv, thick)
        else:
            f.box(deck, length/2, run/2, -thick/2, length, run, thick)
        g.hull([f.p(a, b, c) for a in (0, length) for b in (0, run) for c in (-thick, .05)])
        if rafters:
            count = max(2, round(length/.85))
            for i in range(count+1):
                a = .06+(length-.12)*i/count
                f.box(rafters, a, run/2, -thick-.06, .08, run-.04, .12)
        for a in (.0, length):
            f.box(rafters or deck, a, run/2, -.04, .045, run, .22)
        f.box(rafters or deck, length/2, 0, -.05, length, .045, .2)
        cover = dict(opt)
        if kind == "tiles":
            pantiles(f, length, run, rng, holes=gaps, **cover)
        elif kind == "corrugated":
            corrugated(f, length, run, rng, **cover)
        elif kind == "boards":
            boards(f, ("oldwood", "darkwood", "oldwood"), length, run, rng, thick=.03, **cover)
    # Ridge caps
    count = max(1, round((x1-x0+2*side)/.4))
    step = (x1-x0+2*side)/count
    for i in range(count):
        if any(gaps and any(abs((i+.5)*step-x) < q*.8 and y+q > .97*hypot(half, ridge-eave) for x, y, q in gaps) for gaps in holes):
            continue
        a = x0-side+i*step
        mat = rng.choice(("tile", "tile", "tile_dark")) if kind == "tiles" else ("zinc_dull" if kind == "corrugated" else "oldwood")
        arc = [(.15*cos(pi*k/6), .1*sin(pi*k/6)) for k in range(7)]
        for (p, q), (r, s) in zip(arc, arc[1:]):
            g.face(mat, [(a, ym-r, ridge+s-.01), (a, ym-p, ridge+q-.01), (a+step+.03, ym-p, ridge+q+.004), (a+step+.03, ym-r, ridge+s+.004)][::-1])
    return out


def gutter(g, mat, a, b, r=.062):
    """Half-round gutter between two points of equal height."""
    f = Frame(g, a, sub(b, a))
    size = hypot(b[0]-a[0], b[1]-a[1])
    arc = [(-cos(pi*k/6)*r, -sin(pi*k/6)*r) for k in range(7)]
    for (p, q), (s, t) in zip(arc, arc[1:]):
        f.face(mat, (0, q, p), (size, q, p), (size, t, s), (0, t, s))
    for u in range(int(size/1.1)+1):
        f.box("steel", .15+u*1.1, -.01, -.03, .025, .02, .16)


# ---- openings ----------------------------------------------------------------------------

def window(f, x, z, w, h, thick, rng, frame="whitewood", shutters=None, glass=.7, sill="concrete", bars=2, lintel=None, trim=None):
    """Sash in a cut opening of a wall. The reveal stays open where the glass is gone."""
    c = z+h/2
    d = -thick*.55
    for s in (-1, 1):
        f.box(frame, x+s*(w/2-.035), c, d, .07, h, .09)
    for v in (z+.035, z+h-.035):
        f.box(frame, x, v, d, w-.14, .07, .09)
    f.box(frame, x, c, d+.004, .065, h-.14, .075)
    for s in (-1, 1):
        cx = x+s*(w/4-.005)
        pw = w/2-.11
        rows = bars+1
        for k in range(1, rows):
            f.box(frame, cx, z+.07+(h-.14)*k/rows, d, pw, .026, .04)
        for k in range(rows):
            if rng.random() < glass:
                f.box("pane", cx, z+.07+(h-.14)*(k+.5)/rows, d, pw, (h-.14)/rows-.026, .008)
            elif rng.random() < .8:
                a, b = cx-pw/2, z+.07+(h-.14)*k/rows
                t = (h-.14)/rows
                q = rng.uniform(.3, .75)
                f.face("pane", (a, b+.01, d), (a+pw*q, b+.01, d), (a+pw*.2, b+t*.35, d), (a, b+t*rng.uniform(.5, .95), d))
    if sill:
        f.box(sill, x, z-.035, .03, w+.2, .07, .16)
    if lintel:
        f.box(lintel, x, z+h+.09, .012, w+.34, .18, .05)
    if trim:
        for s in (-1, 1):
            f.box(trim, x+s*(w/2+.055), c, .02, .11, h+.02, .04)
        f.box(trim, x, z+h+.07, .024, w+.28, .13, .05)
    if shutters:
        for s in (-1, 1):
            if rng.random() < .12:
                continue
            open_by = rng.choice((172, 168, 150, 176))
            hinge = f.swing(x+s*(w/2+.01), 0, .03, open_by if s < 0 else -open_by)
            leaf = w/2-.01
            shift = -s*leaf/2
            sag = rng.uniform(-1.3, 1.3)
            hinge = hinge.turn(0, c, 0, sag)
            k = 4
            for i in range(k):
                hinge.box(shutters, shift+(i-(k-1)/2)*leaf/k, 0, 0, leaf/k-.006, h, .028)
            for side in (-.024, .024):
                for v in (-.34, .34):
                    hinge.box(shutters, shift, v*h, side, leaf-.03, .09, .022)


def frame_door(f, x, z, w, h, thick, mat="greenwood", trim="darkwood", swing=None, broken=False, collide=True):
    """Door frame in an opening, plus a plank door. swing in degrees opens inward; None leaves it out."""
    d = -thick*.5
    for s in (-1, 1):
        f.box(trim, x+s*(w/2-.03), z+h/2, d, .06, h, thick+.05)
    f.box(trim, x, z+h-.03, d, w-.12, .06, thick+.05)
    if swing is None:
        return
    leaf = w-.13
    leaf_f = f.swing(x-leaf/2, z, -thick*.35, -swing)
    if broken:
        leaf_f = leaf_f.turn(0, 0, 0, -4)
    n = 5
    for i in range(n):
        if broken and i == 3:
            continue
        leaf_f.box(mat, (i+.5)*leaf/n, h/2-.02, 0, leaf/n-.006, h-.09, .035)
    for v in (.32, h/2, h-.4):
        for k in (-.028, .028):
            leaf_f.box(mat, leaf/2, v, k, leaf-.06, .12, .022)
    for k in (-.055, .055):
        leaf_f.bar("steel", (leaf-.09, h/2-.08, k), (leaf-.2, h/2-.08, k), .011)
        leaf_f.box("steel", leaf-.08, h/2-.1, k*.8, .05, .19, .012)
    if collide:
        c = leaf_f.p(leaf/2, h/2, 0)
        g = f.g
        yaw = degrees(atan2(leaf_f.u[1], leaf_f.u[0]))
        g.collider(c, (leaf, .07, h-.09), yaw)


def stairs(g, x, y, z, width, run, rise, direction, mat="oldwood", steps=None, rail=None):
    """Straight stair starting at (x, y, z), climbing along direction (dx, dy). Ramp collision."""
    steps = steps or max(2, round(rise/.185))
    f = Frame(g, (x, y, z), (direction[0], direction[1], 0))
    r, t = rise/steps, run/steps
    for i in range(steps):
        f.box(mat, (i+.5)*t-.01, (i+1)*r-.022, 0, t+.03, .044, width-.06)
        f.box(mat, i*t+.012, (i+.5)*r, 0, .02, r-.03, width-.08)
    slope = f.turn(0, 0, 0, degrees(atan2(rise, run)))
    size = hypot(rise, run)
    for s in (-1, 1):
        slope.box(mat, size/2, .0, s*(width/2-.02), size, .3, .045)
    g.hull([f.p(a, b, c) for c in (-width/2, width/2) for a, b in ((0, 0), (run, rise), (run, rise-.35), (.35, 0))])
    if rail:
        for s in rail:
            n = max(2, round(run/.9))
            for i in range(n+1):
                a = run*i/n
                f.box(mat, a, a/run*rise+.5, s*(width/2-.03), .07, 1.0, .06)
            slope.box(mat, size/2, .98, s*(width/2-.03), size+.1, .06, .09)
    return f


def erosion(f, x, z, w, h, rng, under="red_brick", d=.0):
    """Ragged patch where render fell off, a rim of mortar around the masonry."""
    edge = []
    n = 26
    for i in range(n):
        a = tau*i/n
        r = rng.uniform(.68, 1)
        edge.append((cos(a)*w/2*r, sin(a)*h/2*r))
    for i in range(n):
        (a, b), (c, e) = edge[i], edge[(i+1) % n]
        f.face("concrete", (x, z, d+.006), (x+a, z+b, d+.004), (x+c, z+e, d+.004))
        f.face(under, (x, z, d+.013), (x+a*.88, z+b*.88, d+.01), (x+c*.88, z+e*.88, d+.01))


def grime(f, width, rng, mat="grime", z=0, height=.4, d=.004, cuts=(), a=0):
    """Splashed dirt along the foot of a wall with a ragged upper edge."""
    count = max(2, round((width-a)/.09))
    raw = [rng.uniform(0, 1) for _ in range(count//5+3)]
    def level(i):
        t = i/5
        n, r = int(t), t-int(t)
        return raw[n]*(1-r)+raw[n+1]*r
    tops = [height*(.3+.55*level(i)+rng.uniform(0, .12)) for i in range(count+1)]
    for i in range(count):
        p, q = a+(width-a)*i/count, a+(width-a)*(i+1)/count
        if any(p < c+w/2 and q > c-w/2 for c, w in cuts):
            continue
        f.face(mat, (p, z, d), (q, z, d), (q, z+tops[i+1], d), (p, z+tops[i], d))


def runs(f, points, rng, mat="grime", d=.004):
    """Water stains below sills and eaves. points are (u, z, width, length)."""
    for x, z, w, size in points:
        n = max(3, round(w/.09))
        for i in range(n):
            a = x-w/2+w*i/n
            q = size*rng.uniform(.25, 1)
            f.face(mat, (a, z, d), (a+w/n*.45, z-q, d), (a+w/n, z, d))


def rock(g, mat, center, size, rng, power=.55, n=9):
    """Rounded, uneven stone."""
    steps = max(4, n//2)
    twist = rng.uniform(0, tau)
    bumps = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(.03, .13)) for _ in range(5)]
    def soft(v):
        return abs(v)**power*(1 if v >= 0 else -1)
    def pt(i, j):
        t, s = tau*(i % n)/n, pi*(j/steps-.5)
        if j in (0, steps):
            t = 0
        v = (soft(cos(t))*soft(cos(s)) if j not in (0, steps) else 0, soft(sin(t))*soft(cos(s)) if j not in (0, steps) else 0, soft(sin(s)))
        k = 1+sum(q*sin(3*(a*v[0]+b*v[1]+c*v[2])+a*9) for a, b, c, q in bumps)
        x, y, z = (v[a]*size[a]*k/2 for a in range(3))
        return center[0]+x*cos(twist)-y*sin(twist), center[1]+x*sin(twist)+y*cos(twist), center[2]+z
    if size[0] > 1.35*size[1] or size[1] > 1.35*size[0]:
        twist = rng.uniform(-.06, .06)
    g.solid = True
    for j in range(steps):
        for i in range(n):
            q = [pt(i, j), pt(i+1, j), pt(i+1, j+1), pt(i, j+1)]
            if j == 0:
                q = [q[0], q[2], q[3]]
            elif j == steps-1:
                q = q[:3]
            g.face(mat, q)
    g.solid = False


# ---- plants ------------------------------------------------------------------------------

def leaf(g, mat, p, direction, size, rng, wide=.42, full=True):
    """One folded leaf. Its halves share a rib and catch the light differently."""
    d = unit(direction)
    side = cross(d, (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
    if sum(i*i for i in side) < 1e-4:
        return
    side = unit(side)
    n = cross(side, d)
    tip = add(p, mul(d, size))
    mid = add(p, mul(d, size*.45), mul(n, -.10*size))
    if size > .15 and full:
        low, high = add(p, mul(d, size*.22), mul(n, -.05*size)), add(p, mul(d, size*.68), mul(n, -.08*size))
        for s in (1, -1):
            q = [p, add(low, mul(side, s*wide*size*.8), mul(n, .12*size)), add(high, mul(side, s*wide*size*.8), mul(n, .14*size)), tip]
            g.face(mat, q if s > 0 else q[::-1])
        return
    g.face(mat, [p, add(mid, mul(side, wide*size), mul(n, .16*size)), tip])
    g.face(mat, [p, tip, add(mid, mul(side, -wide*size), mul(n, .16*size))])


def foliage(g, mats, center, radii, count, size, rng, up=.25):
    """Leaves in a loose shell, denser at the outside."""
    for _ in range(round(count*1.25)):
        v = unit((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)))
        r = rng.uniform(.35, 1)**.5
        p = tuple(c+i*q*r for c, i, q in zip(center, v, radii))
        d = add(v, (rng.uniform(-.8, .8), rng.uniform(-.8, .8), rng.uniform(-.8, .8)+up))
        if sum(i*i for i in d) > .01:
            leaf(g, rng.choice(mats), p, d, size*rng.uniform(.75, 1.35), rng, .31, False)


def blade(g, mat, x, y, z, h, w, lean, turn, bend=.5):
    """A grass blade of three pieces, bending over towards the tip."""
    a, b = cos(turn), sin(turn)
    prev = None
    for i in range(4):
        t = i/3
        r = lean*h*t**(1+bend)
        half = w/2*(1-t)**.7
        px, py, pz = x+a*r, y+b*r, z+h*t*(1-.22*lean*t)
        cur = ((px-b*half, py+a*half, pz), (px+b*half, py-a*half, pz))
        if prev:
            g.face(mat, [prev[0], prev[1], cur[1], cur[0]] if i < 3 else [prev[0], prev[1], (px, py, pz)])
        prev = cur

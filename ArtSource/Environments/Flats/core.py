"""Geometry helpers of the Flats set, on top of the kit shared by Crash and Wawa.

Metres, +Z up, the front of every asset faces local -Y.
"""
from contextlib import contextmanager
from math import atan2, cos, degrees, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bmesh
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/"Wawa"), str(HERE.parent/"Crash")]
import geometry

PREFIX = "Flats_"
BAY = 3.0       # Width of one facade or wall module
STOREY = 3.0    # Floor to floor
OUTER = .20     # Facade panel thickness
INNER = .14     # Partition thickness


class Kit(geometry.Kit):
    def __init__(self):
        super().__init__()
        self.tf = Matrix()
        self.offset = (0, 0)
        self.labels = {}

    def new(self, name, group, label):
        """Start an asset. Label is the Dutch name used in the overview pictures."""
        self.group = group
        self.asset(PREFIX+name)
        self.layout.pop()
        self.labels[PREFIX+name] = label
        self.tf = Matrix()
        self.offset = (0, 0)

    @contextmanager
    def at(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=1):
        """Move everything drawn inside the block. Rotation in degrees, XYZ order."""
        old = self.tf
        turn = Euler([r*pi/180 for r in rot]).to_matrix().to_4x4()
        self.tf = old @ Matrix.Translation(pos) @ turn @ Matrix.Scale(scale, 4)
        try:
            yield
        finally:
            self.tf = old

    def face(self, mat, points, uv=None):
        points = [tuple(p) for p in points]
        if uv is None:
            n = Vector()
            for a, b in zip(points, points[1:]+points[:1]):
                a, b = Vector(a), Vector(b)
                n += a.cross(b)
            d = max(range(3), key=lambda k: abs(n[k]))
            scale = self.materials[mat][2]
            s, t = self.shift[0]+self.offset[0], self.shift[1]+self.offset[1]
            uv = [(p[1 if d == 0 else 0]/scale+.5+s, p[1 if d == 2 else 2]/scale+.5+t) for p in points]
        moved = [tuple(round(c, 5) for c in self.tf @ Vector(p)) for p in points]
        super().face(mat, moved, uv)

    def collider(self, center, size, yaw=0):
        spin = self.tf.to_3x3()
        if abs(spin.col[2].normalized().z) > .9995:
            turn = degrees(atan2(spin[1][0], spin[0][0]))
            s = spin.col[0].length
            super().collider(tuple(self.tf @ Vector(center)), tuple(s*c for c in size), yaw+turn)
            return
        half = [c/2 for c in size]
        a = yaw*pi/180
        pts = [self.tf @ Vector((center[0]+i*half[0]*cos(a)-j*half[1]*sin(a),
                                 center[1]+i*half[0]*sin(a)+j*half[1]*cos(a), center[2]+k*half[2]))
               for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        lo = [min(p[k] for p in pts) for k in range(3)]
        hi = [max(p[k] for p in pts) for k in range(3)]
        super().collider(tuple((p+q)/2 for p, q in zip(lo, hi)), tuple(q-p for p, q in zip(lo, hi)))

    def convex(self, mat, faces):
        """Watertight convex solid. Faces are turned outward from their common centre."""
        pts = [Vector(p) for f in faces for p in f]
        mid = sum(pts, Vector())/len(pts)
        self.solid = True
        for k, f in enumerate(faces):
            f = [Vector(p) for p in f]
            n = Vector()
            for a, b in zip(f, f[1:]+f[:1]):
                n += (a-f[0]).cross(b-f[0])
            m = mat if isinstance(mat, str) else mat[k]
            self.face(m, f if n.dot(sum(f, Vector())/len(f)-mid) >= 0 else f[::-1])
        self.solid = False

    def block(self, mat, center, size, yaw=0, c=.015, hit=False):
        """Box with a small bevel, so cast concrete and wood catch light on the edge."""
        x, y, z = center
        h = [s/2 for s in size]
        c = min(c, *(s*.45 for s in h))
        cs, sn = cos(yaw*pi/180), sin(yaw*pi/180)

        def p(sign, axis):
            v = [sign[k]*(h[k] if k == axis else h[k]-c) for k in range(3)]
            return x+v[0]*cs-v[1]*sn, y+v[0]*sn+v[1]*cs, z+v[2]
        faces = []
        for axis in range(3):
            u, w = (axis+1) % 3, (axis+2) % 3
            for s in (-1, 1):
                ring = []
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    sign = [0, 0, 0]
                    sign[axis], sign[u], sign[w] = s, i, j
                    ring.append(p(sign, axis))
                faces.append(ring)
            for i in (-1, 1):
                for j in (-1, 1):
                    a, b = [0, 0, 0], [0, 0, 0]
                    a[axis], b[axis] = -1, 1
                    a[u] = b[u] = i
                    a[w] = b[w] = j
                    faces.append([p(a, u), p(b, u), p(b, w), p(a, w)])
        for i in (-1, 1):
            for j in (-1, 1):
                for k in (-1, 1):
                    faces.append([p((i, j, k), a) for a in range(3)])
        if mat in geometry.BOARDS:
            seed = 127.1*x+311.7*y+74.7*z
            self.shift = (seed % 1, seed*1.618 % 1)
        self.convex(mat, faces)
        self.shift = (0, 0)
        if hit:
            self.collider(center, size, yaw)

    def solidbox(self, mat, center, size, yaw=0):
        self.box(mat, center, size, yaw)
        self.collider(center, size, yaw)

    def hull(self, mat, points):
        bm = bmesh.new()
        for p in points:
            bm.verts.new(p)
        res = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.dissolve_limit(bm, angle_limit=.06, verts=bm.verts, edges=bm.edges)
        faces = [[tuple(v.co) for v in f.verts] for f in bm.faces]
        bm.free()
        self.convex(mat, faces)

    def chunk(self, mat, center, size, rng, points=11):
        """Broken lump of concrete with flat, sharp breaks."""
        pts = []
        for _ in range(points):
            v = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            m = max(abs(c) for c in v)
            v *= rng.uniform(.75, 1)/(m*.55+.45)
            pts.append([center[k]+v[k]*size[k]/2 for k in range(3)])
        self.shift = (rng.random(), rng.random())
        self.hull(mat, pts)
        self.shift = (0, 0)

    def shard(self, mat, center, size, thick, rng, tilt=25, edge=None, yaw=None):
        """Piece of a cast slab: two flat sides and a jagged outline."""
        n = rng.randint(5, 8)
        out = []
        for i in range(n):
            a = tau*(i+rng.uniform(-.3, .3))/n
            r = rng.uniform(.68, 1.05)
            out.append((cos(a)*r*size[0]/2, sin(a)*r*size[1]/2))
        with self.at(center, (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt),
                              rng.uniform(0, 360) if yaw is None else yaw)):
            self.shift = (rng.random(), rng.random())
            self.prism(mat, out, thick, rng, edge or "flats_break")
            self.shift = (0, 0)

    def prism(self, mat, outline, thick, rng=None, edge=None, rough=.0):
        """Extrude an XY outline around z = 0. Broken edges get a ragged middle line."""
        area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(outline, outline[1:]+outline[:1]))
        if area < 0:
            outline = outline[::-1]
        t = thick/2
        self.solid = True
        self.face(mat, [(x, y, t) for x, y in outline])
        self.face(mat, [(x, y, -t) for x, y in outline[::-1]])
        n = len(outline)
        if rng and not rough:
            rough = min(.05, thick*.35)
        mid = []
        for i, (x, y) in enumerate(outline):
            if rough:
                a, b = outline[i-1], outline[(i+1) % n]
                dx, dy = b[0]-a[0], b[1]-a[1]
                size = hypot(dx, dy) or 1
                k = rng.uniform(-.4, 1)*rough
                mid.append((x+dy/size*k, y-dx/size*k, rng.uniform(-.25, .25)*thick))
        for i in range(n):
            a, b = outline[i], outline[(i+1) % n]
            if rough:
                m, q = mid[i], mid[(i+1) % n]
                self.face(edge, [(*a, -t), (*b, -t), q, m])
                self.face(edge, [m, q, (*b, t), (*a, t)])
            else:
                self.face(edge or mat, [(*a, -t), (*b, -t), (*b, t), (*a, t)])
        self.solid = False

    def rebar(self, points, r=.009, mat="flats_rust"):
        self.tube(mat, points, r, 5)

    def bent(self, start, direction, length, rng, r=.009, sag=.5):
        """Loose steel that leaves the concrete straight and droops towards its end."""
        p, d = Vector(start), Vector(direction).normalized()
        pts = [tuple(p)]
        for _ in range(4):
            d = (d+Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), -sag*rng.uniform(.1, .5)))).normalized()
            p = p+d*length/4
            pts.append(tuple(p))
        self.rebar(pts, r)

    def lathe(self, mat, rings, n=16, caps=True, center=(0, 0)):
        """Closed profile of (radius, z) pairs from bottom to top."""
        x, y = center
        rows = [[(x+r*cos(tau*i/n), y+r*sin(tau*i/n), z) for i in range(n)] for r, z in rings]
        faces = []
        for a, b in zip(rows, rows[1:]):
            faces += [(mat, (a[i-1], a[i], b[i], b[i-1])) for i in range(n)]
        if caps:
            faces += [(mat, rows[0][::-1]), (mat, rows[-1])]
        for m, f in faces:
            self.face(m, f)


def ragged(rng, cx, cz, w, h, n=18, depth=.24):
    """Star-shaped jagged opening around (cx, cz)."""
    pts = []
    for i in range(n):
        a = tau*(i+rng.uniform(-.28, .28))/n
        c, s = cos(a), sin(a)
        r = 1/max(abs(c)/(w/2), abs(s)/(h/2), 1.12*hypot(c/w, s/h)*1.25)
        r *= 1-rng.uniform(0, depth)
        pts.append((cx+c*r, cz+s*r))
    return pts


def breach(g, mat, rng, x0, x1, z0, z1, y0, y1, hole, inner=None, bars=True, step=.2):
    """Wall panel with a blown opening, broken edges and bent reinforcement."""
    cx = sum(p[0] for p in hole)/len(hole)
    cz = sum(p[1] for p in hole)/len(hole)
    angles = [(atan2(z-cz, x-cx) % tau, (x, z), True) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    angles += [(atan2(z-cz, x-cx) % tau, (x, z), False) for x, z in hole]
    angles.sort()

    def out(a):
        c, s = cos(a), sin(a)
        k = min((x1-cx)/c if c > 1e-9 else (x0-cx)/c if c < -1e-9 else 9e9,
                (z1-cz)/s if s > 1e-9 else (z0-cz)/s if s < -1e-9 else 9e9)
        return cx+c*k, cz+s*k

    holes = [(a, p) for a, p, corner in angles if not corner]

    def inside(a):
        for k, (b, q) in enumerate(holes):
            if b >= a:
                break
        else:
            k, (b, q) = 0, (holes[0][0]+tau, holes[0][1])
        c, p = holes[k-1]
        if c > b:
            c -= tau
        # Intersect the ray with the edge between the two neighbouring points.
        dx, dz = cos(a), sin(a)
        ex, ez = q[0]-p[0], q[1]-p[1]
        den = dx*ez-dz*ex
        t = ((p[0]-cx)*ez-(p[1]-cz)*ex)/den
        return cx+dx*t, cz+dz*t

    ring = [(out(a), p if not corner else inside(a)) for a, p, corner in angles]
    ym = [rng.uniform(.3, .7)*(y1-y0)+y0 for _ in ring]
    back = [(p[0]+(p[0]-cx)*rng.uniform(.02, .16), p[1]+(p[1]-cz)*rng.uniform(.02, .16)) for _, p in ring]
    back = [(min(x1-.03, max(x0+.03, x)), min(z1-.03, max(z0+.03, z))) for x, z in back]
    n = len(ring)
    for i in range(n):
        (o, p), (o2, p2) = ring[i], ring[(i+1) % n]
        b, b2 = back[i], back[(i+1) % n]
        g.face(mat, [(o[0], y0, o[1]), (o2[0], y0, o2[1]), (p2[0], y0, p2[1]), (p[0], y0, p[1])])
        g.face(inner or mat, [(b[0], y1, b[1]), (b2[0], y1, b2[1]), (o2[0], y1, o2[1]), (o[0], y1, o[1])])
        m = ((p[0]+cx*.04)/1.04, ym[i], (p[1]+cz*.04)/1.04)
        m2 = ((p2[0]+cx*.04)/1.04, ym[(i+1) % n], (p2[1]+cz*.04)/1.04)
        g.face("flats_break", [(p[0], y0, p[1]), (p2[0], y0, p2[1]), m2, m])
        g.face("flats_break", [m, m2, (b2[0], y1, b2[1]), (b[0], y1, b[1])])
        g.face(mat, [(o[0], y1, o[1]), (o2[0], y1, o2[1]), (o2[0], y0, o2[1]), (o[0], y0, o[1])])
    if bars:
        y = (y0+y1)/2
        for (o, p) in ring[::2]:
            d = Vector((cx-p[0], rng.uniform(-.25, .1), cz-p[1]))
            if d.length > .15:
                g.bent((p[0], y, p[1]), d, rng.uniform(.15, .55), rng, .008, .4)
    lo = min(p[0] for p in hole), min(p[1] for p in hole)
    hi = max(p[0] for p in hole), max(p[1] for p in hole)
    t, y = y1-y0, (y0+y1)/2
    pad = .07
    for a, b, c, d in ((x0, lo[0]+pad, z0, z1), (hi[0]-pad, x1, z0, z1),
                       (lo[0]+pad, hi[0]-pad, z0, lo[1]+pad), (lo[0]+pad, hi[0]-pad, hi[1]-pad, z1)):
        if b-a > .03 and d-c > .03:
            g.collider(((a+b)/2, y, (c+d)/2), (b-a, t, d-c))


def pierced(g, mat, x0, x1, z0, z1, y0, y1, holes, inner=None, c=.0):
    """Straight wall with rectangular openings (x, sill, width, height), sorted by x."""
    y, t = (y0+y1)/2, y1-y0

    def part(a, b, lo, hi):
        if b-a < 1e-4 or hi-lo < 1e-3:
            return
        skins = [mat]*6 if not inner else [mat, mat, mat, mat, inner, mat]
        v = [(p, q, r) for r in (lo, hi) for p, q in ((a, y0), (b, y0), (b, y1), (a, y1))]
        idx = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
        g.convex(skins, [[v[i] for i in f] for f in idx])
        g.collider(((a+b)/2, y, (lo+hi)/2), (b-a, t, hi-lo))
    cursor = x0
    for x, sill, w, h in sorted(holes):
        part(cursor, x-w/2, z0, z1)
        part(x-w/2, x+w/2, z0, z0+sill)
        part(x-w/2, x+w/2, z0+sill+h, z1)
        cursor = x+w/2
    part(cursor, x1, z0, z1)


def gravel(g, rng, count, area, sizes=(.02, .09), mats=("flats_break", "flats_concrete", "flats_break", "brick"), z=0):
    """Loose crumbs around a break. Area is (x0, x1, y0, y1)."""
    for _ in range(count):
        s = rng.uniform(*sizes)*rng.uniform(.6, 1)
        g.chunk(rng.choice(mats), (rng.uniform(*area[:2]), rng.uniform(*area[2:]), z+s*.25),
                (s*rng.uniform(.8, 1.7), s*rng.uniform(.8, 1.4), s*rng.uniform(.5, .9)), rng, 7)

"""Shared shapes of the MijnNoord winter mine set. Metres, Z up, the front of an asset faces -Y.

Every model name starts with MijnNoord_. Buildings to enter are split into walls, floors and
roof parts that share one origin, so each part keeps its own lighting data in Unreal.
"""
from math import atan2, cos, degrees, hypot, pi, sin, sqrt, tau
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa")]
import architecture
import geometry

PREFIX = "MijnNoord_"
PALETTE = dict(
    snow=("dfe5ea", "snow", 6), trodden=("c9ccce", "trodden", 9), setts=("6d6a68", "setts", 3.4),
    redbrick=("76503f", "masonry", 3.2), darkbrick=("5f4139", "masonry", 3.2),
    palebrick=("a08a6c", "masonry", 3.2), slate=("4b5058", "slates", 4),
    anthracite=("23252a", "lumps", 1.7), ice=("b9cfda", "glass", 1),
    girder=("4d5a55", "paint", 2.2), girder_red=("7a3a2e", "paint", 2.2), iron=("3d3e40", "metal", 1.8),
    railhead=("83868a", "metal", 1), corrugated=("6e7473", "metal", 2.2), sleeper=("4a3d33", "wood", 1.4),
    planks=("6d5a48", "wood", 1.8), tarred=("37322e", "wood", 1.8), limewash=("b9b6aa", "plaster", 4),
    mustard=("a58a55", "plaster", 4), greywash=("858a8a", "plaster", 4), dado=("4f655f", "plaster", 4),
    doorblue=("3f5868", "wood", 2), doorgreen=("44574a", "wood", 2), windowwhite=("b5b3a8", "wood", 2),
    dustyglass=("4d565b", "glass", 2), glow=("ff9d45", "plain", 1), needle=("35443a", "cloth", 1.2),
    twig=("4a4038", "wood", 1), sack=("7c725f", "cloth", 1.4), fieldgrey=("5c6157", "paint", 2),
    enamel=("a9adab", "paint", 2), lace=("c4c2b8", "cloth", 1), silt=("6d5a48", "wood", 2))

# The muted base colours of Crash.
CRASH = dict(plaster="aea891", sand="b9b59f", brick="938f81", cement="898882", chalk="d1cdb5", wood="806c57",
             wire="292928", olive="686852", bark="494233", rust="6b4b3b")


def lerp(a, b, t):
    return tuple(i+(j-i)*t for i, j in zip(a, b))


class Ripple:
    """Smooth repeatable noise in about -1 to 1."""

    def __init__(self, seed, size=1.):
        r = Random(seed)
        self.waves = []
        for k in range(9):
            a, f = r.uniform(0, tau), r.uniform(.7, 1.5)*(1+k*.55)/size
            self.waves.append((cos(a)*f, sin(a)*f, r.uniform(0, tau), 1/(1+k*.6)))
        self.total = sqrt(sum(w[3]**2 for w in self.waves))

    def __call__(self, x, y=0):
        return sum(a*sin(i*x+j*y+p) for i, j, p, a in self.waves)/self.total


class MineKit(geometry.Kit):
    def __init__(self):
        super().__init__()
        self.sets = {}
        for key, (color, kind, scale) in PALETTE.items():
            self.materials.pop(key, None)
            self.mat(key, "#"+color, kind, scale)
        for key, color in CRASH.items():
            self.materials[key] = ("#"+color, *self.materials[key][1:])

    def asset(self, name, group=None, bundle=None):
        if group:
            self.group = group
        super().asset(PREFIX+name)
        self.layout.pop()
        self.current["group"] = self.group
        self.sets.setdefault(bundle or name, []).append(PREFIX+name)

    def put(self, name, x, y, z=0, yaw=0):
        """Place a whole model, with all of its parts."""
        for part in self.sets[name]:
            self.instance(part, (x, y, z), yaw)

    def block(self, mat, center, size, yaw=0):
        self.box(mat, center, size, yaw)
        self.collider(center, size, yaw)

    def prism(self, mat, points, vec):
        far = [tuple(a+b for a, b in zip(p, vec)) for p in points]
        n = len(points)
        self.closed([(mat, points[::-1]), (mat, far)] +
                    [(mat, (points[i-1], points[i], far[i], far[i-1])) for i in range(n)])

    def beam(self, mat, a, b, w=.12, h=None):
        """Rectangular bar between two points, h measured across the vertical plane."""
        h = h or w
        d = geometry.unit(geometry.sub(b, a))
        s = geometry.unit(geometry.cross(d, (0, 0, 1) if abs(d[2]) < .98 else (0, 1, 0)))
        t = geometry.cross(s, d)
        ends = [[tuple(p[k]+i*s[k]*w/2+j*t[k]*h/2 for k in range(3)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                for p in (a, b)]
        self.prism(mat, ends[0], geometry.sub(b, a))

    def lathe(self, mat, center, profile, n=16):
        """Turned shape. The profile runs from bottom to top as (radius, height)."""
        x, y, z = center
        rings = [[(x+r*cos(tau*i/n), y+r*sin(tau*i/n), z+h) for i in range(n)] for r, h in profile]
        faces = [(mat, rings[0][::-1]), (mat, rings[-1])]
        for lo, hi in zip(rings, rings[1:]):
            faces += [(mat, (lo[i-1], lo[i], hi[i], hi[i-1])) for i in range(n)]
        self.closed(faces)

    def field(self, mat, x0, x1, y0, y1, height, nx, ny, floor=-.15):
        """Closed height field, for ground, drifts and heaps."""
        s = self.materials[mat][2]
        grid = [[(x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny) for i in range(nx+1)] for j in range(ny+1)]
        top = [[(x, y, max(floor+.02, height(x, y))) for x, y in row] for row in grid]
        self.solid_flag(True)
        for j in range(ny):
            for i in range(nx):
                q = top[j][i], top[j][i+1], top[j+1][i+1], top[j+1][i]
                if max(p[2] for p in q) <= floor+.021:
                    continue
                even = (i+j) % 2
                for t in (((0, 1, 2), (0, 2, 3)) if even else ((0, 1, 3), (1, 2, 3))):
                    pts = [q[k] for k in t]
                    self.face(mat, pts, [(p[0]/s, p[1]/s) for p in pts])
        rim = [top[0][i] for i in range(nx+1)]+[top[j][nx] for j in range(1, ny+1)]
        rim += [top[ny][i] for i in range(nx-1, -1, -1)]+[top[j][0] for j in range(ny-1, 0, -1)]
        low = [(x, y, floor) for x, y, _ in rim]
        for i in range(len(rim)):
            self.face(mat, (low[i-1], low[i], rim[i], rim[i-1]))
        self.face(mat, low[::-1])
        self.solid_flag(False)

    def solid_flag(self, on):
        # Fully closed shells may drop their back faces.
        self.solid = on

    def blanket(self, a, b, c, d, depth=.2, seed=0, ragged=.0, step=.45, mat="snow", bare=0):
        """Snow lying on the quad a-b (low edge) d-c (high edge). The rim is rounded and wavy."""
        w = hypot(*geometry.sub(b, a))
        h = hypot(*geometry.sub(d, a))
        nu, nv = max(6, round(w/step)), max(6, round(h/step))
        ripple, edge = Ripple(seed, 1.1), Ripple(seed+7, 1.5)
        normal = geometry.unit(geometry.cross(geometry.sub(b, a), geometry.sub(d, a)))
        if normal[2] < 0:
            normal = tuple(-i for i in normal)
        out = geometry.unit(tuple(i+j for i, j in zip(normal, (0, 0, .6))))
        s = self.materials[mat][2]

        def spread(i, n):
            # Extra rows close to the rim make a soft shoulder.
            t = i/n
            return t+.55*sin(tau*t)/tau*-1
        flat, top = [], []
        for j in range(nv+1):
            row, high = [], []
            for i in range(nu+1):
                u, v = spread(i, nu), spread(j, nv)
                lo = bare+ragged*(.5+.5*edge(u*w))/h
                v = lo+(1-lo)*v
                p = lerp(lerp(a, b, u), lerp(d, c, u), v)
                reach = min(u*w, (1-u)*w, (v-lo)*h, (1-v)*h)
                k = min(1, reach/max(.02, depth*1.1))
                rise = depth*sqrt(1-(1-k)**2)*(1+.28*ripple(u*w, v*h))
                row.append(p)
                high.append(tuple(q+rise*o for q, o in zip(p, out)))
            flat.append(row)
            top.append(high)
        flip = geometry.cross(geometry.sub(b, a), geometry.sub(d, a))[2] < 0
        self.solid_flag(True)
        for j in range(nv):
            for i in range(nu):
                q = top[j][i], top[j][i+1], top[j+1][i+1], top[j+1][i]
                q = q[::-1] if flip else q
                for t in ((0, 1, 2), (0, 2, 3)):
                    pts = [q[k] for k in t]
                    self.face(mat, pts, [((p[0]+p[2]*.4)/s, (p[1]+p[2]*.4)/s) for p in pts])
        rim = flat[0]+[r[-1] for r in flat[1:]]+flat[-1][-2::-1]+[r[0] for r in flat[-2:0:-1]]
        self.face(mat, rim if flip else rim[::-1])
        self.solid_flag(False)

    def cap(self, center, size, yaw=0, depth=.12, seed=0, over=.03, step=.4):
        """Snow on top of a box. The centre is the middle of its top face."""
        x, y, z = center
        w, d = size[0]/2+over, size[1]/2+over
        u, v = cos(yaw*pi/180), sin(yaw*pi/180)
        q = [(x+i*u-j*v, y+i*v+j*u, z-.004) for i, j in ((-w, -d), (w, -d), (w, d), (-w, d))]
        self.blanket(*q, depth, seed, step=min(step, max(.07, min(w, d)/2)))

    def mound(self, mat, rx, ry, h, seed, rough=.16, power=1.25, step=.35, boxes=True, at=(0, 0)):
        """Heap with an uneven foot. Stacked boxes follow its slope."""
        ripple, foot = Ripple(seed, 1.2), Ripple(seed+3, .8)
        cx, cy = at

        def height(x, y):
            u, v = (x-cx)/rx, (y-cy)/ry
            a = atan2(v, u)
            r = hypot(u, v)/(.86+.11*foot(cos(a)*1.3, sin(a)*1.3))
            if r >= 1:
                return -.09
            return h*(1-r*r)**power*(1+rough*ripple(x, y))-.05
        self.field(mat, cx-rx, cx+rx, cy-ry, cy+ry, height, max(8, round(2*rx/step)), max(8, round(2*ry/step)))
        if boxes:
            low = 0
            for t in (.78, .6, .42, .22):
                top = h*(1-(t/.86)**2)**power-.05
                if top-low > .06:
                    self.collider((cx, cy, (low+top)/2), (2*rx*t*.88, 2*ry*t*.88, top-low))
                    low = top
        return height

    def lumps(self, mat, count, spread, size, seed, height=lambda x, y: 0):
        r = Random(seed)
        for _ in range(count):
            a, d = r.uniform(0, tau), sqrt(r.random())
            x, y = cos(a)*d*spread[0], sin(a)*d*spread[1]
            s = r.uniform(*size)
            pts = [(x+s*cos(tau*i/5+a)*r.uniform(.7, 1.1), y+s*sin(tau*i/5+a)*r.uniform(.7, 1.1)) for i in range(5)]
            z = max(0, height(x, y))
            tip = [(x+(p-x)*r.uniform(.4, .8), y+(q-y)*r.uniform(.4, .8), z+s*r.uniform(.7, 1.1)) for p, q in pts]
            low = [(p, q, z-s*.4) for p, q in pts]
            tip = [(p, q, z+s*.85) for p, q, _ in tip]
            self.closed([(mat, low[::-1]), (mat, tip)]+[(mat, (low[i-1], low[i], tip[i], tip[i-1])) for i in range(5)])

    def icicles(self, a, b, count, longest, seed):
        r = Random(seed)
        for _ in range(count):
            p = lerp(a, b, r.random())
            size = longest*r.uniform(.25, 1)
            self.cyl("ice", (p[0], p[1], p[2]+.02), (p[0], p[1], p[2]-size), .012+size*.045, 6, .002)

    def lathe_y(self, mat, center, radius, width, n=24):
        """Tyre with rounded shoulders, standing on its tread."""
        x, y, z = center
        rings = [[(x+r*cos(tau*i/n), y+d, z+r*sin(tau*i/n)) for i in range(n)]
                 for r, d in ((radius*.62, -width*.5), (radius*.9, -width*.5), (radius, -width*.3), (radius, width*.3), (radius*.9, width*.5), (radius*.62, width*.5))]
        faces = [(mat, rings[0][::-1]), (mat, rings[-1])]
        for lo, hi in zip(rings, rings[1:]):
            faces += [(mat, (lo[i-1], lo[i], hi[i], hi[i-1])) for i in range(n)]
        self.closed(faces)

    def wheel(self, center, radius, width, axis=(0, 1, 0), mat="iron", spokes=0):
        def along(k):
            return tuple(c+k*i for c, i in zip(center, axis))
        self.cyl(mat, along(-width/2), along(width/2), radius, 20)
        self.cyl("railhead", along(-width/2-.012), along(width/2+.012), radius*.55, 14)
        self.cyl(mat, along(-width/2-.05), along(width/2+.05), radius*.2, 10)


GLYPHS = {"M": [[(0, 0), (0, 1), (.5, .4), (1, 1), (1, 0)]], "I": [[(.5, 0), (.5, 1)]],
          "J": [[(.1, .2), (.35, 0), (.7, .08), (.8, .3), (.8, 1)]], "N": [[(0, 0), (0, 1), (1, 0), (1, 1)]],
          "O": [[(.2, 0), (0, .25), (0, .75), (.2, 1), (.8, 1), (1, .75), (1, .25), (.8, 0), (.2, 0)]],
          "R": [[(0, 0), (0, 1), (.8, 1), (1, .85), (1, .6), (.8, .48), (0, .48)], [(.5, .48), (1, 0)]],
          "D": [[(0, 0), (0, 1), (.65, 1), (1, .7), (1, .3), (.65, 0), (0, 0)]],
          "S": [[(0, .12), (.25, 0), (.8, 0), (1, .2), (1, .4), (0, .62), (0, .82), (.2, 1), (.75, 1), (1, .88)]],
          "A": [[(0, 0), (.5, 1), (1, 0)], [(.2, .38), (.8, .38)]], "C": [[(1, .15), (.75, 0), (.2, 0), (0, .25), (0, .75), (.2, 1), (.75, 1), (1, .85)]],
          "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .5), (1, .5)]], "T": [[(.5, 0), (.5, 1)], [(0, 1), (1, 1)]],
          "K": [[(0, 0), (0, 1)], [(1, 1), (0, .42)], [(.35, .6), (1, 0)]],
          "L": [[(0, 1), (0, 0), (.9, 0)]], "P": [[(0, 0), (0, 1), (.8, 1), (1, .85), (1, .6), (.8, .48), (0, .48)]],
          "E": [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, .5), (.8, .5)]], "B": [[(0, 0), (0, 1), (.7, 1), (.9, .85), (.9, .62), (.7, .52), (0, .52)], [(.7, .52), (1, .38), (1, .12), (.75, 0), (0, 0)]],
          "1": [[(.2, .75), (.5, 1), (.5, 0)]], "2": [[(0, .8), (.25, 1), (.8, 1), (1, .8), (1, .6), (0, 0), (1, 0)]], "3": [[(0, .9), (.3, 1), (.8, 1), (1, .8), (.8, .52), (.4, .52)], [(.8, .52), (1, .25), (.8, 0), (.2, 0), (0, .1)]], " ": []}


def letters(wall, text, x, z, h, mat="enamel", stroke=None, depth=.05, d=.03):
    """Stroke lettering on a wall, centred on x."""
    stroke, w = stroke or h*.16, h*.62
    step = w+h*.32
    x -= (len(text)*step-h*.32)/2
    for ch in text:
        k = 0
        for line in GLYPHS[ch]:
            for (a, b), (p, q) in zip(line, line[1:]):
                # Each stroke stands a hair prouder, so joints never share a plane.
                flat_stroke(wall, mat, (x+a*w, z+b*h), (x+p*w, z+q*h), stroke, d, depth+.0015*k)
                k += 1
        x += step


def flat_stroke(wall, mat, a, b, w, d, depth):
    u, v = b[0]-a[0], b[1]-a[1]
    n = hypot(u, v)
    u, v = u/n*w/2, v/n*w/2
    pts = [(a[0]-u-v, a[1]-v+u), (a[0]-u+v, a[1]-v-u), (b[0]+u+v, b[1]+v-u), (b[0]+u-v, b[1]+v+u)]
    low, high = (wall.point(pts[0][0], k, 0) for k in (d, d+depth))
    wall.g.prism(mat, [wall.point(p, d, q) for p, q in pts], geometry.sub(high, low))


class Facade(architecture.Wall):
    """Wall with real openings. Depth 0 is the outer face, the wall runs inwards."""
    thick = .3

    def __init__(self, g, origin, axis, length):
        super().__init__(g, origin, axis)
        self.length = length

    def block(self, mat, x, z, w, h, d=None, thick=None, hit=True):
        t = thick or self.thick
        d = -t/2 if d is None else d
        self.box(mat, x, d, z, w, t, h)
        if hit:
            self.g.collider(self.point(x, d, z), (w, t, h), self.yaw)

    def build(self, mat, z, h, openings=(), inner=None, lintel="cement", reveal="cement"):
        """Openings: dict(x, w, h, sill=0, arch=0)."""
        cursor = -self.length/2
        for o in sorted(openings, key=lambda o: o["x"])+[None]:
            left = o["x"]-o["w"]/2 if o else self.length/2
            if left-cursor > .01:
                self.block(mat, (left+cursor)/2, z+h/2, left-cursor, h)
                if inner:
                    self.skin(inner, cursor, left, z, z+1.3, .016)
            if not o:
                break
            sill, top = o.get("sill", 0), o.get("sill", 0)+o["h"]
            if sill:
                self.block(mat, o["x"], z+sill/2, o["w"], sill)
                self.box(reveal, o["x"], -self.thick/2+.03, z+sill, o["w"]+.2, self.thick+.14, .08)
                self.g.cap(self.point(o["x"], .055, z+sill+.04), (o["w"]+.12, .09) if self.axis[0] else (.09, o["w"]+.12), depth=.05, seed=int(o["x"]*10), over=0, step=.2)
            if h-top > .02:
                self.block(mat, o["x"], z+(top+h)/2, o["w"], h-top)
            if o.get("arch"):
                self.arch(mat, o["x"], z+top, o["w"], o["arch"])
            elif lintel:
                self.box(lintel, o["x"], -self.thick/2+.015, z+top+.086, o["w"]+.36, self.thick+.05, .18)
            cursor = o["x"]+o["w"]/2

    def skin(self, mat, x0, x1, z0, z1, t=.014):
        """Paint or plaster on the inner face, which ends at the cross walls."""
        end = self.length/2-(self.thick if self.axis[0] else 0)
        x0, x1 = max(x0, -end), min(x1, end)
        if x1-x0 > .01 and z1-z0 > .01:
            self.box(mat, (x0+x1)/2, -self.thick-t/2, (z0+z1)/2, x1-x0, t, z1-z0)

    def arch(self, mat, x, z, w, rise, n=10):
        """Close the corners above a shallow arch and set a course of standing bricks over it."""
        def curve(i, extra=0.):
            t = pi*i/n
            return x-cos(t)*(w/2+extra), z-rise+sin(t)*(rise+extra)
        inward = geometry.sub(self.point(0, -self.thick, 0), self.point(0, 0, 0))
        for i in range(n):
            (a, b), (p, q) = curve(i), curve(i+1)
            self.g.prism(mat, [self.point(a, -.001, b), self.point(p, -.001, q), self.point(p, -.001, z+.01), self.point(a, -.001, z+.01)],
                         tuple(k*.99 for k in inward))
        for i in range(n*2):
            a, b, c, e = curve(i/2+.03), curve(i/2+.47), curve(i/2+.47, .25), curve(i/2+.03, .25)
            lift = geometry.sub(self.point(0, .035, 0), self.point(0, 0, 0))
            self.g.prism("darkbrick", [self.point(p, 0, q) for p, q in (a, b, c, e)], lift)

    def sash(self, x, z, w, h, rows=3, cols=2, mat="windowwhite", panes=1., seed=0, d=-.16, arch=0, block=True):
        """Glazing bars in an opening. A pane is there or broken out."""
        r = Random(seed)
        g = self.g
        bar = .045
        for s in (-1, 1):
            self.box(mat, x+s*(w/2-.035), d, z+(h-arch)/2, .07, .07, h-arch)
        self.box(mat, x, d, z+.035, w, .07, .07)
        if not arch:
            self.box(mat, x, d, z+h-.035, w, .07, .07)

        def ceiling(u):
            return h if not arch else h-arch+arch*sqrt(max(0, 1-(2*u/w)**2))
        for i in range(1, cols):
            u = -w/2+w*i/cols
            self.box(mat, x+u, d, z+ceiling(u)/2, bar, .05, ceiling(u))
        for j in range(1, rows):
            v = h*j/rows
            half = w/2 if v < h-arch or not arch else w/2*sqrt(max(0, 1-((v-h+arch)/arch)**2))
            self.box(mat, x, d, z+v, 2*half, .05, bar)
        for i in range(cols):
            for j in range(rows):
                a, b = -w/2+w*i/cols, -w/2+w*(i+1)/cols
                lo, hi = h*j/rows, h*(j+1)/rows
                hi_a, hi_b = min(hi, ceiling(a*.999)), min(hi, ceiling(b*.999))
                q = r.random()
                if q > panes and panes <= 0:
                    continue
                if q > panes:
                    if q < panes+.35:
                        # A broken corner stays in the frame.
                        pts = [(a, lo), (a+(b-a)*r.uniform(.4, .9), lo), (a+(b-a)*.3, lo+(hi-lo)*.35), (a, lo+(hi-lo)*r.uniform(.4, .9))]
                        g.prism("dustyglass", [self.point(x+p, d, z+min(k, ceiling(p))) for p, k in pts],
                                geometry.sub(self.point(0, .008, 0), self.point(0, 0, 0)))
                    continue
                if min(hi_a, hi_b) <= lo+.01:
                    continue
                g.prism("dustyglass", [self.point(x+a, d, z+lo), self.point(x+b, d, z+lo), self.point(x+b, d, z+hi_b), self.point(x+a, d, z+hi_a)],
                        geometry.sub(self.point(0, .008, 0), self.point(0, 0, 0)))
        if block:
            g.collider(self.point(x, d, z+h/2), (w, .08, h), self.yaw)

    def panel_door(self, x, z, w=1., h=2.15, mat="doorblue", d=-.14, light=True):
        self.box("tarred", x, d-.03, z+h/2, w-.02, .05, h-.02)
        for s in (-1, 1):
            self.box("windowwhite", x+s*(w/2-.03), d+.02, z+h/2, .08, .13, h)
        self.box("windowwhite", x, d+.02, z+h-.03, w, .13, .08)
        self.box(mat, x, d+.01, z+(h-.4)/2, w-.16, .05, h-.42)
        for i, (lo, size) in enumerate(((.12, .62), (.86, .7))):
            self.box(mat, x, d+.045, z+lo+size/2, w-.42, .03, size)
        if light:
            self.box("dustyglass", x, d, z+h-.21, w-.16, .02, .24)
        self.box("iron", x+w*.33, d+.07, z+1.02, .12, .05, .035)
        self.g.collider(self.point(x, d, z+h/2), (w, .1, h), self.yaw)

    def shutter(self, x, z, w, h, mat, slip=0):
        for k in range(4):
            self.box(mat, x+(k-1.5)*w/4, .03, z+h/2-slip*(k-1.5), w/4-.012, .035, h)
        for t in (.18, .82):
            self.box(mat, x, .06, z+h*t, w-.04, .03, .09)
            self.box("iron", x, .08, z+h*t, w*.7, .012, .03)


def four_walls(g, w, d, kind=Facade):
    """Front and back run full width, the sides fit between them."""
    t = kind.thick
    return (kind(g, (0, -d/2), (1, 0), w), kind(g, (0, d/2), (-1, 0), w),
            kind(g, (-w/2, 0), (0, -1), d-2*t), kind(g, (w/2, 0), (0, 1), d-2*t))


def gable_ends(g, mat, w, d, z, rise, thick=.3):
    """Triangles on the two sides under a roof whose ridge runs along X."""
    for s in (-1, 1):
        x = s*w/2
        g.prism(mat, [(x, -d/2, z), (x, d/2, z), (x, 0, z+rise)], (-s*thick, 0, 0))


def gable_roof(g, w, d, z, rise, mat="slate", over=.35, side=.12, thick=.14):
    """Two slabs with real roof thickness, plus ridge and bargeboards. Returns the upper faces."""
    slope = rise/(d/2)
    k = hypot(d/2, rise)/(d/2)
    out = []
    x = w/2+side
    s = g.materials[mat][2]
    for sign in (-1, 1):
        y, low = sign*(d/2+over), z-over*slope
        up = thick*k
        a, b, c, e = (-x, y, low+up), (x, y, low+up), (x, 0, z+rise+up), (-x, 0, z+rise+up)
        under = [(p, q, h-up) for p, q, h in (a, b, c, e)]
        length = hypot(d/2+over, rise+over*slope)
        order = (0, 1, 2, 3) if sign < 0 else (3, 2, 1, 0)
        top = [(a, b, c, e)[i] for i in order]
        uv = [((-x/s, 0), (x/s, 0), (x/s, length/s), (-x/s, length/s))[i] for i in order]
        g.solid_flag(True)
        g.face(mat, top, uv)
        g.face("tarred", [under[i] for i in order[::-1]])
        g.solid_flag(False)
        quad = (a, b, c, e)
        for i in range(4):
            j = (i+1) % 4
            if i == 2:
                continue
            side_face = (under[i], under[j], quad[j], quad[i])
            g.face("tarred", side_face if sign < 0 else side_face[::-1])
        out.append(quad)
        g.box("iron", (0, y+sign*.06, low+.03), (2*x, .12, .11))
        n = max(2, round(length/2))
        for i in range(n):
            mid = lerp(under[0], under[3], (i+.5)/n)
            g.collider((0, mid[1], mid[2]+up/2), (2*x, abs(y)/n+.02, up+abs(rise+over*slope)/n))
    g.box("cement", (0, 0, z+rise+thick*k+.02), (2*x, .26, .09))
    return out


def roof_snow(g, faces, depth=.24, ragged=.5, seed=1, bare=0.):
    """Snow on both slopes. The low edge lets some slates show."""
    for i, (a, b, c, d) in enumerate(faces):
        g.blanket(a, b, c, d, depth, seed+i*13, ragged, .5, bare=bare)
        lo = lerp(a, d, .015)
        hi = lerp(b, c, .015)
        g.icicles((lo[0], lo[1]+(-.1 if a[1] < 0 else .1), lo[2]-.17), (hi[0], hi[1]+(-.1 if a[1] < 0 else .1), hi[2]-.17),
                  int(hypot(*geometry.sub(b, a))*2.2), .5, seed+i)

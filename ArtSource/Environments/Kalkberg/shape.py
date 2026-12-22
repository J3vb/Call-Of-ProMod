"""Hand-built surfaces for the hill town: soft limewashed clay and laid field stone. Metres."""
from math import cos, sin, tau
from random import Random

import bpy
import numpy as np

import architecture


class Clay:
    """A solid drawn as a distance field, meshed with rounded, slightly uneven surfaces."""

    def __init__(self, lo, hi, cell=.09, seed=1):
        self.cell, self.lo, self.seed = cell, np.array(lo, dtype="f"), seed
        n = np.ceil((np.array(hi)-self.lo)/cell).astype(int)+1
        self.x, self.y, self.z = (self.lo[k]+cell*np.arange(n[k], dtype="f").reshape([-1 if i == k else 1 for i in range(3)])
                                  for k in range(3))
        self.f = np.full(n, 9, dtype="f")

    def _box(self, c, s, r):
        q = [abs(p-c[k])-s[k]/2+r for k, p in enumerate((self.x, self.y, self.z))]
        out = np.sqrt(sum(np.maximum(v, 0)**2 for v in q))
        return out+np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0)-r

    def _ball(self, c, r):
        k = min(r)
        return (np.sqrt(sum(((p-c[i])/r[i])**2 for i, p in enumerate((self.x, self.y, self.z))))-1)*k

    def _tube(self, a, b, r, r2=None):
        a, b = np.array(a, dtype="f"), np.array(b, dtype="f")
        d = b-a
        t = np.clip(sum((p-a[i])*d[i] for i, p in enumerate((self.x, self.y, self.z)))/(d@d), 0, 1)
        gap = np.sqrt(sum((p-a[i]-t*d[i])**2 for i, p in enumerate((self.x, self.y, self.z))))
        return gap-(r+((r2 if r2 is not None else r)-r)*t)

    def _drum(self, c, r, h):
        q = np.sqrt((self.x-c[0])**2+(self.y-c[1])**2)-r, abs(self.z-c[2])-h/2
        return np.minimum(np.maximum(*q), 0)+np.sqrt(np.maximum(q[0], 0)**2+np.maximum(q[1], 0)**2)

    def _arch(self, axis, c, w, h, length):
        """Opening with a round head. The centre is on the floor of the opening."""
        across, along = (self.x-c[0], self.y-c[1]) if axis == "y" else (self.y-c[1], self.x-c[0])
        rise = h-w/2
        body = np.maximum(abs(across)-w/2, abs(self.z-c[2]-rise/2)-rise/2)
        head = np.sqrt(across**2+(self.z-c[2]-rise)**2)-w/2
        return np.maximum(np.minimum(body, head), abs(along)-length/2)

    def add(self, d, soft=0):
        if soft:
            t = np.clip(.5+.5*(d-self.f)/soft, 0, 1)
            self.f = (d*(1-t)+self.f*t-soft*t*(1-t)).astype("f")
        else:
            self.f = np.minimum(self.f, d)
        return self

    def cut(self, d):
        self.f = np.maximum(self.f, -d)
        return self

    def box(self, c, s, r=.06, soft=.05): return self.add(self._box(c, s, r), soft)
    def ball(self, c, r, soft=.05): return self.add(self._ball(c, r), soft)
    def drum(self, c, r, h, soft=.05): return self.add(self._drum(c, r, h), soft)
    def tube(self, a, b, r, r2=None, soft=.05): return self.add(self._tube(a, b, r, r2), soft)
    def hollow(self, c, s): return self.cut(self._box(c, s, .02))
    def hollow_ball(self, c, r): return self.cut(self._ball(c, r))
    def hollow_drum(self, c, r, h): return self.cut(self._drum(c, r, h))
    def arch(self, axis, c, w, h, length): return self.cut(self._arch(axis, c, w, h, length))

    def clip(self, c, s):
        self.f = np.maximum(self.f, self._box(c, s, .06)); return self

    def noise(self, step, amount):
        rng = np.random.default_rng(self.seed*97+int(step*100))
        n = [int(np.ptp(p)/step)+3 for p in (self.x, self.y, self.z)]
        v = rng.standard_normal(n).astype("f")
        for k, p in enumerate((self.x, self.y, self.z)):
            pos = (p.ravel()-self.lo[k])/step
            i = pos.astype(int); t = pos-i; t = t*t*(3-2*t)
            shape = [1, 1, 1]; shape[k] = -1
            t = t.reshape(shape).astype("f")
            v = np.take(v, i, k)*(1-t)+np.take(v, i+1, k)*t
        return v*amount

    def mesh(self, keep=.3, wobble=.016):
        f = self.f+self.noise(1.1, wobble)+self.noise(.38, wobble*.45)
        f[0], f[-1], f[:, 0], f[:, -1], f[:, :, 0], f[:, :, -1] = (1,)*6
        inside = f < 0
        corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        def at(a, c): return a[tuple(slice(o, n-1+o) for o, n in zip(c, a.shape))]
        total = sum(at(inside, c).astype("i1") for c in corner)
        cells = np.argwhere((total > 0) & (total < 8))
        ident = np.full(total.shape, -1, dtype="i"); ident[tuple(cells.T)] = np.arange(len(cells))
        pos = np.zeros((len(cells), 3)); weight = np.zeros(len(cells))
        for a in corner:
            for k in range(3):
                if a[k]: continue
                b = list(a); b[k] = 1
                u, v = f[tuple((cells+a).T)], f[tuple((cells+b).T)]
                hit = (u < 0) != (v < 0)
                t = np.where(hit, u/np.where(hit, u-v, 1), 0)
                p = np.repeat(np.array(a, dtype=float)[None], len(cells), 0); p[:, k] = t
                pos += p*hit[:, None]; weight += hit
        verts = (cells+pos/weight[:, None])*self.cell+self.lo
        faces = []
        for k in range(3):
            i, j = (k+1) % 3, (k+2) % 3
            s0 = [slice(1, -1)]*3; s1 = list(s0); s0[k] = slice(0, -1); s1[k] = slice(1, None)
            a, b = inside[tuple(s0)], inside[tuple(s1)]
            e = np.argwhere(a != b)
            up = a[tuple(e.T)]
            e = e+1; e[:, k] -= 1
            ring = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                q = e.copy(); q[:, i] -= u; q[:, j] -= v
                ring.append(ident[tuple(q.T)])
            ring = np.stack(ring, 1)
            ring[~up] = ring[~up][:, ::-1]
            faces.append(ring)
        me = bpy.data.meshes.new("clay")
        me.from_pydata(verts.tolist(), [], np.concatenate(faces).tolist())
        ob = bpy.data.objects.new("clay", me); bpy.context.scene.collection.objects.link(ob)
        mod = ob.modifiers.new("thin", "DECIMATE"); mod.ratio = keep
        done = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        return ob, done

    def pour(self, g, mat, keep=.3, bands=(), wobble=.016):
        """Put the surface in the current asset. A band is (material, test on centre and normal)."""
        import bmesh
        ob, me = self.mesh(keep, wobble)
        bm = bmesh.new(); bm.from_mesh(me)
        for _, cut, _ in bands:
            if cut is not None:
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, cut), plane_no=(0, 0, 1))
        g.solid = True
        for face in bm.faces:
            c, n = face.calc_center_median(), face.normal
            m = next((name for name, _, test in bands if test(c, n)), mat)
            g.face(m, [tuple(round(q, 4) for q in v.co) for v in face.verts])
        g.solid = False
        bm.free(); ob.to_mesh_clear(); old = ob.data
        bpy.data.objects.remove(ob); bpy.data.meshes.remove(old)


STONES = ("fieldstone", "fieldstone", "fieldstone_pale", "fieldstone_warm", "fieldstone_dark")


class Face(architecture.Wall):
    """One outer face of a wall, with stone, joinery and damage. Positive depth points out."""

    def __init__(self, g, origin, axis, width):
        super().__init__(g, origin, axis); self.width = width

    def stone(self, rng, x, z, w, h, out=.045, d=0, mat=None):
        gap, lip = .012, min(.035, h*.2)
        j = lambda k: rng.uniform(-k, k)
        base = [(x-w/2+gap, z-h/2+gap), (x+w/2-gap, z-h/2+gap), (x+w/2-gap, z+h/2-gap), (x-w/2+gap, z+h/2-gap)]
        e = out*rng.uniform(.55, 1.25)
        top = [(u+(lip if u < x else -lip)+j(lip*.5), v+(lip if v < z else -lip)+j(lip*.5)) for u, v in base]
        lo = [self.point(u+j(.008), d-.05, v+j(.008)) for u, v in base]
        hi = [self.point(u, d+e+j(.01), v) for u, v in top]
        mat = mat or rng.choice(STONES)
        self.g.closed([(mat, lo[::-1]), (mat, hi)]+[(mat, (lo[i-1], lo[i], hi[i], hi[i-1])) for i in range(4)])

    def rubble(self, x0, x1, z0, z1, seed=1, holes=(), d=0, test=None, top=None, size=1, out=.045):
        """Courses of field stone. Holes are (x, width, sill, head). A test keeps ragged patches."""
        rng = Random(seed); z = z0
        while z < z1-.05:
            h = min(rng.uniform(.17, .31)*size, z1-z)
            if z1-z-h < .1: h = z1-z
            spans = [(x0, x1)]
            for c, w, lo, hi in holes:
                if z+h > lo+.02 and z < hi-.02:
                    spans = [s for a, b in spans for s in ((a, min(b, c-w/2)), (max(a, c+w/2), b)) if s[1]-s[0] > .04]
            for a, b in spans:
                x = a
                while x < b-.01:
                    w = min(rng.uniform(.22, .56)*size, b-x)
                    if b-x-w < .16*size: w = b-x
                    c = x+w/2
                    if (test is None or test(c, z+h/2)) and (top is None or z+h*.6 < top(c)):
                        if h > .23 and w < .4 and rng.random() < .3:
                            self.stone(rng, c, z+h*.27, w, h*.54, out, d); self.stone(rng, c, z+h*.77, w, h*.46, out, d)
                        else:
                            self.stone(rng, c, z+h/2, w, h, out, d)
                    x += w
            z += h

    def patch(self, x, z, w, h, seed, d=.012):
        """Fallen limewash. Real stones show inside a torn edge."""
        rng = Random(seed); n = 22
        ring = []
        for i in range(n):
            a = i*tau/n; r = rng.uniform(.74, 1.06)
            ring.append((x+cos(a)*w/2*r, z+sin(a)*h/2*r))
        for i in range(n):
            self.face("mortar", (x, d, z), (*ring[i-1][:1], d, ring[i-1][1]), (ring[i][0], d, ring[i][1]))
        self.rubble(x-w*.4, x+w*.4, z-h*.42, z+h*.42, seed, d=d-.012, out=.022, size=.66,
                    test=lambda u, v: ((u-x)/w*2)**2+((v-z)/h*2)**2 < .74)

    def spout(self, x, z, seed=1, length=.55):
        self.g.cyl("terracotta", self.point(x, -.1, z+.03), self.point(x, length*.75, z-.05), .07, 10, .06)
        self.g.cyl("black", self.point(x, length*.75-.01, z-.05), self.point(x, length*.75+.004, z-.051), .043, 8)

    def leaf(self, x, z, w, h, mat, d=.05, studs=True):
        """Board door leaf with ledges and iron studs."""
        n = max(3, round(w/.17))
        for i in range(n):
            self.box(mat, x+w*((i+.5)/n-.5), d, z+h/2, w/n-.01, .045, h-(.02 if i % 2 else 0))
        for v in (.14, .5, .86):
            self.box(mat, x, d+.035, z+h*v, w-.05, .032, .12)
            if studs:
                for i in range(n):
                    u = x+w*((i+.5)/n-.5)
                    self.g.cyl("wire", self.point(u, d+.045, z+h*v), self.point(u, d+.066, z+h*v), .018, 6, .01)

    def frame(self, x, z, w, h, mat, d=-.27):
        w, h = w+.08, h+.05
        for s in (-1, 1): self.box(mat, x+s*(w/2-.045), d, z+h/2, .09, .12, h)
        self.box(mat, x, d, z+h-.05, w, .13, .1)

    def lattice(self, x, z, w, h, mat, d=-.27):
        self.frame(x, z, w, h, mat, d); self.box(mat, x, d, z+.04, w, .13, .08)
        for i in range(1, max(3, round(w/.16))): self.box(mat, x+w*(i/max(3, round(w/.16))-.5), d+.015, z+h/2, .032, .035, h-.1)
        for i in range(1, max(3, round(h/.2))): self.box(mat, x, d-.02, z+h*i/max(3, round(h/.2)), w-.1, .035, .032)

    def shutters(self, x, z, w, h, mat, d=.1, one=False):
        for s in ((-1,) if one else (-1, 1)): self.leaf(x+s*(w*.75+.04), z, w/2, h, mat, d, False)

    def lintel(self, x, z, w, d=.0, mat="wood_dark"):
        for i in range(2): self.g.cyl(mat, self.point(x-w/2-.22, d-.09-i*.17, z+.07), self.point(x+w/2+.22+.05*i, d-.09-i*.17, z+.07), .085, 7)

    def beams(self, z, count, span=None, out=.32, r=.075):
        """Roof beam ends sticking through the wall."""
        span = span or self.width-1
        rng = Random(count+int(z*10))
        for i in range(count):
            x = span*((i+.5)/count-.5)+rng.uniform(-.04, .04)
            self.g.cyl("wood_dark", self.point(x, -.2, z), self.point(x, out*rng.uniform(.7, 1.1), z+rng.uniform(-.02, .02)), r*rng.uniform(.85, 1.1), 8)

    def solid(self, holes, z0, z1, thick=.5):
        """Straight collision around the openings of this wall."""
        def put(a, b, lo, hi):
            if b-a > .01 and hi-lo > .01:
                size = (b-a, thick, hi-lo) if self.axis[0] else (thick, b-a, hi-lo)
                self.g.collider(self.point((a+b)/2, -thick/2, (lo+hi)/2), size)
        x = -self.width/2
        for c, w, lo, hi in sorted(holes):
            put(x, c-w/2, z0, z1); put(c-w/2, c+w/2, z0, lo); put(c-w/2, c+w/2, hi, z1); x = c+w/2
        put(x, self.width/2, z0, z1)


def faces(g, w, d, x=0, y=0):
    """South, north, west and east faces of a rectangle."""
    return (Face(g, (x, y-d/2), (1, 0), w), Face(g, (x, y+d/2), (-1, 0), w),
            Face(g, (x-w/2, y), (0, -1), d), Face(g, (x+w/2, y), (0, 1), d))


def masonry(g, f, holes, z0, z1, t=.5, seed=1, plaster=True, top=None, lintels=True):
    """Field stone outside, limewash inside. A top profile gives a broken wall."""
    def put(a, b, lo, hi):
        if b-a < .02 or hi-lo < .02: return
        f.box("mortar", (a+b)/2, -t/2, (lo+hi)/2, b-a, t-.02, hi-lo)
        size = (b-a, t, hi-lo) if f.axis[0] else (t, b-a, hi-lo); g.collider(f.point((a+b)/2, -t/2, (lo+hi)/2), size)
        if plaster: f.box("limewash_worn", (a+b)/2, -t-.012, (lo+hi)/2, b-a, .03, hi-lo)
    end = f.width/2
    if top:
        n = round(f.width/.3); rough = Random(seed+3)
        for i in range(n):
            a, b = -end+f.width*i/n, -end+f.width*(i+1)/n
            blocked = [h for h in holes if a < h[0]+h[1]/2-.02 and b > h[0]-h[1]/2+.02]
            hi = min(z1, top((a+b)/2))
            hi -= .1
            if blocked: put(a, b, z0, min(blocked[0][2], hi)); put(a, b, blocked[0][3], hi)
            else: put(a, b, z0, hi)
            if not blocked or hi > blocked[0][3]:
                for k in range(3):
                    x, y, z = f.point((a+b)/2+rough.uniform(-.1, .1), -t*(k+.5)/3, hi-.06+rough.uniform(-.05, .1)); boulder(g, rough, (x, y, z), rough.uniform(.12, .21))
    else:
        x = -end
        for c, w, lo, hi in sorted(holes):
            put(x, c-w/2, z0, z1); put(c-w/2, c+w/2, z0, lo); put(c-w/2, c+w/2, hi, z1); x = c+w/2
        put(x, end, z0, z1)
    f.rubble(-end+.02, end-.02, z0, z1, seed, holes, top=top)
    rng = Random(seed+5)
    for c, w, lo, hi in holes:
        for s in (-1, 1):
            z = lo; k = 0
            while z < hi-.03:
                h = min(rng.uniform(.24, .34), hi-z); b = (.34, .2)[k % 2]
                if top is None or z+h < top(c+s*(w/2+b/2)): f.box("fieldstone_pale", c+s*(w/2+b/2-.02), -.13, z+h/2, b, .4+rng.uniform(0, .03), h-.015)
                z += h; k += 1
        if lintels and (top is None or top(c) > hi+.2): f.lintel(c, hi, w, .05)
        if lo <= .01: f.box("fieldstone_pale", c, -t/2, -.04, w+.04, t+.1, .13)
        elif lo > z0+.1: f.box("fieldstone_pale", c, -.1, lo-.04, w+.3, .42, .09)


def quoins(g, w, d, z0, z1, x=0, y=0, seed=1, top=None):
    """Dressed corner stones, long and short in turn."""
    rng = Random(seed)
    for i, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        z, k = z0, i; hi = z1 if top is None else min(z1, top[i])
        while z < hi-.05:
            h = min(rng.uniform(.27, .38), hi-z); p, q = ((.52, .3), (.3, .52))[k % 2]
            g.box(rng.choice(("fieldstone_pale", "fieldstone")), (x+a*(w/2-p/2+.055), y+b*(d/2-q/2+.055), z+h/2), (p, q, h-.016), rng.uniform(-.8, .8)); z += h; k += 1


def steps(g, x, y, z, width, count, rise, run, seed=1, sides=(-1, 1), fill=.4):
    """Worn stone treads that climb to +Y, with stone cheeks. Returns the far edge and height."""
    rng = Random(seed)
    for i in range(count):
        v, h = y+(i+.5)*run, z+(i+1)*rise; lo = max(z-.1, h-rise-fill-.6)
        g.box("mortar", (x, v, (lo+h-.08)/2), (width-.1, run, h-.08-lo)); g.collider((x, v, (z+h)/2), (width, run, h-z))
        n = max(1, round(width/.75)); a = -width/2
        for k in range(n):
            b = width/2 if k == n-1 else -width/2+width*(k+1)/n+rng.uniform(-.1, .1)
            e = rng.uniform(-.012, .008); g.box(rng.choice(("fieldstone_pale", "fieldstone", "fieldstone_pale")), (x+(a+b)/2, v-.02, h-.05+e), (b-a-.014, run+.05, .1), rng.uniform(-.5, .5))
            g.box("fieldstone", (x+(a+b)/2, v-run/2+.045, h-.1-(rise-.1)/2), (b-a-.03, .08, rise-.09)); a = b
    top = lambda u: z+max(0, min(count, int((u)/run+.5)))*rise-.06
    for s in sides:
        f = Face(g, (x+s*width/2-s*.05, y+count*run/2), (0, s), count*run)
        f.rubble(-f.width/2, f.width/2, z, z+count*rise, seed+s, top=lambda u, s=s: top(s*u+f.width/2)-.02)
    return y+count*run, z+count*rise


def taper(g, k, z0=0):
    """Lean the current asset inwards with height."""
    g.current["verts"] = [(x*(1-k*max(0, z-z0)), y*(1-k*max(0, z-z0)), z) for x, y, z in g.current["verts"]]; g.index = {}


def lathe(g, mat, profile, center=(0, 0, 0), n=20, tilt=None, loop=False):
    """Turned vessel from (radius, height) pairs. The first and last point may be inside."""
    from mathutils import Matrix, Vector
    m = tilt or Matrix.Identity(3); c = Vector(center)
    ring = lambda r, z: [tuple(c+m@Vector((r*cos(i*tau/n), r*sin(i*tau/n), z))) for i in range(n)]
    rings = [ring(*p) for p in profile]; faces = [] if loop else [(mat, rings[0][::-1]), (mat, rings[-1])]
    if loop: rings.append(rings[0])
    faces += [(mat, (a[i-1], a[i], b[i], b[i-1])) for a, b in zip(rings, rings[1:]) for i in range(n)]
    g.closed(faces)


def boulder(g, rng, c, r, mat=None):
    """Loose angular stone."""
    mat = mat or rng.choice(STONES); n = 7
    ring = lambda k, z: [(c[0]+cos(i*tau/n+k)*r*rng.uniform(.75, 1.15), c[1]+sin(i*tau/n+k)*r*rng.uniform(.6, 1), c[2]+z*r*rng.uniform(.85, 1.15)) for i in range(n)]
    a, b, t = ring(0, 0), ring(.1, .55), [(c[0]+(x-c[0])*.55, c[1]+(y-c[1])*.55, z+r*.3) for x, y, z in ring(.1, .6)]
    g.closed([(mat, a[::-1]), (mat, t)]+[(mat, (p[i-1], p[i], q[i], q[i-1])) for p, q in ((a, b), (b, t)) for i in range(n)])


def beam(g, mat, a, b, w, h, up=(0, 0, 1)):
    """Sawn timber between two points, w across and h deep."""
    from geometry import cross, sub, unit
    d = unit(sub(b, a)); s = unit(cross(d, up)); u = cross(s, d)
    ends = [[tuple(p[k]+s[k]*i*w/2+u[k]*j*h/2 for k in range(3)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)]
    g.shift = ((a[0]*3.7+a[1]*1.9) % 1, (a[2]*5.3+a[0]) % 1)
    g.closed([(mat, ends[0][::-1]), (mat, ends[1])]+[(mat, (ends[0][i-1], ends[0][i], ends[1][i], ends[1][i-1])) for i in range(4)]); g.shift = (0, 0)


def curve(profile, k=3):
    """Round a turned profile, keep its first and last point."""
    p = [profile[0], *profile, profile[-1]]; out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(k):
            t = i/k; out.append(tuple(.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in (0, 1)))
    return out+[profile[-1]]

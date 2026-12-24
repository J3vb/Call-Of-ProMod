"""Broken brick walls, flaked plaster, torn floors and rubble.

A wall is a mask of half bricks (0.12 x 0.12 m), so every break follows the bond. Openings
use multiples of 0.12 m. Plaster is a thin sheet with a ragged outline on top of the brick."""
from math import cos, radians, sin
from random import Random

import numpy as np

import architecture
import snow

U = .12


class Face(architecture.Wall):
    """Wall plane with its own base height. d is outward, the wall body lies at d < 0."""
    def __init__(self, g, origin=(0, 0), axis=(1, 0), base=0):
        super().__init__(g, origin, axis)
        self.base = base

    def point(self, x, d, z):
        a, b, c = super().point(x, d, z)
        return a, b, c+self.base

    def block(self, x0, x1, z0, z1, thick, d=0):
        """Collision box in wall coordinates."""
        x, y, z = self.point((x0+x1)/2, d-thick/2, (z0+z1)/2)
        self.g.collider((x, y, z), (x1-x0, thick, z1-z0), self.yaw)


def rectangles(mask):
    """Cover the true cells with as few boxes as a greedy pass finds."""
    left = mask.copy()
    rows, cols = left.shape
    for r in range(rows):
        c = 0
        while c < cols:
            if not left[r, c]:
                c += 1
                continue
            w = 1
            while c+w < cols and left[r, c+w]:
                w += 1
            h = 1
            while r+h < rows and left[r+h, c:c+w].all():
                h += 1
            left[r:r+h, c:c+w] = False
            yield c, r, c+w, r+h
            c += w


def runs(line):
    edges = np.flatnonzero(np.diff(np.concatenate(([0], line.astype(np.int8), [0]))))
    return zip(edges[::2], edges[1::2])


class Panel:
    def __init__(self, face, length, height, thick, top=None, openings=(), holes=(), seed=0,
                 core="brick_red", chew=.3, arches=()):
        """openings: (centre x, sill z, width, height). holes: (x, z, radius).
        top(x) is the height that is left standing."""
        self.face, self.length, self.height, self.thick = face, length, height, thick
        self.openings, self.seed, self.core = openings, seed, core
        self.nx, self.nz = round(length/U), round(height/U)
        self.x0 = -self.nx*U/2
        keep = np.ones((self.nz, self.nx), bool)
        cut = np.zeros_like(keep)
        for r in range(self.nz):
            for c in range(self.nx):
                shift = 1-r % 2
                brick = (c+shift)//2
                x, z = self.x0+(brick*2-shift+1)*U, (r+.5)*U
                noise = chew*snow.hashed(brick, r, seed)*.5
                if top and z > top(x)+noise:
                    keep[r, c] = False
                for i, (a, b, radius) in enumerate(holes):
                    ring = radius*(1+.32*snow.rough(x*1.6, z*1.6, seed+i))
                    if (x-a)**2+(z-b)**2 < (ring+noise*.5)**2:
                        keep[r, c] = False
        for x, z, w, h in openings:
            i, j = round((x-w/2-self.x0)/U), round(z/U)
            cut[j:j+round(h/U), i:i+round(w/U)] = True
        for x, w, spring in arches:
            for r in range(round(spring/U), min(self.nz, round((spring+w/2)/U)+1)):
                reach = ((w/2)**2-((r+.5)*U-spring)**2)
                if reach > 0:
                    i, j = round((x-reach**.5-self.x0)/U), round((x+reach**.5-self.x0)/U)
                    cut[r, i:j] = True
        # Loose bricks without support fall down.
        keep &= ~cut
        for r in range(1, self.nz):
            for a, b in runs(keep[r]):
                if not (keep[r-1, a:b] | cut[r-1, a:b]).any():
                    keep[r, a:b] = False
        self.keep, self.cut = keep, cut
        self._core()

    def has(self, x, z):
        r, c = int(z/U), int((x-self.x0)/U)
        return 0 <= r < self.nz and 0 <= c < self.nx and bool(self.keep[r, c])

    def _core(self):
        f, t, k = self.face, self.thick, self.keep
        X = lambda c: self.x0+c*U
        for a, b, c, d in rectangles(k):
            x, z, u, v = X(a), b*U, X(c), d*U
            f.face(self.core, (x, 0, z), (u, 0, z), (u, 0, v), (x, 0, v))
            f.face(self.core, (u, -t, z), (x, -t, z), (x, -t, v), (u, -t, v))
        wide = np.pad(k, 1)
        for r in range(self.nz):
            for a, b in runs(k[r] & ~wide[r+2, 1:-1]):
                z = (r+1)*U
                f.face(self.core, (X(a), 0, z), (X(b), 0, z), (X(b), -t, z), (X(a), -t, z))
            for a, b in runs(k[r] & ~wide[r, 1:-1]):
                z = r*U
                f.face(self.core, (X(a), -t, z), (X(b), -t, z), (X(b), 0, z), (X(a), 0, z))
        for c in range(self.nx):
            for a, b in runs(k[:, c] & ~wide[1:-1, c]):
                x = X(c)
                f.face(self.core, (x, -t, a*U), (x, 0, a*U), (x, 0, b*U), (x, -t, b*U))
            for a, b in runs(k[:, c] & ~wide[1:-1, c+2]):
                x = X(c+1)
                f.face(self.core, (x, 0, a*U), (x, -t, a*U), (x, -t, b*U), (x, 0, b*U))

    def room(self, x, z):
        """Distance to the nearest break, in metres, up to one metre."""
        if not hasattr(self, "_room"):
            solid = np.pad(self.keep | self.cut, 9, mode="edge")
            dist = np.where(solid, 9, 0)
            for _ in range(9):
                near = dist.copy()
                for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
                    near = np.minimum(near, np.roll(dist, step, axis)+1)
                dist = near
            self._room = dist[9:-9, 9:-9]
        r = min(self.nz-1, max(0, int(z/U)))
        c = min(self.nx-1, max(0, int((x-self.x0)/U)))
        return self._room[r, c]*U

    def sheet(self, mat, field, z0=0, z1=None, x0=None, x1=None, back=False, lift=.03, base=0):
        """Thin layer where field(x, z) > 0, cut cleanly at openings and broken bricks."""
        z1 = self.height if z1 is None else z1
        x0 = self.x0 if x0 is None else x0
        x1 = -self.x0 if x1 is None else x1
        part = self.keep.copy()
        part[:round(z0/U)] = part[round(z1/U):] = False
        part[:, :round((x0-self.x0)/U)] = part[:, round((x1-self.x0)/U):] = False
        s = -1 if back else 1
        near = -self.thick if back else 0
        d, low = near+s*(base+lift), near+s*base
        X = lambda c: self.x0+c*U
        value = np.array([[field(X(c), r*U) for c in range(self.nx+1)] for r in range(self.nz+1)])
        inside = value > 0
        full = part & inside[:-1, :-1] & inside[1:, :-1] & inside[:-1, 1:] & inside[1:, 1:]
        some = part & ~full & (inside[:-1, :-1] | inside[1:, :-1] | inside[:-1, 1:] | inside[1:, 1:])
        put = lambda pts: self.face.face(mat, *(pts if not back else pts[::-1]))
        for a, b, c, e in rectangles(full):
            put([(X(a), d, b*U), (X(c), d, b*U), (X(c), d, e*U), (X(a), d, e*U)])
        for r, c in zip(*np.nonzero(some)):
            corners = [(c, r), (c+1, r), (c+1, r+1), (c, r+1)]
            shape, cuts = [], []
            for (i, j), (m, n) in zip(corners, corners[1:]+corners[:1]):
                a, b = value[j, i], value[n, m]
                if a > 0:
                    shape.append((X(i), d, j*U))
                if (a > 0) != (b > 0):
                    t = a/(a-b)
                    p = X(i+(m-i)*t), d, (j+(n-j)*t)*U
                    shape.append(p)
                    cuts.append((p, a > 0))
            if len(shape) > 2:
                put(shape)
            if len(cuts) == 2:
                (p, leaving), (q, _) = cuts
                if not leaving:
                    p, q = q, p
                put([p, (p[0], low, p[2]), (q[0], low, q[2]), q])
        blank = np.pad(part & (full | some), 1)
        for r, c in zip(*np.nonzero(full)):
            for dr, dc, p, q in ((-1, 0, (c, r), (c+1, r)), (1, 0, (c+1, r+1), (c, r+1)),
                                 (0, -1, (c, r+1), (c, r)), (0, 1, (c+1, r), (c+1, r+1))):
                if not blank[r+1+dr, c+1+dc]:
                    a, b = (X(p[0]), d, p[1]*U), (X(q[0]), d, q[1]*U)
                    put([a, (a[0], low, a[2]), (b[0], low, b[2]), b])

    def plaster(self, mat, wear=.35, margin=.22, back=False, **box):
        """Plaster that let go around breaks and in patches elsewhere."""
        s = self.seed+(50 if back else 0)
        def field(x, z):
            return min(1, (self.room(x, z)-margin)*2.4)+snow.rough(x*.62, z*.62, s)*1.25+.62-wear*1.6 \
                + snow.bump(x*4.1, z*4.1, s+3)*.17
        self.sheet(mat, field, back=back, **box)

    def soot(self, strength=1.0, share=1.0):
        """Smoke stains licking up from burnt windows."""
        for i, (x, z, w, h) in enumerate(self.openings):
            if abs(snow.hashed(i, 11, self.seed)) > share:
                continue
            force = strength*(.6+.4*abs(snow.hashed(i, 5, self.seed)))
            def field(a, b):
                v = (b-z-h)/(2.1*force)
                u = abs(a-x)/(w*(.62-.1*v))
                if v < 0:
                    return 1-u*1.1
                return 1.15-v*1.1-u**2*.8+snow.rough(a*3.2, b*.55, self.seed+i)*.75
            box = dict(x0=max(self.x0, x-w), x1=min(-self.x0, x+w), z0=max(0, z+h), z1=min(self.height, z+h+2.4))
            self.sheet("soot_light", field, base=.03, lift=.003, **box)
            self.sheet("soot", lambda a, b: field(a, b)-.42+.25*snow.bump(a*5, b*1.3, i), base=.033, lift=.003, **box)

    def band(self, mat, z, h, out, x0=None, x1=None, crown=None, frost=.05):
        """Moulding that stops where the wall is gone."""
        x0 = self.x0 if x0 is None else x0
        x1 = -self.x0 if x1 is None else x1
        n = max(1, round((x1-x0)/.36))
        up = np.array([self.has(x0+(x1-x0)*(i+.5)/n, min(self.height-.01, z+h/2)) for i in range(n)])
        for i, (a, b) in enumerate(runs(up)):
            u, v = x0+(x1-x0)*a/n, x0+(x1-x0)*b/n
            self.face.box(mat, (u+v)/2, out/2-.02, z+h/2, v-u, out+.04, h)
            if crown:
                self.face.box(crown, (u+v)/2, out/2+.01, z+h+.03, v-u+.05, out+.11, .06)
            if frost:
                snow.cap(self.face.g, self.face.point, u, v, .01, out+.03, z+h+(.06 if crown else 0),
                         frost, self.seed+i, over=.005)

    def snowline(self, thick=.09, deep=2):
        """Snow on every ledge the break left open to the sky."""
        above = np.zeros(self.nx, bool)
        for r in range(self.nz-1, -1, -1):
            bare = self.keep[r] & ~above
            if r+1 < self.nz:
                bare &= ~self.cut[r+1]
            for a, b in runs(bare):
                if b-a >= deep:
                    snow.cap(self.face.g, self.face.point, self.x0+a*U, self.x0+b*U, -self.thick, 0,
                             (r+1)*U, thick*min(1, .5+(b-a)*.12), self.seed+r)
            above |= self.keep[r]

    def collide(self, step=.72, low=0):
        """Few boxes: columns of the wall, split by openings, merged when equal."""
        k = self.keep
        cols = max(1, round(self.length/step))
        edges = [round(i*self.nx/cols) for i in range(cols+1)]
        for x, _, w, _ in self.openings:
            edges += [round((x-w/2-self.x0)/U), round((x+w/2-self.x0)/U)]
        edges = sorted({e for e in edges if 0 <= e <= self.nx})
        live = {}
        for a, b in zip(edges, edges[1:]):
            line = k[:, a:b].mean(axis=1) > .5
            now = {}
            for lo, hi in runs(line):
                if (hi-lo)*U < .2:
                    continue
                match = next((s for s in live if s[1] == lo and abs(s[2]-hi) <= 3), None)
                if match:
                    now[(match[0], lo, match[2])] = b
                else:
                    now[(a, lo, hi)] = b
            for key, end in live.items():
                if key not in now:
                    self._emit(key, end)
            live = now
        for key, end in live.items():
            self._emit(key, end)

    def _emit(self, key, end):
        a, lo, hi = key
        self.face.block(self.x0+a*U, self.x0+end*U, lo*U, hi*U, self.thick)


def chunk(g, mat, center, size, turn=(0, 0, 0)):
    """Box with any rotation, in degrees about X, Y and Z."""
    a, b, c = map(radians, turn)
    x, y, z = center
    pts = []
    for k in (-.5, .5):
        for i, j in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)):
            u, v, w = i*size[0], j*size[1], k*size[2]
            v, w = v*cos(a)-w*sin(a), v*sin(a)+w*cos(a)
            u, w = u*cos(b)+w*sin(b), -u*sin(b)+w*cos(b)
            u, v = u*cos(c)-v*sin(c), u*sin(c)+v*cos(c)
            pts.append((x+u, y+v, z+w))
    g.closed([(mat, [pts[i] for i in f]) for f in
              ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))])


def slab(g, r, center, size, turn, mat="brick_red", skin=None):
    """A fallen lump of wall with a toothed outline and maybe a side of plaster."""
    w, h, t = size
    a = radians(turn[2])
    tilt, roll = radians(turn[0]), radians(turn[1])
    def put(u, v, k):
        v, k = v*cos(tilt)-k*sin(tilt), v*sin(tilt)+k*cos(tilt)
        u, k = u*cos(roll)+k*sin(roll), -u*sin(roll)+k*cos(roll)
        return center[0]+u*cos(a)-v*sin(a), center[1]+u*sin(a)+v*cos(a), center[2]+k
    rows = max(2, round(h/.12))
    for i in range(rows):
        v0, v1 = -h/2+i*h/rows, -h/2+(i+1)*h/rows
        lo, hi = -w/2+r.uniform(0, w*.24), w/2-r.uniform(0, w*.24)
        for z0, z1, m, inset in ((-t/2, t/2, mat, 0), (t/2, t/2+.03, skin, r.uniform(.02, .16))):
            if not m:
                continue
            p = [put(u, v, z) for z in (z0, z1) for u, v in
                 ((lo+inset, v0), (hi-inset, v0), (hi-inset, v1), (lo+inset, v1))]
            g.closed([(m, [p[k] for k in f]) for f in
                      ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))])


def pile(g, center, rx, ry, height, seed, bricks=60, lumps=4, beams=3, frost=.5, skin="chalk", steel=2):
    """Collapsed masonry: a bumpy core, loose brick, lumps of wall, timber and snow on top."""
    r = Random(seed)
    x0, y0, z0 = center
    top = snow.heap(g, center, rx, ry, height, seed, "gravel", 10, 44, .22, .55, .9)
    def somewhere(reach=.93):
        a, q = r.uniform(0, 6.283), reach*r.random()**.55
        return x0+rx*q*cos(a), y0+ry*q*sin(a)
    for _ in range(bricks):
        x, y = somewhere(1.12)
        s = r.choice((1, 1, .5))
        chunk(g, r.choice(("brick_red", "brick_red", "brick_dark", "cement", skin)),
              (x, y, max(z0, top(x, y))+.03), (.25*s, .12, .07),
              (r.gauss(0, 22), r.gauss(0, 22), r.uniform(0, 180)))
    for _ in range(lumps):
        x, y = somewhere(.8)
        w = r.uniform(.5, 1.25)*min(1, .45+height*.5)
        slab(g, r, (x, y, top(x, y)+.07), (w, w*r.uniform(.6, .95), .26),
             (r.uniform(-32, 32), r.uniform(-26, 26), r.uniform(0, 360)), "brick_red", r.choice((skin, None, skin)))
    for _ in range(beams):
        x, y = somewhere(.6)
        long = r.uniform(1.3, 2.7)*min(1, .4+height*.5)
        chunk(g, r.choice(("wood_dark", "charred")), (x, y, top(x, y)+long*.12), (long, .15, .19),
              (r.uniform(-20, 20), r.uniform(-38, 14), r.uniform(0, 360)))
    for _ in range(steel):
        x, y = somewhere(.75)
        a, h = r.uniform(0, 6.283), r.uniform(.5, 1.05)*min(1, .4+height*.5)
        z = top(x, y)-.05
        g.tube("rusty", [(x, y, z), (x+.1*cos(a), y+.1*sin(a), z+h*.6), (x+.42*cos(a), y+.42*sin(a), z+h),
                        (x+.75*cos(a), y+.75*sin(a), z+h*.8)], .014, 5)
    if frost:
        snow.dusting(g, top, x0-rx*.95, x0+rx*.95, y0-ry*.95, y0+ry*.95, frost, .075, seed+31)
    return top


def pile_blocks(g, center, rx, ry, height, steps=3):
    """Stacked collision boxes that follow a heap closely enough to climb it."""
    for i in range(steps):
        lo, hi = i/steps, (i+1)/steps
        q = 1-(lo+hi)/2*.86-.06
        g.collider((center[0], center[1], center[2]+height*(lo+hi)/2*.94),
                   (rx*1.5*q, ry*1.5*q, height*.94/steps))


def floor(g, x0, x1, y0, y1, z, solid, seed=0, boards="boards", joists=True, ceiling="chalk", frost=True):
    """Timber floor on joists. solid(x, y) > 0 is what is left of it."""
    r = Random(seed)
    def spans(a, b, test):
        n = max(2, round((b-a)/.12))
        flags = np.array([test(a+(b-a)*(i+.5)/n) > 0 for i in range(n)])
        return [(a+(b-a)*i/n, a+(b-a)*j/n) for i, j in runs(flags)]
    n = max(1, round((y1-y0)/.19))
    w = (y1-y0)/n
    for i in range(n):
        y = y0+(i+.5)*w
        for a, b in spans(x0, x1, lambda x: solid(x, y)):
            a += 0 if a <= x0+.01 else r.uniform(-.2, .16)
            b += 0 if b >= x1-.01 else r.uniform(-.16, .2)
            if b-a > .1:
                g.box(boards, ((a+b)/2, y, z-.02), (b-a, w-.012, .04))
    if joists:
        n = max(2, round((x1-x0)/.66))
        for i in range(n+1):
            x = x0+.1+(x1-x0-.2)*i/n
            for a, b in spans(y0, y1, lambda y: solid(x, y)):
                a -= 0 if a <= y0+.01 else r.uniform(.05, .55)
                b += 0 if b >= y1-.01 else r.uniform(.05, .55)
                g.box("wood_dark", (x, (a+b)/2, z-.14), (.11, b-a, .2))
    step = .4
    nx, ny = max(1, round((x1-x0)/step)), max(1, round((y1-y0)/step))
    grid = np.zeros((ny, nx), bool)
    for j in range(ny):
        for i in range(nx):
            x, y = x0+(i+.5)*(x1-x0)/nx, y0+(j+.5)*(y1-y0)/ny
            grid[j, i] = solid(x, y) > .3+.25*snow.hashed(i, j, seed)
    dx, dy = (x1-x0)/nx, (y1-y0)/ny
    for a, b, c, d in rectangles(grid):
        lo, hi = (x0+a*dx, y0+b*dy), (x0+c*dx, y0+d*dy)
        if ceiling:
            g.box(ceiling, ((lo[0]+hi[0])/2, (lo[1]+hi[1])/2, z-.255), (hi[0]-lo[0], hi[1]-lo[1], .03))
        g.collider(((lo[0]+hi[0])/2, (lo[1]+hi[1])/2, z-.13), (hi[0]-lo[0], hi[1]-lo[1], .26))
    if frost:
        def lie(x, y):
            s = min(solid(x, y), solid(x+.15, y), solid(x-.15, y), solid(x, y+.15), solid(x, y-.15))
            return z if s > 0 else z-9
        snow_patch(g, lie, x0, x1, y0, y1, z, seed)


def snow_patch(g, lie, x0, x1, y0, y1, z, seed, amount=.5, step=.24):
    nx, ny = round((x1-x0)/step), round((y1-y0)/step)
    if nx < 1 or ny < 1:
        return
    def spot(i, j):
        x, y = x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny
        q = snow.rough(x*.75, y*.75, seed+61)*1.6+amount*2-1 if lie(x, y) > z-1 else -1
        return (x, y, z+.07*max(-.3, min(1, q*1.5))), q
    grid = [[spot(i, j) for i in range(nx+1)] for j in range(ny+1)]
    for j in range(ny):
        for i in range(nx):
            cell = grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]
            if min(c[1] for c in cell) > -.6 and max(c[1] for c in cell) > 0:
                g.face("snow", [c[0] for c in cell])


def window(p, x, z, w, h, r, style="broken", trim="stone", sill=True, frost=True):
    """Stone surround and a casement frame, as far as the wall around it still stands."""
    f, t = p.face, p.thick
    left, right = p.has(x-w/2-.1, z+h*.5), p.has(x+w/2+.1, z+h*.5)
    top = p.has(x-w/2-.1, z+h+.05) and p.has(x+w/2+.1, z+h+.05) and p.has(x, z+h+.05)
    for s, ok in ((-1, left), (1, right)):
        if ok and trim:
            f.box(trim, x+s*(w/2+.075), .03, z+h/2, .15, .1, h)
        if ok:
            f.box("wood_dark", x+s*(w/2-.03), -.16, z+h/2, .06, .1, h)
    if top:
        if trim:
            f.box(trim, x, .04, z+h+.1, w+.44, .14, .2)
            f.box(trim, x, .07, z+h+.23, w+.56, .22, .07)
            if frost:
                snow.cap(f.g, f.point, x-w/2-.27, x+w/2+.27, 0, .18, z+h+.262, .05, p.seed+round(x*9+z), over=0)
        f.box("wood_dark", x, -.16, z+h-.03, w-.1, .1, .06)
    if sill and p.has(x, z-.06):
        f.box(trim or "cement", x, .05, z-.045, w+.34, .24, .09)
        if frost:
            snow.cap(f.g, f.point, x-w/2-.16, x+w/2+.16, -.12, .15, z, .07, p.seed+round(x*7+z*3), over=0)
    if not (left and right and top):
        return
    if style == "boards":
        n = round(h/.17)
        for i in range(n):
            if r.random() < .86:
                a = r.uniform(-.018, .018)
                f.box(r.choice(("wood", "silt", "wood_dark")), x+r.uniform(-.03, .03), .075, z+(i+.5)*h/n+a,
                      w+.18, .035, h/n-.02)
        return
    bar = lambda a, b, c, e: f.box("frame", (a+b)/2, -.16, (c+e)/2, b-a, .05 if b-a > e-c else .04, e-c)
    if style in ("broken", "frame"):
        bar(x-w/2+.06, x+w/2-.06, z+h*.68-.03, z+h*.68+.03)
        bar(x-.035, x+.035, z, z+h)
        for s in (-1, 1):
            if r.random() < .72:
                c = x+s*w*.25
                bar(c-w*.2, c+w*.2, z+h*.34-.018, z+h*.34+.018)
            if style == "broken" and r.random() < .7:
                shard(p, r, x+s*w*.245, z+r.choice((0, h*.35, h*.7))+.02, w*.42, h*.29)


def shard(p, r, x, z, w, h):
    """What is left of a pane: glass teeth along the edge of the frame."""
    side = r.choice((-1, 1))
    pts = [(x-side*w/2, z)]
    for i in range(5):
        pts.append((x-side*w/2+side*w*(1-i/4)*r.uniform(.45, 1), z+h*i/4*r.uniform(.8, 1)))
    pts.append((x-side*w/2, z+h))
    p.face.face("dustyglass", *[(a, -.155, b) for a, b in pts])


def quoins(g, x, y, sx, sy, panels, base, z0, mat="stone", out=.06):
    """Corner stones, long and short in turn, up to the height both walls still have.
    sx and sy point away from the building. panels: [(panel, x along that panel)]."""
    n, h = 0, .36
    low = min(p.height for p, _ in panels)
    while z0+(n+1)*h <= low+.01 and all(p.has(a, z0+(n+.9)*h) for p, a in panels):
        l, k = (.72, .48) if n % 2 else (.48, .72)
        z = base+z0+(n+.5)*h
        g.box(mat, (x+sx*out-sx*l/2, y+sy*out-sy*k/2, z), (l, k, h-.025))
        n += 1
    return z0+n*h


def rebar(g, r, x, y, z, direction, count, spread, long=.6):
    """Bent reinforcement sticking out of torn concrete."""
    c, s = direction
    for i in range(count):
        o = (i/(max(1, count-1))-.5)*spread
        a, b = x-s*o, y+c*o
        l = long*r.uniform(.45, 1.2)
        dz, dy = r.uniform(-.28, .16), r.uniform(-.2, .2)
        g.tube("rusty", [(a-.06*c, b-.06*s, z), (a+l*.45*c, b+l*.45*s, z+dz*.2),
                        (a+l*c-s*dy, b+l*s+c*dy, z+dz)], .011, 5)

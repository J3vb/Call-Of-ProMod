"""Shared shapes and colours of the harbour set. Metres, ground at zero, long side along X."""
from math import atan2, ceil, cos, degrees, hypot, pi, sin, tan, tau

import geometry

PREFIX = "Haven_"
COLOURS = {
    # The first group has the values of our Crash map, so both kits look alike side by side.
    "plaster": ("aea891", "plaster", 4), "sand": ("b9b59f", "plaster", 3), "brick": ("938f81", "brick", 4.8),
    "cement": ("898882", "plaster", 3), "chalk": ("d1cdb5", "plaster", 4), "wood": ("806c57", "wood", 1.7),
    "wire": ("292928", "plain", 1), "olive": ("686852", "metal", 2), "teal": ("567173", "metal", 2),
    "red": ("814638", "cloth", 1.6), "silt": ("897761", "wood", 2), "dustyglass": ("776f61", "glass", 2),
    "autoglass": ("52605f", "glass", 1.55), "tinplate": ("c5c6b7", "metal", 1.3), "binsteel": ("77786b", "metal", 1.3),
    "oxblood": ("632f29", "metal", 1.3), "drumblue": ("36455f", "metal", 1.3), "indicator": ("b67936", "metal", 1.3),
    "pine": ("b79972", "wood", 1.65),
    # Harbour colours.
    "quay": ("93938b", "plaster", 5), "tar": ("5b5b57", "plaster", 6), "kiln": ("87594a", "brick", 1.9),
    "box_red": ("7d4537", "metal", 2.6), "box_blue": ("46596a", "metal", 2.6), "box_green": ("50624f", "metal", 2.6),
    "box_ochre": ("9b8250", "metal", 2.6), "box_grey": ("90938a", "metal", 2.6), "box_rust": ("75472f", "metal", 1.8),
    "safety": ("ab8a3a", "metal", 1.8), "crane": ("4f6d74", "metal", 3), "galv": ("9a9d98", "metal", 2.2),
    "truck_white": ("b9b8a9", "paint", 1.3), "truck_green": ("4c6a5b", "paint", 1.3), "burnt": ("3f3930", "metal", 1.3),
    "jute": ("9a835d", "cloth", .9), "poly": ("c9c9bd", "cloth", 1.2), "card": ("a38260", "cloth", 1.4),
    "rope": ("9b8c69", "cloth", .4), "lampglass": ("dcd9c4", "plain", 1), "sheet": ("8f958f", "metal", 3),
}
# Trim lies a hair proud of the surface it is set into, so two materials never share one plane.
PROUD = .0012
LEVEL = {**dict.fromkeys(("silt", "cement", "tinplate", "card", "black"), 1),
         **dict.fromkeys(("teal", "tar", "drumblue", "wood_dark", "safety", "oxblood"), 2),
         **dict.fromkeys(("galv", "wire"), 3)}
GLYPHS = {  # Strokes on a grid of two by four.
    "A": "00-04 04-24 24-20 02-22", "C": "24-04 04-00 00-20", "D": "00-04 14-23 23-21 21-10",
    "E": "24-04 04-00 00-20 02-12", "H": "00-04 20-24 02-22", "I": "10-14", "K": "00-04 24-02 02-20",
    "L": "04-00 00-20", "N": "00-04 04-20 20-24", "O": "00-04 04-24 24-20 20-00", "P": "00-04 04-24 24-22 22-02",
    "R": "00-04 04-24 24-22 22-02 12-20", "S": "24-04 04-02 02-22 22-20 20-00", "T": "04-24 10-14",
    "V": "04-10 10-24", "0": "00-04 04-24 24-20 20-00", "1": "03-14 14-10", "2": "04-24 24-22 22-02 02-00 00-20",
    "3": "04-24 24-20 20-00 02-22", "4": "04-02 02-22 24-20", "5": "24-04 04-02 02-22 22-20 20-00",
    "6": "24-04 04-00 00-20 20-22 22-02", "7": "04-24 24-10", "8": "00-04 04-24 24-20 20-00 02-22",
    "9": "20-24 24-04 04-02 02-22", "-": "02-22", " ": "",
}


class Harbour(geometry.Kit):
    def __init__(self):
        super().__init__()
        for name, (color, kind, scale) in COLOURS.items():
            self.materials[name] = ("#"+color, kind, scale)

    def asset(self, name, group=None):
        self.group = group or self.group
        super().asset(PREFIX+name)
        self.layout.pop()

    def put(self, name, x, y, z=0, yaw=0):
        self.instance(PREFIX+name, (x, y, z), yaw)

    def box(self, mat, center, size, yaw=0):
        grow = 2*PROUD*LEVEL.get(mat, 0)
        super().box(mat, center, tuple(c+grow for c in size), yaw)

    def mass(self, mat, center, size, yaw=0):
        self.box(mat, center, size, yaw)
        self.collider(center, size, yaw)

    def strut(self, mat, a, b, w, h=None, shift=(0, 0)):
        """Rectangular bar between two points. Shift moves it sideways and up."""
        h = h or w
        d = geometry.unit(geometry.sub(b, a))
        s = geometry.unit(geometry.cross((0, 0, 1) if abs(d[2]) < .999 else (0, 1, 0), d))
        u = geometry.cross(d, s)
        ends = [[tuple(p[k]+s[k]*(shift[0]+i*w/2)+u[k]*(shift[1]+j*h/2) for k in range(3))
                 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)]
        lo, hi = ends
        self.closed([(mat, lo[::-1]), (mat, hi)] + [(mat, (lo[i-1], lo[i], hi[i], hi[i-1])) for i in range(4)])

    def ibeam(self, mat, a, b, w=.2, h=.3):
        t = max(.018, h*.08)
        self.strut(mat, a, b, t, h-2*t)
        for s in (-1, 1):
            self.strut(mat, a, b, w, t, (0, s*(h-t)/2))

    def prism(self, mat, profile, half, bevel=.05, y=0):
        """Side view in X and Z, given a width. The edges along the sides are chamfered."""
        cx = sum(p[0] for p in profile)/len(profile)
        cz = sum(p[1] for p in profile)/len(profile)
        span = max(max(abs(p[0]-cx), abs(p[1]-cz)) for p in profile)
        k = 1-bevel/span
        small = [(cx+(px-cx)*k, cz+(pz-cz)*k) for px, pz in profile]
        rows = [[(px, y+s, pz) for px, pz in ring] for ring, s in
                ((small, -half), (profile, bevel-half), (profile, half-bevel), (small, half))]
        faces = [(mat, rows[0][::-1]), (mat, rows[-1])]
        for a, b in zip(rows, rows[1:]):
            faces += [(mat, (a[i-1], a[i], b[i], b[i-1])) for i in range(len(profile))]
        self.closed(faces)

    def lathe(self, mats, profile, at=(0, 0, 0), axis="z", n=24):
        """Turn (radius, height) pairs around an axis. One material, or one per band."""
        if isinstance(mats, str):
            mats = [mats]*(len(profile)-1)

        def point(r, h, i):
            u, v = r*cos(tau*i/n), r*sin(tau*i/n)
            x, y, z = {"z": (u, v, h), "x": (h, u, v), "y": (v, h, u)}[axis]
            return at[0]+x, at[1]+y, at[2]+z

        rings = [[point(r, h, i) for i in range(n)] for r, h in profile]
        faces = []
        for (r, _), ring, mat, turn in ((profile[0], rings[0], mats[0], -1), (profile[-1], rings[-1], mats[-1], 1)):
            if r > 1e-6 and profile[0] != profile[-1]:
                faces.append((mat, ring[::turn]))
        for (r0, _), (r1, _), a, b, mat in zip(profile, profile[1:], rings, rings[1:], mats):
            for i in range(n):
                if r0 <= 1e-6 and r1 <= 1e-6:
                    continue
                if r0 <= 1e-6:
                    faces.append((mat, (a[0], b[i], b[i-1])))
                elif r1 <= 1e-6:
                    faces.append((mat, (a[i-1], a[i], b[0])))
                else:
                    faces.append((mat, (a[i-1], a[i], b[i], b[i-1])))
        # The order of the bands decides the side, so orient the whole shell once.
        self.closed([(m, f) for m, f in faces])

    def round_collider(self, x, y, r, z0, z1, k=4):
        """Overlapping boxes that together form a regular polygon."""
        for i in range(k):
            self.collider((x, y, (z0+z1)/2), (2*r, 2*r*tan(pi/(4*k)) if k > 1 else 2*r, z1-z0), 180*i/k)
            if k > 1:
                self.collider((x, y, (z0+z1)/2), (2*r, 2*r*tan(pi/(4*k)), z1-z0), 180*(i+.5)/k)

    def ribbed(self, mat, point, x0, x1, z0, z1, pitch=.28, depth=.036):
        """Folded sheet with vertical ribs. Point maps (across, outward, height)."""
        n = max(1, round((x1-x0)/pitch))
        p = (x1-x0)/n
        shape = ((0, 0), (.36, 0), (.5, 1), (.86, 1), (1, 0))
        for i in range(n):
            for (a, d), (b, e) in zip(shape, shape[1:]):
                u, v = x0+(i+a)*p, x0+(i+b)*p
                self.face(mat, [point(u, d*depth, z0), point(v, e*depth, z0), point(v, e*depth, z1), point(u, d*depth, z1)])

    def truss(self, mat, a, b, w, h, bays, w2=None, h2=None, r=.045, chord=.12):
        """Lattice boom along X with four chords. It may taper towards the end."""
        w2, h2 = w2 or w, h2 or h
        def node(t, i, j):
            c = [p+(q-p)*t for p, q in zip(a, b)]
            return c[0], c[1]+i*(w+(w2-w)*t)/2, c[2]+j*(h+(h2-h)*t)/2
        corner = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for i, j in corner:
            self.strut(mat, node(0, i, j), node(1, i, j), chord)
        for k in range(bays):
            t, u = k/bays, (k+1)/bays
            for m in range(4):
                p, q = corner[m-1], corner[m]
                if k % 2:
                    p, q = q, p
                self.cyl(mat, node(t, *p), node(u, *q), r, 6)
                self.cyl(mat, node(t, *p), node(t, *q), r, 6)
        for m in range(4):
            self.cyl(mat, node(1, *corner[m-1]), node(1, *corner[m]), r, 6)

    def wheel(self, x, y, r, w, hub="galv", z=None, n=28):
        """Tyre with a dished rim, axle along Y."""
        z = r if z is None else z
        half = [(.17, .34), (.32, .34), (.36, .2), (.54, .2), (.6, .47), (.64, .5), (.9, .5), (.97, .44), (1, .33)]
        profile = [(0, -.34*w)] + [(a*r, -b*w) for a, b in half] + [(a*r, b*w) for a, b in half[::-1]] + [(0, .34*w)]
        one = [hub]*5 + ["black"]*4
        self.lathe(one+["black"]+one[::-1], profile, (x, y, z), "y", n)
        for s in (-1, 1):
            for i in range(8):
                a = i*tau/8
                c = (x+.27*r*cos(a), y+s*.34*w, z+.27*r*sin(a))
                self.cyl("wire", c, (c[0], c[1]+s*.022, c[2]), .034*r+.004, 6)

    def hose(self, mat, points, r, n=8, loop=False):
        """Bent tube with shared joints. A loop closes on itself."""
        rows = []
        for i, p in enumerate(points):
            a = points[i-1] if i or loop else p
            b = points[(i+1) % len(points)] if i < len(points)-1 or loop else p
            d = geometry.unit(geometry.sub(b, a))
            s = geometry.unit(geometry.cross((0, 0, 1) if abs(d[2]) < .95 else (0, 1, 0), d))
            u = geometry.cross(d, s)
            rows.append([tuple(p[k]+r*(s[k]*cos(tau*j/n)+u[k]*sin(tau*j/n)) for k in range(3)) for j in range(n)])
        faces = [] if loop else [(mat, rows[0][::-1]), (mat, rows[-1])]
        for a, b in zip(rows, rows[1:]+rows[:1] if loop else rows[1:]):
            faces += [(mat, (a[j-1], a[j], b[j], b[j-1])) for j in range(n)]
        self.closed(faces)

    def text(self, mat, words, point, height, stroke=None):
        """Stencilled strokes. Point maps (across, height) and the text is centred."""
        unit = height/4
        s = stroke or unit*.56
        width = len(words)*2.9*unit-.9*unit
        for k, char in enumerate(words):
            for part in GLYPHS[char].split():
                (x0, y0), (x1, y1) = ((int(c) for c in p) for p in part.split("-"))
                ox = -width/2+k*2.9*unit
                a, b = (ox+x0*unit, y0*unit), (ox+x1*unit, y1*unit)
                length = hypot(b[0]-a[0], b[1]-a[1])
                # Bridges between the strokes, as on a real stencil.
                dx, dy = (b[0]-a[0])/length*s/2, (b[1]-a[1])/length*s/2
                gap = min(1.2, .4*length/s)
                ex, ey = gap*dx, gap*dy
                self.face(mat, [point(u, v) for u, v in
                                ((a[0]+ex+dy, a[1]+ey-dx), (b[0]-ex+dy, b[1]-ey-dx),
                                 (b[0]-ex-dy, b[1]-ey+dx), (a[0]+ex-dy, a[1]+ey+dx))])

    def rail(self, points, mat="safety", h=1.06, gap=1.3, solid=True):
        """Handrail with posts, a knee bar and a kick plate."""
        for k, (a, b) in enumerate(zip(points, points[1:])):
            size = hypot(b[0]-a[0], b[1]-a[1])
            n = max(1, ceil(size/gap))
            for i in range(1 if k else 0, n+1):
                x, y, z = (p+(q-p)*i/n for p, q in zip(a, b))
                self.box(mat, (x, y, z+h/2), (.045, .045, h))
            for z in (h, h*.53):
                self.cyl(mat, (*a[:2], a[2]+z), (*b[:2], b[2]+z), .024, 8)
            self.strut(mat, (*a[:2], a[2]+.06), (*b[:2], b[2]+.06), .012, .11)
            if solid and abs(a[2]-b[2]) < .01:
                self.collider(((a[0]+b[0])/2, (a[1]+b[1])/2, a[2]+h/2), (size, .06, h),
                              degrees(atan2(b[1]-a[1], b[0]-a[0])))

    def flight(self, x, y, z, steps, width, rise=.2, run=.28, mat="galv", rails=(-1, 1)):
        """Open steel steps climbing towards +X."""
        for i in range(steps):
            c = (x+(i+.5)*run, y, z+(i+1)*rise-.02)
            self.box(mat, c, (run+.02, width, .04))
            for k in range(5):
                self.box("wire", (c[0]+(k-2)*run*.18, y, c[2]+.0215), (.014, width-.06, .003))
            self.collider((c[0], y, c[2]-.08), (run, width, .2))
        a, b = (x, z+rise*.5), (x+steps*run, z+steps*rise)
        for s in (-1, 1):
            self.strut("safety", (a[0], y+s*width/2, a[1]), (b[0], y+s*width/2, b[1]-.1), .05, .24)
        for s in rails:
            self.rail([(a[0]+.1, y+s*width/2, a[1]+.12), (b[0], y+s*width/2, b[1])], solid=False)

    def ladder(self, x, y, z0, z1, mat="safety", facing=-1, cage=False):
        for s in (-1, 1):
            self.box(mat, (x+s*.23, y, (z0+z1)/2), (.045, .045, z1-z0))
        for i in range(int((z1-z0)/.3)):
            self.cyl(mat, (x-.23, y, z0+.2+i*.3), (x+.23, y, z0+.2+i*.3), .016, 8)
        if cage:
            for i in range(int((z1-z0-2.3)/.75)+1):
                z = z0+2.3+i*.75
                self.tube(mat, [(x+.36*cos(pi*j/8), y+facing*.62*sin(pi*j/8), z) for j in range(9)], .016, 5)
            for j in (2, 4, 6):
                p = (x+.36*cos(pi*j/8), y+facing*.62*sin(pi*j/8))
                self.cyl(mat, (*p, z0+2.3), (*p, z1), .013, 5)

    def wall(self, w, mat, x0, x1, z0, z1, cuts=(), thick=.3, inner=None):
        """Wall panel with rectangular openings (centre, sill, width, height)."""
        marks = sorted({x0, x1, *(v for x, _, a, _ in cuts for v in (x-a/2, x+a/2))})
        for a, b in zip(marks, marks[1:]):
            mid, floor = (a+b)/2, z0
            holes = sorted((s, s+h) for x, s, width, h in cuts if abs(mid-x) < width/2)
            for lo, hi in (*holes, (z1, z1)):
                if lo-floor > .001:
                    c = w.point(mid, -thick/2, (floor+lo)/2)
                    w.box(mat, mid, -thick/2, (floor+lo)/2, b-a, thick, lo-floor)
                    self.collider(c, (b-a, thick, lo-floor), w.yaw)
                    if inner:
                        w.face(inner, (a, -thick-.004, floor), (b, -thick-.004, floor), (b, -thick-.004, lo), (a, -thick-.004, lo))
                floor = hi

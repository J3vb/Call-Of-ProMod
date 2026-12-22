"""Local metre-space geometry for both Blender and Unreal. The yard faces north (+Y)."""
from math import cos, sin, tau, radians, sqrt
from itertools import pairwise

# Separate boards get their own stretch of grain.
BOARDS = {"wood", "wood_dark", "pine", "bark"}


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k-z*j, z*i-x*k, x*j-y*i


def sub(a, b):
    return tuple(i-j for i, j in zip(a, b))


def unit(v):
    size = sqrt(sum(i*i for i in v))
    return tuple(i/size for i in v)


class Kit:
    def __init__(self):
        self.parts, self.materials, self.layout = {}, {}, []
        self.group = "Yard"
        self.mat("ground", "#b8a88d", "ground", 32)
        self.mat("sky", "#ffe4b9", "sky", 1)
        for name, color, kind, scale in (
            ("plaster", "b6a48a", "plaster", 4), ("ochre", "b49369", "plaster", 5),
            ("chalk", "d6c9ae", "plaster", 4), ("cement", "a39781", "plaster", 3),
            ("brick", "b2a289", "brick", 4.8), ("sand", "c7b394", "plaster", 3),
            ("metal", "69675e", "metal", 1.8), ("olive", "79735c", "metal", 2),
            ("rust", "845438", "metal", 1.5), ("teal", "65867f", "metal", 2),
            ("wood", "a6865f", "wood", 1.7), ("wood_dark", "624b39", "wood", 2),
            ("glass", "3b4141", "glass", 2), ("black", "242323", "plain", 1),
            ("cream", "e2d4b8", "cloth", 1.5), ("red", "ab5742", "cloth", 1.6),
            ("blue", "467588", "cloth", 1.6), ("tarp", "939fcd", "tarp", 2.7),
            ("rubber", "2e2a25", "plain", 1), ("frond", "525236", "cloth", 1.2),
            ("leaf", "7c7941", "cloth", 1), ("bark", "6c5034", "wood", 1),
            ("wire", "494339", "plain", 1), ("paper", "d6c7a6", "plain", 1)
        ):
            self.mat(name, "#"+color, kind, scale)

    def mat(self, name, color, kind="plaster", scale=3):
        spec = (color, kind, scale)
        if name in self.materials and self.materials[name] != spec:
            raise ValueError(f"Material conflict: {name}")
        self.materials[name] = spec
        return name

    def asset(self, name, location=(0, 0, 0), yaw=0):
        if name in self.parts:
            raise ValueError(f"Duplicate part: {name}")
        self.parts[name] = self.current = dict(verts=[], faces=[], slots=[], ids=[], uv=[], boxes=[], shell=[],
                                               group=self.group)
        self.index = {}
        self.shift = (0, 0)
        self.solid = False
        self.instance(name, location, yaw)

    def instance(self, name, location, yaw=0):
        assert name in self.parts
        self.layout.append((name, location, yaw))

    def collider(self, center, size, yaw=0):
        self.current["boxes"].append((center, size, yaw))

    def face(self, mat, points, uv=None):
        data = self.current
        coords = list(map(tuple, points))
        if uv is None:
            a, b, c = coords[:3]
            normal = cross(sub(b, a), sub(c, a))
            d = max(range(3), key=lambda k: abs(normal[k]))
            scale = self.materials[mat][2]
            s, t = self.shift
            uv = [(p[1 if d == 0 else 0]/scale+.5+s, p[1 if d == 2 else 2]/scale+.5+t) for p in coords]
        face = []
        for v in coords:
            if v not in self.index:
                self.index[v] = len(data["verts"])
                data["verts"].append(v)
            face.append(self.index[v])
        if len(set(face)) < len(face):
            return
        data["faces"].append(face)
        data["uv"].extend(uv)
        if mat not in data["slots"]:
            data["slots"].append(mat)
        data["ids"].append(data["slots"].index(mat))
        data["shell"].append(self.solid)

    def closed(self, faces):
        """Add a watertight primitive with every face turned outward."""
        volume = 0
        for _, points in faces:
            for b, c in pairwise(points[1:]):
                n = cross(sub(b, points[0]), sub(c, points[0]))
                volume += sum(i*(j-k) for i, j, k in zip(n, points[0], faces[0][1][0]))
        self.solid = True
        for mat, points in faces:
            self.face(mat, points if volume >= 0 else points[::-1])
        self.solid = False

    def box(self, mat, center, size, yaw=0):
        x, y, z = center
        a, b, c = (i*.5 for i in size)
        u, v = cos(radians(yaw)), sin(radians(yaw))
        corners = [(x+i*u-j*v, y+i*v+j*u, z+k) for k in (-c, c)
                   for i, j in ((-a,-b), (a,-b), (a,b), (-a,b))]
        if mat in BOARDS:
            seed = 127.1*x + 311.7*y + 74.7*z
            self.shift = (seed % 1, seed*1.618 % 1)
        self.closed([(mat, [corners[i] for i in f]) for f in
                     ((0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7))])
        self.shift = (0, 0)

    def cyl(self, mat, start, end, radius, n=10, r2=None):
        if tuple(start) == tuple(end):
            return
        w = unit(sub(end, start))
        a = unit(cross((0,0,1) if abs(w[2]) < .98 else (0,1,0), w))
        b = cross(w, a)
        def ring(p, r):
            return [tuple(x+r*(u*cos(tau*i/n)+v*sin(tau*i/n)) for x,u,v in zip(p,a,b)) for i in range(n)]
        lo, hi = ring(start, radius), ring(end, radius if r2 is None else r2)
        faces = [(mat, lo[::-1]), (mat, hi)]
        for i in range(n):
            faces.append((mat, (lo[i-1], lo[i], hi[i]) if r2 == 0 else (lo[i-1], lo[i], hi[i], hi[i-1])))
        self.closed(faces)

    def tube(self, mat, points, radius, n=8):
        for a,b in pairwise(points):
            self.cyl(mat, a, b, radius, n)

    def ball(self, mat, center, radii, n=10):
        x,y,z = center
        a,b,c = radii
        steps = max(3, n//2)
        faces = []
        for j in range(1, steps):
            t = tau*(j/steps-.5)/2
            hi = [(x+a*cos(tau*i/n)*cos(t), y+b*sin(tau*i/n)*cos(t), z+c*sin(t)) for i in range(n)]
            for i in range(n):
                if j == 1:
                    faces.append((mat, ((x,y,z-c), hi[i], hi[i-1])))
                else:
                    faces.append((mat, (lo[i-1],lo[i],hi[i],hi[i-1])))
                if j == steps-1:
                    faces.append((mat, (hi[i-1], hi[i], (x,y,z+c))))
            lo = hi
        self.closed(faces)

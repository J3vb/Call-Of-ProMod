"""Hard-surface modelling for the service weapons: contours, booleans, bevels. Centimetres.

Every part is a closed solid. A part carries one finish from surface.py and one bone.
Side contours are (x, z) points. A third value rounds that corner with the given radius.
"""

from math import acos, atan2, cos, pi, radians, sin, tan, tau

import bmesh
import bpy
from mathutils import Matrix, Vector

AXES = {"x": 0, "y": 1, "z": 2}


def rounded(points, step=.35):
    """Replace corners that carry a radius with arcs."""
    out = []
    n = len(points)
    for i, point in enumerate(points):
        p = Vector(point[:2])
        r = point[2] if len(point) > 2 else 0
        if not r:
            out.append(tuple(p))
            continue
        a = Vector(points[i - 1][:2]) - p
        b = Vector(points[(i + 1) % n][:2]) - p
        la, lb = a.length, b.length
        a.normalize()
        b.normalize()
        angle = acos(max(-1, min(1, a.dot(b))))
        if angle > pi - .02:
            out.append(tuple(p))
            continue
        cut = min(r / tan(angle / 2), la * .49, lb * .49)
        r = cut * tan(angle / 2)
        centre = p + (a + b).normalized() * (r / sin(angle / 2))
        s, e = p + a * cut - centre, p + b * cut - centre
        start = atan2(s.y, s.x)
        sweep = (atan2(e.y, e.x) - start + pi) % tau - pi
        count = max(2, min(12, round(abs(sweep) / max(.16, min(.5, step * .35 / max(r, .05))))))
        for k in range(count + 1):
            t = start + sweep * k / count
            out.append((centre.x + r * cos(t), centre.y + r * sin(t)))
    return out


def curve(points, steps=6):
    """A smooth line through the points, for magazines and stocks."""
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        for k in range(steps):
            t = k / steps
            out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - w) * t * t + (3 * q - p - 3 * r + w) * t ** 3)
                             for p, q, r, w in zip(a, b, c, d)))
    return out + [tuple(points[-1])]


def ring(n, r, squash=1, turn=0):
    return [(r * cos(tau * (i + turn) / n), squash * r * sin(tau * (i + turn) / n)) for i in range(n)]


class Sheet:
    """Maps a side drawing (u right, v down) to gun space through (drawing, centimetre) stops.

    More than two stops stretch a section, for example to keep the pump under the support hand.
    """

    def __init__(self, across, up):
        self.across, self.up = sorted(across), sorted(up)

    @staticmethod
    def _at(stops, value):
        for (a, p), (b, q) in zip(stops, stops[1:]):
            if value <= b or (b, q) == stops[-1]:
                return p + (value - a) * (q - p) / (b - a)

    def X(self, u):
        return self._at(self.across, u)

    def Z(self, v):
        return self._at(self.up, v)

    def P(self, u, v, r=None):
        p = self.X(u), self.Z(v)
        return p if r is None else (*p, r)

    def L(self, *points):
        return [self.P(*p) for p in points]


def spread(obj, loose, back=False):
    """Stand loose reload parts clear of the weapon and of each other for the bake."""
    names = {g.index: g.name for g in obj.vertex_groups}
    moves = {key: (0, 40 + 12 * i, 0) for i, key in enumerate(loose)}
    if back:
        moves = {key: tuple(a - b for a, b in zip(loose[key], moves[key])) for key in loose}
    for vert in obj.data.vertices if loose else ():
        move = moves.get(names[vert.groups[0].group])
        if move:
            vert.co = [a + b for a, b in zip(vert.co, move)]
    obj.data.update()


def park(obj, loose):
    """After spread: hide the loose parts inside the weapon."""
    spread(obj, loose, back=True)


class Gun:
    def __init__(self, name):
        self.name = name
        self.parts = []

    # Building blocks. They return a Blender object that later calls can cut or join.
    def _solid(self, verts, faces):
        mesh = bpy.data.meshes.new("part")
        mesh.from_pydata(verts, [], faces)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if any(not e.is_manifold for e in bm.edges):
            raise ValueError(f"{self.name}: open solid")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new("part", mesh)
        bpy.context.collection.objects.link(obj)
        return obj

    def extrude(self, points, a, b, axis="y", step=.35):
        """Extrude a contour along an axis from a to b."""
        pts = rounded(points, step)
        k = AXES[axis]
        verts = []
        for d in (a, b):
            for p in pts:
                v = list(p)
                v.insert(k, d)
                verts.append(v)
        n = len(pts)
        faces = [tuple(range(n)), tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return self._solid(verts, faces)

    def plate(self, points, width, y=0, step=.35):
        return self.extrude(points, y - width / 2, y + width / 2, "y", step)

    def box(self, centre, size, rot=(0, 0, 0)):
        x, y, z = (s / 2 for s in size)
        verts = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        obj = self._solid(verts, faces)
        self.move(obj, centre, rot)
        return obj

    def lathe(self, profile, centre=(0, 0, 0), n=32, rot=(0, 0, 0), squash=1):
        """Turn (along, radius) stations around X. Zero radius closes to a point."""
        verts, rings = [], []
        for x, r in profile:
            if r < 1e-4:
                rings.append([len(verts)])
                verts.append((x, 0, 0))
            else:
                rings.append(list(range(len(verts), len(verts) + n)))
                verts.extend((x, u, v) for u, v in ring(n, r, squash))
        faces = []
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                face = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                face = list(dict.fromkeys(face))
                if len(face) > 2:
                    faces.append(face)
        for end in (rings[0], rings[-1]):
            if len(end) > 1:
                faces.append(end)
        obj = self._solid(verts, faces)
        self.move(obj, centre, rot)
        return obj

    def rail(self, x0, x1, top, y=0, width=2.1, height=.95, turn=0, axis=7, pitch=1.0):
        """Accessory rail with cross slots. top is measured from the bore line, turn rolls it around that line."""
        w = width / 2
        section = [(-w * .72, top - height), (-w * .72, top - .52), (-w, top - .28), (-w, top - .18), (-w * .8, top),
                   (w * .8, top), (w, top - .18), (w, top - .28), (w * .72, top - .52), (w * .72, top - height)]
        obj = self.extrude(section, x0, x1, "x")
        count = max(1, int((x1 - x0 - .4) / pitch))
        first = (x0 + x1) / 2 - (count - 1) * pitch / 2
        self.cut(obj, *[self.box((first + i * pitch, 0, top), (pitch * .5, width * 2, .56)) for i in range(count)])
        return self.move(obj, (0, y, axis), (turn, 0, 0))

    def pipe(self, stations, inner, centre=(0, 0, 0), n=32, rot=(0, 0, 0), depth=None):
        """A turned tube with an open bore from its front face."""
        obj = self.lathe(stations, centre, n, rot)
        front = stations[-1][0]
        back = stations[0][0] - 1 if depth is None else front - depth
        return self.cut(obj, self.lathe([(back, inner), (front + 1, inner)], centre, max(12, n // 2), rot))

    def rod(self, a, b, r, n=20, r2=None):
        a, b = Vector(a), Vector(b)
        obj = self.lathe([(0, r), ((b - a).length, r if r2 is None else r2)], n=n)
        obj.data.transform(Matrix.Translation(a) @ (b - a).to_track_quat('X', 'Z').to_matrix().to_4x4())
        return obj

    def tube(self, path, r, n=20):
        """A round bar along a smooth (x, y, z) path, in one piece."""
        path = [Vector(p) for p in path]
        verts, side = [], None
        for i, p in enumerate(path):
            way = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            # Carry the frame along, so that the skin does not twist.
            side = (way.orthogonal() if side is None else side - way * side.dot(way)).normalized()
            up = way.cross(side)
            verts += [tuple(p + side * a + up * b) for a, b in ring(n, r)]
        last = len(verts) - n
        faces = [tuple(range(n)), tuple(range(last, last + n))]
        faces += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for k in range(0, last, n) for i in range(n)]
        return self._solid(verts, faces)

    def loft(self, sections, axis="x"):
        """Skin equal-length closed sections: (along, [(a, b), ...])."""
        k = AXES[axis]
        verts = []
        n = len(sections[0][1])
        for d, pts in sections:
            for p in pts:
                v = list(p)
                v.insert(k, d)
                verts.append(v)
        faces = [tuple(range(n)), tuple(range(len(verts) - n, len(verts)))]
        for s in range(len(sections) - 1):
            faces += [(s * n + i, s * n + (i + 1) % n, (s + 1) * n + (i + 1) % n, (s + 1) * n + i) for i in range(n)]
        return self._solid(verts, faces)

    def pill(self, along, ca, cb, ra, rb, power=2.6, n=28):
        """A rounded-box section for loft: superellipse with half sizes ra and rb."""
        pts = []
        for i in range(n):
            t = tau * i / n
            u, v = cos(t), sin(t)
            pts.append((ca + ra * abs(u) ** (2 / power) * (1 if u >= 0 else -1),
                        cb + rb * abs(v) ** (2 / power) * (1 if v >= 0 else -1)))
        return along, pts

    def bar(self, path, width, thick, y=0, step=.35):
        """Flat strip bent along an (x, z) path."""
        pts = [Vector(p) for p in self._arc(path, step)]
        left, right = [], []
        for i, p in enumerate(pts):
            a = (p - pts[i - 1]).normalized() if i else None
            b = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else None
            d = ((a or b) + (b or a)).normalized()
            k = thick / 2 / max(.4, d.dot(a or b))
            normal = Vector((-d.y, d.x)) * k
            left.append(tuple(p + normal))
            right.append(tuple(p - normal))
        n = len(pts)
        verts = []
        for side in (y - width / 2, y + width / 2):
            verts += [(x, side, z) for x, z in left] + [(x, side, z) for x, z in right]
        m = 2 * n
        faces = []
        for i in range(n - 1):
            faces += [(i, i + 1, n + i + 1, n + i), (m + i, m + i + 1, m + n + i + 1, m + n + i),
                      (i, i + 1, m + i + 1, m + i), (n + i, n + i + 1, m + n + i + 1, m + n + i)]
        for i in (0, n - 1):
            faces.append((i, n + i, m + n + i, m + i))
        return self._solid(verts, faces)

    @staticmethod
    def _arc(path, step):
        if len(path) < 3:
            return [p[:2] for p in path]
        inner = rounded(path, step)
        # rounded() treats the path as closed. End points carry no radius, so they stay in place.
        return inner

    # Operations.
    def move(self, obj, offset, rot=(0, 0, 0)):
        turn = Matrix.Identity(4)
        for axis, angle in zip("XYZ", rot):
            turn = Matrix.Rotation(radians(angle), 4, axis) @ turn
        obj.data.transform(Matrix.Translation(offset) @ turn)
        return obj

    def mirror(self, obj):
        """A copy on the other side of the gun."""
        twin = obj.copy()
        twin.data = obj.data.copy()
        bpy.context.collection.objects.link(twin)
        twin.data.transform(Matrix.Diagonal((1, -1, 1, 1)))
        twin.data.flip_normals()
        return twin

    def _boolean(self, obj, others, operation):
        for other in others:
            mod = obj.modifiers.new("b", 'BOOLEAN')
            mod.operation = operation
            mod.solver = 'EXACT'
            mod.object = other
        self._apply(obj)
        for other in others:
            bpy.data.objects.remove(other)
        if not obj.data.polygons:
            raise ValueError(f"{self.name}: a boolean removed the whole part")
        return obj

    def cut(self, obj, *others):
        return self._boolean(obj, others, 'DIFFERENCE')

    def join(self, obj, *others):
        return self._boolean(obj, others, 'UNION')

    def meet(self, obj, *others):
        return self._boolean(obj, others, 'INTERSECT')

    @staticmethod
    def _apply(obj):
        graph = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
        obj.modifiers.clear()
        old = obj.data
        obj.data = mesh
        bpy.data.meshes.remove(old)

    def soften(self, obj, radius=.7, faces=5000, voxel=.16):
        """Round every edge like a moulded stock. For shapes whose corners are too tight for a bevel.

        Cut afterwards. add() brings the dense result back to about this many triangles.
        """
        mod = obj.modifiers.new("v", 'REMESH')
        mod.mode = 'VOXEL'
        mod.voxel_size = voxel
        self._apply(obj)
        mod = obj.modifiers.new("s", 'SMOOTH')
        mod.factor = .5
        mod.iterations = max(1, round(2 * (radius / voxel) ** 2))
        self._apply(obj)
        obj["faces"] = faces
        return obj

    def add(self, obj, finish, bone="root", bevel=.05, segments=2, angle=28):
        """Round the edges and keep the part."""
        if "faces" in obj:
            mod = obj.modifiers.new("d", 'DECIMATE')
            mod.ratio = min(1, obj["faces"] / sum(len(f.vertices) - 2 for f in obj.data.polygons))
            self._apply(obj)
            self.parts.append((obj, finish, bone))
            return obj
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002)
        bmesh.ops.dissolve_limit(bm, angle_limit=radians(.8), verts=bm.verts, edges=bm.edges)
        bm.to_mesh(obj.data)
        bm.free()
        if bevel:
            mod = obj.modifiers.new("e", 'BEVEL')
            mod.width = bevel
            mod.segments = segments
            mod.limit_method = 'ANGLE'
            mod.angle_limit = radians(angle)
            mod.use_clamp_overlap = True
            mod.miter_outer = 'MITER_ARC'
            self._apply(obj)
        self.parts.append((obj, finish, bone))
        return obj

    def pin(self, x, z, side, y, r=.3, finish="worn", bone="root", slot=False):
        """Flush pin or screw head on one side (side is -1 or 1, y the surface distance)."""
        obj = self.lathe([(-.2, r), (.05, r), (.09, r * .8)], n=20)
        if slot:
            self.cut(obj, self.box((.1, 0, 0), (.1, r * 3, r * .32)))
        obj.data.transform(Matrix.Translation((x, side * y, z)) @ Matrix.Rotation(side * pi / 2, 4, 'Z'))
        return self.add(obj, finish, bone, bevel=0)

    def cartridge(self, case, nose, place, bone):
        """Brass case and copper bullet from two lathe outlines, base at the given place, bullet forward."""
        shell = self.lathe(case, place, 24)
        self.cut(shell, self.lathe([(-.1, .255), (.02, .255)], place, 16))
        self.add(shell, "brass", bone, bevel=0)
        self.add(self.lathe([(.0, .24), (.018, .24), (.03, .2)], place, 16), "satin", bone, bevel=0)
        self.add(self.lathe(nose, place, 20), "copper", bone, bevel=0)

    def assemble(self):
        """Join the parts into one triangulated mesh. Returns the object and the finish list."""
        finishes = []
        bones = {}
        for obj, finish, bone in self.parts:
            if finish not in finishes:
                finishes.append(finish)
                bpy.data.materials.get(finish) or bpy.data.materials.new(finish)
            obj.data.materials.clear()
            obj.data.materials.append(bpy.data.materials[finish])
            for face in obj.data.polygons:
                face.material_index = 0
                face.use_smooth = True
            group = obj.vertex_groups.new(name=bone)
            group.add(range(len(obj.data.vertices)), 1, 'REPLACE')
            bones[bone] = bones.get(bone, 0) + 1
        objects = [p[0] for p in self.parts]
        with bpy.context.temp_override(active_object=objects[0], object=objects[0],
                                       selected_objects=objects, selected_editable_objects=objects):
            bpy.ops.object.join()
        obj = objects[0]
        obj.name = obj.data.name = "SKM_" + self.name
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.dissolve_degenerate(bm, dist=.0008, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
        bm.normal_update()
        for edge in bm.edges:
            edge.smooth = edge.is_manifold and edge.calc_face_angle(0) < radians(40)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.validate()
        mod = obj.modifiers.new("n", 'WEIGHTED_NORMAL')
        mod.keep_sharp = True
        mod.weight = 60
        self._apply(obj)
        return obj

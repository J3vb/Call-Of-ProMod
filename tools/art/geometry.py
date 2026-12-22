"""Centimetre mesh authoring primitives and trim atlas projection for Blender."""

from collections import defaultdict
from itertools import product
from math import copysign, cos, pi, radians, sin, tau

import bmesh
import bpy
from mathutils import Euler, Vector

import cloth
import wardrobe
from distance import reduce_panels

SURFACES = (
    "wool", "twill", "webbing", "canvas",
    "leather", "glove", "rubber", "lens",
    "walnut", "scarf", "steel", "edge",
    "polymer", "tan", "brass", "black",
    # Painted per outfit. The shared atlas has no tile for these.
    "skin", "hair", "eye",
)
STAND_IN = SURFACES.index("tan")


def place(vertices, center, rot):
    transform = Euler(tuple(map(radians, rot))).to_matrix()
    return [transform @ Vector(v) + Vector(center) for v in vertices]


def _bands(count, n, caps=True):
    faces = []
    for i in range(count - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    if caps:
        faces.extend([tuple(reversed(range(n))), tuple(range((count - 1) * n, count * n))])
    return faces


def bounds(vertices):
    return [(min(axis), max(axis)) for axis in zip(*vertices)]


class Geometry:
    def __init__(self, reduced=False, kit=None):
        self.reduced = reduced
        self.kit = kit
        self.dye = {}
        # A painter returns a colour per vertex and wins over the dye.
        self.paint = None
        # Surface and painter for bare hands. Gloves are the default.
        self.hands = self.skin = None
        self.rolled = False
        # Name of an alternative headgear, see factions.HEADS.
        self.headgear = None
        # Extra width of the trousers, as a share of the fitted cut.
        self.loose = 0
        self.parts = defaultdict(list)

    def part(self, group, bone):
        self.group, self.bone = group, bone

    def mesh(self, mat, verts, faces, smooth=False, ring_size=None):
        verts = [tuple(v) for v in verts]
        faces = list(faces)
        if self.reduced:
            verts, faces, ring_size = reduce_panels(verts, faces, smooth, ring_size)
        self.parts[self.group].append((verts, faces, self.bone, SURFACES.index(mat), smooth, ring_size,
                                       self.paint or self.dye.get(mat, wardrobe.UNDYED)))

    def loft(self, mat, axis, sections, n=16, power=1.0):
        vertices = []
        for along, ca, cb, ra, rb in sections:
            for j in range(n):
                u, v = cos(tau * j / n), sin(tau * j / n)
                pair = [ca + ra * copysign(abs(u)**power, u),
                        cb + rb * copysign(abs(v)**power, v)]
                pair.insert("xyz".index(axis), along)
                vertices.append(pair)
        self.mesh(mat, vertices, _bands(len(sections), n), True, ring_size=n)

    def oval(self, mat, center, radii, n=16, rings=10, rot=(0, 0, 0)):
        x, y, z = radii
        verts = []
        for i in range(1, rings):
            angle = pi * (i / rings - .5)
            for j in range(n):
                verts.append((x * cos(angle) * cos(tau * j / n),
                              y * cos(angle) * sin(tau * j / n), z * sin(angle)))
        end = len(verts)
        verts.extend([(0, 0, -z), (0, 0, z)])
        faces = _bands(rings - 1, n, False)
        for j in range(n):
            k = (j + 1) % n
            faces.extend([(end, k, j), (end + 1, end - n + j, end - n + k)])
        self.mesh(mat, place(verts, center, rot), faces, True)

    def rod(self, mat, a, b, radius, n=12, end_radius=None):
        axis = (Vector(b) - Vector(a)).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        verts = []
        for center, r in [(a, radius), (b, radius if end_radius is None else end_radius)]:
            for j in range(n):
                angle = tau * j / n
                verts.append(Vector(center) + r * (cos(angle) * u + sin(angle) * v))
        self.mesh(mat, verts, _bands(2, n), True)

    def box(self, mat, center, size, bevel=0, rot=(0, 0, 0)):
        half = [s * .5 for s in size]
        bevel = max(0, min(bevel, min(half) * .85))
        corners = list(product((-1, 1), repeat=3))
        verts, faces = [], []
        lookup = {}
        for corner in corners:
            for axis in range(3 if bevel else 1):
                lookup[corner, axis] = len(verts)
                verts.append([s * (r if k == axis else r - bevel)
                              for k, (s, r) in enumerate(zip(corner, half))])
            if bevel:
                faces.append([lookup[corner, k] for k in range(3)])
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            def corner(a, b, c):
                return tuple({i: a, j: b, k: c}[d] for d in range(3))
            for s in (-1, 1):
                faces.append([lookup[corner(a, b, s), k if bevel else 0]
                              for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
            if bevel:
                for a, b in product((-1, 1), repeat=2):
                    faces.append([lookup[corner(a, b, c), d]
                                  for c, d in ((1, i), (1, j), (-1, j), (-1, i))])
        self.mesh(mat, place(verts, center, rot), faces)

    def bind(self, group, name, rig, material):
        """One section per module. Keep overlaps intentional inside each trim tile."""
        verts, faces, weights, patches, dyes = [], [], [], [], []
        operator = name.startswith("SKM_Field")
        for vertices, polygons, bind, surface, smooth, ring, dye in self.parts[group]:
            offset = len(verts)
            verts.extend(vertices)
            layout = None
            if operator and ring and SURFACES[surface] in cloth.TEXTILES:
                layout = cloth.unwrap(vertices, ring, offset)
            patch = surface, bounds(vertices), smooth, layout
            patches.extend([patch] * len(vertices))
            dyes.extend(dye(*v)[:3] if callable(dye) else dye for v in vertices)
            faces.extend([tuple(i + offset for i in f) for f in polygons])
            weights.extend(bind(*v) if callable(bind) else {bind: 1.0} for v in vertices)

        data = bpy.data.meshes.new(name)
        data.from_pydata(verts, [], faces)
        if data.validate(verbose=True):
            raise ValueError(f"{name} needed automatic mesh repair")
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        for edge in bm.edges:
            if not edge.is_manifold:
                raise ValueError(f"{name} open seam near {edge.verts[0].co}")
            edge.smooth = edge.calc_face_angle(0) < radians(44)
        bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method='BEAUTY')
        bm.normal_update()
        uv = bm.loops.layers.uv.new("FieldTrim")
        for face in bm.faces:
            surface, extents, smooth, layout = patches[face.verts[0].index]
            panel = cloth.panel_uv(face, layout) if layout else None
            face.smooth = smooth
            # Keep longitudinal wood grain along X. Each projection is injective
            # within a triangle, even on non-planar garment folds.
            normal = face.normal
            drop = max(range(3), key=lambda k: abs(normal[k]))
            a, b = [axis for axis in range(3) if axis != drop]
            width = max(extents[a][1] - extents[a][0], 12)
            height = max(extents[b][1] - extents[b][0], 12)
            for i, loop in enumerate(face.loops):
                if panel:
                    u, v = panel[i]
                else:
                    p = loop.vert.co
                    u = (p[a] - extents[a][0]) / width
                    v = (p[b] - extents[b][0]) / height
                tile = surface if surface < 16 else STAND_IN
                loop[uv].uv = ((tile % 4 + .02 + .96 * u) / 4,
                               (3 - tile // 4 + .02 + .96 * v) / 4)
        bm.to_mesh(data)
        bm.free()
        data.update()
        if operator:
            cloth.shade_folds(data, [SURFACES[p[0]] for p in patches], dyes)
        obj = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(obj)
        obj.parent = rig
        obj.modifiers.new("Skin", "ARMATURE").object = rig
        data.materials.append(material)
        groups = {}
        for i, binding in enumerate(weights):
            for key, value in binding.items():
                if key not in rig.data.bones:
                    raise ValueError(f"{name} refers to missing bone {key}")
                if key not in groups:
                    groups[key] = obj.vertex_groups.new(name=key)
                if value > 0:
                    groups[key].add([i], value, 'REPLACE')
        return obj

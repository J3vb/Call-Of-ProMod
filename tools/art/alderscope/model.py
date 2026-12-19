"""Build the separate Field optic. Run in Blender from the repository root."""

from math import cos, radians, sin, tau
from pathlib import Path
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build
from geometry import Geometry, SURFACES, bounds

ROOT = HERE.parents[2]
ART = Path(os.getenv("FIELD_ART", ROOT / "ArtSource")).resolve()
DEST = ART / "Weapons" / "AlderScope"
AXIS = 15.2
NAME = "SM_AlderScope"


def shape():
    # One closed skin. Each station names the trim that leads to the next.
    # The slope on the front lip changes the silhouette in both profiles.
    g = Geometry()
    g.part("Scope", "Hood and cup")
    sections = [
        (-7.16, 1.81, "black"), (-7.82, 1.94, "edge"),
        (-7.86, 2.06, "rubber"), (-7.83, 2.44, "rubber"),
        (-7.56, 2.63, "rubber"), (-6.22, 2.63, "brass"),
        (-6.07, 2.56, "steel"), (-2.32, 2.56, "edge"),
        (-2.22, 2.50, "black"), (-1.20, 2.50, "steel"),
        (0.50, 1.61, "steel"), (17.7, 1.61, "steel"),
        (22.05, 2.94, "black"), (22.65, 2.94, "brass"),
        (22.81, 2.94, "steel"), (23.12, 3.17, "steel"),
        (27.51, 3.17, "edge", .39), (27.70, 3.05, "black", .39),
        (27.70, 2.76, "black", .39), (25.62, 2.63, "black"),
        (25.48, 2.46, "lens"),
    ]
    n = 28
    verts, faces, trims = [], [], []
    for i, (x, radius, tile, *tilt) in enumerate(sections):
        for j in range(n):
            angle = tau * j / n
            h = radius * sin(angle)
            verts.append((x + (tilt[0] * h if tilt else 0), radius * cos(angle), AXIS + h))
            if i + 1 < len(sections):
                a, b = i * n + j, i * n + (j + 1) % n
                faces.append((a, b, b + n, a + n))
                trims.append(tile)
    for i, x in ((0, -7.33), (len(sections) - 1, 25.76)):
        middle = len(verts)
        verts.append((x, 0, AXIS))
        for j in range(n):
            faces.append((middle, i * n + j, i * n + (j + 1) % n))
            trims.append("lens")
    g.mesh("steel", verts, faces, True)

    # Paired raked saddles leave a window for the original sight silhouette.
    for x, u, base in ((4.8, 5.32, 8.50), (18.71, 16.34, 8.01)):
        g.part("Scope", "Rear saddle" if x < u else "Fore saddle")
        g.loft("black", "z", [
            (base, x, 0, 1.05, 1.31), (9.74, x, 0, 1.19, 1.52),
            (10.13, x, 0, 1.10, 1.52), (12.68, u, 0, .74, 1.04),
            (14.47, u, 0, 1.12, 1.65)
        ], n=8, power=.46)
        g.loft("black", "x", [(u + dx, 0, AXIS, r, r) for dx, r in (
            (-1.08, 1.85), (-.88, 2.05), (.88, 2.05), (1.08, 1.85)
        )], n=14, power=.8)
        for side in (-1, 1):
            g.rod("steel", (x, side * 1.29, 9.48), (x, side * 1.60, 9.48), .43, 6)
            g.box("steel", (u, side * 1.87, AXIS - .41), (1.77, .48, 1.21))
            g.rod("edge", (u, side * 2.08, AXIS - .4), (u, side * 2.23, AXIS - .4), .35, 6)

    g.part("Scope", "Crown")
    g.box("black", (10.45, 0, AXIS), (4.38, 3.69, 3.82), .56)
    g.rod("brass", (10.45, 0, 17), (10.45, 0, 17.38), 1.43, 16)
    g.loft("steel", "z", [(h, 10.45, 0, r, r) for h, r in (
        (17.28, 1.54), (17.55, 1.91), (18.48, 1.91), (18.63, 1.7)
    )], n=16)
    g.rod("black", (10.45, 0, 18.59), (10.45, 0, 18.74), 1.34, 16)
    for dx in (-.29, .29):
        g.box("brass", (10.45 + dx, 0, 18.74), (.21, 1.48, .07), rot=(0, 0, -25))
    for i in range(12):
        t = i * tau / 12
        g.box("black", (10.45 + 1.89 * cos(t), 1.89 * sin(t), 18.02),
              (.15, .41, .83), rot=(0, 0, i * 30))
    g.part("Scope", "Cheeks")
    g.rod("steel", (10.45, -1.73, AXIS), (10.45, -2.72, AXIS), 1.42, 12, 1.23)
    g.rod("black", (10.45, -2.68, AXIS), (10.45, -2.84, AXIS), .95, 12)
    g.rod("steel", (10.45, 1.74, AXIS), (10.45, 2.05, AXIS), 1.32, 8)
    for side, depth in ((-1, 2.84), (1, 2.05)):
        for dx in (-.29, .29):
            g.box("brass", (10.45 + dx, side * depth, AXIS), (.21, .08, 1.01),
                  rot=(0, 25, 0))
    return g.parts["Scope"], trims


def construct():
    parts, trims = shape()
    points, faces, patches, groups = [], [], [], {}
    for i, (verts, polys, group, tile, smooth, _) in enumerate(parts):
        offset = len(points)
        points.extend(verts)
        groups.setdefault(group, []).extend(range(offset, len(points)))
        extents = bounds(verts)
        for j, poly in enumerate(polys):
            faces.append(tuple(offset + k for k in poly))
            patches.append((SURFACES.index(trims[j]) if i == 0 else tile, extents, smooth))

    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(points, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    for edge in bm.edges:
        edge.smooth = edge.calc_face_angle(0) < radians(38)
    # Project each face into a single inset Field swatch before triangulation.
    uv = bm.loops.layers.uv.new("FieldTrim")
    for face in bm.faces:
        tile, extents, face.smooth = patches[face.index]
        drop = max(range(3), key=lambda k: abs(face.normal[k]))
        for loop in face.loops:
            u, v = [(loop.vert.co[k] - a) / max(b - a, 12)
                    for k, (a, b) in enumerate(extents) if k != drop]
            loop[uv].uv = ((tile % 4 + .02 + .96 * u) / 4,
                           (3 - tile // 4 + .02 + .96 * v) / 4)
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method='BEAUTY')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(NAME, mesh)
    bpy.context.collection.objects.link(obj)
    for name, indices in groups.items():
        obj.vertex_groups.new(name=name).add(indices, 1, 'REPLACE')
    return obj


def generate():
    build.clear()
    obj = construct()
    material = bpy.data.materials.new("MI_Field")
    obj.data.materials.append(material)
    print(NAME, len(obj.data.polygons), "triangles", tuple(obj.dimensions))
    # Untextured single slot in FBX, portable PBR graph in the master.
    build.export(DEST / (NAME + ".fbx"), [obj])
    build.ART = ART
    build.shade(material, False)
    # Blender serialises the unused tails of its fixed-size path buffers.
    # Overwrite local data before setting the shorter, portable paths.
    for image in bpy.data.images:
        if image.source == 'FILE':
            image.filepath_raw = "/" * 1023
            image.filepath = "//../../Materials/" + image.name
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    space.params.directory = b"/" * 767
                    space.params.directory = b"//"
                if space.type == 'VIEW_3D' and space.region_3d:
                    space.overlay.show_overlays = False
                    space.shading.color_type = 'TEXTURE'
                    view = space.region_3d
                    view.view_perspective = 'ORTHO'
                    view.view_location = (10, 0, 14)
                    view.view_distance = 31
                    view.view_rotation = Vector((-.55, 1, -.28)).to_track_quat('-Z', 'Y')
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.save_as_mainfile(filepath=str(DEST / "AlderScope.blend"),
                               relative_remap=False, compress=False)


if __name__ == "__main__":
    generate()

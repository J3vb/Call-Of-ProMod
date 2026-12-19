"""Harrier. Closed cosmetic shells for the Field trim atlas. Run inside Blender."""

from math import cos, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
from geometry import Geometry, _bands

FOLDER = build.ART / "Weapons" / "Sidearm"
MASTER = FOLDER / "Harrier.blend"
EXPORT = FOLDER / "SKM_Harrier.fbx"
PIVOTS = dict(bolt=(0, 0, 6), magazine=(-2, 0, -5), trigger=(5, 0, 3),
              sight=(0, 0, 9), support_l=(2, 2, -1), muzzle=(19.75, 0, 6.42))


def rig():
    body = bpy.data.objects.new("Armature", bpy.data.armatures.new("SK_Harrier"))
    bpy.context.collection.objects.link(body)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode='EDIT')
    root = body.data.edit_bones.new("root")
    root.head, root.tail = (0, 0, 0), (0, 5, 0)
    for name, pos in PIVOTS.items():
        bone = body.data.edit_bones.new(name)
        bone.head, bone.tail = pos, Vector(pos) + Vector((2, 0, 0))
        bone.parent = root
    bpy.ops.object.mode_set(mode='OBJECT')
    body.data.display_type = 'STICK'
    return body


class Shells(Geometry):
    def plate(self, mat, profile, a, b, radius=.045, axis=1, slope=0):
        """Extrude a graphic outline with narrow highlight-catching bevels."""
        verts = []
        for t in (a, b):
            for u, v in profile:
                p = [u + v * slope, v]
                p.insert(axis, t)
                verts.append(p)
        bm = bmesh.new()
        try:
            points = [bm.verts.new(p) for p in verts]
            for f in _bands(2, len(profile)):
                bm.faces.new([points[i] for i in f])
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bm.normal_update()
            if radius:
                bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts),
                                offset=radius, segments=1, affect='EDGES', clamp_overlap=True)
            bm.verts.index_update()
            self.mesh(mat, [v.co for v in bm.verts], [[v.index for v in face.verts] for face in bm.faces])
        finally:
            bm.free()

    def flank(self, mat, profile, side, depth, width, radius=.035, slope=0):
        self.plate(mat, profile, depth * side, (depth + width) * side, radius, slope=slope)

    def cut(self, mat, x, z, side, depth, width, height, rake, thickness=.075):
        self.flank(mat, [(x, z), (x + width, z), (x + width + rake, z + height),
                         (x + rake, z + height)], side, depth, thickness, min(.025, thickness / 3))

    def stud(self, x, z, s, depth, radius=.24):
        for mat, advance, scale, n in [('rubber', .039, 1.24, 16), ('steel', .066, 1, 16),
                                       ('black', .078, .54, 6), ('rubber', .085, .38, 6)]:
            self.rod(mat, (x, s * (depth - .04), z), (x, s * (depth + advance), z),
                     radius * scale, n, radius * scale * .89)


def upper(g):
    g.part("Harrier", "bolt")
    # Two distinct silhouettes. A low taper emerges from the taller rear mass.
    rear = [(-1.4, 4.93), (-1.79, 5.26), (-1.79, 7.18), (-1.56, 7.62),
            (-1.03, 8.06), (-.69, 8.18), (.69, 8.18), (1.03, 8.06),
            (1.56, 7.62), (1.79, 7.18), (1.79, 5.26), (1.4, 4.93)]
    g.plate("black", rear, -3.69, 7.48, .105, axis=0)
    g.box("polymer", (2.18, 0, 8.18), (9.74, 1.34, .163), .062)
    g.box("steel", (5.66, 0, 8.26), (3.17, 1.31, .092), .04)
    g.box("black", (4.38, 0, 8.3), (.113, 1.30, .047), .015)
    # The sloping nose carries thin highlights only on its shoulders.
    front = [(-1.19, 4.98), (-1.56, 5.36), (-1.56, 6.45), (-1.32, 7.05),
             (-.72, 7.85), (.72, 7.85), (1.32, 7.05), (1.56, 6.45),
             (1.56, 5.36), (1.19, 4.98)]
    sections = [(7.35, 1.08, .11, 0), (7.84, 1.08, .11, 0), (8.62, 1, 0, 0),
                (17.67, .98, -.04, 0), (19.46, .95, -.04, .20), (19.57, .88, -.04, .20)]
    g.mesh("black", [(x+tilt*(z-6.42), w*y, 6.42+(z-6.42)*w+dz)
                    for x, w, dz, tilt in sections for y, z in front], _bands(len(sections), len(front)))
    g.plate("steel", [(7.49, 7.63), (7.49, 8.04), (8.1, 8.04), (9.15, 7.99),
                      (18.9, 7.99), (19.31, 7.81), (19.31, 7.45)], -.63, .63, .053)
    g.box("polymer", (12.68, 0, 7.99), (9.96, .72, .07), .031)
    for s in (-1, 1):
        g.flank("steel", [(7.64, 5.51), (8.35, 5.28), (18.53, 5.28), (19.13, 5.82),
                          (19.03, 6.42), (10.02, 6.42), (9.16, 6.85), (7.64, 6.85)], s, 1.405, .264, .052)
        g.flank("black", [(9.12, 5.76), (9.74, 6.18), (18.45, 6.18), (18.09, 5.76)],
                s, 1.646, .081, .026)
        for i in range(9):
            x = -3.56+i*.404
            g.cut("rubber", x, 5.28, s, 1.769, .206, 1.86, .65, .079)
            g.cut("black", x+.015, 5.3, s, 1.835, .061, 1.81, .64, .034)
        g.flank("black", [(-3.3, 6.19), (-2.67, 7.30), (-2.01, 7.42), (.61, 6.77),
                          (.68, 6.37), (.43, 6.1), (-2.72, 5.84)], s, 1.76, .21, .075)
        g.stud(-2.39, 6.61, s, 1.982, .445)
        g.flank("steel", [(-1.74, 6.59), (-.08, 6.83), (.53, 6.66), (.34, 6.3),
                          (-1.68, 6.16)], s, 1.935, .287, .056)
        for i in range(3):
            g.box("black", (-.69, s*2.235, 6.34+.139*i), (1.4, .061, .07), .012, (0, -5, 0))
        if s == 1:
            for i in range(2):
                g.cut("tan", 1.32+.41*i, 5.86, s, 1.76, .187, .51, .21, .058)
            g.box("steel", (4.46, 1.8, 6.2), (3.34, .042, .066))
            g.box("steel", (3.71, 1.8, 5.98), (1.84, .042, .045))
        else:
            g.flank("rubber", [(3.07, 6.06), (3.92, 7.25), (7.31, 7.25), (7.31, 6.06)],
                    s, 1.732, .106)
            g.flank("steel", [(3.53, 6.23), (4.13, 7.15), (7.17, 7.15), (7.17, 6.23)],
                    s, 1.81, .079, .02)

    # Recessed disc on the closed, canted front mask.
    for mat, profile in (
            ("steel", [(19.39, 1.21), (19.71, 1.14), (19.71, .91), (19.42, .94)]),
            ("edge", [(19.63, 1.02), (19.75, .963), (19.75, .87), (19.63, .84)]),
            ("black", [(19.61, .94), (19.72, .86), (19.72, .68), (19.61, .67)])):
        n = 40
        verts = [(x+.2*r*sin(tau*j/n), r*cos(tau*j/n), 6.42+r*sin(tau*j/n))
                 for x, r in profile for j in range(n)]
        g.mesh(mat, verts, [tuple(i % len(verts) for i in f) for f in _bands(5, n, False)], True)
    g.mesh("rubber", [(x+.2*sin(tau*j/40), cos(tau*j/40), 6.42+sin(tau*j/40))
                      for x in (19.53, 19.63) for j in range(40)], _bands(2, 40))


def crest(g):
    g.part("Harrier", "bolt")
    g.box("black", (-2.47, 0, 8.26), (1.76, 2.85, .303), .089)
    for s in (-1, 1):
        cheek = [(.329, 8.29), (1.418, 8.29), (1.418, 8.64), (1.09, 9.02), (.329, 9.02)]
        g.plate("black", [(y*s, z) for y, z in cheek], -3.34, -2.13, .058, axis=0)
        g.rod("rubber", (-3.29, s*.754, 8.72), (-3.39, s*.754, 8.72), .229, 20)
        g.rod("edge", (-3.36, s*.754, 8.72), (-3.413, s*.754, 8.72), .157, 20)
    g.plate("black", [(17.94, 7.91), (17.94, 9), (18.44, 9), (19.25, 7.91)], -.205, .205, .045)
    g.box("brass", (17.92, 0, 8.72), (.089, .28, .513), .03)
    # Rounded heel with a single raised thumb pad and clean shoulders.
    g.part("Harrier", "root")
    g.plate("black", [(-3.59, 5.23), (-4.2, 5.41), (-4.48, 5.96), (-4.62, 6.67),
                      (-5.06, 7.24), (-4.87, 7.52), (-4.39, 7.47), (-3.59, 6.81)],
            -.47, .47, .099)
    for i in range(4):
        g.box("steel", (-4.65+i*.147, 0, 6.68-i*.155), (.133, .97, .076), .028, (0, 36, 0))
    g.plate("steel", [(-5.09, 7.24), (-4.90, 7.55), (-4.39, 7.5), (-4.24, 7.29),
                      (-4.37, 7.12), (-4.96, 7.1)], -.58, .58, .08)


def frame(g):
    g.part("Harrier", "root")
    # Curve from the palm into the high rear shelf. Undercut the leading edge.
    g.plate("black", [(-5.3, 5.13), (-4.59, 5.03), (-3.81, 4.86), (18.46, 4.86),
                      (18.17, 4.43), (16.88, 3.64), (15.63, 3.5), (10.03, 3.5),
                      (8.57, 3.18), (7.95, 3.4), (4.72, 3.4), (4.07, 3.12),
                      (3.53, 2.48), (3.26, 1.15), (-2.47, 1.15), (-2.63, 2.19),
                      (-2.97, 3.02), (-3.55, 3.59), (-4.59, 4.04), (-5.25, 4.27),
                      (-5.54, 4.69)], -1.72, 1.72, .12)
    g.box("rubber", (7.27, 0, 4.89), (21.9, 3.38, .14), .056)
    g.box("black", (12.71, 0, 4.98), (10.91, 2.55, .28), .053)
    g.plate("steel", [(10.5, 3.66), (11.57, 3.15), (15.96, 3.15), (16.51, 3.66)],
            -1.36, 1.36, .088)
    for i in range(4):
        g.box("black", (11.95 + 1.17*i, 0, 3.157), (.779, 2.949, .352), .092)
    g.plate("black", [(2.63, -.38), (5.49, -.21), (7.29, -.19), (8.01, .04),
                      (8.66, .64), (9.08, 1.65), (9.29, 2.69), (10.24, 3.68),
                      (8.21, 3.47), (8.42, 2.94), (8.34, 1.82), (7.96, .97),
                      (7.41, .57), (6.72, .42), (4.36, .48), (3.51, .87),
                      (2.99, 1.55)], -1.013, 1.013, .108)
    for s in (-1, 1):
        g.flank("polymer", [(9.9, 3.72), (10.64, 4.52), (17.52, 4.52),
                            (16.77, 3.87), (15.51, 3.72)], s, 1.678, .102)
        g.stud(7.43, 4.12, s, 1.72, .244)
        g.stud(-2.01, 4.07, s, 1.72, .188)
        if s == 1:
            g.flank("steel", [(-.98, 4.55), (5.63, 4.55), (5.64, 3.88),
                              (2.35, 3.88), (1.72, 3.41), (-.98, 3.41)], s, 1.689, .216, .071)
            g.stud(5, 4.18, s, 1.902, .228)
            g.box("black", (.35, s*1.98, 3.992), (2.471, .353, .694), .119)
            for i in range(3):
                g.box("steel", (.35, 2.151, 3.8+i*.19), (2.129, .08, .069), .03)
        else:
            g.stud(4.97, 4.13, s, 1.72, .288)
        g.stud(2.46, 2.21, s, 1.715, .347)
    g.part("Harrier", "trigger")
    g.plate("steel", [(4.52, 3.51), (5.81, 3.53), (5.29, 2.99), (5.11, 2.44),
                      (5.23, 1.87), (5.57, 1.39), (6.15, .95), (6.02, .78), (5.39, .92),
                      (4.92, 1.31), (4.55, 1.91), (4.38, 2.71)], -.449, .449, .086)


def grip(g):
    g.part("Harrier", "root")
    # Broaden the palm and roll the butt into the backstrap.
    profile = [(-7.71, -2.54, 3.25, 1.68), (-7.35, -2.52, 3.42, 1.86),
               (-6.89, -2.44, 3.33, 1.88), (-5.3, -2.07, 3.19, 1.92),
               (-3.61, -1.55, 3.18, 1.95), (-2.03, -.93, 3.07, 1.96),
               (-.55, -.29, 2.97, 1.92), (.17, -.08, 2.99, 1.86),
               (1.34, .27, 3.01, 1.83), (2.25, .48, 3.055, 1.81),
               (2.91, .49, 3.24, 1.73), (3.53, .24, 3.43, 1.62)]
    g.loft("polymer", 'z', [(z, x, 0, a, b) for z, x, a, b in profile], 36, .643)
    for s in (-1, 1):
        panel = [(-2.08, -6.99), (-1.6, -7.29), (1.88, -7.29), (2.49, -6.63),
                 (2.24, -.82), (1.89, .04), (1.31, .54), (1.21, 2.43), (.61, 2.95),
                 (-1.88, 2.95), (-2.48, 1.92), (-2.26, .03), (-2.54, -3.27),
                 (-2.51, -5.75)]
        g.flank("black", panel, s, 1.179, .885, .136, .323)
        inset = [(-1.92, -6.58), (-1.44, -6.96), (1.59, -6.96), (2.08, -6.42),
                 (1.81, -.93), (1.47, -.17), (-.92, 1.03), (-1.71, .78),
                 (-2.17, -3.22), (-2.11, -5.53)]
        g.flank("rubber", inset, s, 1.937, .247, .109, .323)
        # Repeated low relief, with clear borders around the rim and pins.
        for row in range(26):
            z = -6.65 + row*.275
            for col in range(11):
                x = -1.725 + .318*col + .15*(row % 2)
                if z > -.68-.50*x or (x-1.11)**2+(z+5.97)**2 < .42:
                    continue
                x += z * .323
                g.mesh("polymer", [(x+dx, s*2.174, z+dz) for dx, dz in
                                   ((-.157, 0), (.027, .143), (.157, 0), (-.027, -.143))]
                       + [(x, s*2.211, z)],
                       [(3, 2, 1, 0), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
        g.stud(-.20, 1.97, s, 2.066, .312)
        g.stud(-.82, -5.97, s, 2.18, .335)
        for i in range(2):
            g.cut("tan", -2.91+.38*i, -6.19, s, 2.181, .19, .472, .185, .046)
    for z, x, a, b in profile[2:8]:
        g.box("rubber", (x+a-.145, 0, z), (.456, 2.27, .323), .138, (0, 17, 0))
    g.part("Harrier", "magazine")
    g.loft("black", 'z', [(-8.27, -2.59, 0, 3.31, 1.743), (-8.18, -2.59, 0, 3.547, 1.894),
                          (-7.86, -2.59, 0, 3.67, 1.98), (-7.55, -2.56, 0, 3.61, 1.99),
                          (-7.35, -2.54, 0, 3.39, 1.904), (-7.21, -2.54, 0, 3.24, 1.743)], 28, .52)
    for s in (-1, 1):
        g.box("rubber", (-2.59, 1.956*s, -7.83), (3.53, .112, .365), .04)


def create():
    build.clear()
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    body = rig()
    g = Shells()
    for part in (upper, crest, frame, grip):
        part(g)
    mat = bpy.data.materials.new("MI_Field")
    model = g.bind("Harrier", EXPORT.stem, body, mat)
    print("Harrier triangles", len(model.data.polygons))
    build.export(EXPORT, [body, model])
    build.shade(mat, False)
    for image in bpy.data.images:
        if image.source == 'FILE':
            image.filepath = "//../../Materials/" + image.name
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = model
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    # The directory field is a fixed buffer. Clear bytes after the terminator too.
                    space.params.directory = b"//" + b"_" * 1021
                    space.params.directory = b"//"
                elif space.type == 'VIEW_3D':
                    space.overlay.show_overlays = False
                    space.shading.color_type = 'TEXTURE'
                    view = space.region_3d
                    view.view_perspective = 'ORTHO'
                    view.view_location = (8, 0, 2)
                    view.view_distance = 31
                    view.view_rotation = Vector((-.46, -1, -.29)).to_track_quat('-Z', 'Y')
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER), relative_remap=False, compress=True)


if __name__ == "__main__":
    create()

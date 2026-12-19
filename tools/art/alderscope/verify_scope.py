"""Reopen the Blender master and independently import the static Field FBX."""

from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import ART, AXIS, DEST, NAME, build
import verify


def snapshot(source):
    obj, = bpy.context.scene.objects
    verify.require(obj.name == NAME and obj.type == 'MESH', "Unexpected object")
    verify.close(obj.matrix_world, Matrix.Identity(4), "Grip transform changed")
    mesh = obj.data
    verify.require(not mesh.validate() and not obj.modifiers and not obj.animation_data,
                   "Expected a valid static mesh")
    material, = mesh.materials
    verify.require(material.name == "MI_Field", "Incorrect slot")
    if source:
        verify.SOURCE = ART
        verify.check_textures(material)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    verify.require(all(e.is_manifold and e.is_contiguous for e in bm.edges), "Open or flipped seam")
    verify.require(all(len(f.verts) == 3 and f.calc_area() > 1e-7 for f in bm.faces), "Invalid face")
    bm.free()
    coords = np.array([v.co[:] for v in mesh.vertices])
    verify.require(np.isfinite(coords).all(), "Nonfinite position")
    uv = verify.check_uv(mesh)
    normals = np.array([n.vector[:] for n in mesh.corner_normals])
    verify.close(np.linalg.norm(normals, axis=1), 1, "Nonunit normal")
    indices = np.array([loop.vertex_index for loop in mesh.loops])
    print("Master" if source else "FBX", "vertices", len(coords), "triangles", len(uv),
          "bounds", coords.min(0).round(3), coords.max(0).round(3), "size", np.ptp(coords, axis=0).round(3))
    # The centres of both amber faces must agree with the preview camera.
    for sign in (-1, 1):
        centres = coords[(coords[:, 0] * sign > 0) & (np.abs(coords[:, 1]) < .001)
                         & (np.abs(coords[:, 2] - AXIS) < .001)]
        verify.require(len(centres) == 1, "Missing lens centre")
    return coords, indices, uv, normals


def check():
    bpy.ops.wm.open_mainfile(filepath=str(DEST / "AlderScope.blend"))
    original = snapshot(True)
    build.clear()
    result = bpy.ops.import_scene.fbx(filepath=str(DEST / (NAME + ".fbx")))
    verify.require(result == {'FINISHED'}, "Cannot import FBX")
    imported = snapshot(False)
    for expected, actual, label in zip(original, imported, ("vertices", "triangles", "UV", "normals")):
        verify.close(actual, expected, label + " changed", tolerance=.0001)
    bpy.ops.wm.open_mainfile(filepath=str(ART / "Weapons" / "Alder.blend"))
    rifle = bpy.data.objects["SKM_Alder"]
    # Only the two feet should meet the base asset. The sight and bolt
    # geometry stay intact. Check triangle contacts in the rest pose.
    points, corners = imported[:2]
    triangles = corners.reshape((-1, 3))
    scope_tree = BVHTree.FromPolygons(points.tolist(), triangles.tolist(), all_triangles=True)
    rifle_tree = BVHTree.FromPolygons([v.co for v in rifle.data.vertices],
                                     [f.vertices[:] for f in rifle.data.polygons], all_triangles=True)
    contacts = scope_tree.overlap(rifle_tree)
    feet = set()
    for i, j in contacts:
        foot = points[triangles[i]]
        verify.require(foot[:, 2].min() < 9 and (foot[:, 0].max() < 6.1 or foot[:, 0].min() > 17.3),
                       "Unexpected overlap with Alder")
        verify.require(all(rifle.vertex_groups[w.group].name == "root"
                           for v in rifle.data.polygons[j].vertices for w in rifle.data.vertices[v].groups),
                       "Overlap with a moving part")
        feet.add(foot[0, 0] > 10)
    verify.require(len(feet) == 2, "Floating foot")
    print("Both feet contact the static base only")
    total = len(rifle.data.polygons) + len(imported[2])
    verify.require(total <= 17000, "Scoped Alder over budget")
    print("Scoped Alder", total, "/ 17000")
    for outfit in ("FieldModern", "FieldHeritage"):
        bpy.ops.wm.open_mainfile(filepath=str(ART / "Characters" / (outfit + ".blend")))
        parts = {obj.name: len(obj.data.polygons) for obj in verify.objects('MESH')}
        owner = total + parts["SKM_" + outfit + "_Arms"]
        world = total + sum(parts.values())
        print(outfit, "owner", owner, "world", world)
        verify.require(owner <= 41000 and world <= 73000, "Equipped budget exceeded")
    print("Alder scope round trip passed.")


if __name__ == "__main__":
    check()

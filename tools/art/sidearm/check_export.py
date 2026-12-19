"""Reopen the Harrier source, then verify its FBX independently in a clean scene."""

from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harrier
import verify
from verify import close, require


def check_contact(mesh):
    """Every decorative shell must contact the prop in the rest pose."""
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        tree = BVHTree.FromBMesh(bm)
        neighbors = [set() for f in bm.faces]
        for edge in bm.edges:
            a, b = edge.link_faces
            neighbors[a.index].add(b.index)
            neighbors[b.index].add(a.index)
        for a, b in tree.overlap(tree):
            neighbors[a].add(b)
            neighbors[b].add(a)
        pending = [0]
        reached = {0}
        while pending:
            new = neighbors[pending.pop()] - reached
            pending.extend(new)
            reached.update(new)
        require(len(reached) == len(neighbors), "Detached trim or shell")
    finally:
        bm.free()


def check():
    bpy.ops.wm.open_mainfile(filepath=str(harrier.MASTER))
    close(bpy.context.scene.unit_settings.scale_length, .01, "Expected game units")
    rig, hierarchy, bind = verify.skeleton()
    require(hierarchy == {"root": None, **dict.fromkeys(harrier.PIVOTS, "root")}, "Unexpected rig")
    for key, position in {"root": (0, 0, 0), **harrier.PIVOTS}.items():
        close(bind[key][:3, 3], position, key)
    source, = verify.objects("MESH")
    require(source.name == harrier.EXPORT.stem, "Source name")
    vertices, indices, uv, weights, normals, _ = verify.mesh_state(source, rig, True)
    check_contact(source.data)
    triangles = len(indices) // 3
    require(triangles <= 17000 and len(bind) <= 8, "Above Field budget")
    require(max(map(len, weights)) == 1, "Expected rigid skinning")
    require(len(set(tuple(sorted(t)) for t in indices.reshape((-1, 3)))) == triangles, "Repeated faces")
    require(set(name for row in weights for name, _ in row) == {"root", "trigger", "bolt", "magazine"},
            "Unexpected skin groups")
    print(f"{triangles} triangles, {len(vertices)} vertices, {len(bind)} bones")
    print("Bounds in game units", vertices.min(axis=0), vertices.max(axis=0), np.ptp(vertices, axis=0))
    rig, poses = verify.import_fbx(harrier.EXPORT, hierarchy)
    for bone, matrix in bind.items():
        close(poses[bone], matrix, bone)
    imported, = verify.objects("MESH")
    require(imported.name == harrier.EXPORT.stem, "Wrong FBX mesh name")
    v2, i2, uv2, w2, n2, _ = verify.mesh_state(imported, rig, False)
    check_contact(imported.data)
    close(v2, vertices, "Vertices")
    require(np.array_equal(indices, i2), "Index order changed")
    close(uv2, uv, "UVs", 1e-6)
    require(weights == w2, "Skinning changed")
    dot = (normals * n2).sum(axis=1).min()
    require(dot > .999, f"Normal change {dot}")
    print("Maximum position error", abs(v2 - vertices).max(), "minimum normal dot", dot)
    print("Harrier source and FBX checks passed.")


if __name__ == "__main__":
    check()

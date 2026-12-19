"""Build, reopen and round-trip the isolated Shrike delivery with Blender."""

from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build
import shrike
import verify
from verify import close, require

DEST = build.ART / "Weapons" / "SpecOps"
MASTER = DEST / "Shrike.blend"
EXPORT = DEST / "SKM_Shrike.fbx"


def create():
    build.clear()
    build.GUNS["Shrike"] = shrike
    rig = build.skeleton("Shrike")
    mat = bpy.data.materials.new("MI_Field")
    obj = shrike.assemble(rig, mat)
    print("Source triangles", len(obj.data.polygons), flush=True)
    build.export(EXPORT, [rig, obj])
    build.shade(mat, operator=True)  # FieldWear tints share the operator's multiply.
    for image in bpy.data.images:
        if image.source == 'FILE':
            image.filepath = "//../../Materials/" + image.name
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    # Blender serializes even unused bytes after the string terminator.
                    space.params.directory = b"/" * 767
                    space.params.directory = b"//"
                elif space.type == 'VIEW_3D':
                    space.overlay.show_overlays = False
                    space.shading.color_type = 'TEXTURE'
                    view = space.region_3d
                    view.view_perspective = 'ORTHO'
                    view.view_location = (4, 0, -.5)
                    view.view_distance = 66
                    view.view_rotation = Vector((-.27, 1, -.21)).to_track_quat('-Z', 'Y')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    # Avoid a user profile thumbnail write in background builds.
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER), relative_remap=False, compress=False)


def state(rig, source):
    obj, = verify.objects("MESH")
    require(obj.name == "SKM_Shrike", "Unexpected mesh name")
    vertices, indices, uv, weights, normals, _ = verify.mesh_state(obj, rig, source)
    require(len(uv) <= 21000, "Owner triangle cap exceeded")
    require(all(len(row) == 1 for row in weights), "Expected rigid weights")
    require({row[0][0] for row in weights} == {"root", "trigger", "bolt", "magazine"},
            "Unexpected skin assignment")
    layer, = obj.data.color_attributes
    require(layer.name == "FieldWear" and layer.domain == 'CORNER', "Missing FieldWear")
    colors = np.empty(4 * len(indices), dtype=np.float32)
    layer.data.foreach_get("color", colors)
    require(0 < colors.min() < .1 and colors.max() <= 1, "Missing tint range")
    return vertices, indices, uv, weights, normals, colors


def validate():
    for file in (MASTER, EXPORT):
        payload = file.read_bytes().lower()
        for marker in (b"users\\", b"users/", b"/home/", b".codex", b"worktrees"):
            require(marker not in payload, f"Local path fragment in {file.name}")
    bpy.ops.wm.open_mainfile(filepath=str(MASTER), load_ui=False, use_scripts=False)
    close(bpy.context.scene.unit_settings.scale_length, .01, "Expected centimetres", 1e-6)
    rig, parents, bind = verify.skeleton()
    pivots = dict(verify.PIVOTS, muzzle=shrike.MUZZLE)
    require(parents == {name: None if name == "root" else "root" for name in pivots},
            "Unexpected Field hierarchy")
    for bone, location in pivots.items():
        close(bind[bone][:3, 3], location, f"Pivot {bone}")
    vertices, indices, uv, weights, normals, colors = state(rig, True)
    rig, imported = verify.import_fbx(EXPORT, parents)
    for bone in bind:
        close(imported[bone], bind[bone], f"Rest matrix {bone}")
    points, loops, tex, skin, directions, wear = state(rig, False)
    close(points, vertices, "Vertex positions")
    require(np.array_equal(loops, indices), "Connectivity changed")
    close(tex, uv, "Trim coordinates", 1e-6)
    require(weights == skin, "Skin changed")
    dot = np.einsum("ij,ij->i", normals, directions)
    require(dot.min() > .999, f"Split normal changed at corner {dot.argmin()}")
    close(wear, colors, "Linear vertex colors", 1e-5)
    print("Bounds (cm)", points.min(0), points.max(0), "extent", np.ptp(points, axis=0))
    print(f"PASS {len(points)} vertices, {len(tex)} triangles, {len(bind)} bones, "
          f"1 slot, 1 influence, min normal dot {dot.min():.7f}")


if __name__ == "__main__":
    if "verify-only" not in sys.argv:
        create()
    validate()

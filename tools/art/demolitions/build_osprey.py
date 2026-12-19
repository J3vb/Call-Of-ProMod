"""Build the editable Osprey source and a one-section Field skeletal mesh."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from field_source import FOLDER, HERE, mirror

sys.path.insert(0, str(HERE.parent))
import build
from geometry import Geometry
import osprey


def create():
    build.clear()
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    build.ART = mirror()
    build.GUNS["Osprey"] = osprey
    rig = build.skeleton("Osprey")
    bpy.ops.object.mode_set(mode="EDIT")
    bone = rig.data.edit_bones.new("pump")
    bone.head = (21, 0, 3)
    bone.tail = (23, 0, 3)
    bone.parent = rig.data.edit_bones["root"]
    bpy.ops.object.mode_set(mode="OBJECT")

    material = bpy.data.materials.new("MI_Field")
    g = Geometry()
    osprey.build(g)
    mesh = g.bind("Osprey", "SKM_Osprey", rig, material)
    count = len(mesh.data.polygons)
    print(f"Osprey | {count} triangles | {tuple(mesh.dimensions)}")
    if count > 21000:
        raise ValueError("Exceeded the Field owner budget")
    build.export(FOLDER / "SKM_Osprey.fbx", [rig, mesh])
    build.shade(material, False)
    for image in bpy.data.images:
        if image.source == 'FILE':
            if tuple(image.size) not in {(4096, 4096), (2048, 2048)}:
                raise ValueError(f"Check the atlas for {image.name}")
            image.filepath = "//../../Materials/" + image.name
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = mesh
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    # The directory field is a fixed buffer. Clear bytes after the terminator too.
                    space.params.directory = b"/" * 1023
                    space.params.directory = b"//"
                elif space.type == "VIEW_3D":
                    space.overlay.show_overlays = False
                    space.shading.color_type = "TEXTURE"
                    view = space.region_3d
                    view.view_perspective = "ORTHO"
                    view.view_location = (16, 0, 2)
                    view.view_distance = 74
                    view.view_rotation = Vector((-.31, -1, -.21)).to_track_quat("-Z", "Y")
    bpy.ops.wm.save_as_mainfile(filepath=str(FOLDER / "Osprey.blend"),
                               relative_remap=False, compress=True)


if __name__ == "__main__":
    create()

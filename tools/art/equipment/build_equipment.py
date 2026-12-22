"""Build the grenade props and their distance meshes. Run from the repository root.

    blender -b --factory-startup --python-exit-code 1 -P tools/art/equipment/build_equipment.py
    blender -b --factory-startup --python-exit-code 1 -P tools/art/equipment/build_equipment.py -- verify-only

Overwrites ArtSource/Equipment. Weapons are built by tools/art/service/pack.py.
"""

from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build
import grenades

PROPS = build.ART / "Equipment"
# Largest share of the full triangle count per distance level.
LEVELS = {1: .50, 2: .21}


def plain_paths():
    """Keep the local checkout path out of the shared master."""
    for image in bpy.data.images:
        if image.source == 'FILE':
            image.filepath_raw = "/" * 1023
            image.filepath = "//../Materials/" + image.name
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    space.params.directory = b"/" * 767
                    space.params.directory = b"//"
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'


def props():
    for name in grenades.BUILDERS:
        build.clear()
        material = bpy.data.materials.new("MI_Field")
        obj = grenades.assemble(name, material)
        full = len(obj.data.polygons)
        build.export(PROPS / f"{name}.fbx", [obj])
        for level in LEVELS:
            bpy.data.objects.remove(obj)
            obj = grenades.assemble(name, material, level)
            obj.name = f"{name}_LOD{level}"
            build.export(PROPS / "LOD" / f"{obj.name}.fbx", [obj])
            print(f"{name} LOD{level} {len(obj.data.polygons)} / {full}", flush=True)
    build.clear()
    material = bpy.data.materials.new("MI_Field")
    build.shade(material, True)
    for index, name in enumerate(grenades.BUILDERS):
        grenades.assemble(name, material).location.x = 14 * index
    plain_paths()
    bpy.ops.wm.save_as_mainfile(filepath=str(PROPS / "Grenades.blend"),
                               relative_remap=False, compress=False)


def load(path):
    build.clear()
    bpy.ops.import_scene.fbx(filepath=str(path))
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    if len(meshes) != 1 or rigs:
        raise ValueError(f"Unexpected objects in {path.name}")
    mesh = meshes[0].data
    if [m.name for m in mesh.materials] != ["MI_Field"] or len(mesh.uv_layers) != 1:
        raise ValueError(f"Expected one MI_Field slot and one UV set in {path.name}")
    points = [meshes[0].matrix_world @ v.co for v in mesh.vertices]
    box = [(min(a), max(a)) for a in zip(*points)]
    for face in mesh.polygons:
        tiles = set()
        center = sum((mesh.uv_layers[0].data[i].uv for i in face.loop_indices),
                     mesh.uv_layers[0].data[0].uv * 0) / len(face.loop_indices)
        cell = int(center.x * 4), int(center.y * 4)
        for i in face.loop_indices:
            u, v = mesh.uv_layers[0].data[i].uv
            tiles.add((int(min(max(u, 0), .9999) * 4), int(min(max(v, 0), .9999) * 4)))
        if tiles != {cell}:
            raise ValueError(f"UV crosses an atlas tile in {path.name}")
    colors = len(mesh.color_attributes)
    return len(mesh.polygons), box, colors


def verify():
    for name in grenades.BUILDERS:
        full, box, colors = load(PROPS / f"{name}.fbx")
        row = [full]
        for level, share in LEVELS.items():
            path = PROPS / "LOD" / f"{name}_LOD{level}.fbx"
            if any(mark in path.read_bytes().lower() for mark in (b"/home/", b"/users/", b"\\users\\")):
                raise ValueError(f"Local path in {path.name}")
            count, far, tint = load(path)
            # A distance mesh may lose a pull ring, never a visible part of the outline.
            drift = max(abs(x - y) for p, q in zip(box, far) for x, y in zip(p, q))
            if tint != colors or count > full * share or drift > .7:
                raise ValueError(f"{path.name}: count {count}, outline drift {drift:.2f} cm")
            row.append(count)
        print("PASS", name, " / ".join(map(str, row)), flush=True)
    if b"/home/" in (PROPS / "Grenades.blend").read_bytes().lower():
        raise ValueError("Local path in Grenades.blend")


if __name__ == "__main__":
    if "verify-only" not in sys.argv:
        props()
    verify()

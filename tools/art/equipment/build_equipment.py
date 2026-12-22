"""Build the grenade props and the weapon distance meshes. Run from the repository root.

    blender -b --factory-startup --python-exit-code 1 -P tools/art/equipment/build_equipment.py
    blender -b --factory-startup --python-exit-code 1 -P tools/art/equipment/build_equipment.py -- verify-only

Overwrites ArtSource/Equipment and ArtSource/Weapons/LOD. The weapon masters stay untouched.
"""

from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build
import detail
import grenades

PROPS = build.ART / "Equipment"
LODS = build.ART / "Weapons" / "LOD"
WEAPONS = {
    "Alder": "Alder", "Kestrel": "Kestrel", "Harrier": "Sidearm/Harrier",
    "Shrike": "SpecOps/Shrike", "Osprey": "Demolitions/Osprey",
}
# Share of the full triangle count and the smallest shell that survives, in cm.
LEVELS = {1: (.40, .9), 2: (.12, 2.2)}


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


def weapons():
    for name, source in WEAPONS.items():
        for level, (share, smallest) in LEVELS.items():
            # Append into an empty scene. An opened master writes its own path into the FBX.
            build.clear()
            path = str(build.ART / "Weapons" / (source + ".blend"))
            with bpy.data.libraries.load(path) as (_, target):
                target.objects = ["SKM_" + name]
            obj, = target.objects
            bpy.context.collection.objects.link(obj)
            bpy.context.collection.objects.link(obj.find_armature())
            rig = obj.find_armature()
            if rig.animation_data:
                rig.animation_data_clear()
            for bone in rig.pose.bones:
                bone.matrix_basis.identity()
            full = len(obj.data.polygons)
            count = detail.reduce(obj, round(full * share), smallest)
            # An untextured slot keeps the absolute atlas paths out of the FBX.
            for other in list(bpy.data.materials):
                other.name = "Old"
            obj.data.materials.clear()
            obj.data.materials.append(bpy.data.materials.new("MI_Field"))
            build.export(LODS / f"SKM_{name}_LOD{level}.fbx", [rig, obj])
            print(f"{name} LOD{level} {count} / {full}", flush=True)


def load(path):
    build.clear()
    bpy.ops.import_scene.fbx(filepath=str(path))
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    if len(meshes) != 1 or len(rigs) > 1:
        raise ValueError(f"Unexpected objects in {path.name}")
    mesh = meshes[0].data
    if [m.name for m in mesh.materials] != ["MI_Field"] or len(mesh.uv_layers) != 1:
        raise ValueError(f"Expected one MI_Field slot and one UV set in {path.name}")
    points = [meshes[0].matrix_world @ v.co for v in mesh.vertices]
    box = [(min(a), max(a)) for a in zip(*points)]
    bones = {b.name: tuple(round(x, 3) for x in b.head_local) for b in rigs[0].data.bones} if rigs else {}
    groups = {g.index: g.name for g in meshes[0].vertex_groups}
    if rigs and any(len(v.groups) != 1 for v in mesh.vertices):
        raise ValueError(f"Weights must stay rigid in {path.name}")
    used = {groups[v.groups[0].group] for v in mesh.vertices} if rigs else set()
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
    return len(mesh.polygons), box, bones, used, colors


def verify():
    pairs = [(PROPS / f"{n}.fbx", PROPS / "LOD" / f"{n}_LOD") for n in grenades.BUILDERS]
    pairs += [(build.ART / "Weapons" / Path(s).parent / f"SKM_{n}.fbx", LODS / f"SKM_{n}_LOD")
              for n, s in WEAPONS.items()]
    for base, stem in pairs:
        full, box, bones, used, colors = load(base)
        row = [full]
        for level, (share, _) in LEVELS.items():
            path = stem.with_name(f"{stem.name}{level}.fbx")
            payload = path.read_bytes().lower()
            if any(mark in payload for mark in (b"/home/", b"/users/", b"\\users\\")):
                raise ValueError(f"Local path in {path.name}")
            count, far, rig, skin, tint = load(path)
            # A distance mesh may lose a pull ring or
            # the edge of a rubber pad, never a visible part of the outline.
            drift = max(abs(x - y) for p, q in zip(box, far) for x, y in zip(p, q))
            # Props are rebuilt with fewer sides, so their count is not exact.
            cap = full * share * 1.05 if bones else full * (.5, .21)[level - 1]
            if rig != bones or skin != used or tint != colors or count > cap or drift > .7:
                raise ValueError(f"{path.name}: count {count}, outline drift {drift:.2f} cm, bones {skin ^ used}")
            row.append(count)
        print("PASS", base.stem, " / ".join(map(str, row)), flush=True)
    if b"/home/" in (PROPS / "Grenades.blend").read_bytes().lower():
        raise ValueError("Local path in Grenades.blend")


if __name__ == "__main__":
    if "verify-only" not in sys.argv:
        props()
        weapons()
    verify()

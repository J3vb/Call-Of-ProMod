"""Build the weapons of this set with their maps and distance meshes. Run from the repository root.

    python tools/art/service4/build_service4.py OUT_ROOT [names...]

Needs the bpy module. Writes under OUT_ROOT in repository layout:
ArtSource/Weapons/Service4/SKM_<Name>.fbx, LOD/SKM_<Name>_LOD1|2.fbx and Maps/T_<Name>_BC|N|ORM.png.
Each mesh has one MI_<Name> slot. The normal maps use the OpenGL green channel.
"""

import importlib
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import bpy
import build
import surface
from equipment import detail
from solid import Gun

WEAPONS = ("falcon", "heron", "swift", "wren")
LEVELS = {1: (.50, .5), 2: (.20, 1.4)}


def rig_for(name, bones):
    rig = bpy.data.objects.new("Armature", bpy.data.armatures.new("SK_" + name))
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    root = rig.data.edit_bones.new("root")
    root.head, root.tail = (0, 0, 0), (0, 5, 0)
    for key, (x, y, z) in bones.items():
        bone = rig.data.edit_bones.new(key)
        bone.head, bone.tail, bone.parent = (x, y, z), (x + 2, y, z), root
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def produce(key, out, size=2048, samples=8):
    module = importlib.import_module(key)
    name = key.capitalize()
    folder = out / "ArtSource" / "Weapons" / "Service4"
    build.clear()
    gun = Gun(name)
    module.build(gun)
    obj = gun.assemble()
    surface.unwrap(obj)
    surface.bake(obj, folder / "Maps", size, samples)
    # A plain slot keeps local image paths out of the FBX.
    material = bpy.data.materials.new("MI_" + name)
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.material_index = 0
    rig = rig_for(name, module.BONES)
    obj.parent = rig
    obj.modifiers.new("Armature", 'ARMATURE').object = rig
    full = obj.data.copy()
    build.export(folder / f"SKM_{name}.fbx", [rig, obj])
    counts = [len(full.polygons)]
    for level, (share, smallest) in LEVELS.items():
        obj.data = full.copy()
        counts.append(detail.reduce(obj, round(len(full.polygons) * share), smallest))
        obj.name = obj.data.name = f"SKM_{name}_LOD{level}"
        build.export(folder / "LOD" / f"{obj.name}.fbx", [rig, obj])
    return folder, name, counts, module


def verify(folder, name, counts, module):
    """Import every file again: one slot, one UV set, rigid weights, right bones, no local paths."""
    first = None
    for level, count in enumerate(counts):
        path = folder / (f"LOD/SKM_{name}_LOD{level}.fbx" if level else f"SKM_{name}.fbx")
        payload = path.read_bytes().lower()
        if any(mark in payload for mark in (b"/home/", b"/users/", b"\\users\\", b"/tmp/", b"/mnt/")):
            raise ValueError(f"Local path in {path.name}")
        build.clear()
        bpy.ops.import_scene.fbx(filepath=str(path))
        obj, = [o for o in bpy.data.objects if o.type == 'MESH']
        rig, = [o for o in bpy.data.objects if o.type == 'ARMATURE']
        mesh = obj.data
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        box = [f(a) for a in zip(*points) for f in (min, max)]
        first = first or box
        drift = max(abs(a - b) for a, b in zip(first, box))
        place = {b.name: rig.matrix_world @ b.head_local for b in rig.data.bones}
        off = max(abs(p - q) for key, at in module.BONES.items() for p, q in zip(place[key], at))
        if (len(mesh.polygons) != count or len(mesh.uv_layers) != 1 or [m.name for m in mesh.materials] != ["MI_" + name]
                or any(len(v.groups) != 1 for v in mesh.vertices) or set(place) != {"root", *module.BONES}
                or off > .01 or drift > .8):
            raise ValueError(f"{path.name}: {len(mesh.polygons)} of {count}, outline drift {drift:.2f}, bones off {off:.2f}")
    print("PASS", name, " / ".join(map(str, counts)), "triangles,",
          "box " + ", ".join(f"{v:.1f}" for v in first), flush=True)


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    for weapon in sys.argv[2:] or WEAPONS:
        began = time.time()
        verify(*produce(weapon, target))
        print(f"{weapon}: {time.time() - began:.0f} s", flush=True)

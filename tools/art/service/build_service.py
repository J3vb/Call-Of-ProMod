"""Build the service weapons and one shared master. Run from the repository root.

    blender -b --factory-startup --python-exit-code 1 -P tools/art/service/build_service.py

Overwrites ArtSource/Weapons/Service. The older weapon masters only supply their skeletons.
Run tools/art/equipment/build_equipment.py afterwards for the distance levels and the checks.
"""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build
import heritage
import modern
from parts import Service

OUT = build.ART / "Weapons" / "Service"
# Builder, master that owns the skeleton, bones moved from that skeleton.
# The builders place the port and handle on +Y. Alder already has them on -Y, the right-hand side.
WEAPONS = {
    "Alder": (heritage.rifle, "Alder", {}, False),
    "Kestrel": (modern.carbine, "Kestrel", {}, True),
    "Harrier": (modern.pistol, "Sidearm/Harrier", {}, True),
    "Shrike": (modern.compact, "SpecOps/Shrike", {}, True),
    "Osprey": (modern.pump, "Demolitions/Osprey", {}, True),
    "Merlin": (modern.marksman, "Alder", {}, True),
    "Sparrow": (heritage.sparrow, "Kestrel", {"magazine": (28.4, 0, 3), "muzzle": (56, 0, 7)}, True),
}


def skeleton(name, source, moved):
    with bpy.data.libraries.load(str(build.ART / "Weapons" / (source + ".blend"))) as (found, target):
        target.objects = [n for n in found.objects if n == "SKM_" + Path(source).name]
    old, = target.objects
    # A copy, because appended blocks remember the path they came from.
    source_rig = old.find_armature()
    rig = source_rig.copy()
    rig.data = source_rig.data.copy()
    bpy.context.collection.objects.link(rig)
    source_data = source_rig.data
    bpy.data.objects.remove(old)
    bpy.data.objects.remove(source_rig)
    bpy.data.armatures.remove(source_data)
    rig.animation_data_clear()
    rig.name = "Armature"
    rig.data.name = "SK_" + name
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
    if moved:
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        for key, place in moved.items():
            bone = rig.data.edit_bones[key]
            shift = Vector(place) - bone.head
            bone.head += shift
            bone.tail += shift
        bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def assemble(name, material):
    make, source, moved, mirrored = WEAPONS[name]
    rig = skeleton(name, source, moved)
    g = Service()
    make(g)
    obj = g.wrap(name, "SKM_" + name, rig, material)
    if mirrored:
        for vert in obj.data.vertices:
            vert.co.y *= -1
        obj.data.flip_normals()
        obj.data.update()
    return rig, obj


def main():
    for name in WEAPONS:
        build.clear()
        rig, obj = assemble(name, bpy.data.materials.new("MI_Field"))
        build.export(OUT / f"SKM_{name}.fbx", [rig, obj])
        print(f"{name} {len(obj.data.polygons)} triangles", flush=True)
    # The master keeps the maps for a colour preview.
    from equipment import build_equipment
    build.clear()
    material = bpy.data.materials.new("MI_Field")
    build.shade(material, True)
    for index, name in enumerate(WEAPONS):
        rig, obj = assemble(name, material)
        rig.name = "Armature_" + name
        rig.location.y = 40 * index
    # Appending leaves the old actions behind, and the path of every source master.
    for stale in (bpy.data.actions, bpy.data.libraries):
        for block in list(stale):
            stale.remove(block)
    bpy.data.orphans_purge(do_recursive=True)
    build_equipment.plain_paths()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Service.blend"), relative_remap=False, compress=False)


if __name__ == "__main__":
    main()

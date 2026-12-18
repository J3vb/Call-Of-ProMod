"""Measure hydrated Field sources in Blender and check every modular loadout."""

from itertools import product
from pathlib import Path

import bpy

ART = Path(__file__).resolve().parents[2] / "ArtSource"
MAPS = {ART / "Materials" / f"T_Field_{key}.png" for key in ("BC", "N", "ORM")}
MODULES = ("Body", "Helmet", "Vest", "Gear", "Arms")
OUTFITS = ("FieldModern", "FieldHeritage")
WEAPONS = {"Alder": 17_000, "Kestrel": 23_000}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def measure(name, textures):
    gun = name in WEAPONS
    folder = ART / ("Weapons" if gun else "Characters")
    bpy.ops.wm.open_mainfile(filepath=str(folder / f"{name}.blend"), load_ui=False, use_scripts=False)
    objects = bpy.context.scene.objects
    rig, = [obj for obj in objects if obj.type == 'ARMATURE']
    joints = len(rig.data.bones)
    require(0 < joints <= (8 if gun else 64), f"{name} has {joints} bones")
    parts = {}
    for obj in objects:
        if obj.type != 'MESH':
            continue
        part = obj.name.split("_")[-1]
        require(part not in parts and obj.find_armature() == rig, f"Unexpected module {obj.name}")
        require(len(obj.material_slots) == 1, f"{obj.name} needs one material slot")
        material = obj.material_slots[0].material
        images = [node.image for node in material.node_tree.nodes if node.type == 'TEX_IMAGE']
        paths = {Path(bpy.path.abspath(image.filepath)).resolve() for image in images}
        require(len(images) == 3 and paths == MAPS, f"{obj.name} must share the Field atlas")
        for image in images:
            width, height = image.size
            require(width == height and width in (2048, 4096), f"Invalid atlas size for {image.name}")
            textures[image.name] = width
        mesh = obj.data
        mesh.calc_loop_triangles()
        parts[part] = len(mesh.loop_triangles)
        peak = max(len(vertex.groups) for vertex in mesh.vertices)
        require(0 < peak <= (1 if gun else 4), f"{obj.name} has {peak} influences per vertex")
        print(f"{obj.name}: {parts[part]:,} triangles, {joints} rig bones, {peak} max influences, 1 slot")
    require(parts.keys() == ({name} if gun else set(MODULES)), f"{name} module list changed")
    if gun:
        require(parts[name] <= WEAPONS[name], f"{name} exceeds {WEAPONS[name]} triangles")
    return parts


def mip_bytes(size):
    # Conservative 16-byte BC blocks for all three maps, including the mip tail.
    return sum(16 * ((2**level + 3) // 4)**2 for level in range(size.bit_length()))


def main():
    textures = {}
    sources = {name: measure(name, textures) for name in (*OUTFITS, *WEAPONS)}
    require(len(textures) == 3 and len(set(textures.values())) == 1, "Inconsistent atlas sharing")
    mib = sum(map(mip_bytes, textures.values())) / 2**20
    require(mib <= 65, f"Shared texture budget exceeded at {mib:.2f} MiB")
    print(f"Shared mip estimate: {mib:.2f} MiB")

    # Choose the era of each module independently. One base-pass section per slot.
    fp, tp, count = 0, 0, 0
    for selection in product(OUTFITS, repeat=len(MODULES)):
        parts = {key: sources[era][key] for key, era in zip(MODULES, selection)}
        require(parts["Arms"] <= 18_000 and sum(parts.values()) <= 40_000,
                f"Character triangle budget exceeded by {selection}")
        for gun in WEAPONS:
            count += 1
            fp = max(fp, parts["Arms"] + sources[gun][gun])
            tp = max(tp, sum(parts.values()) + sources[gun][gun])
    fp_sections, tp_sections = 2, len(MODULES) + 1
    require(fp <= 41_000 and tp <= 63_000 and tp_sections <= 6, "Loadout budget exceeded")
    print(f"{count} combinations. Peak FP {fp:,} triangles / {fp_sections} sections, "
          f"TP {tp:,} triangles / {tp_sections} sections")
    for remote in (7, 15, 31):
        print(f"FP + {remote} visible TP at LOD0: {fp + tp * remote:,} triangles, "
              f"{fp_sections + tp_sections * remote} estimated base-pass draws")


if __name__ == "__main__":
    main()

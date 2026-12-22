"""Measure hydrated Field sources in Blender and check every outfit with every weapon."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factions import HEADS, OUTFITS, skinned

ART = Path(__file__).resolve().parents[2] / "ArtSource"
MODULES = ("Body", "Helmet", "Vest", "Gear", "Arms")
WEAPONS = {"Alder": 17_000, "Kestrel": 23_000}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def maps(stem):
    return {ART / "Materials" / f"{stem}_{key}.png" for key in ("BC", "N", "ORM")}


def measure(name, textures, modules=MODULES):
    gun = name in WEAPONS
    stem = f"T_{name}" if modules != MODULES or not gun and skinned(name) else "T_Field"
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
        require(len(images) == 3 and paths == maps(stem), f"{obj.name} must use the {stem} maps")
        for image in images:
            width, height = image.size
            require(width == height and width in ((2048, 4096) if modules == MODULES else (1024,)), f"Invalid atlas size for {image.name}")
            textures.setdefault(stem, {})[Path(image.filepath).stem] = width
        mesh = obj.data
        mesh.calc_loop_triangles()
        parts[part] = len(mesh.loop_triangles)
        peak = max(len(vertex.groups) for vertex in mesh.vertices)
        require(0 < peak <= (1 if gun else 4), f"{obj.name} has {peak} influences per vertex")
        print(f"{obj.name}: {parts[part]:,} triangles, {joints} rig bones, {peak} max influences, 1 slot")
    require(parts.keys() == ({name} if gun else set(modules)), f"{name} module list changed")
    if gun:
        require(parts[name] <= WEAPONS[name], f"{name} exceeds {WEAPONS[name]} triangles")
    return parts


def mip_bytes(size):
    # Conservative 16-byte BC blocks for all three maps, including the mip tail.
    return sum(16 * ((2**level + 3) // 4)**2 for level in range(size.bit_length()))


def distance_meshes(name, modules):
    parts = {}
    for part in modules:
        stem = f"SKM_{name}_{part}_LOD1"
        path = ART / "Characters" / "LOD1" / f"{stem}.fbx"
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(path), colors_type='LINEAR')
        obj, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        require(obj.name == stem and len(obj.material_slots) == 1, f"Unexpected module {stem}")
        require(len(obj.find_armature().data.bones) <= 64, f"Extra joints on {stem}")
        obj.data.calc_loop_triangles()
        parts[part] = len(obj.data.loop_triangles)
    print(f"{name} LOD1 triangles: {parts}")
    return parts


def heads(name):
    return [f"Helmet{head}" for head in HEADS.get(name, ())]


def heaviest(name, parts):
    """The game shows one headgear module at a time. Budget the largest."""
    return {**{part: parts[part] for part in MODULES}, "Helmet": max(parts[part] for part in ("Helmet", *heads(name)))}


def loadouts(sources, tier, arm_cap, body_cap, total_cap):
    # FieldView loads all five modules of one outfit. One base-pass section per slot.
    fp, tp, count = 0, 0, 0
    for outfit in OUTFITS:
        parts = sources[outfit]
        require(parts["Arms"] <= arm_cap and sum(parts.values()) <= body_cap,
                f"Character triangle budget exceeded by {outfit}")
        for gun in WEAPONS:
            count += 1
            fp = max(fp, parts["Arms"] + sources[gun][gun])
            tp = max(tp, sum(parts.values()) + sources[gun][gun])
    fp_sections, tp_sections = 2, len(MODULES) + 1
    require(fp <= 41_000 and tp <= total_cap and tp_sections <= 6, "Loadout budget exceeded")
    print(f"LOD{tier}: {count} combinations. Peak FP {fp:,} triangles / {fp_sections} sections, "
          f"TP {tp:,} triangles / {tp_sections} sections")
    return fp, tp


def main():
    textures = {}
    sources = {name: measure(name, textures) for name in (*OUTFITS, *WEAPONS)}
    for name in OUTFITS:
        for head in HEADS.get(name, ()):
            sources[name] |= measure(f"{name}_{head}", textures, (f"Helmet{head}",))
    # A match loads the shared atlas plus the own maps of at most two teams.
    total = {}
    for stem, sizes in textures.items():
        require(len(sizes) == 3 and len(set(sizes.values())) == 1, f"Inconsistent map set {stem}")
        total[stem] = sum(map(mip_bytes, sizes.values())) / 2**20
        limit = 65 if stem == "T_Field" else 17 if stem[2:] in OUTFITS else 4.5
        require(total[stem] <= limit, f"{stem} texture budget exceeded at {total[stem]:.2f} MiB")
        print(f"{stem} mip estimate: {total[stem]:.2f} MiB")
    own = sorted((sum(total.get(stem, 0) for stem in (f"T_{name}", *(f"T_{name}_{head}" for head in HEADS.get(name, ()))))
                  for name in OUTFITS), reverse=True)
    print(f"Peak texture estimate per match: {total['T_Field'] + sum(own[:2]):.2f} MiB")

    fp, tp = loadouts(sources | {name: heaviest(name, sources[name]) for name in OUTFITS}, 0, 20_000, 53_000, 73_000)
    reduced = {name: distance_meshes(name, (*MODULES, *heads(name))) for name in OUTFITS}
    for name in OUTFITS:
        for part in reduced[name]:
            require(reduced[name][part] <= sources[name][part], f"LOD1 growth on {name} {part}")
    _, mid = loadouts(sources | {name: heaviest(name, reduced[name]) for name in OUTFITS}, 1, 18_000, 40_000, 63_000)
    for remote in (7, 15, 31):
        print(f"FP + {remote} visible TP: {fp + tp * remote:,} triangles near, "
              f"{fp + mid * remote:,} with remote LOD1, "
              f"{2 + (len(MODULES) + 1) * remote} estimated base-pass draws")


if __name__ == "__main__":
    main()

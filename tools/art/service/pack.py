"""Build finished weapons from their modules: textures, near mesh, two distance meshes and a master.

    python tools/art/service/pack.py GUNS_DIR OUT_DIR [Name ...]
    python tools/art/service/pack.py GUNS_DIR OUT_DIR [Name ...] --verify

GUNS_DIR holds one module per weapon with build(gun). It may set BONES to move or add bones.
A module with STATIC = True, such as a scope, becomes SM_<Name>.fbx without a skeleton.
LOOSE = {bone: (x, y, z)} is for reload parts such as a cartridge. Draw them, and give their BONES,
where they sit during the reload. The shift parks part and bone inside the weapon, where nothing
shows. An animation puts the part in place by moving the bone back by that shift.
NAME overrides the asset name, which is otherwise the file name with a capital.
OUT_DIR gets SKM_<Name>.fbx, LOD/, Textures/T_<Name>_BC|ORM|N.png and Masters/<Name>.blend.
Other weapon sets use this script too, with their own two folders.
"""

import importlib.util
from pathlib import Path
import sys
import time

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "equipment")]
import build
import detail
import surface
from solid import Gun, park, spread

BONES = dict(bolt=(0, 0, 7), magazine=(10, 0, 3), trigger=(5, 0, 3), sight=(0, 0, 12),
             support_l=(21, 0, 3), muzzle=(54, 0, 7))
# Share of the full triangle count and the smallest shell that survives, in cm.
LEVELS = {1: (.45, .9), 2: (.15, 2.2)}
SIZE = 2048
SAMPLES = 4


def module(path):
    spec = importlib.util.spec_from_file_location("gun_" + path.stem, path)
    found = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(found)
    return found


def bones(found):
    places = {**BONES, **getattr(found, "BONES", {})}
    for key, shift in getattr(found, "LOOSE", {}).items():
        places[key] = tuple(a + b for a, b in zip(places[key], shift))
    return places


def title(path, found):
    name = getattr(found, "NAME", path.stem.capitalize())
    return name, ("SM_" if getattr(found, "STATIC", False) else "SKM_") + name


def rig(name, places):
    obj = bpy.data.objects.new("Armature", bpy.data.armatures.new("SK_" + name))
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    root = obj.data.edit_bones.new("root")
    root.head, root.tail = (0, 0, 0), (0, 5, 0)
    for key, (x, y, z) in places.items():
        bone = obj.data.edit_bones.new(key)
        bone.head, bone.tail, bone.parent = (x, y, z), (x + 2, y, z), root
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.data.display_type = 'STICK'
    return obj


def bind(obj, armature):
    obj.parent = armature
    obj.modifiers.new("Armature", 'ARMATURE').object = armature


def plain(obj, name):
    """An untextured slot keeps local paths out of the FBX."""
    obj.data.materials.clear()
    obj.data.materials.append(bpy.data.materials.new("MI_" + name))
    for face in obj.data.polygons:
        face.material_index = 0


def make(path, out):
    start = time.time()
    found = module(path)
    name, asset = title(path, found)
    build.clear()
    gun = Gun(name)
    found.build(gun)
    obj = gun.assemble()
    surface.unwrap(obj)
    loose = getattr(found, "LOOSE", {})
    spread(obj, loose)
    maps = surface.bake(obj, out / "Textures", SIZE, SAMPLES)
    park(obj, loose)
    plain(obj, name)
    obj.name = obj.data.name = asset
    static = asset.startswith("SM_")
    armature = None if static else rig(name, bones(found))
    if static:
        obj.vertex_groups.clear()
    full, counts = obj.data.copy(), [len(obj.data.polygons)]
    if armature:
        bind(obj, armature)
    build.export(out / f"{asset}.fbx", [o for o in (armature, obj) if o])
    for level, (share, smallest) in LEVELS.items():
        far = obj.copy()
        far.data = full.copy()
        far.name = far.data.name = f"{asset}_LOD{level}"
        bpy.context.collection.objects.link(far)
        counts.append(detail.reduce(far, round(counts[0] * share), smallest))
        build.export(out / "LOD" / f"{far.name}.fbx", [o for o in (armature, far) if o])
        bpy.data.objects.remove(far)
    # The master shows the maps through relative paths.
    surface.textured(obj.data.materials[0], maps)
    bpy.data.orphans_purge(do_recursive=True)
    for image in bpy.data.images:
        if image.source == 'FILE':
            image.filepath_raw = "/" * 1023
            image.filepath = "//../Textures/" + image.name.split(".")[0] + ".png"
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    (out / "Masters").mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Masters" / f"{name}.blend"), relative_remap=False, compress=False)
    print(f"{name}: {' / '.join(map(str, counts))} triangles in {time.time() - start:.0f} s", flush=True)


def load(path, name):
    if any(mark in path.read_bytes().lower() for mark in (b"/home/", b"/users/", b"\\users\\")):
        raise ValueError(f"Local path in {path.name}")
    build.clear()
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj, = [o for o in bpy.data.objects if o.type == 'MESH']
    armature = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
    mesh = obj.data
    if [m.name for m in mesh.materials] != ["MI_" + name] or len(mesh.uv_layers) != 1 or mesh.color_attributes:
        raise ValueError(f"Expected one MI_{name} slot, one UV set and no vertex colour in {path.name}")
    if any(len(v.groups) != (1 if armature else 0) for v in mesh.vertices):
        raise ValueError(f"Weights must stay rigid in {path.name}")
    if any(not -.001 <= x <= 1.001 for uv in mesh.uv_layers[0].uv for x in uv.vector):
        raise ValueError(f"UV outside the map in {path.name}")
    groups = {g.index: g.name for g in obj.vertex_groups}
    box = [(min(a), max(a)) for a in zip(*(obj.matrix_world @ v.co for v in mesh.vertices))]
    heads = {b.name: tuple(round(x, 2) for x in b.head_local) for b in armature.data.bones} if armature else {}
    return len(mesh.polygons), box, heads, {groups[v.groups[0].group] for v in mesh.vertices if armature}


def verify(path, out):
    found = module(path)
    name, asset = title(path, found)
    full, box, heads, used = load(out / f"{asset}.fbx", name)
    wanted = {"root": (0, 0, 0), **{k: tuple(round(x, 2) for x in v) for k, v in bones(found).items()}}
    if asset.startswith("SM_"):
        wanted = {}
    if heads != wanted:
        raise ValueError(f"{name}: bones {heads}, expected {wanted}")
    row = [full]
    for level, (share, _) in LEVELS.items():
        count, far, rest, skin = load(out / "LOD" / f"{asset}_LOD{level}.fbx", name)
        drift = max(abs(x - y) for p, q in zip(box, far) for x, y in zip(p, q))
        if rest != heads or skin - used or count > full * share * 1.05 or drift > .7:
            raise ValueError(f"{name} LOD{level}: {count} triangles, outline drift {drift:.2f} cm")
        row.append(count)
    for key in ("BC", "ORM", "N"):
        image = bpy.data.images.load(str(out / "Textures" / f"T_{name}_{key}.png"))
        if tuple(image.size) != (SIZE, SIZE):
            raise ValueError(f"{image.name} is {tuple(image.size)}")
    if b"/home/" in (out / "Masters" / f"{name}.blend").read_bytes().lower():
        raise ValueError(f"Local path in {name}.blend")
    print("PASS", name, " / ".join(map(str, row)), [tuple(round(x, 1) for x in side) for side in box], flush=True)


def main(args):
    check = "--verify" in args
    source, out, *names = [a for a in args if a != "--verify"]
    names = [name.lower() for name in names]
    out = Path(out).resolve()
    for path in sorted(Path(source).resolve().glob("*.py")):
        if names and path.stem.lower() not in names:
            continue
        if not check:
            make(path, out)
        verify(path, out)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

"""UE 5.9 Python commandlet. Import the grenade props and the service weapons with distance levels.

Run it with the editor closed, see docs/art/Equipment/README.md. New props are created once.
Existing weapons are replaced in place and keep their skeleton. A digest of the source files is
stored on each weapon, so a second run changes nothing.
"""

import hashlib
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_arsenal as arsenal

ROOT = Path(__file__).resolve().parents[2]
PROPS = ("SM_FieldFrag", "SM_FieldFlash")
WEAPONS = ("SKM_Alder", "SKM_Kestrel", "SKM_Harrier", "SKM_Shrike", "SKM_Osprey")
NEW_WEAPONS = ("SKM_Merlin", "SKM_Sparrow")
TAG = "FieldServiceSHA256"
LEVELS = (1, 2)
# Height of the bounds on screen at which each level takes over.
PROP_SCREENS = (1.0, .06, .02)
WEAPON_SCREENS = (1.0, .30, .10)


def fbx(path):
    arsenal.require(path.read_bytes()[:18] == b"Kaydara FBX Binary", f"Invalid FBX or LFS pointer: {path.name}")
    return str(path)


def add_prop(name, material):
    path = f"{arsenal.TARGET}/{name}"
    if arsenal.EDITOR.does_asset_exist(path):
        ue.log(f"Field {name} already present")
        return []
    source = ROOT / "ArtSource/Equipment"
    fbx(source / f"{name}.fbx")
    mesh = arsenal.import_mesh(source / f"{name}.fbx", False, True)
    slots = mesh.get_editor_property("static_materials")
    arsenal.require(len(slots) == 1, f"Expected one hardware slot for {name}")
    mesh.set_material(0, material)
    tools = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    for level in LEVELS:
        result = tools.import_lod(mesh, level, fbx(source / f"LOD/{name}_LOD{level}.fbx"))
        arsenal.require(result == level, f"LOD{level} import failed for {name}")
    arsenal.require(tools.set_lod_screen_sizes(mesh, PROP_SCREENS), f"No screen sizes for {name}")
    arsenal.require(mesh.get_num_lods() == 3, f"Expected three levels for {name}")
    ue.log(f"Field {name} new: {mesh.get_bounds()}")
    return [mesh]


def add_weapon(name, material, expected):
    source = ROOT / "ArtSource/Weapons"
    files = [source / f"Service/{name}.fbx"] + [source / f"LOD/{name}_LOD{level}.fbx" for level in LEVELS]
    digest = hashlib.sha256(b"".join(Path(fbx(path)).read_bytes() for path in files)).hexdigest()
    path = f"{arsenal.TARGET}/{name}"
    old = arsenal.EDITOR.load_asset(path) if arsenal.EDITOR.does_asset_exist(path) else None
    arsenal.require(old is not None or not expected, f"Missing weapon {name}")
    skeleton = None
    if old is not None:
        arsenal.require(isinstance(old, ue.SkeletalMesh), f"Unexpected asset {name}")
        if arsenal.EDITOR.get_metadata_tag(old, TAG) == digest:
            ue.log(f"Field {name} already current")
            return []
        skeleton = old.get_editor_property("skeleton")
        arsenal.require(skeleton is not None, f"No skeleton on {name}")
    rig = skeleton.get_path_name() if skeleton else arsenal.asset_path(name + "_Skeleton")
    mesh = arsenal.import_mesh(files[0], True, skeleton=skeleton)
    skeleton = mesh.get_editor_property("skeleton")
    arsenal.require(skeleton and skeleton.get_path_name() == rig
                    and mesh.get_path_name() == arsenal.asset_path(name), f"Wrong rig or path for {name}")
    slots = mesh.get_editor_property("materials")
    arsenal.require(len(slots) == 1, f"Expected one hardware slot for {name}")
    slot = slots[0].copy()
    slot.set_editor_property("material_interface", material)
    slots[0] = slot
    mesh.set_editor_property("materials", slots)
    tools = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
    for level in LEVELS:
        result = tools.import_lod(mesh, level, str(files[level]))
        arsenal.require(result == level, f"LOD{level} import failed for {name}")
    count = tools.get_lod_count(mesh)
    arsenal.require(count == 3, f"Expected three levels for {name}")
    info = mesh.get_editor_property("lod_info")
    for level, size in enumerate(WEAPON_SCREENS):
        screen = ue.PerPlatformFloat()
        screen.set_editor_property("default", size)
        entry = info[level].copy()
        entry.set_editor_property("screen_size", screen)
        info[level] = entry
    mesh.set_editor_property("lod_info", info)
    ue.log(f"Field {name} vertices {[tools.get_num_verts(mesh, i) for i in range(count)]}")
    arsenal.EDITOR.set_metadata_tag(mesh, TAG, digest)
    return [skeleton, mesh]


def main():
    arsenal.require(arsenal.PROJECT.parent == ROOT, "Run against this checkout only")
    material = arsenal.EDITOR.load_asset(arsenal.MATERIAL)
    arsenal.require(material is not None, "Field hardware material missing")
    flag = "Interchange.FeatureFlags.Import.Enable"
    previous = ue.SystemLibrary.get_console_variable_bool_value(flag)
    pending = []
    try:
        ue.SystemLibrary.execute_console_command(None, f"{flag} 0")
        for name in PROPS:
            pending.extend(add_prop(name, material))
        for name in WEAPONS:
            pending.extend(add_weapon(name, material, True))
        for name in NEW_WEAPONS:
            pending.extend(add_weapon(name, material, False))
        for asset in pending:
            arsenal.require(arsenal.EDITOR.save_loaded_asset(asset, False), f"Save failed for {asset.get_name()}")
    finally:
        ue.SystemLibrary.execute_console_command(None, f"{flag} {int(previous)}")
    ue.log(f"Field equipment ready, {len(pending)} packages saved")


if __name__ == "__main__":
    main()

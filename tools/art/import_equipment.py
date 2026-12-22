"""UE 5.9 Python commandlet. Import the grenade props and add distance levels to the weapons.

Run it with the editor closed, see docs/art/Equipment/README.md. New props are created once.
A weapon that already has more than one LOD is left alone, so a second run changes nothing.
"""

from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_arsenal as arsenal

ROOT = Path(__file__).resolve().parents[2]
PROPS = ("SM_FieldFrag", "SM_FieldFlash")
WEAPONS = ("SKM_Alder", "SKM_Kestrel", "SKM_Harrier", "SKM_Shrike", "SKM_Osprey")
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


def add_levels(name):
    mesh = arsenal.EDITOR.load_asset(f"{arsenal.TARGET}/{name}")
    arsenal.require(isinstance(mesh, ue.SkeletalMesh), f"Missing weapon {name}")
    tools = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
    if tools.get_lod_count(mesh) > 1:
        ue.log(f"Field {name} already has distance levels")
        return []
    for level in LEVELS:
        path = fbx(ROOT / f"ArtSource/Weapons/LOD/{name}_LOD{level}.fbx")
        result = tools.import_lod(mesh, level, path)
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
    return [mesh]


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
            pending.extend(add_levels(name))
        for asset in pending:
            arsenal.require(arsenal.EDITOR.save_loaded_asset(asset, False), f"Save failed for {asset.get_name()}")
    finally:
        ue.SystemLibrary.execute_console_command(None, f"{flag} {int(previous)}")
    ue.log(f"Field equipment ready, {len(pending)} packages saved")


if __name__ == "__main__":
    main()

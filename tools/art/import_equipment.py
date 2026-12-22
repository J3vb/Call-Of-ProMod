"""Import the grenade props and every weapon set with its own maps.

Run it in UE 5.9 with -ExecutePythonScript, see docs/art/Equipment/README.md. A commandlet has no
static mesh subsystem. Python cannot reach the LOD screen sizes of skeletal meshes in 5.9, so
weapons keep the engine defaults. New props are created once. Unreal also stores the full path of
every LOD file. Run tools/local_paths.py --fix afterwards, before the commit.
A weapon set is a folder under ArtSource/Weapons written by tools/art/service/pack.py. Existing
weapons are replaced in place and keep their skeleton. A digest of the source files is stored on
each weapon, so a second run changes nothing.
"""

import hashlib
from pathlib import Path
import sys

import unreal as ue

# The script may run from a copy in a folder without spaces, so the project gives the checkout.
ROOT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve().parent
sys.path.insert(0, str(ROOT / "tools/art"))
import import_arsenal as arsenal
from import_field import set_source

PROPS = ("SM_FieldFrag", "SM_FieldFlash")
MAPS = ("BC", "N", "ORM")
SURFACE = "/Game/ProMod/Materials/Weapons/Field"
PARENT = "/Game/ProMod/Materials/Characters/Field/M_Field"
TAG = "FieldServiceSHA256"
LEVELS = (1, 2)
# Height of the bounds on screen at which each level takes over.
PROP_SCREENS = (1.0, .06, .02)
PART_SCREENS = (1.0, .30, .10)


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
    set_source(mesh, source / f"{name}.fbx", arsenal.TARGET)
    ue.log(f"Field {name} new: {mesh.get_bounds()}")
    return [mesh]


def weapon_sets():
    """Every folder that pack.py wrote: SKM_<Name>.fbx or SM_<Name>.fbx next to a Textures folder."""
    found = {}
    for textures in sorted((ROOT / "ArtSource/Weapons").glob("*/Textures")):
        for path in sorted(textures.parent.glob("S*M_*.fbx")):
            arsenal.require(path.stem not in found, f"{path.stem} is in two weapon sets")
            found[path.stem] = textures.parent
    arsenal.require(bool(found), "No weapon set in ArtSource/Weapons. Hydrate the LFS files first.")
    return found


def add_surface(weapon, files):
    """Import the three maps and point MI_<Name> at them."""
    name = weapon.split("_", 1)[1]
    kinds = ue.TextureCompressionSettings
    compression = {"BC": kinds.TC_DEFAULT, "N": kinds.TC_NORMALMAP, "ORM": kinds.TC_MASKS}
    tasks = []
    for key in MAPS:
        arsenal.require(files[key].read_bytes()[:4] == b"\x89PNG", f"Invalid PNG or LFS pointer: {files[key].name}")
        task = ue.AssetImportTask()
        task.filename = str(files[key])
        task.destination_path = SURFACE
        task.destination_name = f"T_{name}_{key}"
        task.automated = task.replace_existing = True
        task.save = False
        tasks.append(task)
    tools = ue.AssetToolsHelpers.get_asset_tools()
    tools.import_asset_tasks(tasks)
    path = f"{SURFACE}/MI_{name}"
    if arsenal.EDITOR.does_asset_exist(path):
        instance = arsenal.EDITOR.load_asset(path)
    else:
        instance = tools.create_asset(f"MI_{name}", SURFACE, ue.MaterialInstanceConstant,
                                      ue.MaterialInstanceConstantFactoryNew())
    arsenal.require(isinstance(instance, ue.MaterialInstanceConstant), f"No material for {weapon}")
    parent = arsenal.EDITOR.load_asset(PARENT)
    arsenal.require(parent is not None, "M_Field missing")
    library = ue.MaterialEditingLibrary
    library.set_material_instance_parent(instance, parent)
    textures = []
    for key in MAPS:
        texture = arsenal.EDITOR.load_asset(f"{SURFACE}/T_{name}_{key}")
        arsenal.require(isinstance(texture, ue.Texture2D), f"Texture import failed for T_{name}_{key}")
        set_source(texture, files[key], SURFACE)
        texture.set_editor_property("compression_settings", compression[key])
        texture.set_editor_property("srgb", key == "BC")
        texture.set_editor_property("flip_green_channel", key == "N")
        texture.set_editor_property("lod_group", ue.TextureGroup.TEXTUREGROUP_WEAPON_NORMAL_MAP if key == "N"
                                    else ue.TextureGroup.TEXTUREGROUP_WEAPON)
        library.set_material_instance_texture_parameter_value(instance, key, texture)
        arsenal.require(library.get_material_instance_texture_parameter_value(instance, key) == texture,
                        f"M_Field has no {key} parameter")
        textures.append(texture)
    library.update_material_instance(instance)
    return instance, textures


def package(name, source):
    """The maps, the three meshes and one digest over all of them."""
    short = name.split("_", 1)[1]
    maps = {key: source / f"Textures/T_{short}_{key}.png" for key in MAPS}
    files = [source / f"{name}.fbx"] + [source / f"LOD/{name}_LOD{level}.fbx" for level in LEVELS]
    payload = [Path(fbx(path)).read_bytes() for path in files] + [maps[key].read_bytes() for key in MAPS]
    return maps, files, hashlib.sha256(b"".join(payload)).hexdigest()


def add_part(name, source):
    """A loose part of a weapon, such as a scope. It has no skeleton."""
    maps, files, digest = package(name, source)
    path = f"{arsenal.TARGET}/{name}"
    if arsenal.EDITOR.does_asset_exist(path):
        old = arsenal.EDITOR.load_asset(path)
        arsenal.require(isinstance(old, ue.StaticMesh), f"Unexpected asset {name}")
        if arsenal.EDITOR.get_metadata_tag(old, TAG) == digest:
            ue.log(f"Field {name} already current")
            return []
    material, textures = add_surface(name, maps)
    mesh = arsenal.import_mesh(files[0], False, True, replace=True)
    for index in range(len(mesh.get_editor_property("static_materials"))):
        mesh.set_material(index, material)
    tools = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    for level in LEVELS:
        result = tools.import_lod(mesh, level, str(files[level]))
        arsenal.require(result == level, f"LOD{level} import failed for {name}")
    arsenal.require(tools.set_lod_screen_sizes(mesh, PART_SCREENS), f"No screen sizes for {name}")
    arsenal.require(mesh.get_num_lods() == 3, f"Expected three levels for {name}")
    set_source(mesh, files[0], arsenal.TARGET)
    arsenal.EDITOR.set_metadata_tag(mesh, TAG, digest)
    return [*textures, material, mesh]


def add_weapon(name, source):
    maps, files, digest = package(name, source)
    path = f"{arsenal.TARGET}/{name}"
    old = arsenal.EDITOR.load_asset(path) if arsenal.EDITOR.does_asset_exist(path) else None
    skeleton = None
    if old is not None:
        arsenal.require(isinstance(old, ue.SkeletalMesh), f"Unexpected asset {name}")
        if arsenal.EDITOR.get_metadata_tag(old, TAG) == digest:
            ue.log(f"Field {name} already current")
            return []
        skeleton = old.get_editor_property("skeleton")
        arsenal.require(skeleton is not None, f"No skeleton on {name}")
    material, textures = add_surface(name, maps)
    rig = skeleton.get_path_name() if skeleton else arsenal.asset_path(name + "_Skeleton")
    mesh = arsenal.import_mesh(files[0], True, skeleton=skeleton)
    skeleton = mesh.get_editor_property("skeleton")
    arsenal.require(skeleton and skeleton.get_path_name() == rig
                    and mesh.get_path_name() == arsenal.asset_path(name), f"Wrong rig or path for {name}")
    slots = mesh.get_editor_property("materials")
    # An import over an older mesh may keep its old slot, so every slot gets the new surface.
    for index in range(len(slots)):
        slot = slots[index].copy()
        slot.set_editor_property("material_interface", material)
        slots[index] = slot
    mesh.set_editor_property("materials", slots)
    tools = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
    for level in LEVELS:
        result = tools.import_lod(mesh, level, str(files[level]))
        arsenal.require(result == level, f"LOD{level} import failed for {name}")
    count = tools.get_lod_count(mesh)
    arsenal.require(count == 3, f"Expected three levels for {name}")
    ue.log(f"Field {name} vertices {[tools.get_num_verts(mesh, i) for i in range(count)]}")
    set_source(mesh, files[0], arsenal.TARGET)
    arsenal.EDITOR.set_metadata_tag(mesh, TAG, digest)
    return [*textures, material, skeleton, mesh]


def main():
    arsenal.require(ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem) is not None,
                    "Start the full editor with -ExecutePythonScript, not -run=pythonscript")
    material = arsenal.EDITOR.load_asset(arsenal.MATERIAL)
    arsenal.require(material is not None, "Field hardware material missing")
    flag = "Interchange.FeatureFlags.Import.Enable"
    previous = ue.SystemLibrary.get_console_variable_bool_value(flag)
    pending = []
    try:
        ue.SystemLibrary.execute_console_command(None, f"{flag} 0")
        for name in PROPS:
            pending.extend(add_prop(name, material))
        for name, source in weapon_sets().items():
            add = add_part if name.startswith("SM_") else add_weapon
            pending.extend(add(name, source))
        for asset in pending:
            arsenal.require(arsenal.EDITOR.save_loaded_asset(asset, False), f"Save failed for {asset.get_name()}")
    finally:
        ue.SystemLibrary.execute_console_command(None, f"{flag} {int(previous)}")
    ue.log(f"Field equipment ready, {len(pending)} packages saved")
    ue.log("Close the editor and run: python tools/local_paths.py --fix")


if __name__ == "__main__":
    main()

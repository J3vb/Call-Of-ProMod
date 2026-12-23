"""Update the imported operators in place and attach their distance levels.

Run in the UE 5.9 editor or a Python commandlet. Skeletons, clips, weapons and
material instances keep their packages. See docs/art/Import.md.
Python cannot reach the LOD screen sizes in 5.9, so the engine defaults stay.
"""

from pathlib import Path
import sys

import unreal as ue

HERE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).parent / "tools/art"
sys.path.insert(0, str(HERE))
from factions import HEADS, OUTFITS, skinned
from import_field import CHAR, EDITOR, GRAPH, SOURCE, SURFACE, TOOLS, set_source

PARTS = ("Body", "Arms", "Helmet", "Vest", "Gear")
RIGS = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def replace(path, directory, factory, options=None):
    task = ue.AssetImportTask()
    for key, value in dict(filename=str(path), destination_path=directory, destination_name=path.stem,
                           automated=True, replace_existing=True, replace_existing_settings=False,
                           save=False, factory=factory, options=options).items():
        task.set_editor_property(key, value)
    TOOLS.import_asset_tasks([task])
    package = f"{directory}/{path.stem}"
    require(any(obj.get_path_name() == f"{package}.{path.stem}" for obj in task.get_objects()),
            f"Import failed for {path.name}")
    asset = EDITOR.load_asset(package)
    set_source(asset, path, directory)
    return asset


def options(skeleton):
    ui = ue.FbxImportUI()
    for key, value in dict(automated_import_should_detect_type=False, import_as_skeletal=True,
                           import_mesh=True, mesh_type_to_import=ue.FBXImportType.FBXIT_SKELETAL_MESH,
                           import_animations=False, import_materials=False, import_textures=False,
                           create_physics_asset=False, skeleton=skeleton).items():
        ui.set_editor_property(key, value)
    data = ui.get_editor_property("skeletal_mesh_import_data")
    for key, value in dict(convert_scene=True, force_front_x_axis=False, convert_scene_unit=True,
                           import_uniform_scale=1.0, update_skeleton_reference_pose=True,
                           vertex_color_import_option=ue.VertexColorImportOption.REPLACE,
                           normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
        data.set_editor_property(key, value)
    return ui


def skin(outfit):
    """Import the own maps of an outfit or headgear and return them with its material instance."""
    settings = ue.TextureCompressionSettings
    kinds = dict(BC=settings.TC_DEFAULT, N=settings.TC_NORMALMAP, ORM=settings.TC_MASKS)
    path = f"{SURFACE}/MI_{outfit}"
    if EDITOR.does_asset_exist(path):
        instance = EDITOR.load_asset(path)
    else:
        instance = TOOLS.create_asset(f"MI_{outfit}", SURFACE, ue.MaterialInstanceConstant,
                                      ue.MaterialInstanceConstantFactoryNew())
    require(isinstance(instance, ue.MaterialInstanceConstant), f"Missing MI_{outfit}")
    parent = EDITOR.load_asset(f"{SURFACE}/M_Field")
    require(parent, "Missing M_Field")
    GRAPH.set_material_instance_parent(instance, parent)
    changed = []
    for key, compression in kinds.items():
        texture = replace(SOURCE / "Materials" / f"T_{outfit}_{key}.png", SURFACE, ue.TextureFactory())
        for name, value in dict(compression_settings=compression, srgb=key == "BC",
                                flip_green_channel=key == "N").items():
            texture.set_editor_property(name, value)
        GRAPH.set_material_instance_texture_parameter_value(instance, key, texture)
        require(GRAPH.get_material_instance_texture_parameter_value(instance, key) == texture,
                f"MI_{outfit} rejected {key}")
        changed.append(texture)
    GRAPH.update_material_instance(instance)
    return [*changed, instance]


def module(name, finish=None):
    # A new faction or headgear borrows the skeleton and material from the Modern module.
    known = EDITOR.does_asset_exist(f"{CHAR}/{name}")
    part = next(part for part in PARTS if name.split("_")[-1].startswith(part))
    old = EDITOR.load_asset(f"{CHAR}/{name if known else 'SKM_FieldModern_' + part}")
    require(isinstance(old, ue.SkeletalMesh), f"Missing {name}")
    skeleton = old.get_editor_property("skeleton")
    finish = finish or old.get_editor_property("materials")[0].get_editor_property("material_interface")
    mesh = replace(SOURCE / "Characters" / f"{name}.fbx", CHAR, ue.FbxFactory(), options(skeleton))
    require(mesh.get_editor_property("skeleton") == skeleton, f"{name} changed skeleton")
    for level in (1, 2, 3):
        path = SOURCE / "Characters" / f"LOD{level}" / f"{name}_LOD{level}.fbx"
        require(RIGS.import_lod(mesh, level, str(path)) == level, f"{name} LOD{level} import failed")
    require(RIGS.get_lod_count(mesh) == 4, f"{name} needs four levels")
    slots = mesh.get_editor_property("materials")
    require(len(slots) == 1, f"{name} has {len(slots)} material slots")
    slot = slots[0].copy()
    slot.set_editor_property("material_interface", finish)
    mesh.set_editor_property("materials", [slot])
    ue.log(f"Field {name}: {[RIGS.get_num_verts(mesh, level) for level in range(4)]} vertices per level")
    return mesh


def main():
    flag = "Interchange.FeatureFlags.Import.Enable"
    previous = ue.SystemLibrary.get_console_variable_bool_value(flag)
    ue.SystemLibrary.execute_console_command(None, f"{flag} 0")
    try:
        changed = []
        for key in ("BC", "N", "ORM"):
            old = EDITOR.load_asset(f"{SURFACE}/T_Field_{key}")
            keep = {name: old.get_editor_property(name)
                    for name in ("compression_settings", "srgb", "flip_green_channel")}
            new = replace(SOURCE / "Materials" / f"T_Field_{key}.png", SURFACE, ue.TextureFactory())
            for name, value in keep.items():
                new.set_editor_property(name, value)
            changed.append(new)
        for outfit in OUTFITS:
            # A faction without its own maps uses the shared atlas, not the Marine set.
            finish = None if skinned(outfit) else EDITOR.load_asset(f"{SURFACE}/MI_Field_Kit")
            require(skinned(outfit) or finish, "Missing MI_Field_Kit")
            if skinned(outfit):
                own = skin(outfit)
                finish = own[-1]
                changed.extend(own)
            for part in PARTS:
                changed.append(module(f"SKM_{outfit}_{part}", finish))
            for head in HEADS.get(outfit, ()):
                own = skin(f"{outfit}_{head}")
                changed.extend([*own, module(f"SKM_{outfit}_Helmet{head}", own[-1])])
        # Save only after every module passed its checks.
        for asset in changed:
            require(EDITOR.save_loaded_asset(asset, False), f"Save failed {asset.get_name()}")
        ue.log(f"FIELD UPDATED {len(changed)} packages")
    finally:
        ue.SystemLibrary.execute_console_command(None, f"{flag} {int(previous)}")


if __name__ == "__main__":
    main()

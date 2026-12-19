"""One-time Unreal Editor import. Read docs/art/Import.md before running."""

import os
from pathlib import Path

import unreal as ue

PROJECT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
SOURCE = PROJECT.parent / "ArtSource"
ROOT = "/Game/ProMod"
CHAR = ROOT + "/Characters/Field"
GUN = ROOT + "/Weapons/Field"
ANIM = ROOT + "/Animations/Field"
SURFACE = ROOT + "/Materials/Characters/Field"
FINISH = ROOT + "/Materials/Weapons/Field"
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
EDITOR = ue.EditorAssetLibrary
GRAPH = ue.MaterialEditingLibrary


def sources():
    for key in ("BC", "N", "ORM"):
        yield SOURCE / "Materials" / f"T_Field_{key}.png", SURFACE, None
    for outfit in ("FieldModern", "FieldHeritage"):
        for part in ("Body", "Arms", "Helmet", "Vest", "Gear"):
            yield SOURCE / "Characters" / f"SKM_{outfit}_{part}.fbx", CHAR, "Field"
    for gun in ("Alder", "Kestrel"):
        yield SOURCE / "Weapons" / f"SKM_{gun}.fbx", GUN, gun
    clips = ("Idle Walk Sprint Jump Land Crouch Prone LeanL LeanR Equip Switch "
             "ReloadAlder ReloadKestrel ADS")
    for kind in ("Field", "FieldFP"):
        for clip in clips.split():
            yield SOURCE / "Characters/Animations" / f"AS_{kind}_{clip}.fbx", ANIM, "Field"
    for gun in ("Alder", "Kestrel"):
        yield SOURCE / "Weapons/Animations" / f"AS_{gun}_Reload{gun}.fbx", ANIM, gun


def check_inputs():
    for directory in (CHAR, GUN, ANIM, SURFACE, FINISH):
        if EDITOR.does_directory_exist(directory):
            raise RuntimeError(f"Destination already exists. Inspect in Content Browser: {directory}")
    for path, _, _ in sources():
        signature = b"Kaydara FBX Binary" if path.suffix == ".fbx" else b"\x89PNG\r\n\x1a\n"
        with path.open("rb") as stream:
            if stream.read(len(signature)) != signature:
                raise RuntimeError(f"Invalid source or LFS pointer: {path.name}")


def set_source(asset, path, directory):
    # ArtSource lives outside the uproject. Do not serialize a machine-specific drive path.
    package_dir = PROJECT / "Content" / directory.removeprefix("/Game/")
    data = asset.get_editor_property("asset_import_data")
    data.scripted_add_filename(Path(os.path.relpath(path, package_dir)).as_posix(), 0, "")
    if Path(data.get_first_filename()).resolve() != path.resolve():
        raise RuntimeError(f"Unable to resolve source for {path.name}")


def import_asset(path, directory, skeleton=None):
    task = ue.AssetImportTask()
    task.set_editor_property("filename", str(path))
    task.set_editor_property("destination_path", directory)
    task.set_editor_property("destination_name", path.stem)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", False)
    task.set_editor_property("save", False)
    expected = ue.Texture2D
    if path.suffix == ".fbx":
        clip = directory == ANIM
        expected = ue.AnimSequence if clip else ue.SkeletalMesh
        if clip and not skeleton:
            raise RuntimeError(f"Missing target skeleton for {path.name}")
        kind = ue.FBXImportType.FBXIT_ANIMATION if clip else ue.FBXImportType.FBXIT_SKELETAL_MESH
        options = ue.FbxImportUI()
        options.set_editor_property("automated_import_should_detect_type", False)
        options.set_editor_property("import_as_skeletal", True)
        options.set_editor_property("import_mesh", not clip)
        options.set_editor_property("mesh_type_to_import", kind)
        options.set_editor_property("import_animations", clip)
        options.set_editor_property("import_materials", False)
        options.set_editor_property("import_textures", False)
        options.set_editor_property("create_physics_asset", False)
        options.set_editor_property("skeleton", skeleton)
        data = options.get_editor_property("anim_sequence_import_data" if clip else "skeletal_mesh_import_data")
        data.set_editor_property("convert_scene", True)
        data.set_editor_property("force_front_x_axis", False)
        data.set_editor_property("convert_scene_unit", True)
        data.set_editor_property("import_uniform_scale", 1.0)
        if clip:
            data.set_editor_property("use_default_sample_rate", True)
        else:
            if directory == CHAR:
                data.set_editor_property("vertex_color_import_option", ue.VertexColorImportOption.REPLACE)
            data.set_editor_property("normal_import_method", ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        task.set_editor_property("factory", ue.FbxFactory())
        task.set_editor_property("options", options)
    else:
        task.set_editor_property("factory", ue.TextureFactory())
    TOOLS.import_asset_tasks([task])
    assets = [obj for obj in task.get_objects() if isinstance(obj, expected)]
    if len(assets) != 1 or assets[0].get_path_name() != f"{directory}/{path.stem}.{path.stem}":
        raise RuntimeError(f"Unexpected importer result for {path.name}. Check the importer and Output Log.")
    set_source(assets[0], path, directory)
    return assets[0]


def create_materials(textures):
    parent = TOOLS.create_asset("M_Field", SURFACE, ue.Material, ue.MaterialFactoryNew())
    parent.set_editor_property("used_with_skeletal_mesh", True)
    settings = ue.TextureCompressionSettings
    sampler = ue.MaterialSamplerType
    prop = ue.MaterialProperty
    maps = (
        ("BC", settings.TC_DEFAULT, sampler.SAMPLERTYPE_COLOR, [("", prop.MP_BASE_COLOR)]),
        ("N", settings.TC_NORMALMAP, sampler.SAMPLERTYPE_NORMAL, [("", prop.MP_NORMAL)]),
        ("ORM", settings.TC_MASKS, sampler.SAMPLERTYPE_MASKS,
         [("R", prop.MP_AMBIENT_OCCLUSION), ("G", prop.MP_ROUGHNESS), ("B", prop.MP_METALLIC)]),
    )
    for row, (key, compression, sample, outputs) in enumerate(maps):
        texture = textures[key]
        texture.set_editor_property("compression_settings", compression)
        texture.set_editor_property("srgb", key == "BC")
        if key == "N":
            texture.set_editor_property("flip_green_channel", True)
        node = GRAPH.create_material_expression(parent, ue.MaterialExpressionTextureSampleParameter2D,
                                                -520, row * 340)
        node.set_editor_property("parameter_name", key)
        node.set_editor_property("texture", texture)
        node.set_editor_property("sampler_type", sample)
        if key == "BC":
            wear = GRAPH.create_material_expression(parent, ue.MaterialExpressionVertexColor, -520, -240)
            multiply = GRAPH.create_material_expression(parent, ue.MaterialExpressionMultiply, -210, -30)
            if not (GRAPH.connect_material_expressions(node, "", multiply, "A") and
                    GRAPH.connect_material_expressions(wear, "", multiply, "B")):
                raise RuntimeError("Cannot connect Field vertex shading")
            node = multiply
        for channel, target in outputs:
            if not GRAPH.connect_material_property(node, channel, target):
                raise RuntimeError(f"Cannot wire {key}/{channel}. Follow the manual material setup.")
    GRAPH.recompile_material(parent)
    instances = {}
    for folder, name, category in ((SURFACE, "MI_Field_Kit", CHAR), (FINISH, "MI_Field_Hardware", GUN)):
        instance = TOOLS.create_asset(name, folder, ue.MaterialInstanceConstant,
                                      ue.MaterialInstanceConstantFactoryNew())
        GRAPH.set_material_instance_parent(instance, parent)
        instances[category] = instance
    return instances


def main():
    check_inputs()
    flag = "Interchange.FeatureFlags.Import.Enable"
    previous = ue.SystemLibrary.get_console_variable_bool_value(flag)
    try:
        ue.SystemLibrary.execute_console_command(None, f"{flag} 0")
        import_collection()
    finally:
        ue.SystemLibrary.execute_console_command(None, f"{flag} {int(previous)}")


def import_collection():
    textures, rigs, materials = {}, {}, {}
    for path, directory, rig in sources():
        asset = import_asset(path, directory, rigs.get(rig))
        if directory == SURFACE:
            textures[path.stem.split("_")[-1]] = asset
            continue
        skeleton = asset.get_editor_property("skeleton")
        if not skeleton or skeleton != rigs.setdefault(rig, skeleton):
            raise RuntimeError(f"Skeleton mismatch on {path.name}")
        if directory != ANIM:
            if not materials:
                materials = create_materials(textures)
            slots = asset.get_editor_property("materials")
            if len(slots) != 1:
                raise RuntimeError(f"Expected a single trim slot on {path.name}")
            slot = slots[0].copy()
            slot.set_editor_property("material_interface", materials[directory])
            slots[0] = slot
            asset.set_editor_property("materials", slots)
            ue.log(f"Field mesh {path.stem}: {asset.get_bounds()}")
    for folder in (SURFACE, FINISH, CHAR, GUN, ANIM):
        if not EDITOR.save_directory(folder):
            raise RuntimeError(f"Save failed for {folder}")
    ue.log("Field import complete. Validate scale, materials and animation in the editor.")


if __name__ == "__main__":
    main()

"""Import the harbour set into /Game/ProMod/Sets/Haven. No level is touched.

First run studio.py with the word export. Then run this file with -ExecutePythonScript in the
full UE 5.9 editor; a commandlet has no static mesh subsystem. A second run replaces the same assets.
"""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/ProMod/Sets/Haven"
SOURCE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))/"Haven/Export"
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
GRAPH = ue.MaterialEditingLibrary


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


require(MESHES, "Start the full editor with -ExecutePythonScript, not -run=pythonscript")
require((SOURCE/"set.json").is_file(), "Run studio.py -- export first")


def bring(source, package, factory, options=None):
    require(source.is_file(), f"Missing {source.name}")
    task = ue.AssetImportTask()
    task.filename = str(source)
    task.destination_path, task.destination_name = package.rsplit("/", 1)
    task.automated = task.replace_existing = True
    task.save = False
    task.factory, task.options = factory, options
    TOOLS.import_asset_tasks([task])
    found = [obj.get_path_name().split(".")[0] for obj in task.get_objects()]
    require(found == [package], f"Unexpected import result for {source.name}: {found}")
    return ASSETS.load_asset(package)


def texture(key, suffix):
    asset = bring(SOURCE/f"T_{key}{suffix}.png", f"{ROOT}/Textures/T_Haven_{key}{suffix}", ue.TextureFactory())
    kind = ue.TextureCompressionSettings
    asset.set_editor_property("compression_settings", kind.TC_NORMALMAP if suffix else kind.TC_DEFAULT)
    asset.set_editor_property("srgb", not suffix)
    return asset


def material(key, props):
    package = f"{ROOT}/Materials/M_Haven_{key}"
    maps = [texture(key, suffix) for suffix in (("", "_N") if props["bump"] else ("",))]
    if ASSETS.does_asset_exist(package):
        asset = ASSETS.load_asset(package)
        GRAPH.delete_all_material_expressions(asset)
    else:
        folder, name = package.rsplit("/", 1)
        asset = TOOLS.create_asset(name, folder, ue.Material, ue.MaterialFactoryNew())
    asset.set_editor_property("two_sided", props["two_sided"])
    asset.set_editor_property("used_with_nanite", True)
    for image, slot, sampler, y in zip(maps, (ue.MaterialProperty.MP_BASE_COLOR, ue.MaterialProperty.MP_NORMAL),
                                       (ue.MaterialSamplerType.SAMPLERTYPE_COLOR, ue.MaterialSamplerType.SAMPLERTYPE_NORMAL), (-200, 200)):
        node = GRAPH.create_material_expression(asset, ue.MaterialExpressionTextureSample, -500, y)
        node.set_editor_property("texture", image)
        node.set_editor_property("sampler_type", sampler)
        GRAPH.connect_material_property(node, "RGB", slot)
    rough = GRAPH.create_material_expression(asset, ue.MaterialExpressionConstant, -300, 60)
    rough.set_editor_property("r", props["rough"])
    GRAPH.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS)
    GRAPH.recompile_material(asset)
    return asset, maps


def options():
    ui = ue.FbxImportUI()
    ui.automated_import_should_detect_type = False
    ui.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    ui.import_mesh = True
    ui.import_materials = ui.import_textures = False
    data = ui.static_mesh_import_data
    data.combine_meshes = True
    data.auto_generate_collision = False
    data.convert_scene = False
    data.build_nanite = True
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    return ui


def mesh(name, spec, surfaces):
    package = f"{ROOT}/{spec['group']}/SM_{name}"
    if ASSETS.does_asset_exist(package):
        MESHES.remove_collisions(ASSETS.load_asset(package))
    asset = bring(SOURCE/f"SM_{name}.fbx", package, ue.FbxFactory(), options())
    slots = [str(slot.material_slot_name) for slot in asset.get_editor_property("static_materials")]
    require(set(slots) == set(spec["slots"]), f"{name} has other material slots: {slots}")
    for index, key in enumerate(slots):
        asset.set_material(index, surfaces[key])
    settings = asset.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    # Shots, footsteps and decals trace the fallback. Keep it identical.
    settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.RELATIVE_ERROR)
    settings.set_editor_property("fallback_relative_error", 0.0)
    MESHES.set_nanite_settings(asset, settings, True)
    # Blender X is negated on import, as in the Crash map.
    box = asset.get_bounding_box()
    for expected, value in ((spec["hi"], (-box.min.x, box.max.y, box.max.z)), (spec["lo"], (-box.max.x, box.min.y, box.min.z))):
        require(all(abs(a*100-b) < .35 for a, b in zip(expected, value)), f"{name} axis or scale {box}")
    hulls = asset.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems")
    require(len(hulls) == len(spec["boxes"]), f"{name} has {len(hulls)} collision boxes, expected {len(spec['boxes'])}")
    return asset


ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Enable 0")
plan = json.loads((SOURCE/"set.json").read_text(encoding="utf-8"))
pending, surfaces = [], {}
for key, props in plan["materials"].items():
    surfaces[key], maps = material(key, props)
    pending += [*maps, surfaces[key]]
pending += [mesh(name, spec, surfaces) for name, spec in plan["assets"].items()]
# Validate every asset before the first save.
for asset in pending:
    require(ASSETS.save_loaded_asset(asset, False), f"Save failed {asset.get_name()}")
ue.log(f"HAVEN IMPORTED meshes={len(plan['assets'])} materials={len(surfaces)} packages={len(pending)}")

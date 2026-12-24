"""Import the Zandstad set into empty folders below /Game/ProMod/Environments/Zandstad.

Run with -ExecutePythonScript in the full UE 5.9 editor. It never replaces an asset
and saves nothing until every asset has passed its checks.
"""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/ProMod/Environments/Zandstad"
PROJECT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
SOURCE = PROJECT.parent/"ArtSource/Environments/Zandstad"
PLAN = json.loads((SOURCE/"zandstad.json").read_text(encoding="utf-8"))
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
GRAPH = ue.MaterialEditingLibrary


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def load(source, folder, factory, options=None):
    require(source.is_file() and source.stat().st_size > 1000, f"{source.name} is missing or an LFS pointer")
    task = ue.AssetImportTask()
    task.filename = str(source)
    task.destination_path = f"{ROOT}/{folder}"
    task.destination_name = source.stem
    task.automated = True
    task.replace_existing = False
    task.save = False
    task.factory = factory
    task.options = options
    TOOLS.import_asset_tasks([task])
    found = task.get_objects()
    require(len(found) == 1 and found[0].get_name() == source.stem, f"Unexpected import result for {source.name}")
    return found[0]


def texture(name, normal):
    asset = load(SOURCE/f"Textures/{name}.png", "Textures", ue.TextureFactory())
    kind = ue.TextureCompressionSettings
    asset.set_editor_property("compression_settings", kind.TC_NORMALMAP if normal else kind.TC_DEFAULT)
    asset.set_editor_property("srgb", not normal)
    return asset


def surface(key, spec, made):
    mat = TOOLS.create_asset(f"M_{key}", f"{ROOT}/Surfaces", ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("two_sided", spec["two_sided"])
    mat.set_editor_property("used_with_nanite", True)
    for normal in (False, True) if spec["bump"] else (False,):
        image = texture(f"T_{key}{'_N' if normal else ''}", normal)
        made.append(image)
        node = GRAPH.create_material_expression(mat, ue.MaterialExpressionTextureSample, -600, 300*normal)
        node.set_editor_property("texture", image)
        kind = ue.MaterialSamplerType
        node.set_editor_property("sampler_type", kind.SAMPLERTYPE_NORMAL if normal else kind.SAMPLERTYPE_COLOR)
        target = ue.MaterialProperty.MP_NORMAL if normal else ue.MaterialProperty.MP_BASE_COLOR
        GRAPH.connect_material_property(node, "RGB", target)
    rough = GRAPH.create_material_expression(mat, ue.MaterialExpressionConstant, -300, 200)
    rough.set_editor_property("r", spec["rough"])
    GRAPH.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS)
    GRAPH.recompile_material(mat)
    made.append(mat)
    return mat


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


def model(name, spec, surfaces):
    asset = load(SOURCE/f"FBX/SM_{name}.fbx", "Meshes", ue.FbxFactory(), options())
    slots = [str(slot.material_slot_name) for slot in asset.get_editor_property("static_materials")]
    require(set(slots) == set(spec["slots"]), f"{name} materials {slots}")
    for index, key in enumerate(slots):
        asset.set_material(index, surfaces[key])
    # Shots and footsteps trace the fallback. Keep it identical.
    settings = asset.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.RELATIVE_ERROR)
    settings.set_editor_property("fallback_relative_error", 0.0)
    MESHES.set_nanite_settings(asset, settings, True)
    # Blender X is negated on import, as in the Crash and Wawa importers.
    box = asset.get_bounding_box()
    for expected, value in ((spec["hi"], (-box.min.x, box.max.y, box.max.z)),
                            (spec["lo"], (-box.max.x, box.min.y, box.min.z))):
        require(all(abs(a*100-b) < .35 for a, b in zip(expected, value)), f"{name} axis or scale {box}")
    hulls = asset.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems")
    require(len(hulls) == spec["boxes"], f"{name} has {len(hulls)} hulls, expected {spec['boxes']}")
    return asset


require(MESHES, "Start the full editor with -ExecutePythonScript, not -run=pythonscript")
require(not ASSETS.list_assets(ROOT, True, False), f"{ROOT} is not empty")
ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Enable 0")
made = []
used = {key for spec in PLAN["assets"].values() for key in spec["slots"]}
surfaces = {key: surface(key, PLAN["materials"][key], made) for key in sorted(used)}
made += [model(name, spec, surfaces) for name, spec in PLAN["assets"].items()]
for asset in made:
    require(ASSETS.save_loaded_asset(asset, False), f"Save failed {asset.get_name()}")
ue.log(f"ZANDSTAD READY {len(made)} packages")

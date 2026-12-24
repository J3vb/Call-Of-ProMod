"""Import the Farmland models into Unreal 5.9 as loose assets. No level is made or touched.

Run studio.py with export first. Use the full editor with -ExecutePythonScript: a commandlet
has no static mesh tools. The script refuses to overwrite an earlier import.
"""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/ProMod/Sets/Farmland"
SOURCE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))/"Farmland/Export"
PLAN = json.loads((SOURCE/"layout.json").read_text(encoding="utf-8"))
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
GRAPH = ue.MaterialEditingLibrary
packages = []


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def bring(filename, folder, factory, options=None):
    task = ue.AssetImportTask()
    task.filename = str(SOURCE/filename)
    task.destination_path = f"{ROOT}/{folder}"
    task.automated = True
    task.replace_existing = False
    task.save = False
    task.factory = factory
    task.options = options
    TOOLS.import_asset_tasks([task])
    found = task.get_objects()
    require(len(found) == 1 and found[0].get_name() == Path(filename).stem, f"Unexpected import result for {filename}: {found}")
    packages.append(found[0])
    return found[0]


def surface(key, props):
    name = "Farmland_"+key
    mat = TOOLS.create_asset("M_"+name, ROOT+"/Surfaces", ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("two_sided", props["two_sided"])
    mat.set_editor_property("used_with_nanite", True)

    def sample(suffix, normal, y):
        tex = bring(f"T_{name}{suffix}.png", "Textures", ue.TextureFactory())
        tex.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_NORMALMAP if normal else ue.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property("srgb", not normal)
        node = GRAPH.create_material_expression(mat, ue.MaterialExpressionTextureSample, -640, y)
        node.set_editor_property("texture", tex)
        node.set_editor_property("sampler_type", ue.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else ue.MaterialSamplerType.SAMPLERTYPE_COLOR)
        return node

    GRAPH.connect_material_property(sample("", False, -220), "RGB", ue.MaterialProperty.MP_BASE_COLOR)
    rough = GRAPH.create_material_expression(mat, ue.MaterialExpressionConstant, -320, 40)
    rough.set_editor_property("r", props["rough"])
    GRAPH.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS)
    if props["bump"]:
        GRAPH.connect_material_property(sample("_N", True, 160), "RGB", ue.MaterialProperty.MP_NORMAL)
    GRAPH.recompile_material(mat)
    packages.append(mat)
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


def model(name, spec, mats):
    mesh = bring(f"SM_{name}.fbx", "Meshes/"+spec["group"], ue.FbxFactory(), options())
    slots = [str(s.material_slot_name) for s in mesh.get_editor_property("static_materials")]
    names = {"Farmland_"+key: key for key in spec["slots"]}
    require(set(slots) == set(names), f"{name} slots {slots}")
    for index, slot in enumerate(slots):
        mesh.set_material(index, mats[names[slot]])
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    # Shots and footsteps trace the fallback. Keep it identical.
    settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.RELATIVE_ERROR)
    settings.set_editor_property("fallback_relative_error", 0.0)
    if spec["group"] in ("Trees", "Shrubs", "Grass", "Crops"):
        # Thin leaves would vanish at a distance without this
        if hasattr(ue, "NaniteShapePreservation"):
            settings.set_editor_property("shape_preservation", ue.NaniteShapePreservation.PRESERVE_AREA)
        else:
            settings.set_editor_property("preserve_area", True)
    MESHES.set_nanite_settings(mesh, settings, True)
    # Blender X is negated on import, as for Crash
    bounds = mesh.get_bounding_box()
    for expected, value in ((spec["hi"], (-bounds.min.x, bounds.max.y, bounds.max.z)), (spec["lo"], (-bounds.max.x, bounds.min.y, bounds.min.z))):
        require(all(abs(a*100-b) < .35 for a, b in zip(expected, value)), f"{name} axis or scale {bounds}")
    geometry = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
    hulls = len(geometry.get_editor_property("box_elems"))+len(geometry.get_editor_property("convex_elems"))
    require(hulls == len(spec["boxes"])+len(spec["hulls"]), f"{name} has {hulls} hulls")
    ue.log(f"FARMLAND {name} slots={len(slots)} hulls={hulls}")


require(MESHES, "Start the full editor with -ExecutePythonScript, not -run=pythonscript")
require(not ASSETS.list_assets(ROOT, True, False), f"{ROOT} already holds assets")
ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Enable 0")
materials = {key: surface(key, props) for key, props in PLAN["materials"].items()}
for key, spec in PLAN["assets"].items():
    model(key, spec, materials)
for package in packages:
    require(ASSETS.save_loaded_asset(package, False), f"Save failed {package.get_name()}")
ue.log(f"FARMLAND READY {len(packages)} packages, {len(PLAN['assets'])} models")

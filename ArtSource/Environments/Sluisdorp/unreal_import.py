"""Import the exported set into /Game/ProMod/Sets/Sluisdorp with UE 5.9. It makes no level.

Run with -run=pythonscript in an editor build after studio.py -- export. See README.md."""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/ProMod/Sets/Sluisdorp"
SOURCE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))/"Sluisdorp/Export"
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
GRAPH = ue.MaterialEditingLibrary
packages = []


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def load(name, folder, options=None):
    task = ue.AssetImportTask()
    task.filename = str(SOURCE/name)
    task.destination_path = f"{ROOT}/{folder}"
    task.automated = True
    task.replace_existing = task.save = False
    task.factory = ue.FbxFactory() if options else ue.TextureFactory()
    task.options = options
    TOOLS.import_asset_tasks([task])
    found = task.get_objects()
    require(len(found) == 1 and found[0].get_name() == Path(name).stem, f"Import mismatch {name}: {found}")
    packages.append(found[0])
    return found[0]


def surface(key, spec):
    mat = TOOLS.create_asset(f"M_Sluisdorp_{key}", f"{ROOT}/Surfaces", ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("two_sided", spec["two_sided"])
    mat.set_editor_property("used_with_nanite", True)

    def sample(suffix, normal, y):
        tex = load(f"T_{key}{suffix}.png", "Textures")
        kind = ue.TextureCompressionSettings
        tex.set_editor_property("compression_settings", kind.TC_NORMALMAP if normal else kind.TC_DEFAULT)
        tex.set_editor_property("srgb", not normal)
        node = GRAPH.create_material_expression(mat, ue.MaterialExpressionTextureSample, -640, y)
        node.set_editor_property("texture", tex)
        kind = ue.MaterialSamplerType
        node.set_editor_property("sampler_type", kind.SAMPLERTYPE_NORMAL if normal else kind.SAMPLERTYPE_COLOR)
        return node
    GRAPH.connect_material_property(sample("", False, -240), "RGB", ue.MaterialProperty.MP_BASE_COLOR)
    rough = GRAPH.create_material_expression(mat, ue.MaterialExpressionConstant, -320, 60)
    rough.set_editor_property("r", spec["rough"])
    GRAPH.connect_material_property(rough, "", ue.MaterialProperty.MP_ROUGHNESS)
    if spec["bump"]:
        GRAPH.connect_material_property(sample("_N", True, 180), "RGB", ue.MaterialProperty.MP_NORMAL)
    GRAPH.recompile_material(mat)
    packages.append(mat)
    return mat


def fbx_options():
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


# Bowls and rims that boxes cannot follow. Players and shots use the mesh itself.
SOLID = {"Sluisdorp_Crater"}


def model(name, spec, mats):
    mesh = load(f"SM_{name}.fbx", f"Meshes/{spec['group']}", fbx_options())
    slots = [str(slot.material_slot_name) for slot in mesh.get_editor_property("static_materials")]
    require(set(slots) == set(spec["slots"]), f"{name} materials {slots}")
    for index, key in enumerate(slots):
        mesh.set_material(index, mats[key])
    # Shots, footsteps and decals trace the fallback. Keep it identical.
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.RELATIVE_ERROR)
    settings.set_editor_property("fallback_relative_error", 0.0)
    mesh.set_editor_property("nanite_settings", settings)
    # Blender X is negated on import, as for Crash.
    box = mesh.get_bounding_box()
    for expected, value in ((spec["hi"], (-box.min.x, box.max.y, box.max.z)), (spec["lo"], (-box.max.x, box.min.y, box.min.z))):
        require(all(abs(a*100-b) < .35 for a, b in zip(expected, value)), f"{name} axis or scale {box}")
    hulls = mesh.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems")
    require(len(hulls) == len(spec["boxes"]), f"{name} has {len(hulls)} hulls, expected {len(spec['boxes'])}")
    if name in SOLID:
        mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)


plan = json.loads((SOURCE/"layout.json").read_text(encoding="utf-8"))
require(not ASSETS.list_assets(ROOT, True, False), f"{ROOT} is not empty")
ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Enable 0")
surfaces = {key: surface(key, spec) for key, spec in plan["materials"].items()}
for name, spec in plan["assets"].items():
    model(name, spec, surfaces)
# Everything is checked before the first save.
for package in packages:
    require(ASSETS.save_loaded_asset(package, False), f"Save failed {package.get_name()}")
ue.log(f"SLUISDORP READY {len(plan['assets'])} meshes, {len(plan['materials'])} materials, {len(packages)} packages")

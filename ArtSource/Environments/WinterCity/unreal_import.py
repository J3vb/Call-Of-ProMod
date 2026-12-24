"""UE 5.9 Python. Import the winter city set as loose meshes into ProMod/Sets/WinterCity.
No level is made or changed. Refuses to overwrite: remove the folder first to import again."""
from pathlib import Path
import json

import unreal as u

ROOT = "/Game/ProMod/Sets/WinterCity"
src = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/"WinterCity/Export"
plan = json.loads((src/"set.json").read_text())
editor = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
graph = u.MaterialEditingLibrary
packages = []


def ensure(ok, text):
    if not ok:
        raise RuntimeError(text)


def bring(filename, dest, mesh=False):
    task = u.AssetImportTask()
    task.filename = str(src/filename)
    task.destination_path = ROOT+"/"+dest
    task.automated, task.replace_existing, task.save = True, False, False
    if mesh:
        task.factory = u.FbxFactory()
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_mesh, ui.import_materials, ui.import_textures = True, False, False
        settings = ui.static_mesh_import_data
        settings.combine_meshes = True
        settings.auto_generate_collision = False
        settings.convert_scene = False
        settings.build_nanite = True
        settings.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task.options = ui
    else:
        task.factory = u.TextureFactory()
    tools.import_asset_tasks([task])
    objs = task.get_objects()
    ensure(len(objs) == 1 and objs[0].get_name() == Path(filename).stem, "Import mismatch "+filename)
    packages.append(objs[0])
    return objs[0]


def surface(key, props):
    material = tools.create_asset("M_WinterCity_"+key, ROOT+"/Surfaces", u.Material, u.MaterialFactoryNew())
    material.set_editor_property("two_sided", props["two_sided"])
    material.set_editor_property("used_with_nanite", True)

    def channel(suffix, normal, y):
        tex = bring(f"T_{key}{suffix}.png", "Textures")
        kinds = u.TextureCompressionSettings
        tex.set_editor_property("compression_settings", kinds.TC_NORMALMAP if normal else kinds.TC_DEFAULT)
        tex.set_editor_property("srgb", not normal)
        node = graph.create_material_expression(material, u.MaterialExpressionTextureSample, -670, y)
        node.set_editor_property("texture", tex)
        kinds = u.MaterialSamplerType
        node.set_editor_property("sampler_type", kinds.SAMPLERTYPE_NORMAL if normal else kinds.SAMPLERTYPE_COLOR)
        return node
    graph.connect_material_property(channel("", False, -240), "RGB", u.MaterialProperty.MP_BASE_COLOR)
    rough = graph.create_material_expression(material, u.MaterialExpressionConstant, -320, 60)
    rough.set_editor_property("r", props["rough"])
    graph.connect_material_property(rough, "", u.MaterialProperty.MP_ROUGHNESS)
    if props["bump"]:
        graph.connect_material_property(channel("_N", True, 180), "RGB", u.MaterialProperty.MP_NORMAL)
    graph.recompile_material(material)
    packages.append(material)
    return material


def part(name, spec):
    mesh = bring("SM_"+name+".fbx", "Meshes", True)
    slots = [str(m.material_slot_name) for m in mesh.get_editor_property("static_materials")]
    ensure(set(slots) == set(spec["slots"]), name+" materials "+str(slots))
    for index, key in enumerate(slots):
        mesh.set_material(index, surfaces[key])
    # Shots and footsteps trace the fallback, so it stays identical.
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("fallback_target", u.NaniteFallbackTarget.RELATIVE_ERROR)
    settings.set_editor_property("fallback_relative_error", 0.0)
    mesh.set_editor_property("nanite_settings", settings)
    bounds = mesh.get_bounding_box()
    for expected, value in ((spec["hi"], (-bounds.min.x, bounds.max.y, bounds.max.z)),
                            (spec["lo"], (-bounds.max.x, bounds.min.y, bounds.min.z))):
        ensure(all(abs(a*100-b) < .5 for a, b in zip(expected, value)), name+" axis or scale "+str(bounds))
    geometry = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
    ensure(len(geometry.get_editor_property("box_elems")) == spec["boxes"], name+" collision boxes")


ensure(not editor.does_directory_exist(ROOT) or not editor.list_assets(ROOT), ROOT+" is not empty")
surfaces = {key: surface(key, props) for key, props in plan["materials"].items()}
for name, spec in plan["assets"].items():
    part(name, spec)
for asset in packages:
    ensure(editor.save_loaded_asset(asset, False), "Not saved "+asset.get_name())
u.log(f"WINTERCITY IMPORTED {len(plan['assets'])} meshes, {len(surfaces)} surfaces")

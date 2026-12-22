"""UE 5.9 Python. Import the Kalkberg kit in an empty destination. Places nothing in a level."""
import json
from pathlib import Path

import unreal as u

ROOT = "/Game/ProMod/Sets/Kalkberg"
src = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/"Kalkberg/Export"
kit = json.loads((src/"kit.json").read_text())
editor = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
graph = u.MaterialEditingLibrary
packages = []


def ensure(ok, text):
    if not ok:
        raise RuntimeError(text)


def import_file(filename, dest, mesh=False):
    task = u.AssetImportTask()
    task.filename, task.destination_path = str(src/filename), ROOT+"/"+dest
    task.automated, task.replace_existing, task.save = True, False, False
    if mesh:
        task.factory = u.FbxFactory()
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_mesh, ui.import_materials, ui.import_textures = True, False, False
        settings = ui.static_mesh_import_data
        settings.combine_meshes, settings.auto_generate_collision, settings.convert_scene = True, False, False
        settings.build_nanite = True
        settings.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task.options = ui
    else:
        task.factory = u.TextureFactory()
    tools.import_asset_tasks([task])
    found = task.get_objects()
    ensure(len(found) == 1 and found[0].get_name() == Path(filename).stem, "Import mismatch "+filename)
    packages.append(found[0])
    return found[0]


def surface(key, props):
    material = tools.create_asset("M_"+key, ROOT+"/Surfaces", u.Material, u.MaterialFactoryNew())
    material.set_editor_property("two_sided", props["two_sided"])
    material.set_editor_property("used_with_nanite", True)

    def channel(suffix, normal, y):
        texture = import_file("T_"+key+suffix+".png", "Textures")
        texture.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_NORMALMAP if normal else u.TextureCompressionSettings.TC_DEFAULT)
        texture.set_editor_property("srgb", not normal)
        node = graph.create_material_expression(material, u.MaterialExpressionTextureSample, -670, y)
        node.set_editor_property("texture", texture)
        node.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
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


def part(name, spec, materials):
    mesh = import_file("SM_"+name+".fbx", "Meshes", True)
    slots = [str(m.material_slot_name) for m in mesh.get_editor_property("static_materials")]
    ensure(set(slots) == set(spec["slots"]), name+" materials "+str(slots))
    for index, key in enumerate(slots):
        mesh.set_material(index, materials[key])
    # Shots and footsteps trace the fallback. Keep it identical.
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("fallback_target", u.NaniteFallbackTarget.RELATIVE_ERROR)
    settings.set_editor_property("fallback_relative_error", 0.0)
    mesh.set_editor_property("nanite_settings", settings)
    bounds = mesh.get_bounding_box()
    for expected, value in ((spec["hi"], (-bounds.min.x, bounds.max.y, bounds.max.z)), (spec["lo"], (-bounds.max.x, bounds.min.y, bounds.min.z))):
        ensure(all(abs(a*100-b) < .35 for a, b in zip(expected, value)), name+" axis or scale "+str(bounds))
    boxes = len(mesh.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems"))
    ensure(boxes == spec["boxes"], name+" collider count "+str(boxes))


ensure(not editor.does_directory_have_assets(ROOT), ROOT+" already holds assets")
materials = {key: surface(key, props) for key, props in kit["materials"].items()}
for name, spec in kit["assets"].items():
    part(name, spec, materials)
for asset in packages:
    ensure(editor.save_loaded_asset(asset, False), "Save failed "+asset.get_name())
u.log(f"KALKBERG READY meshes={len(kit['assets'])} materials={len(materials)} saved={len(packages)}")

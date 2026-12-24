"""UE 5.9 Python commandlet. Import the MijnNoord models into an empty destination.

Run studio.py first. It makes no level. Models: /Game/ProMod/Maps/MijnNoord/Meshes/<group>.
"""
from pathlib import Path
import json
import unreal as u

ROOT = "/Game/ProMod/Maps/MijnNoord"
src = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))/"MijnNoord/Export"
plan = json.loads((src/"layout.json").read_text())
editor = u.get_editor_subsystem(u.EditorAssetSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
graph = u.MaterialEditingLibrary
packages = []


def ensure(ok, text):
    if not ok:
        raise RuntimeError(text)


def import_file(filename, dest, mesh=False):
    task = u.AssetImportTask()
    task.filename = str(src/filename)
    task.destination_path = ROOT+"/"+dest
    task.automated = True
    task.replace_existing = False
    task.save = False
    if mesh:
        task.factory = u.FbxFactory()
        ui = u.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        ui.import_mesh = True
        ui.import_materials = False
        ui.import_textures = False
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
    ensure(len(objs) == 1 and objs[0].get_name() == Path(filename).stem, "Import mismatch "+filename+" "+str(objs))
    return objs[0]


def create_surface(key, props):
    material = tools.create_asset("M_MijnNoord_"+key, ROOT+"/Surfaces", u.Material, u.MaterialFactoryNew())
    material.set_editor_property("two_sided", props["two_sided"])
    material.set_editor_property("used_with_nanite", True)

    def expression(cls, x, y):
        return graph.create_material_expression(material, cls, x, y)

    def channel(suffix, normal, y):
        tex = import_file("T_"+key+suffix+".png", "Textures")
        kind = u.TextureCompressionSettings
        tex.set_editor_property("compression_settings", kind.TC_NORMALMAP if normal else kind.TC_DEFAULT)
        tex.set_editor_property("srgb", not normal)
        packages.append(tex)
        node = expression(u.MaterialExpressionTextureSample, -670, y)
        node.set_editor_property("texture", tex)
        node.set_editor_property("sampler_type", u.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal
                                 else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        return node
    paint = channel("", False, -240)
    if props["glow"]:
        material.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
        mul = expression(u.MaterialExpressionMultiply, -340, -160)
        mul.set_editor_property("const_b", 2.0)
        graph.connect_material_expressions(paint, "RGB", mul, "A")
        graph.connect_material_property(mul, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        graph.connect_material_property(paint, "RGB", u.MaterialProperty.MP_BASE_COLOR)
        rough = expression(u.MaterialExpressionConstant, -320, 60)
        rough.set_editor_property("r", props["rough"])
        graph.connect_material_property(rough, "", u.MaterialProperty.MP_ROUGHNESS)
        if props["bump"]:
            graph.connect_material_property(channel("_N", True, 180), "RGB", u.MaterialProperty.MP_NORMAL)
    graph.recompile_material(material)
    packages.append(material)
    return material


def part(name, spec):
    mesh = import_file("SM_"+name+".fbx", "Meshes/"+spec["group"].replace(" ", ""), True)
    slots = [str(m.material_slot_name) for m in mesh.get_editor_property("static_materials")]
    ensure(set(slots) == set(spec["slots"]), name+" materials "+str(slots))
    for index, key in enumerate(slots):
        mesh.set_material(index, mats[key])
    # Shots, footsteps and decals trace the fallback. Keep it identical.
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("fallback_target", u.NaniteFallbackTarget.RELATIVE_ERROR)
    settings.set_editor_property("fallback_relative_error", 0.0)
    mesh.set_editor_property("nanite_settings", settings)
    # Blender FBX (-Y,Z), legacy importer, no scene conversion: negate X only.
    bounds = mesh.get_bounding_box()
    for expected, value in ((spec["hi"], (-bounds.min.x, bounds.max.y, bounds.max.z)),
                            (spec["lo"], (-bounds.max.x, bounds.min.y, bounds.min.z))):
        ensure(all(abs(a*100-b) < .35 for a, b in zip(expected, value)), name+" axis or scale: "+str(bounds))
    boxes = len(mesh.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems"))
    ensure(boxes == len(spec["boxes"]), name+" collider count "+str(boxes))
    packages.append(mesh)


ensure(not editor.list_assets(ROOT, True, False), "Refusing to overwrite existing MijnNoord packages")
u.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Enable 0")
mats = {key: create_surface(key, v) for key, v in plan["materials"].items()}
for key, v in plan["assets"].items():
    part(key, v)
for package in packages:
    ensure(editor.save_loaded_asset(package, False), "Save failed "+package.get_name())
u.log(f"MIJNNOORD IMPORTED {len(plan['assets'])} models, {len(packages)} packages")

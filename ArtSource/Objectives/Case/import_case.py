"""One-time UE 5.9 Python commandlet. See docs/match/Case.md."""

from pathlib import Path
import os

import unreal as ue

project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
src = project / "Saved/ObjectiveCase/Export"
root = "/Game/ProMod/Objectives/Case"
editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
tools = ue.AssetToolsHelpers.get_asset_tools()
graph = ue.MaterialEditingLibrary


def material(slot):
    mat = tools.create_asset("M_Case"+slot, root, ue.Material, ue.MaterialFactoryNew())

    def node(cls, x):
        return graph.create_material_expression(mat, cls, x, 0)

    if slot == "Paint":
        # Decode the display-space palette carried by the FBX vertex colours.
        color = node(ue.MaterialExpressionVertexColor,-640)
        linear = node(ue.MaterialExpressionPower,-360)
        linear.set_editor_property("const_exponent",2.0)
        assert graph.connect_material_expressions(color,"",linear,"Base")
        assert graph.connect_material_property(linear,"",ue.MaterialProperty.MP_BASE_COLOR)
        rough = graph.create_material_expression(mat,ue.MaterialExpressionConstant,-360,250)
        rough.set_editor_property("r",.64)
        assert graph.connect_material_property(rough,"",ue.MaterialProperty.MP_ROUGHNESS)
    else:
        mat.set_editor_property("shading_model",ue.MaterialShadingModel.MSM_UNLIT)
        if slot == "Display":
            color = node(ue.MaterialExpressionTextureSampleParameter2D,-620)
            color.set_editor_property("parameter_name","Panel")
            color.set_editor_property("texture",ue.load_asset("/Engine/EngineResources/WhiteSquareTexture"))
        else:
            color = node(ue.MaterialExpressionVectorParameter,-620)
            color.set_editor_property("parameter_name","Tint")
            color.set_editor_property("default_value",ue.LinearColor(.05,.15,.18,1))
        inverse = node(ue.MaterialExpressionEyeAdaptationInverse,-300)
        assert graph.connect_material_expressions(color,"",inverse,"")
        assert graph.connect_material_property(inverse,"",ue.MaterialProperty.MP_EMISSIVE_COLOR)
    graph.recompile_material(mat)
    return mat


def import_part(name):
    path = src / ("SM_Case"+name+".fbx")
    task = ue.AssetImportTask()
    task.filename = str(path)
    task.destination_path = root
    task.automated = True
    task.factory = ue.FbxFactory()
    ui = ue.FbxImportUI()
    ui.automated_import_should_detect_type = False
    ui.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    ui.import_mesh = True
    ui.import_materials = False
    ui.import_textures = False
    data = ui.static_mesh_import_data
    data.combine_meshes = True
    data.convert_scene = False
    data.auto_generate_collision = False
    data.generate_lightmap_u_vs = False
    data.build_nanite = False
    data.vertex_color_import_option = ue.VertexColorImportOption.REPLACE
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    task.options = ui
    tools.import_asset_tasks([task])
    mesh, = task.get_objects()
    assert mesh.get_name() == path.stem
    folder = project / "Content" / root.removeprefix("/Game/")
    metadata = mesh.get_editor_property("asset_import_data")
    metadata.scripted_add_filename(Path(os.path.relpath(path,folder)).as_posix(),0,"")
    assert Path(metadata.get_first_filename()).resolve() == path.resolve()
    slots = [str(m.material_slot_name) for m in mesh.get_editor_property("static_materials")]
    for i, key in enumerate(slots):
        mesh.set_material(i, materials[key])
    bounds = mesh.get_bounding_box()
    ue.log(f"KITE {name} {slots} {bounds}")
    if name == "Lid":
        # Front latch projects 0.985 cm past the shell.
        assert abs(bounds.min.x+24.985) < .1 and "Display" in slots
    return mesh


if editor.list_assets(root,True,False):
    raise RuntimeError("Import requires an empty Case folder.")
ue.SystemLibrary.execute_console_command(None,"Interchange.FeatureFlags.Import.Enable 0")
materials = {key:material(key) for key in ("Paint","Display","Signal")}
meshes = [import_part(part) for part in ("Lid","Base","Key","Glove","Index","Tip")]
for asset in [*materials.values(), *meshes]:
    if not editor.save_loaded_asset(asset,False):
        raise RuntimeError("Save failed for "+asset.get_name())
ue.log("KITE ready")

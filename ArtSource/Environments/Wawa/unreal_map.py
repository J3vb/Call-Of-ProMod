"""UE 5.9 Python commandlet. Create the local Wawa map only in an empty destination."""
from pathlib import Path
import json
import unreal as u

ROOT = "/Game/ProMod/Maps/Wawa"
LEVEL = ROOT+"/Lvl_Wawa"
src = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "Wawa/Export"
plan = json.loads((src/"layout.json").read_text())
editor = u.get_editor_subsystem(u.EditorAssetSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
graph = u.MaterialEditingLibrary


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
        settings.build_nanite = Path(filename).stem != "SM_Sky"
        settings.normal_import_method = u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task.options = ui
    else:
        task.factory = u.TextureFactory()
    tools.import_asset_tasks([task])
    objs = task.get_objects()
    expected = Path(filename).stem
    ensure(len(objs)==1 and objs[0].get_name()==expected, "Import mismatch "+filename+" "+str(objs))
    return objs[0]


def create_surface(key, props):
    material = tools.create_asset("M_"+key, ROOT+"/Surfaces", u.Material, u.MaterialFactoryNew())
    material.set_editor_property("two_sided", props["two_sided"])
    material.set_editor_property("used_with_nanite", not props["sky"])
    def expression(cls, x, y):
        return graph.create_material_expression(material,cls,x,y)
    def channel(suffix, normal, y):
        tex = import_file("T_"+key+suffix+".png","Textures")
        if normal:
            tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property("srgb",False)
        else:
            tex.set_editor_property("compression_settings",u.TextureCompressionSettings.TC_DEFAULT)
            tex.set_editor_property("srgb",True)
        packages.append(tex)
        node = expression(u.MaterialExpressionTextureSample,-670,y)
        node.set_editor_property("texture",tex)
        node.set_editor_property("sampler_type",u.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal
                                 else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        return node
    paint = channel("",False,-240)
    if props["sky"]:
        material.set_editor_property("shading_model",u.MaterialShadingModel.MSM_UNLIT)
        material.set_editor_property("is_sky", True)
        mul = expression(u.MaterialExpressionMultiply,-340,-160)
        mul.set_editor_property("const_b",2.4)
        graph.connect_material_expressions(paint,"RGB",mul,"A")
        graph.connect_material_property(mul,"",u.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        graph.connect_material_property(paint,"RGB",u.MaterialProperty.MP_BASE_COLOR)
        rough = expression(u.MaterialExpressionConstant,-320,60)
        rough.set_editor_property("r",props["rough"])
        graph.connect_material_property(rough,"",u.MaterialProperty.MP_ROUGHNESS)
        if props["bump"]:
            graph.connect_material_property(channel("_N",True,180),"RGB",u.MaterialProperty.MP_NORMAL)
    graph.recompile_material(material)
    packages.append(material)
    return material


def part(name,spec):
    mesh = import_file("SM_"+name+".fbx","Meshes",True)
    slots = [str(m.material_slot_name) for m in mesh.get_editor_property("static_materials")]
    ensure(set(slots)==set(spec["slots"]),name+" materials "+str(slots))
    for index,key in enumerate(slots):
        mesh.set_material(index,mats[key])
    if name != "Sky":
        # Shots, footsteps and decals trace the fallback. Keep it identical.
        settings = mesh.get_editor_property("nanite_settings")
        settings.set_editor_property("fallback_target",u.NaniteFallbackTarget.RELATIVE_ERROR)
        settings.set_editor_property("fallback_relative_error",0.0)
        mesh.set_editor_property("nanite_settings",settings)
    # Blender FBX (-Y,Z), legacy importer, no scene conversion: negate X only.
    bounds = mesh.get_bounding_box()
    for expected, value in ((spec["hi"],(-bounds.min.x,bounds.max.y,bounds.max.z)),
                            (spec["lo"],(-bounds.max.x,bounds.min.y,bounds.min.z))):
        ensure(all(abs(a*100-b)<.35 for a,b in zip(expected,value)),name+" axis or scale: "+str(bounds))
    geometry = mesh.get_editor_property("body_setup").get_editor_property("agg_geom")
    boxes = len(geometry.get_editor_property("box_elems"))
    ensure(boxes==len(spec["boxes"]),name+" collider count "+str(boxes))
    packages.append(mesh)
    u.log(f"WAWA {name} slots={len(slots)} hulls={boxes}")
    return mesh


def spawn(cls,label,folder,position=(0,0,0),yaw=0,pitch=0):
    x,y,z = position
    actor = actors.spawn_actor_from_class(cls,u.Vector(-100*x,100*y,100*z),u.Rotator(0,pitch,yaw))
    ensure(actor is not None, "Actor creation failed: "+label)
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    return actor


def populate():
    for index,(name, pos, yaw) in enumerate(plan["layout"]):
        spec = plan["assets"][name]
        actor = spawn(u.StaticMeshActor, f"{name}_{index:02}", spec["group"],pos,-yaw)
        comp = actor.static_mesh_component
        comp.set_static_mesh(meshes[name])
        comp.set_mobility(u.ComponentMobility.STATIC)
        comp.set_collision_profile_name("BlockAll" if spec["boxes"] else "NoCollision")
        if spec["group"]=="Cover" and spec["boxes"]:
            actor.set_editor_property("tags",["WawaCover"])
        if name in ("Court","Dunes","Sky"):
            comp.set_cast_shadow(False)
        if name=="Sky":
            comp.set_editor_property("affect_distance_field_lighting", False)
            comp.set_editor_property("visible_in_ray_tracing", False)
    for i, (x,y,yaw) in enumerate(plan["starts"]):
        start = spawn(u.PlayerStart,"Start_"+str(i+1),"Starts",(x,y,1.05),180-yaw)
        start.set_editor_property("player_start_tag","Yard"+str(i+1))
    sun = spawn(u.DirectionalLight,"Afternoon","Light",(2,2,16),155,-55)
    direct = sun.get_component_by_class(u.DirectionalLightComponent)
    direct.set_mobility(u.ComponentMobility.MOVABLE)
    direct.set_intensity(3.35)
    direct.set_light_color(u.LinearColor(1,.955,.912,1))
    direct.set_editor_property("light_source_angle",6.0)
    direct.set_editor_property("atmosphere_sun_light",False)
    sky = spawn(u.SkyLight,"Courtyard bounce","Light",(0,0,14))
    skycomp = sky.get_component_by_class(u.SkyLightComponent)
    skycomp.set_mobility(u.ComponentMobility.MOVABLE)
    skycomp.set_editor_property("sky_distance_threshold",9000)
    skycomp.set_intensity(.92)
    skycomp.set_light_color(u.LinearColor(.55,.73,1,1))
    fog = spawn(u.ExponentialHeightFog,"Distant dust","Light",(0,0,2))
    haze = fog.get_component_by_class(u.ExponentialHeightFogComponent)
    haze.set_fog_density(.04)
    haze.set_fog_height_falloff(.17)
    haze.set_start_distance(800)
    haze.set_fog_inscattering_color(u.LinearColor(.74,.58,.40,1))
    pp = spawn(u.PostProcessVolume,"Exposure","Light",(0,0,5))
    pp.set_editor_property("unbound",True)
    settings = pp.get_editor_property("settings")
    settings.set_editor_property("override_color_saturation",True)
    settings.set_editor_property("color_saturation",u.Vector4(1,1,1,.76))
    for key, value in (("auto_exposure_min_brightness",0.0),("auto_exposure_max_brightness",0.0),
                       ("auto_exposure_bias",0.),("motion_blur_amount",0.), ("bloom_intensity",.2)):
        settings.set_editor_property("override_"+key,True)
        settings.set_editor_property(key,value)
    pp.set_editor_property("settings",settings)


ensure(not editor.list_assets(ROOT,True,False),"Refusing to overwrite an existing Wawa level or packages")
u.SystemLibrary.execute_console_command(None,"Interchange.FeatureFlags.Import.Enable 0")
packages = []
mats = {key:create_surface(key,v) for key,v in plan["materials"].items()}
meshes = {key:part(key,v) for key,v in plan["assets"].items()}
world = u.EditorLoadingAndSavingUtils.new_blank_map(False)
ensure(world is not None, "Failed to create an empty level")
populate()
for package in packages:
    ensure(editor.save_loaded_asset(package,False),"Save failed "+package.get_name())
ensure(u.EditorLoadingAndSavingUtils.save_map(world,LEVEL),"Level not saved")
u.log(f"WAWA READY {len(packages)} packages, {len(plan['layout'])} placed meshes, {len(plan['starts'])} starts")

"""UE 5.9 Python commandlet. Create the local Crash map only in an empty destination."""
from pathlib import Path
import json
import unreal as u

ROOT = "/Game/ProMod/Maps/Crash"
LEVEL = ROOT+"/Lvl_Crash"
src = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "Crash/Export"
plan = json.loads((src/"layout.json").read_text())
editor = u.get_editor_subsystem(u.EditorAssetSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
tools = u.AssetToolsHelpers.get_asset_tools()
graph = u.MaterialEditingLibrary


def ensure(ok, text):
    if not ok:
        raise RuntimeError(text)


def nanite(name):
    # The long perimeter walls, wires and street surfaces span many shadow
    # pages. Keep these out of the conventional mesh marking queue.
    return (plan["assets"][name]["group"] in ("Buildings", "Surroundings") or
            name in ("Roads", "Kerbs", "Parcels", "Gardens", "Lines", "Impact"))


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
        settings.build_nanite = nanite(Path(filename).stem[3:])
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
    material.set_editor_property("two_sided", True)
    if any(nanite(name) and key in spec["slots"] for name, spec in plan["assets"].items()):
        material.set_editor_property("used_with_nanite", True)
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
    if props["sky"] or key in ("coal","glow"):
        material.set_editor_property("shading_model",u.MaterialShadingModel.MSM_UNLIT)
        material.set_editor_property("is_sky", props["sky"])
        mul = expression(u.MaterialExpressionMultiply,-340,-160)
        mul.set_editor_property("const_b",2.4 if props["sky"] else 8.0)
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
    if name == "Gardens":
        # A map-wide bounding box would otherwise simplify away small leaves
        # and masonry at the breach when the fallback mesh is used.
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
    u.log(f"CRASH {name} slots={len(slots)} hulls={boxes}")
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
        if name in ("Hills","Sky"):
            comp.set_cast_shadow(False)
        if name=="Sky":
            comp.set_editor_property("affect_distance_field_lighting", False)
            comp.set_editor_property("visible_in_ray_tracing", False)
    for i, (x,y,yaw) in enumerate(plan["starts"]):
        start = spawn(u.PlayerStart,"Start_"+str(i+1),"Starts",(x,y,1.05),180-yaw)
        start.set_editor_property("player_start_tag","Quarter"+str(i+1))
    for i, floor in enumerate((3.5, 6.92)):
        light = spawn(u.PointLight, "Cafe ceiling "+str(i+1),"Light",(9.4,2.37,floor+2.6))
        bulb = light.get_component_by_class(u.PointLightComponent)
        bulb.set_mobility(u.ComponentMobility.MOVABLE)
        bulb.set_intensity(2.4)
        bulb.set_attenuation_radius(390)
        bulb.set_light_color(u.LinearColor(.79,.93,1,1))
    light = spawn(u.PointLight,"Kitchen ceiling","Light",(31.03,-13.50,6.26))
    bulb = light.get_component_by_class(u.PointLightComponent)
    bulb.set_mobility(u.ComponentMobility.MOVABLE)
    bulb.set_intensity(6.)
    bulb.set_attenuation_radius(525)
    bulb.set_light_color(u.LinearColor(1.,.84,.64,1.))
    sun = spawn(u.DirectionalLight,"Afternoon","Light",(2,2,16),48,-54)
    direct = sun.get_component_by_class(u.DirectionalLightComponent)
    direct.set_mobility(u.ComponentMobility.MOVABLE)
    direct.set_intensity(4.0)
    direct.set_light_color(u.LinearColor(1,.942,.863,1))
    direct.set_editor_property("light_source_angle",3.2)
    direct.set_editor_property("atmosphere_sun_light",False)
    sky = spawn(u.SkyLight,"Sky bounce","Light",(0,0,14))
    skycomp = sky.get_component_by_class(u.SkyLightComponent)
    skycomp.set_mobility(u.ComponentMobility.MOVABLE)
    skycomp.set_editor_property("sky_distance_threshold",9000)
    skycomp.set_intensity(.92)
    skycomp.set_light_color(u.LinearColor(.57,.81,1,1))
    fog = spawn(u.ExponentialHeightFog,"Distant dust","Light",(0,0,2))
    haze = fog.get_component_by_class(u.ExponentialHeightFogComponent)
    haze.set_fog_density(.052)
    haze.set_fog_height_falloff(.17)
    haze.set_start_distance(800)
    haze.set_fog_inscattering_color(u.LinearColor(.52,.67,.73,1))
    pp = spawn(u.PostProcessVolume,"Exposure","Light",(0,0,5))
    pp.set_editor_property("unbound",True)
    settings = pp.get_editor_property("settings")
    settings.set_editor_property("override_color_saturation",True)
    settings.set_editor_property("color_saturation",u.Vector4(1,1,1,.78))
    for key, value in (("auto_exposure_min_brightness",0.0),("auto_exposure_max_brightness",0.0),
                       ("auto_exposure_bias",0.),("motion_blur_amount",0.), ("bloom_intensity",.2)):
        settings.set_editor_property("override_"+key,True)
        settings.set_editor_property(key,value)
    pp.set_editor_property("settings",settings)


ensure(not editor.list_assets(ROOT,True,False),"Refusing to overwrite an existing Crash level or packages")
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
u.log(f"CRASH READY {len(packages)} packages, {len(plan['layout'])} placed meshes, {len(plan['starts'])} starts")

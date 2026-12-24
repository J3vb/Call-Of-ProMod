"""Add the furniture and litter of dressing.py to the existing Crash level in UE 5.9.

Run with -ExecutePythonScript in the full editor after studio.py. The rest of the level stays as it is.
A second run replaces the meshes and the actors it placed before.
"""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/ProMod/Maps/Crash"
LEVEL = ROOT+"/Lvl_Crash"
GROUPS = ("Furniture", "Litter", "Loose")
# Litter is a few centimetres high. Further away it is less than a pixel.
LITTER_RANGE = 6000.
LOOSE_RANGE = 4500.
# UFieldPhysics lets actors with this tag fly away.
LOOSE_TAG = "FieldLoose"
SOURCE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))/"Crash/Export"
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
LEVELS = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


require(MESHES, "Start the full editor with -ExecutePythonScript, not -run=pythonscript")


def surface(key):
    material = ASSETS.load_asset(f"{ROOT}/Surfaces/M_{key}")
    require(isinstance(material, ue.Material), f"Missing material {key}")
    return material


def mesh(name, spec):
    package = f"{ROOT}/Meshes/SM_{name}"
    source = SOURCE/f"SM_{name}.fbx"
    require(source.is_file(), f"Export {source.name} first")
    if ASSETS.does_asset_exist(package):
        # Hulls come back from the FBX. Clear the old set so none are doubled.
        MESHES.remove_collisions(ASSETS.load_asset(package))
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
    task = ue.AssetImportTask()
    task.filename = str(source)
    task.destination_path, task.destination_name = package.rsplit("/", 1)
    task.automated = True
    task.replace_existing = True
    task.save = False
    task.factory = ue.FbxFactory()
    task.options = ui
    TOOLS.import_asset_tasks([task])
    found = [obj.get_path_name().split(".")[0] for obj in task.get_objects()]
    require(found == [package], f"Unexpected import result for {source.name}: {found}")
    new = ASSETS.load_asset(package)
    slots = [str(slot.material_slot_name) for slot in new.get_editor_property("static_materials")]
    require(set(slots) == set(spec["slots"]), f"{name} materials {slots}")
    for index, key in enumerate(slots):
        new.set_material(index, surface(key))
    settings = new.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", True)
    # Shots and footsteps trace the fallback. Keep it identical.
    settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.RELATIVE_ERROR)
    settings.set_editor_property("fallback_relative_error", 0.0)
    MESHES.set_nanite_settings(new, settings, True)
    bounds = new.get_bounding_box()
    # Blender X is negated on import. See unreal_map.py.
    for expected, value in ((spec["hi"], (-bounds.min.x, bounds.max.y, bounds.max.z)),
                            (spec["lo"], (-bounds.max.x, bounds.min.y, bounds.min.z))):
        require(all(abs(a*100-b) < .35 for a, b in zip(expected, value)), f"{name} axis or scale {bounds}")
    boxes = new.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems")
    require(len(boxes) == len(spec["boxes"]), f"{name} has {len(boxes)} hulls, expected {len(spec['boxes'])}")
    if spec["group"] == "Loose":
        # An upright prism with eight sides, so that a can rolls.
        MESHES.add_simple_collisions(new, ue.ScriptCollisionShapeType.NDOP10_Z)
        require(MESHES.get_convex_collision_count(new) == 1, f"{name} has no shape to fall with")
    return new


def place(index, name, spec, position, yaw, model):
    x, y, z = position
    actor = ACTORS.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(-100*x, 100*y, 100*z), ue.Rotator(0, 0, -yaw))
    require(actor is not None, f"Could not place {name}")
    actor.set_actor_label(f"{name}_{index:02}")
    actor.set_folder_path(spec["group"])
    component = actor.static_mesh_component
    component.set_static_mesh(model)
    component.set_mobility(ue.ComponentMobility.MOVABLE if spec["group"] == "Loose" else ue.ComponentMobility.STATIC)
    component.set_collision_profile_name("BlockAll" if spec["boxes"] else "NoCollision")
    if spec["group"] == "Litter":
        component.set_editor_property("affect_distance_field_lighting", False)
        component.set_cull_distance(LITTER_RANGE)
    if spec["group"] == "Loose":
        actor.tags = [LOOSE_TAG]
        component.set_editor_property("affect_distance_field_lighting", False)
        component.set_cull_distance(LOOSE_RANGE)


def dress():
    plan = json.loads((SOURCE/"layout.json").read_text(encoding="utf-8"))
    specs = {name: spec for name, spec in plan["assets"].items() if spec["group"] in GROUPS}
    require(specs, "Run studio.py first")
    require(LEVELS.load_level(LEVEL), "Crash does not load")
    before = {actor.get_actor_label(): actor for actor in ACTORS.get_all_level_actors()}
    # The dressing comes last, so every older placement must already be in the level. Compare mesh and place, not
    # the label: a gate was removed from both, which left every later label one higher than its number here.
    have = set()
    for actor in before.values():
        model = isinstance(actor, ue.StaticMeshActor) and actor.static_mesh_component.static_mesh
        if model:
            at = actor.get_actor_location()
            have.add((model.get_name(), round(at.x), round(at.y), round(at.z)))
    missing = [f"{name}_{index:02}" for index, (name, (x, y, z), _) in enumerate(plan["layout"]) if name not in specs
               and (f"SM_{name}", round(-100*x), round(100*y), round(100*z)) not in have]
    require(not missing, f"The level differs from district.py: {missing[:5]}")
    ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Enable 0")
    models = {name: mesh(name, spec) for name, spec in specs.items()}
    old = [actor for actor in before.values() if str(actor.get_folder_path()) in GROUPS]
    for actor in old:
        require(ACTORS.destroy_actor(actor), "Could not remove an older piece")
    count = 0
    for index, (name, position, yaw) in enumerate(plan["layout"]):
        if name in specs:
            place(index, name, specs[name], position, yaw, models[name])
            count += 1
    after = len(ACTORS.get_all_level_actors())
    require(after == len(before)-len(old)+count, f"Expected {len(before)-len(old)+count} actors, found {after}")
    for model in models.values():
        require(ASSETS.save_loaded_asset(model, False), f"Save failed {model.get_name()}")
    require(LEVELS.save_current_level(), "Level not saved")
    ue.log(f"CRASH DRESSED {len(models)} meshes, {count} placed, {len(old)} replaced")


dress()

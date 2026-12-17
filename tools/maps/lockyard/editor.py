"""Run by python -m tools.maps.lockyard --editor ... in a fresh UE 5.9 process."""

import json
import os
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parent))
from surfaces import create_materials


def require(result, message):
    if not result:
        raise RuntimeError(message)


def spawn(cls, name, center, rotation=(0, 0, 0)):
    pitch, yaw, roll = rotation
    actor = ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
        cls, ue.Vector(*center), ue.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    require(actor, f"Could not place {name}")
    actor.set_actor_label(name)
    return actor


def lighting():
    spawn(ue.SkyAtmosphere, "Afternoon", (0, 0, 0))
    sun = spawn(ue.DirectionalLight, "Sun", (0, 0, 2600), (-45, -128, 0))
    light = sun.get_component_by_class(ue.DirectionalLightComponent)
    light.set_mobility(ue.ComponentMobility.MOVABLE)
    light.set_editor_property("atmosphere_sun_light", True)
    light.set_editor_property("light_source_angle", 6.0)
    light.set_intensity(10.0)
    sky = spawn(ue.SkyLight, "DiffuseSky", (0, 0, 1800))
    fill = sky.get_component_by_class(ue.SkyLightComponent)
    fill.set_mobility(ue.ComponentMobility.MOVABLE)
    fill.set_intensity(1.7)
    fill.recapture_sky()
    volume = spawn(ue.PostProcessVolume, "Visibility", (0, 0, 2100))
    volume.set_editor_property("unbound", True)
    settings = volume.get_editor_property("settings")
    for key in ("motion_blur_amount", "bloom_intensity", "lens_flare_intensity",
                "vignette_intensity"):
        settings.set_editor_property("override_" + key, True)
        settings.set_editor_property(key, 0.0)
    volume.set_editor_property("settings", settings)
    for name, center in (("CustomsFill", (-1410, -1500, 309)), ("OfficeFill", (1390, 1350, 309)),
                         ("CanopyFill", (550, 3130, 440))):
        lamp = spawn(ue.PointLight, name, center).get_component_by_class(ue.PointLightComponent)
        lamp.set_mobility(ue.ComponentMobility.MOVABLE)
        lamp.set_editor_property("attenuation_radius", 640.0)
        lamp.set_intensity(1000.0)


def mesh_label(index, part):
    return f"LY_{index:04d}_{part['name']}"


def place(data, meshes, materials):
    for index, part in enumerate(data["parts"]):
        label = mesh_label(index, part)
        actor = spawn(ue.StaticMeshActor, label, part["center"], part["rotation"])
        comp = actor.get_component_by_class(ue.StaticMeshComponent)
        comp.set_static_mesh(meshes[part["shape"]])
        comp.set_material(0, materials[part["material"]])
        comp.set_collision_profile_name("BlockAll" if part["collision"] else "NoCollision")
        actor.set_actor_scale3d(ue.Vector(*(v / 100 for v in part["size"])))
        actor.set_folder_path("Lockyard/Solids" if part["collision"] else "Lockyard/Art")
    for point in data["starts"]:
        actor = spawn(ue.PlayerStart, point["name"], point["position"], (0, point["yaw"], 0))
        actor.set_editor_property("player_start_tag", point["name"])
    for key, position in data["points"].items():
        marker = spawn(ue.TargetPoint, "LY_" + key, position)
        marker.set_editor_property("tags", ["Lockyard." + key])
    lighting()


def close_to(vector, xyz):
    return all(abs(a - b) <= 0.1 for a, b in zip((vector.x, vector.y, vector.z), xyz))


def verify(data):
    """Check saved actor placement, collision profiles and real visibility traces."""
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    by_label = {actor.get_actor_label(): actor for actor in actors}
    require(sum(isinstance(a, ue.PlayerStart) for a in actors) == 10, "Expected ten starts")
    for index, part in enumerate(data["parts"]):
        label = mesh_label(index, part)
        actor = by_label[label]
        comp = actor.get_component_by_class(ue.StaticMeshComponent)
        expected = "BlockAll" if part["collision"] else "NoCollision"
        require(str(comp.get_collision_profile_name()) == expected, f"Collision mismatch at {label}")
        require(close_to(actor.get_actor_location(), part["center"]), f"Position mismatch at {label}")
        require(comp.get_material(0).get_name() == "M_Lockyard_" + part["material"],
                f"Material mismatch at {label}")
        if part["collision"]:
            require(comp.get_collision_response_to_channel(ue.CollisionChannel.ECC_PAWN)
                    == ue.CollisionResponse.ECR_BLOCK, f"Pawn collision disabled at {label}")
            origin, extent = actor.get_actor_bounds(True)
            require(close_to(origin, part["center"]) and close_to(extent, [s / 2 for s in part["size"]]),
                    f"Bounds mismatch at {label}")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    trace = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], ue.DrawDebugTrace.NONE, True)
    for point in data["starts"]:
        actor = by_label[point["name"]]
        yaw = actor.get_actor_rotation().yaw
        require(abs((yaw - point["yaw"] + 180) % 360 - 180) < 0.1, "Start orientation mismatch")
        require(str(actor.get_editor_property("player_start_tag")) == point["name"] and
                close_to(actor.get_actor_location(), point["position"]), "Start mismatch")
    for key, position in data["points"].items():
        marker = by_label["LY_" + key]
        require(close_to(marker.get_actor_location(), position) and
                "Lockyard." + key in map(str, marker.get_editor_property("tags")),
                f"Missing marker at {key}")
    feet = {s["name"]: [*s["position"][:2], 0] for s in data["starts"]}
    for name, (x, y, z) in {**feet, **data["points"]}.items():
        floor = ue.SystemLibrary.line_trace_single(
            world, ue.Vector(x, y, z + 4), ue.Vector(x, y, z - 4), *trace)
        require(floor is not None, f"Missing floor at {name}")
        obstruction = ue.SystemLibrary.capsule_trace_single(
            world, ue.Vector(x, y, z + 98), ue.Vector(x, y, z + 100), 34, 96, *trace)
        require(obstruction is None, f"Capsule blocked at {name}")


def main():
    preset = os.environ["LOCKYARD_PRESET"]
    require(preset in ("blockout", "village", "flat"), "Unknown preset")
    receipt = Path(os.environ["LOCKYARD_RECEIPT"])
    data = json.loads((receipt.parent.parent / "scene.json").read_text(encoding="utf-8"))
    name = "L_Lockyard_" + preset.title()
    level = "/Game/ProMod/Maps/Lockyard/" + name
    folder = "/Game/ProMod/Materials/Environment/Lockyard/" + name
    require(not ue.EditorAssetLibrary.does_asset_exist(level) and
            not ue.EditorAssetLibrary.does_directory_exist(folder), "Refusing to overwrite assets")
    meshes = {}
    primitives = {"box": "Cube", "cylinder": "Cylinder", "sphere": "Sphere"}
    for key in sorted({p["shape"] for p in data["parts"]}):
        primitive = primitives[key]
        mesh = ue.load_asset("/Engine/BasicShapes/" + primitive)
        require(mesh, f"Missing engine {primitive}")
        meshes[key] = mesh
    levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    require(levels.new_level(level), f"Could not create {level}")
    materials = create_materials(folder, data["materials"], preset == "village")
    place(data, meshes, materials)
    require(levels.save_current_level(), f"Could not save {level}")
    require(levels.load_level(level), f"Could not reopen {level}")
    verify(data)
    receipt.write_text(json.dumps(dict(level=name, parts=len(data["parts"]),
                                       starts=len(data["starts"]))), encoding="utf-8")
    ue.log(f"Lockyard verified {level}")


if __name__ == "__main__":
    main()

"""Place or update the ceiling lamps in the room at bomb site A of the Crash level.

Run with -ExecutePythonScript in UE 5.9 after unreal_map.py, or on the included level.
Without them the room has bounced light only, and that can differ between two players.
A second run moves nothing and adds nothing. The other level actors stay untouched.
"""
import unreal as ue

LEVEL = "/Game/ProMod/Maps/Crash/Lvl_Crash"
HOUSE = "BlueHouse"
# Plan position in metres, candelas and reach in centimetres. The first two hang under
# the modelled light fittings, the third between the stair wall and the divider.
LAMPS = (
    ("North house ceiling 1", (-1.33, 28.22, 3.08), 7., 650),
    ("North house ceiling 2", (-1.33, 22.89, 3.08), 7., 650),
    ("North house ceiling 3", (-4.27, 24.91, 3.08), 4., 450),
)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
FILES = ue.EditorLoadingAndSavingUtils


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def labelled(prefix):
    return [actor for actor in ACTORS.get_all_level_actors() if actor.get_actor_label().startswith(prefix)]


def lamp(label, plan, candelas, reach):
    # Blender X is negated on import. See unreal_map.py.
    spot = ue.Vector(-100*plan[0], 100*plan[1], 100*plan[2])
    found = labelled(label)
    require(len(found) < 2, f"{label} exists {len(found)} times")
    if found:
        actor = found[0]
        require(isinstance(actor, ue.SpotLight), f"{label} is not a spot light")
        actor.set_actor_location_and_rotation(spot, ue.Rotator(0, -90, 0), False, True)
    else:
        actor = ACTORS.spawn_actor_from_class(ue.SpotLight, spot, ue.Rotator(0, -90, 0))
        require(actor, f"{label} was not created")
        actor.set_actor_label(label)
        actor.set_folder_path("Light")
    bulb = actor.get_component_by_class(ue.SpotLightComponent)
    bulb.set_mobility(ue.ComponentMobility.MOVABLE)
    bulb.set_intensity_units(ue.LightUnits.CANDELAS)
    bulb.set_intensity(candelas)
    bulb.set_attenuation_radius(reach)
    # A wide cone lights the walls and players, and leaves no hot spot on the ceiling.
    bulb.set_outer_cone_angle(80)
    bulb.set_inner_cone_angle(65)
    bulb.set_light_color(ue.LinearColor(.79, .93, 1, 1))
    bulb.set_cast_shadows(True)
    return actor, not found


world = FILES.load_map(LEVEL)
require(world, "Crash did not load")
houses = labelled(HOUSE+"_")
require(len(houses) == 1, f"Expected one {HOUSE}, found {len(houses)}")
origin, extent = houses[0].get_actor_bounds(False)
placed = [lamp(*row) for row in LAMPS]
for actor, _ in placed:
    at = actor.get_actor_location()
    require(all(abs(getattr(at, axis)-getattr(origin, axis)) < getattr(extent, axis) for axis in "xyz"),
            f"{actor.get_actor_label()} is outside {HOUSE}: {at}")
require(FILES.save_map(world, LEVEL), "Level not saved")
ue.log(f"CRASH LAMPS READY {len(placed)} lamps, {sum(new for _, new in placed)} added")

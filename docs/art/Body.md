# World-body movement

How other players see an operator move. The first-person arms, the hands and the reloads are separate:
see [Hands and weapon clips](WeaponClips.md).

| Movement | Clips | One cycle covers |
| --- | --- | --- |
| Walk | `Walk` and seven directions, `WalkFR` to `WalkFL` | 232 to 327 cm |
| Sprint | `Dash`, rifle across the chest | 371 cm |
| Crouch | `CrouchF` and seven directions | 188 cm |
| Crawl | `CrawlF`, `CrawlB`, `CrawlL`, `CrawlR` | 84 cm |
| Ladder | `Climb`, rifle on the back | two rungs, 58 cm |
| Obstacle | `Mantle` onto a ledge, `Vault` over a thin wall, left hand on the edge | follows the height and the distance |
| Case | `Kneel` while planting or defusing, rifle on the back | 2 s loop |
| Death | `FallBack`, `FallFront`, `FallLeft`, `FallRight`, `FallProne` | plays once |

The clips stay in place. [FieldStride](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldStride.cpp) picks a
direction from the velocity and advances the cycle by the distance covered, so the boots do not slide at any
speed. The hips turn for the last few degrees between two directions. A ladder cycle follows the height of the
feet, which keeps hands and boots on the rungs of the Crash ladder. A climb over an obstacle first follows the
height left to the edge and then the distance across it, so the hand stays in place on any height.

[FieldBody](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldBody.cpp) lays a second take over the legs:

- Upright, the whole torso of the aim, reload or weapon switch moves along on the hips.
- Crouched, prone or leaning, only the weapon and the hands follow that take, in front of the shoulders.

A reload therefore needs one standing world clip. It does not need a version for each stance.

Standing still, the boots stay planted until the view has turned 35 degrees and then take a step. A fall goes
away from the shot. Players who die do not see their own body fall while the view stays at their eyes, because the
view would be inside the head. Without the clips in this table the body keeps the original set.

## Hit shapes

Hits use capsules on the bones of these clips. `FieldHitbox` runs the same `FFieldBodyState` as the visible body, so
clip, stride, fade, boots and raised sights match. All outfits share one body. Every headgear has its own
shape, `Crowns` in `FieldFaction`, so a visible helmet can be hit. Packs, pouches and wide brims do not count. The targets of the range use the same shapes.

[hit_shapes.py](../../tools/art/hit_shapes.py) writes the poses and the shapes to `FieldHitboxPoses.inl`. Run it after a
change to a clip. With `--check` it lays the shapes over the outline of every outfit in every clip and fails when the
head shape lies more than 4 cm beside the model, any other shape more than 7 cm, or when a headgear shape does not fit. Each computer advances the stride
from the distance that it sees, so the legs of a player on another computer can differ a little from the shapes.

A player who plants or defuses kneels toward the case. The server uses the hit shapes of `Kneel` in the same place. Other
clients learn about the hold as soon as they see any part of the player, so they never aim at a standing pose that is
not there. See `CanSeeWorker` and `FindCaseWork`. With the case under the feet, body and hit shape move back up to 35 cm
so that the hands reach it.

## Change a clip

1. Edit `tools/art/body_motion.py`. Stride lengths and names also live in `FieldStride.cpp`.
2. With Blender 4.3 as a Python module, run `python tools/art/build_body.py`, then
   `python tools/art/verify_body.py`. It checks loops, sliding boots, the floor for every outfit and the FBX files.
3. Run `python tools/art/hit_shapes.py` and then the same with `--check`.
4. In Unreal run `tools/art/import_body.py`. It refreshes the 29 sequences in `/Game/ProMod/Animations/Field`.
5. Run `CallOfProMod.Equipment.FieldStride` and look at each movement from a second client.

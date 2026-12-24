# Sprint 1 movement

Open [CallOfProMod.uproject](../CallOfProMod/CallOfProMod.uproject) with UE 5.9 after [building](../README.md#start-on-windows). Play the default `Lvl_FirstPerson` map and select **Play** in the [start menu](ui/front-end.md). The sprint-first preset uses original values. It rewards a short run-up, sharp reversals and a well-timed change of direction in the air.

| Desktop input | Behavior |
| --- | --- |
| WASD, mouse | Move relative to facing and look around. Diagonals share the same speed budget. |
| Hold Left Shift | Sprint forward, including W+A or W+D. Sideways, backward and low movement cannot sprint. In [ProMod matches](#promod-matches) one tap is enough. |
| Space while moving at an obstacle | [Climb](#climbing) onto it or over it. |
| Space | Jump once on the ground. From either low stance, request standing first. Press again to jump. |
| C or X | Toggle crouch or prone. Switch directly with the other key. Airborne changes wait for the ground. A blocked rise retries when clear. A wall that only touches the body does not block it: the player moves half a centimetre away. |
| Hold Q or E | Lean left or right while grounded. Lean cancels sprint. Holding both centers the view. |
| Esc | Stop Play in Editor. |

## One-minute playtest

1. From the yellow starting platform face the cylinder ahead. Tap A and D, reverse a full strafe, then release. Compare W with W + Left Shift. Try Shift with D alone.
2. Run forward with Shift for at least 0.15 s. Press Space near the edge. Once airborne release W, hold D and turn the mouse smoothly right. Compare with jumping immediately from rest and with holding W all the way. Repeat to the left. Release movement to stop on landing.
3. At a wall, try C, X, Q and E. Compare eye heights and check that leaning toward the wall stops short. Use Space to stand. Jump, tap C in the air and check the stance after landing. Try losing focus during sprint, then returning with keys released.
4. For a second view, use **Play → Multiplayer Options**, two players and **Play As Client** with a dedicated server. Check both players can see the other crouch, go prone and lean. Repeat from opposite sides and watch for corrections on turns. Restore your usual Play options afterward.

## Tuning

Select the Character Movement component of `/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter`. Edit **Classic Movement → Motion** in class defaults. Use identical defaults on client and server. Disable **Enable Sprint** for a walk-only ruleset. Adjust the **Classic View** settings on the character for eye heights, response and lean. The template's generic Max Walk Speed and Air Control do not set these speeds.

| Default | Effect |
| --- | --- |
| Walk 490, sprint 695, crouch 290, prone 120 cm/s | Sprint requires forward alignment of at least 0.65. |
| Acceleration 4800, counter 9300, braking 8400 cm/s² | A reversal cancels opposing momentum before accelerating in the new direction. |
| Jump 405 cm/s | At 980 cm/s² gravity a level jump rises about 84 cm and lasts 0.83 s. |
| Air acceleration 1050 cm/s², projection limit 200 cm/s | Input adds speed only along its direction up to the projection limit. A perpendicular strafe from full sprint reaches about 723 cm/s. |
| Air cap 790 cm/s, landing retention 79% | A landing removes speed once. Repeating jumps requires another run-up for full speed. |
| Eye heights 164 / 104 / 48 cm, lean 32 cm and 7° | View angles ease in. Camera and pawn collision channels limit the eye path. |

[ClassicMotion](../CallOfProMod/Source/CallOfProMod/Movement/ClassicMotion.cpp) holds the horizontal equations. Unreal Character Movement owns floor contact, gravity, collision, prediction and server correction. Saved moves carry requests for sprint, low stance and lean. The server resolves the allowed motion and replicates the resulting pose to observers. The upright capsule shrinks for crouch and prone. The visible body is a prototype. Network matches test shots against separate [body shapes](match/Combat.md#shot-handling) that follow the stance, lean and vertical aim.

## Climbing

Hold forward and press **Space** at an obstacle that is too high for a jump. The player pulls up onto it, or swings over it when it is less than half a metre thick. Pressing Space again during a jump works too. Without forward the jump stays a jump. It works the same in standard and ProMod matches.

| Rule | Value |
| --- | --- |
| Height of the edge above the ground | From just under a full jump (74 cm standard, 89 cm ProMod) to 155 cm. From the top of a wall, without floor behind the player, to 145 cm |
| Width of the edge | At least 40 cm, so a drum counts and a lamp post does not |
| Distance to the obstacle | Up to 51 cm, at an angle of up to 60° |
| Duration | About half a second to a second, depending on the height |
| Weapon | Lowered. No shots, sights, reloads, grenades or knife until the climb ends. |

Call of Duty 4 is the reference. The reach and angle match names and settings listed for that game. It has 145 cm as the height limit. Ours is 155 cm, so every wall that a standing player clearly looks over behaves the same. The speeds, the thin wall limit and the choice to leave lower edges to a jump are our own estimates. That game marks climbable places by hand in each map. Here every solid piece of level geometry with a flat top counts, unless it is too narrow or the standing body does not fit. The body rises over an uneven edge, such as a broken wall, and climbs a second step within reach at once, such as the roof of a car. An open window works like a thin wall: the body swings over the sill, crouches in the opening and stands up behind it. It moves up to 40 cm aside to clear the frame. The opening has to leave 118 cm above the sill, with room to stand behind the wall, so a window with furniture right behind it stays closed. Other players are never an obstacle to climb on.

[ClassicMantle](../CallOfProMod/Source/CallOfProMod/Movement/ClassicMantle.cpp) finds the way once and stores it in the saved moves, so the client predicts the climb and a server correction replays it. The saved moves also carry the size of the body, because it changes halfway through a window. `verify.py` of the Crash map checks that climbing cannot leave the playable area or reach the shop roofs. Run such a check for a new map as well.

The owner sees the left hand take the edge, see [WeaponClips](art/WeaponClips.md#climbing). Other players see the body climb with the left hand on the edge, see [Body](art/Body.md).

## Ladder

Crash has one ladder, in the alley by the pallets. On the ground, face it and hold forward. In the air, hold forward and look towards it, up to about 65° from straight on. The hands take it anywhere between the two rails, from 20 cm above the street to the terrace, and the body swings in front of the rungs. Strafe to let go. Pressing forward again during the fall takes hold again. It works the same in standard and ProMod matches. The reach is our own estimate.

[ClassicLadder](../CallOfProMod/Source/CallOfProMod/Movement/ClassicLadder.cpp) decides this from the predicted position and input, so client and server take hold in the same move. The ladder goes before a climb over an obstacle.

## ProMod matches

A match with ProMod on ignores the preset above and uses [MatchMotion](../CallOfProMod/Source/CallOfProMod/Movement/MatchMotion.h). Standard matches and solo play do not change.

| Value | Effect |
| --- | --- |
| Walk 483 cm/s, strafe ×0.8, backwards ×0.7 | Assault is 5% slower. Raised rifle sights leave 40% of the speed, Harrier, Shrike and Osprey 80%. |
| Crouch ×0.65, prone ×0.15 | Prone uses a faster acceleration, so it still starts at once. |
| Sprint ×1.5, 724 cm/s | One tap starts it. It lasts four seconds and ends on a jump, on releasing forward or when the weapon is needed. A new sprint needs a new tap and at least one second of rest. |
| Gravity 2032 cm/s², jump 99 cm | A level jump lasts 0.62 s. |
| Friction 5.5, ground acceleration 9, air acceleration 1 | Friction works on the speed itself, without a cap in the air. A perfect strafe jump from a sprint reaches about 900 cm/s. |
| Landing ×0.65 and heavy legs for 1.8 s | Only after a jump. More friction and a lower next jump stop players from hopping around. |

Speed, gravity, the class penalty and the sprint length are ProMod settings or were equal in two setting dumps. The acceleration, the landing slowdown, the recovery of the sprint and the speed behind sights, crouched and prone are estimates. Compare them side by side before tuning anything else on top.

During strat time clients send no movement or jump input. The server goes live a moment before its players see it, and a key held until then would otherwise start the walk there first and cause a correction.

The sprint state travels with the saved moves, so a server correction replays the same sprint. [Falls](match/Combat.md#promod-values) from 3.6 m hurt in these matches.

Run `python tools/unreal.py` with the editor closed. The [movement tests](ci.md#unreal-results) include a Play in Editor key sequence and measure real pawn displacement at 30–240 Hz. Keep rendered input and two-client checks in the playtest above.

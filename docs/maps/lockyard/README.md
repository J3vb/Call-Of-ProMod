# Lockyard · Weir Street

A 5v5 Search & Destroy layout for a fictional Low Countries mill village. A team entering the square can threaten either courtyard. The lock bridge exposes a fast push to A, while three stairways let a retaking team split the loading dock at B. See the [three route studies](concepts.md), [kit and renders](art.md) and [verification plan](verification.md).

![North-up tactical plan with routes from both central starts](plan.svg)

## Generate a level on Windows

Use Python 3.11+ from the repository root. Generation writes separate levels under `/Game/ProMod/Maps/Lockyard/`. The startup map, project plugins, default pawn and game mode stay as configured on `main`. Each level has ten PlayerStarts, markers and static geometry. The First Person game mode chooses among the starts. Team assignment, planting, combat rules and respawning by mode remain gameplay work.

1. Complete the [Windows setup](../../../README.md#start-on-windows), including LFS, Win64 C++ builds and engine automation. Use a short checkout path without spaces. Close Unreal Editor and Live Coding. Keep the UE 5.9 **Python Editor Script Plugin** and **Editor Scripting Utilities** installed. The launcher enables them for its own editor process.
2. Run the following in PowerShell, adjusting the executable path for a custom engine location. Omit `--editor` to generate and validate just the offline files on any OS. Blender is optional.

```powershell
$editor = 'C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe'
python -m tools.maps.lockyard --preset blockout --editor $editor
```

3. Wait for **Saved and checked**. The editor script creates materials, spawns the level, saves, reopens and checks the geometry, collision profiles, starts and markers. It probes the floor and standing room at all 13 anchors. The launcher checks the process exit, the map file and a fresh verification receipt. Engine execution and shader compilation still need confirmation on Windows.
4. Open `CallOfProMod/CallOfProMod.uproject` and select **File → Open Level → ProMod → Maps → Lockyard → L_Lockyard_Blockout**. Choose **Default Player Start** and **Play**. Look around the gatehouse on either side to leave spawn. Try WASD and Space. See [the test route](verification.md) for the other controls on a movement-enabled build.

| Preset | Level name | Contents |
| --- | --- | --- |
| `blockout` (default) | `L_Lockyard_Blockout` | 125 solids, site paint, plates and water. Start here for collision and timing. |
| `flat` | `L_Lockyard_Flat` | Full village with simple opaque materials. Use for a matched shading comparison. |
| `village` | `L_Lockyard_Village` | Full village with procedural surfaces and ripples. Use for the mill slice. |

Each preset writes `scene.json`, `report.json` and `plan.svg` under `CallOfProMod/Saved/Lockyard/<preset>/`. The report includes all 30 starting routes, the A–B path and the first visible eye pair. These files are disposable. Generated levels and material assets are separate, ordinary Unreal packages. The editor never imports a GLB or downloads an asset.

**Repeat runs.** Run one editor generator at a time. Each preset owns one level and `/Game/ProMod/Materials/Environment/Lockyard/<level name>/`. Generation refuses to overwrite either. To rebuild, back up any manual edits and use Unreal's Content Browser to move the old level and its materials together or remove only disposable generated assets. Fix redirectors, close the editor and retry. A failed run can leave a partial level or material directory. Inspect `CallOfProMod/Saved/Logs/CallOfProMod.log` locally before cleaning up. The full editor process times out after 30 minutes. For a first shader build, warm the project in the editor first. Keep generated packages out of unrelated commits.

## Read the plan

The 112 × 80 m grid is a drawing frame. The main connected ground runs from X −5500 to +5500 cm, Y −3100 to +3400 cm before subtracting solids. North is −Y, east is +X. The towpath, mill and factory extend beyond the playable perimeter. The centre of each marker is the timing destination.

| Callout | Position or feature | Decision |
| --- | --- | --- |
| West Gate / East Gate | X ±5000, Y 0, ±175, ±350. Attack faces east. | Pick a side of the gatehouse. Slots 4 and 5 favour opposite lanes. |
| West Row / East Row | Workers' terraces along the northern approaches | Use the corner for a lean before crossing a quay or cutting inside. |
| Customs / Office | Two through-rooms with 240 × 250 cm openings and a 98 cm sill | Cross at grade or watch the flank through a single open window. |
| Old Mill / Bridge / A | Red A at (625, −2675, 0), east end of a 9 m iron bridge | Cross the deck or turn past Ward from the square. The water lies 120 cm below grade. |
| Pump / Mid | (300, 0, 0), just east of the stone pump | Check the staggered street exits. Ward screens the A–B angle. |
| Tannery / Chapel / Stores | South shed, short terrace and east warehouse | Approach B through the loading yard or regroup in the centre. |
| Kiln / B | Ochre B at (475, 2700, 120), under the chimney skyline | Enter from either side or take the north stairs. Use the canopy for cover. |

## Movement and timing

Movement reference [aad5672](https://github.com/J3vb/Call-Of-ProMod/tree/aad56720ce2b5c19fbe9d37c02a6c76807211f71) was inspected separately. Its `docs/movement.md`, `ClassicMotion.h/.cpp`, `ClassicMovementComponent.cpp` and `CallOfProModCharacter.h/.cpp` agree on walk/sprint/crouch/prone speeds 490/695/290/120 cm/s, 4800 cm/s² acceleration, a forward sprint threshold of 0.65, 405 cm/s jump, eye heights 164/104/48 cm and 32 cm ground lean. The standing capsule envelope is 68 × 192 cm. Crouch and prone use heights 116 and 72 cm. The reference branch was never merged. These tuning estimates describe its defaults. The template on main has different inputs.

| Earliest slot to marker | Attack distance / sprint | Defence distance / sprint | Defence lead |
| --- | ---: | ---: | ---: |
| A | 68.96 m / 9.99 s | 56.22 m / 8.16 s | 1.83 s |
| Mid | 58.89 m / 8.55 s | 53.58 m / 7.78 s | 0.77 s |
| B | 71.08 m / 10.30 s | 65.51 m / 9.50 s | 0.80 s |

- The first sampled standing sightline opens at **5.32 s sprint / 7.49 s walk** over 41.73 m. One eye is at (−2100, −600, 164), the other at (2000, 175, 164). This ray clears a pump corner by about 0.5 cm. Expanding blockers by 10 cm in plan shifts contact to **5.35 s sprint / 7.54 s walk** at 41.19 m. Verify player recognition and weapon clearance separately in PIE.
- The shortest ordinary **A–B rotation is 59.76 m**, 12.25 s walk / 8.67 s sprint in either direction. The table uses the fastest team slots. The drawing follows slot 1 for both teams.
- Estimate a level jump at 980 cm/s² gravity by `405² / (2 × 980) = 83.7 cm`. Approach the 70 cm skips from the alleys, turn into the square and strafe across them. From full speed, the 0.334 s above 70 cm gives about 232 cm of sprint travel against an 84 cm wall plus a 68 cm capsule. A diagonal approach needs more. At B try climbing the 68 cm pallet then jumping another 52 cm onto the dock. All three stair flights use 20 cm rises and 45 cm treads.
- For team deathmatch use the two sheltered start groups. For free-for-all training use the through-rooms and centre to practise clears and sight changes. A shipping deathmatch mode would need dispersed respawn candidates with enemy-distance and visibility checks. The present map provides route and movement practice without those rules.

# Crash | local level study

Choose **Select Map** and then **Crash** in solo practice. To start from the editor, open `/Game/ProMod/Maps/Crash/Lvl_Crash` in Unreal Engine 5.9, start Play in Editor and select **Play** in the game menu. The project still opens on the First Person map.

## Street review route

1. At the wreck, walk around the shuttered café. Jump onto the stack of pallets beside the columns to look over the wall. Walk through the gap beyond the building, next to the garden.
2. The four street arches have recessed shutters. In the opposite garden the freestanding arch has been removed. The pharmacy has one entrance on the garden side, with the upstairs windows unchanged.
3. Walk through the broken section of the eastern wall. A split planter runs along the other side. Its lower curb helps you reach the rim.
4. Enter the corner workshop by the dumpster. The stairs lead through a kitchen to the terrace. The exterior ladder is in the alley by the pallets. The other workshop keeps its original single storey.

## References and limits

The user supplied nine views of [Crash from Call of Duty 4](https://callofdutymaps.com/cod-4-modern-warfare/crash/) and a 675 × 675 overview. The geometry and surfaces were authored locally with Codex. The project includes no extracted game files, original models or screenshot textures. Rights to redistribute the referenced design and images have not been established. The repository owner decided to include it in public game releases without a rights review. See [NOTICE](../../../NOTICE.md#local-map-studies). This document grants no license for the level or art.

The outer walls, building positions, vehicles and wreck follow the plan. The calibration is approximately 4.5 pixels per metre, giving the playable perimeter an extent of about 132 × 70 m. Pixel (300, 308) maps to the gap between the two halves. East and north are positive X and Y in Blender. Dimensions, angles, building interiors, obstructed areas, signs, street detail and lighting are inferred. Some footprint edges are simplified. Camera views are approximations, and routes and sight lines may differ from the source game.

The level contains ten `PlayerStart` actors tagged `Quarter1` to `Quarter10` at the two ends of the map. At runtime `CallOfProModGameMode.cpp` moves them to fitted positions, and Search & Destroy uses its own starts and sites from `SearchDestroyGameMode.cpp`. Moving a start in the editor therefore has no effect in game. See [Crash starts](../../../docs/match/README.md#crash-starts). Buildings outside the boundary are scenery. Cars, rubble, fire and vegetation are static. The level uses simple collision for the main obstacles, floors and stairs, with small decorative objects left clear. The level file itself holds no mode objectives, team logic or AI navigation.

## Assets and placement

- `Crash.blend` contains the editable scene with packed textures, linked mesh data for repeated objects, nine street and interior cameras, an aerial camera and a plan camera. Select a camera in the Outliner and use **View → Cameras → Set Active Object as Camera** to change views.
- `airframe.py`, `street.py`, `market.py`, `blocks.py`, `plaza.py`, `town.py` and `skyline.py` construct the individual models. `road.py` generates the street surface. `furniture.py` and `dressing.py` add the contents of the rooms and the litter. The generators import shared geometry, architecture, surface and street helpers from the adjacent `Wawa` directory. `district.py` composes the kit and defines placements, starts and camera transforms.
- `studio.py` builds the Blender assets, exports each model and its collision boxes, assembles the scene, and saves the packed file. Local interchange files go to `CallOfProMod/Saved/Crash/Export`. The placement and asset manifest is `layout.json`.
- `unreal_map.py` creates the Unreal assets in `ProMod/Maps/Crash/{Meshes,Surfaces,Textures}` and places them in the level. It converts metres to centimetres, negates X and yaw and checks bounds, material slots and collision counts against the manifest. The FBX files include the unit conversion. Dynamic lights and fog are level actors. Rooms without a lamp, such as the one at bomb site A, depend on the sky light. The engine captures that light once while loading, and `Effects/SkyLightCheck.cpp` captures it again two or three times in the first 14 seconds of every map.

## Update the included level

`ArtSource/Environments/unreal_refresh.py` replaces the textures and meshes of Crash and Wawa at their existing paths. The levels, placements, material slots and Crash's close-up material layer stay as they are. Run both `studio.py` scripts first, close the editor and set `$editor` and `$project` as below.

```powershell
$refresh = Join-Path $env:TEMP ("Refresh_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item ArtSource/Environments/unreal_refresh.py -Destination $refresh
& $editor $project "-ExecutePythonScript=$refresh" -EnablePlugins=PythonScriptPlugin -unattended -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

This script needs the full editor, a `-run=pythonscript` commandlet has no static mesh tools. It takes about five minutes. Check for `CRASH REFRESHED` and `WAWA REFRESHED`. Every asset is checked before the first one is saved. Every mesh except the sky uses Nanite with an exact fallback, because shots and footsteps trace it. Surfaces found only on closed shapes are one-sided.

## Furniture and litter

`furniture.py` builds the furniture, shop stock and ground litter from the materials the map already has. `dressing.py` places them. Rooms are listed by hand per building. Drifts of soil, gravel, leaves and trash are scattered over the street with a fixed seed. Furniture blocks players and bullets. The `Litter` group, rugs and cushions have no collision. The `Loose` group, cans and bottles on the furniture, is movable and [flies away when it is hit](../../../docs/match/Combat.md#falling-bodies-and-loose-things). Everything is placed after the rest of the district, so older actors keep their names.

`verify.py` fails when a piece stands in a wall or another piece, floats, cuts off or narrows a route, blocks a window or a start, stands where a player plants or defuses at site A, or gives a way up to a new roof.

After `studio.py`, close the editor and run `unreal_dress.py` the same way as `unreal_refresh.py` above. It adds the new meshes and actors to the included level and leaves the rest alone. Check for `CRASH DRESSED`. Run it again after changing a piece or a placement. When a piece disappears from the kit, delete its package by hand.

## Rebuild in a disposable copy

Save any manual work separately. Run from the repository root with Blender 5.3 on PATH. The generator replaces the Blender file and local exports. Omit `render` to skip the eleven Cycles images.

```powershell
python -B ArtSource/Environments/Crash/verify.py
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/Crash/studio.py -- render
```

Use an editor build of the project and an empty Crash content destination in the disposable copy. The importer refuses to overwrite existing packages. Set `UE_ROOT` to the Unreal 5.9 installation directory. The Python plugin is enabled for the commandlet only. A temporary script path avoids spaces in the project directory.

```powershell
$editor = Join-Path $env:UE_ROOT 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path CallOfProMod/CallOfProMod.uproject).Path
$script = Join-Path $env:TEMP ("Crash_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item ArtSource/Environments/Crash/unreal_map.py -Destination $script
& $editor $project -run=pythonscript "-script=$script" -EnablePlugins=PythonScriptPlugin -unattended -AllowCommandletRendering -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

## Close-up material detail

After the base import, run this second pass in the same disposable project, with the editor closed. Use Blender 5.3's bundled Python and NumPy for the first command. Set `$blenderPython` to that interpreter and keep `$editor` and `$project` from above.

```powershell
& $blenderPython -B ArtSource/Environments/Crash/microtiles.py
if ($LASTEXITCODE) { throw "Detail synthesis failed" }
$detail = Join-Path $env:TEMP ("Detail_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item ArtSource/Environments/Crash/unreal_detail.py -Destination $detail
& $editor $project -run=pythonscript "-script=$detail" -EnablePlugins=PythonScriptPlugin -unattended -AllowCommandletRendering -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

`microtiles.py` synthesizes four repeating pairs of textures for asphalt, masonry, plaster and wood. The sources use seeded noise and height fields without external images. They stay in `Saved/TexturePass` alongside the scale and hash manifest. The Unreal pass uses the original metre-calibrated UVs and keeps the larger features such as tyre tracks and soot. Each surface adds two samples, a tangent normal blended with the original relief and a linear mask containing roughness multiplier, half-strength colour multiplier and occlusion in RGB. The four pairs at 1.45–1.95 mm per texel cost approximately 3.5 MiB at full resolution with BC1/BC5 mip chains. This additional layer is specific to Unreal.

Check for `CRASH DETAIL READY materials=19 textures=8 saved=27`. A second run with identical sources should report `saved=0`. Use a fresh base import when changing the sources. The pass rejects unexpected base graphs and mismatched texture hashes.

## Shine

`finish.py` holds the roughness of every material kind, with exceptions for burnt, rusted and dusty metal. `studio.py` uses it for new exports. `unreal_finish.py` writes the same values into the existing Crash materials. Start it with `-ExecutePythonScript` like `unreal_refresh.py`, but from its place in the repository. It logs each change and `CRASH FINISH READY saved=<count>`. A second run saves nothing.

## Light and colour

`Effects/MapMood.cpp` changes the sun, sky light, haze and colours when Crash starts. The level file keeps its own values, which are mood 0. Mood 1 is clear and cool, mood 2 is warm. `promod.Mood` picks one before the map starts, and so does `-Mood=2` on the command line. Mood 2 is the default. Moods 3 to 5 are the [weather](#weather). In an online match only the choice of the host counts.

The haze and colours are the same on every quality level, and no mood has denser haze than the level. The sun rays need **Fog and Light Rays** in Graphics, which is on from High. `CallOfProMod.Crash.Mood` checks this. Pictures and frame times are opt-in and go to `CallOfProMod/Saved/CrashMood`. Each view is saved with and without a soldier, to compare how well he stands out.

```powershell
& $editor $project -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding -RenderOffscreen -MoodScreens -stdout "-ExecCmds=Automation RunTests CallOfProMod.Crash.Mood;Quit"
```

### Shadows while walking

`CallOfProMod.Crash.Shadows` plans eight walks through the map at eye height, two of them from the team starts. With `-ShadowScreens` it walks them at running speed on High, once as the game is and once for each changed setting. It follows the brightness of hundreds of fixed places on the ground and the walls, and saves a picture every 4 m. `Player` and `PlayerEpic` look through the player with body and weapon, the others through a loose camera. `-ShadowVariants=Base+Player` walks only those. A shadow that only appears from close by shows up as a place that suddenly gets darker. `shadow_walk.py` lists those places. The virtual display must be as large as the picture, so `r.SetRes` goes first. Its height includes 32 pixels for the title bar.

```powershell
& $editor $project -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding -RenderOffscreen -ShadowScreens -ShadowWidth=5120 -ShadowHeight=1440 -stdout "-ExecCmds=r.SetRes 5120x1472w,t.MaxFPS 60,Automation RunTests CallOfProMod.Crash.Shadows;Quit"
python ArtSource/Environments/Crash/shadow_walk.py CallOfProMod/Saved/CrashShadow
```

## Weather

The host picks midday, sunrise, night or rain for Crash. Midday is mood 2, the look the map already had. See [Match/Weather.h](../../../CallOfProMod/Source/CallOfProMod/Match/Weather.h). The game state sends the choice to everybody, and each PC sets the light by itself. ProMod always plays by day. The level file does not change.

- `Effects/MapWeather.cpp` adds what the lights of the level cannot do: another sky on the `Sky` mesh, lamps at night, and rain. It has no collision and is the same on every quality level.
- **Night** lights the nine street lamps and hangs a bulb in every room that players can enter. The rooms are a list in the code. Add a room there when the map gets one, or it stays black.
- **Rain** needs to know what has a roof. When it first rains, the game traces the map from above in cells of 25 cm and keeps the heights in a small texture. Drops only show above those heights. The same texture keeps the floor inside dry. The wet ground is one decal over the whole map, so no material of the map changes. Its sheen stays too dull for Lumen to trace reflections, except in puddles.
- Rain has no sound yet.
- The smoke grenade is unlit, so each mood sets its brightness with `Daylight`. That changes the colour only, never how much the smoke hides.
- [field_weather.py](../../../tools/art/field_weather.py) authors the four materials as the only packages under `/Game/ProMod/Weapons/Field/Weather`. Run it like the [impact generator](../../../docs/impacts.md#artwork-and-regeneration) and add the packages to Git LFS. Delete the old packages first when the script has changed.

`CallOfProMod.Crash.Mood` checks the lamps and the roofs, and `CallOfProMod.SearchDestroy.CrashFFAPIE` that every client gets the night of the host.

## Glass in the windows

The open windows of the houses hold glass that can break. The houses are single meshes, so the glass is not in them or in the level. After moving a house or an opening, run `python -B ArtSource/Environments/Crash/panes.py`. It writes the place of every pane for the game. A repository check fails when that list is old. [Impacts](../../../docs/impacts.md#things-that-break) explains how things break. `ProduceCrates` and `Cartons` are found by the name of their mesh, so nothing should depend on them for support.

## Fire at the wreck

[WreckFire](../../../CallOfProMod/Source/CallOfProMod/Effects/WreckFire.cpp) lights the wreck when Crash starts, on each PC by itself. It finds the `Tail` mesh and builds nine fires, two smoke columns with sparks, five flickering lights and one sound around it. The places are in metres in the axes of `airframe.py`. The level file does not change. The `Embers` meshes keep their coals, and a new material cuts away their still flames.

- The fire is a picture only. It has no collision, does no damage and is the same on every quality level.
- It may not take away a view. Fires in reach of players stay under 1.4 m, and the tall ones stand on top of the wreck or in the closed nose. A bright flame hides a soldier long before it is opaque. So the flames on top hug the mast and the fin, and every flame is a faint glow in front of anything but the wreck, the bare street (low fires only) and the sky. Judge this on pictures with a soldier behind the flames, not on the opacity. Smoke starts above the wreck and covers at most 55% up to 9.4 m, where the upper floors look across the map. It gets thick above that.
- The lights have no shadows, bounces or rays, because a flickering light would redraw those all the time.
- [field_fire.py](../../../tools/art/field_fire.py) authors the three materials as the only packages under `/Game/ProMod/Weapons/Field/Fire`, which is always cooked. Run it like the [impact generator](../../../docs/impacts.md#artwork-and-regeneration) and add the packages to Git LFS. Delete the old packages first when the script has changed. Without them the old still flames stay.
- `CallOfProMod.Crash.Fire` checks these rules. With `-FireScreens` it also saves pictures under `CallOfProMod/Saved/WreckFire` and logs the milliseconds per frame with and without the fire.

## Minimap and traversal

After changing footprints, run `python -B ArtSource/Environments/radar.py` with Pillow installed. This regenerates all three local minimaps. Keep the centre and span in sync with `UI/FieldRadar.h`. The white dot follows the player and the arrow follows the camera. The plates stay north up.

`CallOfProMod.Crash.Ladder` follows a client from the street to the terrace and back with a listen server and another client observing. It checks stopping, resuming, mounting from either side of the centre line, letting go and grabbing the ladder with a jump from the pallets. The street end faces negative Y. Keep the contact point and landing in `Movement/ClassicLadder.cpp` aligned with the exterior ladder in the workshop mesh.

## Verification

`verify.py` samples the collision boxes on a 20 cm grid. It checks paths between starts, gates, the wreck, interiors, balconies and the kitchen terrace. It also checks that the café and arcaded building stay closed. It reads sites A and B from `SearchDestroyGameMode.cpp` and fails when any part, even one without collision, enters the space of the open case or its close-up view. It approximates a walking player and cannot verify jumping or actual Unreal physics.

After `CRASH READY`, close the editor and run `python tools/unreal.py`. The `CallOfProMod.Crash.Traversal` test checks the ten starts, the wreck, floors, shutters, lines of sight and passage clearance in both directions in PIE. It walks the player up the kitchen stairs and jumps onto the café pallets and the planter. For rendered evidence, run the following command separately. Player views and survey cameras write PNG files to `CallOfProMod/Saved/Crash`. The survey views hide the player and HUD.

```powershell
& $editor $project /Game/ProMod/Maps/Crash/Lvl_Crash -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding -RenderOffscreen -CrashScreens -stdout "-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.Crash.Traversal;Quit"
```

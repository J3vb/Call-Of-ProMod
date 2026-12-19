# Crash | local level study

Choose **Select Map** and then **Crash** in solo practice. To start from the editor, open `/Game/ProMod/Maps/Crash/Lvl_Crash` in Unreal Engine 5.9, start Play in Editor and select **Play** in the game menu. Follow the street to the wreck, walk between the two halves, or climb the stairs in the café beside the nose to the roof. The default map, weapon selection and game rules are unchanged.

## References and limits

The user supplied nine views of [Crash from Call of Duty 4](https://callofdutymaps.com/cod-4-modern-warfare/crash/) and a 675 × 675 overview. The geometry and surfaces were authored locally with Codex. The project includes no extracted game files, original models or screenshot textures. Rights to redistribute the referenced design and images have not been established. Keep the study local pending rights and credit review. This document grants no license for the level or art.

The outer walls, building positions, vehicles and wreck follow the plan. The calibration is approximately 4.5 pixels per metre, giving the playable perimeter an extent of about 132 × 70 m. Pixel (300, 308) maps to the gap between the two halves. East and north are positive X and Y in Blender. Dimensions, angles, building interiors, obstructed areas, signs, street detail and lighting are inferred. Some footprint edges are simplified. Camera views are approximations, and routes and sight lines may differ from the source game.

Ten practice starts are distributed across the two ends of the map without team assignments. Buildings outside the boundary are scenery. Cars, rubble, fire and vegetation are static. The level uses simple collision for the main obstacles, floors and stairs, with small decorative objects left clear. It adds no mode objectives, team logic or AI navigation.

## Assets and placement

- `Crash.blend` contains the editable scene with packed textures, linked mesh data for repeated objects, nine street and interior cameras, an aerial camera and a plan camera. Select a camera in the Outliner and use **View → Cameras → Set Active Object as Camera** to change views.
- `airframe.py`, `street.py`, `market.py`, `blocks.py`, `plaza.py`, `town.py` and `skyline.py` construct the individual models. `road.py` generates the street surface. The generators import shared geometry, architecture, surface and street helpers from the adjacent `Wawa` directory. `district.py` composes the kit and defines placements, starts and camera transforms.
- `studio.py` builds the Blender assets, exports each model and its collision boxes, assembles the scene, and saves the packed file. Local interchange files go to `CallOfProMod/Saved/Crash/Export`. The placement and asset manifest is `layout.json`.
- `unreal_map.py` creates the Unreal assets in `ProMod/Maps/Crash/{Meshes,Surfaces,Textures}` and places them in the level. It converts metres to centimetres, negates X and yaw and checks bounds, material slots and collision counts against the manifest. The FBX files include the unit conversion. Dynamic lights and fog are level actors.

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

## Verification

`verify.py` samples the collision boxes on a 20 cm grid. It checks paths between starts, gates, the wreck, interiors, balconies and the café roof. It approximates a walking player and cannot verify jumping or actual Unreal physics.

After `CRASH READY`, close the editor and run `python tools/unreal.py`. The `CallOfProMod.Crash.Traversal` test checks the ten starts, the wreck, floors and clearance in PIE. It drives the player up the first café staircase. For rendered evidence, run the following command separately. The player view and ten survey cameras write PNG files to `CallOfProMod/Saved/Crash`. The survey views hide the player and HUD.

```powershell
& $editor $project /Game/ProMod/Maps/Crash/Lvl_Crash -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding -RenderOffscreen -CrashScreens -stdout "-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.Crash.Traversal;Quit"
```

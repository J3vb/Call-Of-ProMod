# Wawa | local level study

Choose **Select Map** and then **Wawa** in solo practice. To start from the editor, open `/Game/ProMod/Maps/Wawa/Lvl_Wawa` in the Unreal 5.9 editor, Play, then choose **Play** in the existing game menu. The startup map and LAN browser are unchanged. To explore, start behind the outer row, move around the tall central stack and try the low pallet beside the east fence. The four starts support practice. They are not assigned to teams. Players on the same edge can see one another.

## Scope and provenance

The four screenshots supplied for this request, including an overhead view, depict [Wawa](https://gamebanana.com/mods/140087). Layout, silhouettes, material colors and camera framing are reconstructed from those views. The local geometry and surface generators were written with Codex for this project. No original map file, game textures or extracted models were used. The screenshots are kept out of the project packages. Rights in the referenced design and images have not been established for redistribution. The repository owner decided to include it in public game releases without a rights review. See [NOTICE](../../../NOTICE.md#local-map-studies). No new license for the map or its art is granted here.

The play area is approximately 24.5 by 26.8 m. A plan calibration of about 32 pixels per metre and a perspective correction for the tops of the crates informed the placement. Absolute dimensions, hidden sides, borders, lighting and starts are estimates. Surrounding buildings and streets are scenery without playable interiors. The court mesh has five simple boxes for the ground and limits. Each major obstacle has a simple solid bound, including the open bin and cages. No new weapons, match rules or navigation for AI are included.

## Reuse

* Open `Wawa.blend` in Blender 5.3. The four scene collections contain editable meshes. Repeated pieces are linked instances. The five cameras include the four reference angles. All surface maps are packed.
* In Unreal, browse `ProMod/Maps/Wawa/Meshes`, `Surfaces` and `Textures`. Drag a mesh from the Content Browser for reuse. Decorative meshes have no movement collision. The level uses dynamic lighting.
* The generated FBX files, PNG textures and placement manifest are in `CallOfProMod/Saved/Wawa/Export`. This is a regenerable local export. Blender units are metres. The FBX files carry the centimetre transform. The importer negates Blender X and the yaw and verifies all transformed bounds, material slots and collision counts.

## Update the included level

`ArtSource/Environments/unreal_refresh.py` replaces the textures and meshes of Crash and Wawa at their existing paths. The levels, placements, material slots and Crash's close-up material layer stay as they are. Run both `studio.py` scripts first, close the editor and set `$editor` and `$project` as below.

```powershell
$refresh = Join-Path $env:TEMP ("Refresh_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item ArtSource/Environments/unreal_refresh.py -Destination $refresh
& $editor $project "-ExecutePythonScript=$refresh" -EnablePlugins=PythonScriptPlugin -unattended -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

This script needs the full editor, a `-run=pythonscript` commandlet has no static mesh tools. It takes about five minutes. Check for `CRASH REFRESHED` and `WAWA REFRESHED`. Every asset is checked before the first one is saved. Every mesh except the sky uses Nanite with an exact fallback, because shots and footsteps trace it. Surfaces found only on closed shapes are one-sided.

## Rebuild in a disposable copy

Save any manual work separately. The generator replaces the exported files and the Blender scene. Run from the repository root with Blender 5.3 on PATH. Omit `render` to skip the five Cycles views.

```powershell
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/Wawa/studio.py -- render
```

The Python importer creates a **new** level. It refuses to replace assets, so use a separate project copy with an empty Wawa destination. Use the existing editor target and set `UE_ROOT` to the 5.9 installation directory. The script runs only in the UE editor process. The project does not need a permanent Python plugin change.

```powershell
$editor = Join-Path $env:UE_ROOT 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path CallOfProMod/CallOfProMod.uproject).Path
$script = Join-Path $env:TEMP ("Wawa_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item ArtSource/Environments/Wawa/unreal_map.py -Destination $script
& $editor $project -run=pythonscript "-script=$script" -EnablePlugins=PythonScriptPlugin -unattended -AllowCommandletRendering -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

Check the output for `WAWA READY`. Close the editor before running `python tools/unreal.py`. The Wawa test uses the real PIE physics scene, inspects the starts, perimeter and cover, and drives the pawn. For fresh offscreen captures in `CallOfProMod/Saved/Wawa`, use the additional command below. The first shot shows the real player. The four survey shots hide the pawn and use test cameras.

```powershell
& $editor $project /Game/ProMod/Maps/Wawa/Lvl_Wawa -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding -RenderOffscreen -WawaScreens -stdout "-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.Wawa.Court;Quit"
```

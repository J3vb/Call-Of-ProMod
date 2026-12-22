# Zandstad

A loose set of 20 desert town pieces in the style of Crash. It is not a level. The project team designed the pieces for this game. No model, texture, layout or picture from another game is part of it.

![All pieces](Previews/Overzicht.jpg)

Every mesh is called `SM_Zandstad_<Name>`. There are 22 meshes with 31,438 triangles in total, because `HuisOpen` has separate walls, floor and roof (`_Muren`, `_Vloer`, `_Dak`). Its walls are 35 cm thick, so its rooms can be lit from inside.

- `zandstad.py` builds the pieces with the wall, window and surface tools of Wawa and Crash.
- `studio.py` writes the FBX files with their `UBX_` collision boxes, the textures, `zandstad.json` and the pictures.
- `sheet.py` puts the pictures on one sheet.
- `unreal_import.py` imports the set into Unreal.

Units are metres in Blender. The pivot is on the ground and the front faces -Y.

## Rebuild

From the repository root, with Blender 5.3 or its Python module `bpy`:

```sh
python ArtSource/Environments/Zandstad/studio.py -- OUT 24 show,cards,export
python ArtSource/Environments/Zandstad/sheet.py OUT
```

Copy `FBX`, `Textures` and `zandstad.json` from `OUT` to this folder. `T_ground` is only for the pictures.

## Import in Unreal 5.9

Hydrate the LFS files first. Set `UE_ROOT` to the 5.9 installation directory.

```powershell
$editor = Join-Path $env:UE_ROOT 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$project = (Resolve-Path CallOfProMod/CallOfProMod.uproject).Path
$script = Join-Path $env:TEMP ("Zandstad_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item ArtSource/Environments/Zandstad/unreal_import.py -Destination $script
& $editor $project "-ExecutePythonScript=$script" -EnablePlugins=PythonScriptPlugin -unattended -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

Check for `ZANDSTAD READY`. To import the set again, first empty the folder in a disposable project copy. The script needs an empty `/Game/ProMod/Environments/Zandstad` and checks size, materials and collision boxes before it saves.

The set was imported this way on Windows with Unreal 5.9. The 94 packages are in `CallOfProMod/Content/ProMod/Environments/Zandstad`, and every mesh has its materials and collision boxes. Walking through the pieces in the game and the frame rate are not tested yet.

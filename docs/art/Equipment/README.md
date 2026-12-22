# Grenades, service weapons and distance levels

![Frag with a yellow band and flash with a blue band](Grenades.png)

The frag and flash replace the engine sphere and cylinder in [FieldGrenade.cpp](../../../CallOfProMod/Source/CallOfProMod/Equipment/FieldGrenade.cpp). They turn while they move. Damage, fuse, bounce and the 6 cm collision sphere are unchanged. Without the two Unreal packages the game keeps the plain shapes.

The props are about 30% larger than real objects. The yellow and blue bands replace the glowing band. Check in a match that a live grenade is still easy to see.

| Triangles | Near | LOD1 | LOD2 |
| --- | ---: | ---: | ---: |
| SM_FieldFrag | 1,988 | 950 | 398 |
| SM_FieldFlash | 3,044 | 1,200 | 296 |

## Service weapons

![Seven service weapons](Service.png)

Kestrel, Shrike, Osprey, Harrier and Merlin follow a modern service look. Alder and Sparrow follow a blued steel and wood look. Real proportions, no maker marks. The five existing weapons keep their asset names, bones and sight points, so the reload clips still fit. Kestrel has one extra bone, `foregrip`, so the game can hide the grip when a launcher is mounted. The Shrike muzzle moved from X 35 to X 41.3, to the end of the longer barrel. Merlin (bolt rifle, with its own scope `SM_MerlinScope`, axis at Z 12.7) and Sparrow (submachine gun, magazine bone at X 29.7, muzzle at 56.9, 0, 8.5) are new and need a game slot before a player can pick them.

| Triangles | Near | LOD1 | LOD2 |
| --- | ---: | ---: | ---: |
| SKM_Kestrel | 47,830 | 21,524 | 7,174 |
| SKM_Shrike | 32,114 | 14,450 | 4,816 |
| SKM_Osprey | 30,044 | 13,520 | 4,506 |
| SKM_Harrier | 21,372 | 9,616 | 3,206 |
| SKM_Merlin | 20,852 | 9,382 | 3,128 |
| SM_MerlinScope | 20,730 | 10,528 | 3,508 |
| SKM_Alder | 33,340 | 15,002 | 5,000 |
| SKM_Sparrow | 32,625 | 14,681 | 4,893 |

Alder, Merlin and Osprey have loose reload parts: a clip and cartridges, one cartridge, and one shell with a loading gate. They are parked inside the weapon until an animation moves their bones. The Unreal packages still hold the older meshes of these three, so run the import before animating them.

The scope FBX has 23,396 near triangles. Unreal drops 2,666 of them on import, because they have almost no area.

Before this change each weapon used its near mesh at every distance. The first-person weapon stays on the near mesh.

Each weapon has one slot, `MI_<Name>`, with its own 2048 maps for colour, normal and occlusion/roughness/metal. The parent is the existing `M_Field`. That material multiplies by vertex colour, so the meshes carry none.

The files in `ArtSource/Weapons/Service` replace the older masters as the import source. Do not run `import_arsenal.py` after this import: its digests describe the older meshes and it will stop with a mismatch.

## Rebuild in Blender

Each weapon is one module in `tools/art/service/guns`. `solid.py` has the shape tools, `surface.py` the finishes and the bake. Run the scripts with a Python that has the `bpy` 5.x module, or with `blender -b -P <script> -- <arguments>`.

```sh
# Shape only, in seconds. Use 1024 instead of 0 for a textured preview.
python tools/art/service/look.py tools/art/service/guns/kestrel.py OUT_DIR 0 LRQA
# Textures, near mesh, distance meshes, masters and checks. Takes some minutes per weapon.
python tools/art/service/pack.py tools/art/service/guns ArtSource/Weapons/Service
python tools/art/service/pack.py tools/art/service/guns ArtSource/Weapons/Service --verify
python tools/art/equipment/build_equipment.py
```

The check covers triangle counts, outline, bones, rigid weights, UV range, map size and local paths.

## Import in Unreal

Close the editor, hydrate the LFS files and set `UE_ROOT`.

```powershell
$project = (Resolve-Path CallOfProMod/CallOfProMod.uproject).Path
$copy = Join-Path $env:TEMP ("Equipment_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item tools/art/import_equipment.py -Destination $copy
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" $project "-ExecutePythonScript=$copy" -EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities -unattended -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

This needs the full editor, because a `-run=pythonscript` commandlet has no static mesh tools. The weapons keep Unreal's default LOD screen sizes. To tune them, use the LOD settings of the Skeletal Mesh Editor.

The script imports every folder under `ArtSource/Weapons` that has `SKM_*.fbx` or `SM_*.fbx` files and a `Textures` folder, so later weapon sets need no change here. Expect `Field equipment ready, 49 packages saved` for this set: two grenades, six packages for each of the seven weapons (mesh, skeleton, three textures, material) and five for the scope, which has no skeleton.

Unreal stores the full path of every imported LOD file in the package. Remove those paths with the editor closed, before the commit. The command must end with `0 local paths left`.

```powershell
python tools/local_paths.py --fix
```

Then check in the editor:

1. Both grenades show their colours, match the picture and are about 11 and 13 cm tall.
2. Each weapon has three levels and does not pop visibly when a player walks away.
3. Aim, fire and reload each existing weapon. Hands, sights and magazine still line up.
4. In PIE, throw both grenades as host and as client. They turn in flight, stop turning at rest and burst as before.

## Provenance

The weapon proportions were judged by eye from public screenshots and photos. The Call Of ProMod Character & Weapon Art Team authored these meshes procedurally with Claude Code for this project. No game files, scans or reference images are included. The [Field notice](../../../NOTICE.md#field-collection) and [MIT license](../../../LICENSE) apply.

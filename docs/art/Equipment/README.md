# Grenades, service weapons and distance levels

![Frag with a yellow band and flash with a blue band](Grenades.png)

The frag and flash replace the engine sphere and cylinder in [FieldGrenade.cpp](../../../CallOfProMod/Source/CallOfProMod/Equipment/FieldGrenade.cpp). They turn in the air and [roll on their side](../../match/Combat.md#bounce-and-roll). The collision stays a 6 cm sphere. Without the two Unreal packages the game keeps the plain shapes.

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

Alder, Merlin and Osprey have loose reload parts: a clip and cartridges, one cartridge, and one shell with a loading gate. They are parked inside the weapon until an animation moves their bones. The Unreal packages hold these meshes too.

The scope FBX has 23,396 near triangles. Unreal drops 2,666 of them on import, because they have almost no area.

Before this change each weapon used its near mesh at every distance. The first-person weapon stays on the near mesh.

Each weapon has one slot, `MI_<Name>`, with its own 2048 maps for colour, normal and occlusion/roughness/metal. The parent is the existing `M_Field`. That material multiplies by vertex colour, so the meshes carry none.

The files in `ArtSource/Weapons/Service` replace the older masters as the import source. Do not run `import_arsenal.py` after this import: its digests describe the older meshes and it will stop with a mismatch.

## Older service weapons

`ArtSource/Weapons/Heritage` holds the source files of twenty older-era weapons, four scopes and five grenades. Their 165 Unreal packages are included, so the weapons appear in the menus; see [Field weapons](../../match/Weapons.md). The grenades are not used by the game yet. Each has its own 2048 colour, normal and occlusion/roughness/metal maps, like the set above.

| Triangles | Near | LOD1 | LOD2 |
| --- | ---: | ---: | ---: |
| SKM_Bittern | 25,994 | 11,696 | 3,898 |
| SKM_Bustard | 28,586 | 12,864 | 4,288 |
| SKM_Crane | 37,578 | 16,910 | 5,636 |
| SKM_Curlew | 32,086 | 14,438 | 4,812 |
| SKM_Dunlin | 34,496 | 15,522 | 5,174 |
| SKM_Finch | 20,894 | 9,402 | 3,134 |
| SKM_Gannet | 37,803 | 17,031 | 5,691 |
| SKM_Goshawk | 24,278 | 10,924 | 3,642 |
| SKM_Lapwing | 19,504 | 8,776 | 2,926 |
| SKM_Lark | 28,452 | 12,793 | 4,258 |
| SKM_Magpie | 33,148 | 14,916 | 4,972 |
| SKM_Pelican | 30,210 | 13,594 | 4,532 |
| SKM_Pipit | 22,808 | 10,264 | 3,420 |
| SKM_Plover | 24,138 | 10,862 | 3,620 |
| SKM_Puffin | 33,112 | 14,900 | 4,966 |
| SKM_Raven | 34,055 | 15,325 | 5,107 |
| SKM_Rook | 23,355 | 10,509 | 3,503 |
| SKM_Starling | 22,668 | 10,200 | 3,400 |
| SKM_Stint | 30,484 | 13,718 | 4,572 |
| SKM_Tern | 17,732 | 7,978 | 2,660 |
| SM_Avocet | 9,040 | 4,068 | 1,356 |
| SM_Eider | 7,868 | 3,540 | 1,180 |
| SM_GoshawkScope | 15,828 | 7,122 | 2,374 |
| SM_Knot | 12,868 | 5,790 | 1,930 |
| SM_LapwingScope | 13,208 | 5,944 | 1,980 |
| SM_LarkScope | 13,992 | 6,296 | 2,098 |
| SM_PloverScope | 18,736 | 8,430 | 2,810 |
| SM_Quail | 8,416 | 3,786 | 1,262 |
| SM_Snipe | 12,556 | 5,650 | 1,882 |

The weapons use real proportions, so sight height, magazine and muzzle bones differ per weapon. Each module in `tools/art/service2/guns` holds them. Crane has its sights 2.6 cm left of the bore and Pelican 11.5 cm. Magpie, Lark, Plover, Lapwing and Gannet carry loose reload parts, parked inside the stock until an animation moves them. Puffin has six rounds and a speed loader in the cylinder. Puffin, Finch, Bustard and Pipit have extra bones for their moving parts.

```sh
python tools/art/service/pack.py tools/art/service2/guns ArtSource/Weapons/Heritage --verify
```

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

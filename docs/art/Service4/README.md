# Modern weapon set

28 weapons and pieces of equipment in the modern service look, next to the [first weapon set](../Equipment/README.md). They use the same tools, maps, distance levels and import script. No maker marks, text or logos.

The imported Unreal packages are included, 165 for this set. The twenty guns have a weapon slot. Albatross, the three launchers, Wagtail, Chiffchaff, Dotterel and Nuthatch have none; Nuthatch is the knife of the ProMod attack.

| Triangles | Kind | Near | LOD1 | LOD2 |
| --- | --- | ---: | ---: | ---: |
| SKM_Falcon | Rifle | 25,581 | 11,511 | 3,837 |
| SKM_Heron | Rifle | 29,484 | 13,268 | 4,422 |
| SKM_Egret | Rifle | 21,617 | 9,727 | 3,243 |
| SKM_Ibis | Rifle | 25,874 | 11,642 | 3,880 |
| SKM_Jay | Rifle | 23,406 | 10,532 | 3,510 |
| SKM_Swift | Submachine gun | 21,169 | 9,525 | 3,175 |
| SKM_Petrel | Submachine gun | 20,756 | 9,340 | 3,112 |
| SKM_Twite | Submachine gun | 16,868 | 7,590 | 2,530 |
| SKM_Dipper | Submachine gun | 17,456 | 7,854 | 2,618 |
| SKM_Grouse | Machine gun | 41,933 | 18,869 | 6,289 |
| SKM_Ptarmigan | Machine gun | 37,564 | 16,904 | 5,634 |
| SKM_Cormorant | Machine gun | 37,686 | 16,958 | 5,652 |
| SKM_Siskin | Marksman rifle | 30,106 | 13,548 | 4,516 |
| SKM_Buzzard | Marksman rifle | 28,381 | 12,771 | 4,257 |
| SKM_Linnet | Marksman rifle | 16,988 | 7,644 | 2,548 |
| SKM_Condor | Marksman rifle | 35,124 | 15,806 | 5,268 |
| SKM_Nightjar | Shotgun | 22,688 | 10,210 | 3,402 |
| SKM_Wren | Pistol | 17,913 | 8,061 | 2,687 |
| SKM_Martin | Pistol | 18,059 | 8,127 | 2,709 |
| SKM_Dove | Pistol | 20,088 | 9,040 | 3,012 |
| SKM_Albatross | Rocket launcher | 27,358 | 12,310 | 4,104 |
| SKM_Fulmar | Launcher under a rifle | 10,564 | 4,754 | 1,584 |
| SKM_Sanderling | Launcher under a rifle | 9,272 | 4,172 | 1,390 |
| SKM_Skua | Launcher under a rifle | 11,354 | 5,108 | 1,702 |
| SM_Wagtail | Charge | 7,214 | 3,246 | 1,082 |
| SKM_Chiffchaff | Trigger | 3,888 | 1,750 | 582 |
| SM_Dotterel | Mine | 6,456 | 2,904 | 968 |
| SM_Nuthatch | Knife | 5,488 | 2,470 | 822 |

## For the game code

Each module in `tools/art/service4/guns` states the numbers the game needs, in cm from the grip.

- `SIGHT` is the height of the sight line. It differs per weapon, so the game needs a value for each one. For Siskin, Buzzard, Linnet and Condor it is the axis of the scope, which is part of the weapon mesh.
- `BONES` holds the moving parts, the muzzle and the support hand. Unlisted bones use the defaults in [pack.py](../../../tools/art/service/pack.py).
- Linnet, Nightjar, Grouse, Ptarmigan and Cormorant have extra bones for the reload clips, such as a loose round or an opening top cover. They are in `BONES` too.
- Swift, Egret, Petrel and Grouse have a `handle` bone for the charging handle, so it stays still while firing. The handle of Heron never moves.
- `HOSTS` gives the place of a launcher on its rifle: Fulmar on Heron, Sanderling on Kestrel, Skua on Falcon. The rifles stay the same without a launcher. Hide the `foregrip` bone of Kestrel when Sanderling is mounted.
- Wagtail, Dotterel and Nuthatch are static meshes without a skeleton.

## Rebuild and import

```sh
python tools/art/service/pack.py tools/art/service4/guns ArtSource/Weapons/Service4
python tools/art/service/pack.py tools/art/service4/guns ArtSource/Weapons/Service4 --verify
```

The [import steps](../Equipment/README.md#import-in-unreal) cover this set too, including the removal of local paths afterwards.

## Provenance

The shapes were judged by eye from public photos and screenshots and authored procedurally with Claude Code for this project. No game files, scans or reference images are included. The [Field notice](../../../NOTICE.md#field-collection) and [MIT license](../../../LICENSE) apply.

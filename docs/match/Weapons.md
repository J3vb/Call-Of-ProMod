# Field weapons

Every weapon is one row in [FieldWeapons.h](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldWeapons.h). The row holds its name, model, handling and two sets of values: one for the standard rules and the solo range, one for ProMod. A weapon without ProMod values is not part of any ProMod class.

| Slot | Name | Modelled after | Action | ProMod class |
| ---: | --- | --- | --- | --- |
| 0 | Kestrel | M4 | Automatic | Assault |
| 1 | Alder | Karabiner 98k | Bolt | — |
| 2 | Harrier | Desert Eagle | Semi-automatic | Sidearm |
| 3 | Shrike | AK-74u | Automatic | Spec Ops, default |
| 4 | Osprey | Winchester 1200 | Pump, 8 pellets | Demolitions, default |
| 5 | Alder S | Karabiner 98k with a scope | Bolt | — |
| 6 | Merlin | M40A3 | Bolt with a scope | Sniper, default |
| 7 | Falcon | AK-47 | Automatic | Assault, default |
| 8 | Heron | M16A4 | Bursts of three | Assault |
| 9 | Swift | MP5 | Automatic | Spec Ops |
| 10 | Wren | M9 | Semi-automatic | Sidearm |
| 11 | Raven | MP44 | Automatic | Assault |
| 12 | Sparrow | MP40 | Automatic | — |
| 13 | Magpie | M1 Garand | Semi-automatic | — |
| 14 | Rook | Thompson | Automatic | — |
| 15 | Bittern | PPSh-41 | Automatic | — |
| 16 | Finch | Luger | Semi-automatic | — |
| 17 | Egret | G3 | Semi-automatic | Assault |
| 18 | Ibis | G36C | Automatic | Assault |
| 19 | Petrel | P90 | Automatic | — |
| 20 | Martin | USP .45 | Semi-automatic | Sidearm |
| 21 | Dove | M1911 | Semi-automatic | Sidearm |
| 22 | Jay | M14 | Semi-automatic | Assault |
| 23 | Siskin | M21 | Semi-automatic with a scope | — |
| 24 | Buzzard | Dragunov | Semi-automatic with a scope | — |
| 25 | Linnet | Remington 700 | Bolt with a scope | Sniper |
| 26 | Condor | Barrett M82 | Semi-automatic with a scope | — |
| 27 | Twite | Skorpion | Automatic | — |
| 28 | Dipper | Mini-Uzi | Automatic | Spec Ops |
| 29 | Nightjar | M1014 | Semi-automatic, 8 pellets | Demolitions |
| 30 | Grouse | M249 | Automatic | — |
| 31 | Ptarmigan | RPD | Automatic | — |
| 32 | Cormorant | M60E4 | Automatic | — |
| 33 | Bustard | BAR | Automatic | — |
| 34 | Crane | Bren | Automatic | — |
| 35 | Curlew | SVT-40 | Semi-automatic | — |
| 36 | Goshawk | Gewehr 43 | Semi-automatic | — |
| 37 | Lark | Lee-Enfield No. 4 | Bolt | — |
| 38 | Plover | Mosin-Nagant carbine | Bolt | — |
| 39 | Starling | Sten | Automatic | — |
| 40 | Tern | M1 Carbine | Semi-automatic | — |
| 41 | Lapwing | Springfield M1903A4 | Bolt with a scope | — |
| 42 | Pipit | M3 Grease Gun | Automatic | — |
| 43 | Gannet | M1897 trench gun | Pump, 8 pellets | — |
| 44 | Dunlin | PPS | Automatic | — |
| 45 | Puffin | Webley Mk VI | Semi-automatic | — |
| 46 | Stint | TT-30 | Semi-automatic | — |
| 47 | Lark S | Lee-Enfield No. 4 with a scope | Bolt | — |
| 48 | Plover S | Mosin-Nagant carbine with a scope | Bolt | — |
| 49 | Goshawk S | Gewehr 43 with a scope | Semi-automatic | — |

A weapon appears in the menus once its own model is imported as `/Game/ProMod/Weapons/Field/SKM_<Name>`. [FieldArsenal](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldArsenal.h) checks this at startup. Until then a ProMod default such as the Falcon or the Merlin still works with its own values and borrows the model of its stand-in, the Kestrel or the scoped Alder. All players need the same build.

The first six weapons lend their sounds and menu drawing to the others. The Merlin, Lapwing, Lark S, Plover S and Goshawk S have a scope of their own, such as `SM_MerlinScope`, and only appear once both parts are imported. The new weapons have no sounds or drawings of their own yet.

## Standard values

These are this project's own balance. Nobody has played them yet. Damage is the final amount to the chest, from close range to the end of the falloff.

| Weapon | Magazine and reserve | Chest | Head, close | Seconds per shot | Reload, empty |
| --- | --- | --- | ---: | ---: | --- |
| Kestrel | 30 + 120 | 56 to 42 | 78 | 0.085 | 2.5 s, 3.25 s |
| Alder | 5 + 30 | 441, limbs 98 | 441 | 1.03 | 2.4 s |
| Harrier | 12 + 48 | 36 to 22 | 50 | 0.155 | 1.35 s, 1.65 s |
| Shrike | 32 + 128 | 33 to 18 | 47 | 0.068 | 1.85 s, 2.35 s |
| Osprey | 6 + 24 | 16 to 0 per pellet | 16 | 0.82 | 3.2 s |
| Alder S | 5 + 30 | 441, limbs 98 | 441 | 1.03 | 1.9 s, then 0.47 s per extra round |
| Merlin | 5 + 30 | 441, limbs 98 | 441 | 1.05 | 2.8 s |
| Falcon | 30 + 120 | 58 to 47 | 82 | 0.092 | 2.5 s, 3.25 s |
| Heron | 30 + 120 | 56 to 44 | 78 | 0.065 | 2 s, 2.4 s |
| Swift | 30 + 120 | 39 to 22 | 54 | 0.075 | 2.1 s, 2.7 s |
| Wren | 15 + 60 | 30 to 18 | 43 | 0.13 | 1.4 s, 1.7 s |
| Raven | 30 + 120 | 64 to 49 | 90 | 0.115 | 2.75 s, 3.5 s |
| Sparrow | 32 + 128 | 44 to 28 | 62 | 0.12 | 2.3 s, 3 s |
| Magpie | 8 + 64 | 77 to 70 | 107 | 0.17 | 3.1 s, 2.4 s |
| Rook | 30 + 120 | 42 to 23 | 58 | 0.086 | 2.3 s, 3 s |
| Bittern | 71 + 284 | 28 to 16 | 39 | 0.067 | 3.2 s, 3.8 s |
| Finch | 8 + 48 | 39 to 21 | 54 | 0.14 | 1.8 s, 2.45 s |
| Egret | 20 + 100 | 67 to 56 | 94 | 0.12 | 2.7 s, 3.4 s |
| Ibis | 30 + 120 | 51 to 37 | 72 | 0.08 | 2.2 s, 3 s |
| Petrel | 50 + 150 | 30 to 16 | 43 | 0.067 | 2.4 s, 3 s |
| Martin | 12 + 48 | 39 to 22 | 54 | 0.14 | 1.4 s, 1.7 s |
| Dove | 7 + 42 | 44 to 23 | 62 | 0.15 | 1.4 s, 1.7 s |
| Jay | 20 + 100 | 75 to 64 | 105 | 0.15 | 2.5 s, 3.1 s |
| Siskin | 10 + 40 | 86 to 78 | 156 | 0.28 | 2.6 s, 3.2 s |
| Buzzard | 10 + 40 | 86 to 78 | 156 | 0.26 | 2.7 s, 3.3 s |
| Linnet | 4 + 28 | 441, limbs 98 | 441 | 1.1 | 2.6 s |
| Condor | 10 + 30 | 441, limbs 98 | 441 | 0.7 | 3.4 s, 4 s |
| Twite | 20 + 120 | 36 to 18 | 50 | 0.07 | 1.8 s, 2.2 s |
| Dipper | 32 + 128 | 30 to 16 | 43 | 0.063 | 1.9 s, 2.4 s |
| Nightjar | 4 + 24 | 12 to 0 per pellet | 12 | 0.26 | 2.6 s |
| Grouse | 100 + 200 | 50 to 39 | 70 | 0.07 | 6 s, 6.6 s |
| Ptarmigan | 100 + 200 | 56 to 44 | 78 | 0.085 | 5.6 s, 6.2 s |
| Cormorant | 100 + 200 | 64 to 53 | 90 | 0.108 | 6.4 s, 7 s |
| Bustard | 20 + 100 | 70 to 58 | 98 | 0.11 | 2.6 s, 3.3 s |
| Crane | 30 + 120 | 70 to 58 | 98 | 0.12 | 2.8 s, 3.5 s |
| Curlew | 10 + 60 | 75 to 65 | 105 | 0.17 | 2.3 s, 3 s |
| Goshawk | 10 + 60 | 78 to 68 | 109 | 0.18 | 2.3 s, 3 s |
| Lark | 10 + 40 | 441, limbs 98 | 441 | 0.9 | 3.4 s |
| Plover | 5 + 30 | 441, limbs 98 | 441 | 1.08 | 2.4 s |
| Starling | 32 + 128 | 42 to 25 | 58 | 0.11 | 2.3 s, 3 s |
| Tern | 15 + 90 | 53 to 39 | 74 | 0.14 | 2.2 s, 2.9 s |
| Lapwing | 5 + 30 | 441, limbs 98 | 441 | 1.04 | 1.9 s, then 0.47 s per extra round |
| Pipit | 30 + 120 | 47 to 29 | 66 | 0.13 | 2.3 s, 3 s |
| Gannet | 6 + 24 | 18 to 0 per pellet | 18 | 0.86 | 1.77 s, then 0.57 s per extra round |
| Dunlin | 35 + 140 | 37 to 22 | 52 | 0.092 | 2.3 s, 3 s |
| Puffin | 6 + 36 | 58 to 35 | 82 | 0.22 | 2.8 s |
| Stint | 8 + 48 | 37 to 21 | 52 | 0.135 | 1.8 s, 2.05 s |
| Lark S | 10 + 40 | 441, limbs 98 | 441 | 0.95 | 1.9 s, then 0.47 s per extra round |
| Plover S | 5 + 30 | 441, limbs 98 | 441 | 1.1 | 1.9 s, then 0.47 s per extra round |
| Goshawk S | 10 + 40 | 86 to 78 | 156 | 0.28 | 2.3 s, 3 s |

The reload times of the older guns follow their own hand animations. Their rounds count before the reload ends, at `Load` and, for an empty weapon, `EmptyLoad` in the table. At zero the rounds count at the end. The Magpie takes longer with rounds left, because the old clip has to come out first. The Gannet, the Lapwing and the Alder, Lark and Plover with a scope load one round at a time. Fire stops that after the round in hand.

The ProMod values and their source are listed under [ProMod values](Combat.md#promod-values).

## Bursts

One click on the Heron fires three rounds 65 ms apart, also when the button comes up after the first one. Then the weapon waits 0.2 s. A held button does not start a second burst. A sprint, a weapon switch, a reload, the case or an empty magazine ends a burst early. The server decides on every round. The 0.2 s is an estimate, because the ProMod weapon settings contain no value for it.

## Add a weapon

1. Import the model as `SKM_<Name>` with the grip at the origin and the bones `muzzle`, `sight`, `support_l`, `bolt` and `magazine`. A pump gun also needs `pump`. The view reads the sight line and the support hand from those bones. For a built-in scope the `sight` bone lies on its axis. A `sight` bone beside the barrel, as on the Crane, comes to the middle while aiming. A separate scope is a static mesh `SM_<ScopePart>` in the same grip space, with its name and axis height in the table.
2. Add an ID at the end of `FieldWeapon` and a row at the end of the table. Never renumber: saved loadouts and network messages use these IDs.
3. Choose `Action` for the way the hands work it, a stand-in from the first six and the underside of the magazine in centimetres from the grip. Set `Feed` when the magazine sits above or on the left, or to `Fixed` for a revolver.
4. Enlarge both arrays in `FSearchDestroyRifle`. The build fails until they match the table.
5. For a ProMod weapon fill in `.Match` and add the ID to `ClassWeapons` or `ClassSidearms`.
6. Extend the capacities in `SearchDestroyCombatTests.cpp` and run the checks. `CallOfProMod.Equipment.FieldWeapons` tests every row, class and imported model.

## Still open

- ProMod also allows silencers. They are not in the game yet.
- The RPG-7, Panzerschreck, C4, Claymore and grenade launchers need rules of their own and are not in the table.
- The magazine positions are measured on the models. The reworked Kestrel and Shrike have shorter magazines: with their import, set them to 13.2 and -11, and to 15.1 and -12. Hands, aim and reload of the new models still need a look in Unreal, first of all the magazines of the Petrel, the Crane and the Starling, because the hand animation was made for a magazine below the weapon. The Puffin does not open its cylinder.
- The older guns borrow reload sounds that are shorter than their reloads. The recorded Alder reload lasts 1.03 s.
- The first player model loads the meshes of all imported weapons at once. Measure the load time and memory when every model is in.

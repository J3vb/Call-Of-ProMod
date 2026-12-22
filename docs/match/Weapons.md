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

A weapon appears in the menus once its own model is imported as `/Game/ProMod/Weapons/Field/SKM_<Name>`. [FieldArsenal](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldArsenal.h) checks this at startup. Until then a ProMod default such as the Falcon or the Merlin still works with its own values and borrows the model of its stand-in, the Kestrel or the scoped Alder. All players need the same build.

The first six weapons lend their sounds and menu drawing to the others. The Merlin has its own scope, `SM_MerlinScope`, and only appears once both parts are imported. The new weapons have no sounds or drawings of their own yet.

## Standard values

These are this project's own balance. Nobody has played them yet. Damage is the final amount to the chest, from close range to the end of the falloff.

| Weapon | Magazine and reserve | Chest | Head, close | Seconds per shot | Reload, empty |
| --- | --- | --- | ---: | ---: | --- |
| Kestrel | 30 + 120 | 56 to 42 | 78 | 0.085 | 2.5 s, 3.25 s |
| Alder | 5 + 30 | 441, limbs 98 | 441 | 1.03 | 1.03 s |
| Harrier | 12 + 48 | 36 to 22 | 50 | 0.155 | 1.35 s, 1.65 s |
| Shrike | 32 + 128 | 33 to 18 | 47 | 0.068 | 1.85 s, 2.35 s |
| Osprey | 6 + 24 | 16 to 0 per pellet | 16 | 0.82 | 3.2 s |
| Alder S | 5 + 30 | 441, limbs 98 | 441 | 1.03 | 1.03 s |
| Merlin | 5 + 30 | 441, limbs 98 | 441 | 1.05 | 2.8 s |
| Falcon | 30 + 120 | 58 to 47 | 82 | 0.092 | 2.5 s, 3.25 s |
| Heron | 30 + 120 | 56 to 44 | 78 | 0.065 | 2 s, 2.4 s |
| Swift | 30 + 120 | 39 to 22 | 54 | 0.075 | 2.1 s, 2.7 s |
| Wren | 15 + 60 | 30 to 18 | 43 | 0.13 | 1.4 s, 1.7 s |
| Raven | 30 + 120 | 64 to 49 | 90 | 0.115 | 2.75 s, 3.5 s |
| Sparrow | 32 + 128 | 44 to 28 | 62 | 0.12 | 2.2 s, 2.8 s |
| Magpie | 8 + 64 | 77 to 70 | 107 | 0.17 | 2 s |
| Rook | 20 + 120 | 42 to 23 | 58 | 0.086 | 2.1 s, 2.7 s |
| Bittern | 71 + 284 | 28 to 16 | 39 | 0.067 | 3.2 s, 3.7 s |
| Finch | 8 + 48 | 39 to 21 | 54 | 0.14 | 1.4 s, 1.7 s |

The ProMod values and their source are listed under [ProMod values](Combat.md#promod-values).

## Bursts

One click on the Heron fires three rounds 65 ms apart, also when the button comes up after the first one. Then the weapon waits 0.2 s. A held button does not start a second burst. A sprint, a weapon switch, a reload, the case or an empty magazine ends a burst early. The server decides on every round. The 0.2 s is an estimate, because the ProMod weapon settings contain no value for it.

## Add a weapon

1. Import the model as `SKM_<Name>` with the grip at the origin and the bones `muzzle`, `sight`, `support_l`, `bolt` and `magazine`. A pump gun also needs `pump`. The view reads the sight line and the support hand from those bones. For a built-in scope the `sight` bone lies on its axis. A separate scope is a static mesh `SM_<ScopePart>` in the same grip space, with its name and axis height in the table.
2. Add an ID at the end of `FieldWeapon` and a row at the end of the table. Never renumber: saved loadouts and network messages use these IDs.
3. Choose `Action` for the way the hands work it, a stand-in from the first six and the underside of the magazine in centimetres from the grip.
4. Enlarge both arrays in `FSearchDestroyRifle`. The build fails until they match the table.
5. For a ProMod weapon fill in `.Match` and add the ID to `ClassWeapons` or `ClassSidearms`.
6. Extend the capacities in `SearchDestroyCombatTests.cpp` and run the checks. `CallOfProMod.Equipment.FieldWeapons` tests every row, class and imported model.

## Still open

- ProMod also allows the G3, G36C, M14, Mini-Uzi, M1014, Remington 700, USP .45 and M1911, and silencers. They can follow once their models exist.
- The magazine position of the Raven is a guess, because its model does not exist yet. The other positions come from the first version of each model. Hands, aim and reload of the new models still need a look in Unreal.

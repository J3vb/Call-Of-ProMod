# Field solo practice

With one player in standalone mode, choose **Play** for Training or
**Select Map** and then **Wawa** for the courtyard. To launch Training
from the repository root, set `UE_ROOT` to your UE 5.9 installation directory.

```powershell
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor.exe" (Resolve-Path CallOfProMod/CallOfProMod.uproject).Path /Game/FirstPerson/Lvl_FirstPerson -game
```

Choose **Play** or press **Enter**. Try both outfits with each weapon. Change the defaults below in **Settings > Key Bindings**.

| Control | Action |
| --- | --- |
| 1 | Kestrel, hold fire for automatic bursts, 30 rounds |
| 2 | Alder, press once per shot, automatic bolt cycle, 5 rounds |
| 3 | Put the weapon away |
| V | Switch between Modern and Heritage |
| Left mouse | Fire after raising the weapon and leaving sprint |
| Hold right mouse | Aim down sights, with stronger zoom on the Alder |
| R | Reload from reserve |
| M | Open the menu or resume |

In Training, look around your spawn for three stationary operators.
In Wawa, find two along the south wall and the third opposite them.
Aim at a torso and compare the hit marker and counter with a shot into cover.
Each stationary operator has 100 HP. Only confirmed damage earns a marker.
Try a single Kestrel shot, then a short burst. Watch the shoulders recoil and
the knees give way. A fallen operator immediately stops blocking shots,
stays down briefly and returns after three seconds on the solo range.
The targets do not block movement or return fire.
Changing kit preserves magazines. Switching
weapons during a reload cancels the refill. Cycling the Alder bolt never
adds ammunition. Open **Settings** to choose a dot, cross or no reticle.

This is an uncooked local playtest. Other maps and network sessions retain
their existing equipment. Field meshes and clips load by name. Verify cook
inclusion before packaging. The range uses the [Field import](Import.md)
at its original detail level and synthesized audio cues.

## Tuning and hit zones

The original implementation in [FieldTuning.h](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldTuning.h)
uses the requested numerical references from the [automatic rifle](https://github.com/cod4mw/promod/blob/master/weapons/mp/ak47_mp),
[bolt-action rifle](https://github.com/cod4mw/promod/blob/master/weapons/mp/m40a3_mp),
[bullet scaling](https://github.com/cod4mw/promod/blob/master/maps/mp/gametypes/_globallogic.gsc)
and [recovery](https://github.com/cod4mw/promod/blob/master/maps/mp/gametypes/_healthoverlay.gsc).
No external scripts, models or animation clips are included.

| Weapon | Magazine | Timing | Final damage at full health |
| --- | ---: | --- | --- |
| Kestrel | 30 | 85 ms interval, 250 ms aim, 2.50 s reload or 3.25 s from empty | 56 to 42 on body or limbs, 78 to 58 on head |
| Alder | 5 | 250 ms aim in, 400 ms out, 31 frames at 30 Hz for bolt or reload | 441 on head, neck or torso, 98 on limbs |

Kestrel base damage declines linearly from 40 at 38.10 m to 30 at 50.80 m.
Headshots multiply it by 1.4. Alder starts at 70 with a 4.5 multiplier on
vital hits at any distance. Both profiles include one 1.4 bullet multiplier
before truncation. Range targets use upright capsule bands and lateral shot
offset for arms. Player capsules use the gameplay eye for head and neck
height. These zones approximate the silhouette and do not follow
individual limbs. The original Field skeleton drives both outfits, including
the hit, knee bend, shoulder fall and rifle release. No physics asset is needed.

## Reuse in round play

Register one `UFieldHealthComponent` from `Equipment/FieldHealthComponent.h`
on each replicated pawn on the server. Make its damage capsule block
`ECC_Visibility`. Validate firing, ammunition, team and round rules on the server.
Trace from the shooter's gameplay eye, ignoring that pawn. Use the first hit
and pass the final amount to Unreal once.

```cpp
const auto Zone = FieldTuning::HitZone(Hit);
const int32 Damage = FieldTuning::BulletDamage(Slot, Hit.Distance, Zone);
UGameplayStatics::ApplyPointDamage(Hit.GetActor(), Damage, Direction, Hit, Controller, ShooterPawn, nullptr);
```

Slots 0 and 1 select Kestrel and Alder. Distances are in centimetres.
For bone-specific traces supply an explicit `FieldTuning::EZone`. The receiver
requires a living shooter, a matching damage causer and a clear server sight
line. It accepts point damage only. Read replicated `GetHealth()` and `IsAlive()`
on clients. The server emits `OnWounded(FVector Point)` for a surviving hit
or `OnEliminated(AActor* Victim, AController* Instigator, AActor* DamageCauser)`
once on death. Match code owns player collision, presentation, scoring and
round transitions. Call `ResetForRound()` on the server to restore 100 HP.
After five damage-free seconds, a living actor above 55 HP heals immediately.
At 55 HP or below, recovery starts in 10 HP steps every 50 ms. New damage
restarts the delay. Death and round resets cancel pending recovery.

## Verification

Run `python tools/unreal.py` with the editor closed. Check the report for
`CallOfProMod.Equipment.FieldTuning` and `CallOfProMod.Equipment.FieldDamage`.
The latter runs a dedicated PIE server and two clients with server-side
point damage. Where Unreal supports network simulation, it adds 35 ms
of outbound delay and 2% packet loss to the server after both joins.
It covers authority, stale hits through cover, recovery,
one elimination, replicated HP and explicit round reset. For visual checks run
`Automation RunTests CallOfProMod.Equipment.FieldPractice` in a rendering editor
launched with `-FieldScreens`. The test writes gameplay captures under
`CallOfProMod/Saved/Field/Field*.png`.
For the courtyard run `CallOfProMod.Wawa.FieldPractice` with the same flag
and inspect `CallOfProMod/Saved/Wawa/Field*.png`. Compare Ready, Hit, Fall
and Down for Modern and Heritage in each folder.

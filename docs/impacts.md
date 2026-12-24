# Field impact marks

In matches and on the solo range, all six Field weapons leave temporary marks on solid scenery. The muzzle flash and the feedback for damaging a target still run separately. A bullet never gives light where it lands. Only the muzzle glows.

## Placement and budget

1. `FFieldCombat::ShowEffects` passes the existing blocking hit to `UFieldImpactSubsystem::Show`. The subsystem has no firing, ammo, targeting or damage decisions.
2. A cosmetic complex trace follows the original view ray on the same static mesh component. Only its first front-facing triangle within 24 cm of the simple blocker can receive a mark. A missing triangle, an invisible collision volume, a character, the sky and a receiver with decals disabled are skipped. When the blocker has no visible face there, the nearest static wall without collision up to 35 cm behind it takes the mark. The limits of Wawa work this way.
3. The face material selects chipped stone, split wood, a metal burr, loose soil or a neutral chip. The map authoring names include painted steel and timber. A hash of the point selects a tile, radius and roll without consuming gameplay randomness. The decal projects inward, extends 2.4 mm to either side of the triangle and masks steeply angled and rear surfaces using the scene normal.
4. Each game or PIE world keeps up to 96 transient marks across all shooters. Coincident hits replace the old mark. Overflow evicts the oldest. Each mark holds for 14 seconds and fades for three seconds using Unreal's decal lifetime opacity. The lifespan destroys only the component. World teardown clears remaining entries.

The hit filter excludes direct operator hits. Field view parts also disable decal reception before registration to exclude even a resting glove or gun intersecting the projection.

## Dust and bits

[FieldDebris](../CallOfProMod/Source/CallOfProMod/Effects/Impacts/FieldDebris.h) adds one to three puffs of dust and a few loose bits to every mark, in a paler colour than the material. Stone and soil give the most, metal the least. The bits are splinters with their own shape and fall for at most 0.65 seconds and the dust is gone within a second. A puff stays under 48 cm and 45 percent cover, and new puffs beside others are thinner, so automatic fire does not build a wall of dust. The dust takes its light at the angle of the wall, so it stays dark in a dark room.

The world has two instanced meshes with room for 48 puffs and 96 bits. The oldest ones make room for new ones, and nothing updates while no dust is in the air. They give no light and have no shadow or collision. They only follow from the shown hit, so nothing extra goes over the network. Bits further than 35 m from the camera are skipped.

[field_debris.py](../tools/art/field_debris.py) makes both materials in `/Game/ProMod/Weapons/Field/Debris`. Run it like the generator below, into an empty folder. Without the materials the game plays without dust.

## Things that break

On Crash the windows, the small produce crates and the cartons break, in both modes. Stacked pallets and the large crates that give cover never do. [FieldBreakables](../CallOfProMod/Source/CallOfProMod/Effects/Breaking/FieldBreakables.h) is one replicated actor with the state of every pane and crate. The host decides, so everybody has the same broken windows, also after joining late. The level file does not change.

- A whole pane shows a slanting reflection near its sides and top that moves as you walk, dust in the corners and a light edge. The middle stays as clear as before, to see a player behind it.
- A pane has no collision and never changes a shot, a throw or a step. The host only tests whether a path crosses its rectangle. The first bullet cracks it and the second breaks it. A grenade or a player that goes through breaks it at once. A frag breaks glass within 9 m, a flash within 2.5 m and the bomb within 25 m, unless a wall is in between.
- A crate falls apart after four hits and a carton after three, or by a frag within 3.2 m. Then it no longer stops players or bullets.
- All is whole again at the start of every round. In solo practice this happens a minute after the last thing broke, but not while somebody is in a broken window.
- [FieldFragments](../CallOfProMod/Source/CallOfProMod/Effects/Breaking/FieldFragments.h) draws the pieces on each PC by itself. Two short traces find the place where a piece lands. Its path then follows from its age, without a physics body. The pieces have a fixed limit per kind, no shadow and no collision. They lie still for about 25 seconds and nothing updates in that time.
- A second hit within 20 cm of a mark on a stone or plaster wall bares the blocks there and drops some lumps. The wall keeps its shape and collision. There are at most 24 such spots, for 49 seconds each.
- There is no recording of breaking glass yet. The game plays the existing sounds of a bullet on glass.

[field_breaking.py](../tools/art/field_breaking.py) makes the four materials in `/Game/ProMod/Weapons/Field/Breaking`, into an empty folder like the generators below. Without them everything still breaks, but the glass and its pieces are not drawn. The places of the windows are in `CrashPanes.inl`, written by [panes.py](../ArtSource/Environments/Crash/panes.py). `CallOfProMod.Crash.Breaking` checks a host and a client. With `-BreakScreens` it instead saves pictures under `CallOfProMod/Saved/Breaking` and logs the milliseconds per frame with and without glass.

## Muzzle flash

[FieldFlash](../CallOfProMod/Source/CallOfProMod/Equipment/FieldFlash.h) draws the flash in matches and in solo play: a flame along the barrel with a few side jets, different for every shot, for 0.05 seconds. It is smaller for pistols and with raised sights. The material adds light to the picture and is not solid, because Lumen lets a solid glowing object light any wall behind it on the screen. A point light at the muzzle lights only what is within 2.2 m. Close to a wall it moves back towards the eye and gets weaker, because inside the wall it would light only the edges around it. It has no shadow and no bounced light.

[field_flash.py](../tools/art/field_flash.py) makes the material in `/Game/ProMod/Weapons/Field/Flash`, into an empty folder like the others. Without it there is no flash.

## Multiplayer

`USearchDestroyCombat::MulticastShot` carries only the first static mesh contact, the final 32 cm of the incoming path and, after a wallbang, the point where the bullet came out. That point gets its own mark and dust. It sends an empty hit for misses and characters. Clients show the cosmetic mark once, including on the listen host. This message never contains a secondary hit or victim. ProMod suppresses the shooter's hit marker through walls. The existing health and pose replication still updates relevant clients. Cosmetic events can be lost without affecting damage. The dedicated server creates no decals. `CallOfProMod.Match.CombatView` checks the owner and observing client in Wawa.

## Reproduce

Run `python tools/unreal.py` from the repository root with the editor closed. For rendered evidence, use PowerShell with `UE_ROOT` pointing to UE 5.9.

```powershell
$project = (Resolve-Path CallOfProMod/CallOfProMod.uproject).Path
$report = Join-Path (Split-Path $project) ("Saved/Automation/Impacts-" + (Get-Date -Format yyyyMMdd-HHmmss))
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" $project -unattended -NoSound -NoSplash -RenderOffscreen -NoP4 -NoLiveCoding -NoCrashDialog -ImpactScreens "-ReportExportPath=$report" '-ExecCmds=t.MaxFPS 45,Automation RunTests CallOfProMod.Impacts;Quit'
```

Check `Saved/Impacts` under the project for before, after and detail captures. Training also exercises the receiver filter, a missing triangle, replacement, eviction and timed cleanup. Wawa covers a crate, a steel skip with mismatched collision and the ground. On Crash the player fires the equipped Kestrel at the café via the controller. Check that the magazine spends one round, the wall shows one mark and the player receives no hit marker.

## Artwork and regeneration

The project team authored all 16 tiles mathematically in [field_impacts.py](../tools/art/field_impacts.py) with Codex. The original generator is covered by the existing [MIT license](../LICENSE) for independent scripts. Retain its copyright and permission notice. No outside textures or game assets were sampled. The packages convert that output for Unreal Engine 5.9. The [project notices](../NOTICE.md) continue to apply to Unreal technology. This note grants no additional distribution rights.

The shared deferred decal material and its 512 × 512 BC7 color and opacity atlas live under `/Game/ProMod/Weapons/Field/Impacts` in the existing Field cook directory. The material uses the red and green decal color channels as UV offsets into a four-by-four grid. The generator creates its intermediate TGA in `Saved/Impacts`. Only the two Unreal packages belong in Git LFS. Generate in an empty destination in a disposable checkout with a built editor target.

```powershell
$script = (Resolve-Path tools/art/field_impacts.py).Path.Replace('\','/')
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" $project -run=pythonscript "-script=$script" -EnablePlugins=PythonScriptPlugin -AllowCommandletRendering -RenderOffscreen -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding -NoCrashDialog
```

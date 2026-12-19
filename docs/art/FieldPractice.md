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
The three stationary targets use simple hit capsules. They do not block
movement, return fire or die. Changing kit preserves magazines. Switching
weapons during a reload cancels the refill. Cycling the Alder bolt never
adds ammunition. Open **Settings** to choose a dot, cross or no reticle.

This is an uncooked local playtest. Other maps and network sessions retain
their existing equipment. Field meshes and clips load by name. Verify cook
inclusion before packaging. The range uses the [Field import](Import.md)
at its original detail level and synthesized audio cues.

Run `python tools/unreal.py` with the editor closed. For visual checks run
`Automation RunTests CallOfProMod.Equipment.FieldPractice` in a rendering editor
launched with `-FieldScreens`. The test writes gameplay captures under
`CallOfProMod/Saved/Field/Field*.png`.
For the courtyard run `CallOfProMod.Wawa.FieldPractice` with the same flag.

# Wawa solo practice

Build the editor target and start a solo game. In the start menu choose
**Select Map** and confirm **Wawa** to enter the range directly.
You can also launch Wawa from the repository root with the UE 5.9
installation directory in `UE_ROOT`.

```powershell
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor.exe" (Resolve-Path CallOfProMod/CallOfProMod.uproject).Path /Game/ProMod/Maps/Wawa/Lvl_Wawa -game
```

When launching the map directly, choose **Play** or press **Enter**. Try both outfits with each weapon.
The defaults below can be changed in [Settings](../ui/front-end.md#personal-settings).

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

Find the two operators along the south wall and the third opposite them.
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
`Automation RunTests CallOfProMod.Wawa.FieldPractice` in a rendering editor
launched with `-FieldScreens`. The test writes gameplay captures under
`CallOfProMod/Saved/Wawa/Field*.png`.

# Lockyard front end

Launch the default map in standalone desktop play. The title menu appears on top of the existing practice level. **Play** enters practice. The canal scene is [title artwork](artwork.md). The startup map, movement preset, Shooter and Horror variants stay unchanged.

| Action | Mouse and keyboard | Controller |
| --- | --- | --- |
| Select a row | Hover, wheel or Up / Down | D-pad Up / Down |
| Activate | Click or Enter | Bottom face button |
| Return | Backspace, right click or Back | Right face button |
| Open menu during play / resume from Home | M | Menu / Start |
| View the roster while playing | Hold Tab | Hold View / Select |
| Primary / pistol / unarmed | 1 / 2 / 3 | D-pad Up / Right / Down |
| Cycle a setting | Click, Enter or Left / Right | Bottom face button or D-pad Left / Right |

Esc ends Play in Editor using the editor shortcut. In a standalone game it opens the menu or goes back. The game continues while the menu is open. Network clients skip the title screen. Shared split-screen play skips this modal menu to avoid changing viewport capture for another player.

## Menu options

- **Play** enters practice. During play the same button reads **Resume**. Only gameplay can show the scoreboard. It displays the practice roster until the game supplies a [competitive snapshot](README.md#supply-a-competitive-snapshot).
- **Server Browser** opens offline. Choose **Refresh LAN** to search for compatible hosts or **Host LAN Game** to start a listen server for up to ten players on the practice map. **Direct Connect** accepts a numerical IPv4 address with an optional port, such as `127.0.0.1:7777`. Use the browser again to leave a server or stop hosting.
- **Loadout** sets the primary to rifle or launcher and chooses which slot to equip on play. Switch slots in practice using the keys above. These first-person models and poses are local to the player. They have no firing, damage or replicated equipment state.
- **Player Profile** sets the callsign shared with other players and the highlight color for your own roster row. Use 1–16 letters, digits, hyphens or underscores. Letters become uppercase. Space enters an underscore.
- **Settings** includes HUD scale, crosshair, menu rain and **Controls**. Scale affects the scoreboard and competitive HUD. The crosshair can be off, a dot or a cross. Menu rain controls the animated streaks.
- **Quit Game** defaults to **Cancel**. Confirming ends the current play session in the editor and exits a standalone game.

While editing an address or callsign, press Enter to confirm, Backspace to erase or right-click to cancel. On a controller use D-pad Up / Down to cycle characters, Right to append and Left to delete. Confirm and cancel use the usual face buttons. Interactive sessions store the loadout, profile and settings in the local GameUserSettings file. Automation runs use defaults and skip writes.

### LAN playtest

Use a trusted private network. Discovery uses UDP 14001 and shows up to five matching hosts after a 2.5-second search. There is no public directory or authentication. If the network blocks broadcasts, type the host's address and game port directly. The default game port is UDP 7777. From a standalone host and two clients, check that each roster contains three players, that callsign changes appear on the other machines, and that leaving returns each client to Home. Stop hosting after the test.

## Input and layout

The first-person game mode selects `AProModHUD`. The owning controller offers input to the HUD before Enhanced Input. An open menu consumes gameplay events, flushes pressed keys and holds one move/look lock. Closing releases those locks. A held scoreboard is read-only and allows normal play. Losing focus clears held scoreboard keys.

`UI/FrontEndCanvas.cpp` uses the same row bounds for drawing and hit testing. The two PNGs are staged by the runtime module and loaded from the project directory. Keep both hydrated with Git LFS. The [scoreboard](README.md) shares its model and drawing instructions with the portable tests.

## Capture the interface

With the editor closed, run `python tools/unreal.py` from the repository root. For a rendered check in PowerShell, set `UE_ROOT` to your UE 5.9 installation and run the following command after the build.

```powershell
$project = (Resolve-Path 'CallOfProMod/CallOfProMod.uproject').Path
$report = Join-Path (Split-Path $project) ("Saved/FrontEnd/Report-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" $project -unattended -NoSound -NoSplash -RenderOffscreen -FrontEndScreens -NoP4 -NoLiveCoding "-ReportExportPath=$report" '-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.UI.FrontEnd;Quit'
```

Open `Saved/FrontEnd` inside the project to compare the title, browser, loadout, profile, settings, controls, three equipped weapons, practice roster and injected match snapshot. All eleven captures must be fresh. Check the report for the test result. The test passes simulated key events through the player controller. Manually check the pointer at different window sizes and with a physical controller before release.

# Lockyard front end

Launch the default map in standalone desktop play. The title menu appears on top of the existing practice level. **Play** enters practice. The canal scene is [title artwork](artwork.md). The startup map, movement preset, Shooter and Horror variants stay unchanged.

| Action | Mouse and keyboard | Controller |
| --- | --- | --- |
| Select a row | Hover, wheel or Up / Down | D-pad Up / Down |
| Choose a numbered row at once | 1 to 9 | — |
| Activate | Click or Enter | Bottom face button |
| Return | Backspace, right click or Back | Right face button |
| Open menu during play / resume from Home | M | Menu / Start |
| View the roster while playing | Hold Tab | Hold View / Select |
| Kestrel / Alder / unarmed (solo Training, Crash and Wawa) | 1 / 2 / 3 | D-pad Up / Right / Down |
| Harrier / Shrike / Osprey / scoped Alder (solo and Standard) | 6 / 7 / 8 / 9 | D-pad Left cycles all weapons |
| Class primary / sidearm (ProMod) | 1 / 2 | D-pad Up / Right |
| Cycle a setting | Click, Enter or Left / Right | Bottom face button or D-pad Left / Right |

Esc ends Play in Editor using the editor shortcut. In a standalone game it opens the menu or goes back. The game continues while the menu is open. Network clients skip the title screen. Shared split-screen play skips this modal menu to avoid changing viewport capture for another player.

## Look

All pages share the ProMod style of the [HUD](README.md): text straight on a dark picture or the world, without panels. Every row has a large number, the focused row a yellow number and a thin line. The two lines at the bottom explain the focused row and the keys. Before play starts the title picture stays behind a page, after that the world.

Number keys act at once, with one exception: on a row with a value they only move the focus, and Left / Right change it. The key bindings and graphics lists are too long for numbers. While you type a name or an address, digits are text.

## Menu options

- **Play Solo** enters practice. During play the same button reads **Resume**. Only gameplay can show the scoreboard. It displays the practice roster until the game supplies a [competitive snapshot](README.md#supply-a-competitive-snapshot).
- **Multiplayer** hosts a [match](../match/README.md) or starts the solo drill. Left and Right switch the ProMod rules, T changes the teams, B sets the [bots](../match/README.md#bots), K switches the knife round (ProMod), W sets the time of day and R the rain (both Crash, normal rules). Hold Shift with a letter to go back through the choices, or click the left arrow. On a controller: X, Y, RB and LB for the rain, with LT held to go back. The choices are saved. This row and Select Map are hidden during a network match.
- **Select Map** is available in solo practice. Highlight a map to preview it, then click or confirm to play immediately. **Training** opens the default practice area. **Crash** places three targets at the spawn of the other team. **Wawa** opens the Field firing range. Press **M** during play to switch. Choosing the current map resumes in place. Switching maps starts a fresh session and clears session-only choices. A fresh launch still starts on Training unless you specify a map.
- **Server Browser** opens offline. Choose **Refresh LAN** to search for compatible hosts or **Host a Game** to open the Multiplayer page. Found servers and, during a match, the lobby rows stand on the right. **Direct Connect** accepts a numerical IPv4 address with an optional port, such as `127.0.0.1:7777`. It starts from the last address you used. Use the browser again to leave a server or stop hosting.
- **Loadout** selects a weapon and outfit for [solo practice](../art/FieldPractice.md). Fire with left mouse, hold right mouse to aim and reload with R. Use B to change outfit on Training and Wawa. Crash solo uses a Modern squad and Heritage targets. In multiplayer, the server applies the [match loadout rules](loadouts.md).
- **Player Profile** sets the callsign shared with other players and the highlight color for your own roster row. Use 1–16 letters, digits, hyphens or underscores. Letters become uppercase. Space enters an underscore.
- **Settings** includes key bindings, mouse response, graphics, master volume, HUD scale, crosshair and menu rain. Scale affects the scoreboard and competitive HUD. The [crosshair](#crosshair) has its own page. Menu rain controls the animated streaks.
- **Demos** only appears on the title menu. It lists your recorded online matches and plays them. It also holds the switch for recording. See [demos](../match/demos.md).
- **Quit to Menu** appears while you play solo. It returns to the title menu at once.
- **Disconnect** only appears during a network match. It defaults to **Cancel**. Confirming returns to the title menu. When the host confirms, the match ends for everyone.
- **Quit Game** defaults to **Cancel**. Confirming ends the current play session in the editor and exits a standalone game.

While editing an address, callsign or loadout name, press Enter to confirm, Backspace to erase or right-click to cancel. Ctrl+V pastes. An address replaces the field, and text around it is ignored. On AZERTY the number row types digits without Shift, and the semicolon key types a period. On a controller use D-pad Up / Down to cycle characters, Right to append and Left to delete. Confirm and cancel use the usual face buttons. Interactive sessions save the profile, settings, [loadouts](loadouts.md), last address and ProMod choice in the local GameUserSettings file. Automation runs use defaults and skip writes.

## Settings and new versions

A packaged game keeps settings, key bindings, profile and loadouts in `%LOCALAPPDATA%\CallOfProMod\Saved\Config\Windows\GameUserSettings.ini`. All versions use that file, also those from the launcher. A setting that is new in a version starts on its default and leaves the rest alone. `-userdir=` still chooses another folder, and the editor keeps using the project's `Saved` folder.

Builds up to 0.1.0.11 kept the file inside their own folder. When the shared file doesn't exist yet, the game copies it once from the last played build it finds. It looks in its own folder and in folders whose name starts with `CallOfProMod`, next to it or one level higher. The old build keeps its file. If the old build is somewhere else, close the game and copy `CallOfProMod\Saved\Config\Windows\GameUserSettings.ini` from there to the address above.

When you add, rename or remove a setting, keep reading what players already have: never give an existing key another meaning, and check every value when loading. `CallOfProMod.UI.SettingsHome` covers the copy.

Unreal deletes the whole file at startup when `Version` is missing from `[/Script/Engine.GameUserSettings]` or differs from its own. It writes that line with the graphics settings and at a normal quit, so a crash, a killed game or a power cut in the first session would lose the profile. So before the engine reads the file, the game adds the line to a file that has a profile but no version. The number belongs to Unreal 5.9. When you move to another Unreal version, compare it with `UE_GAMEUSERSETTINGS_VERSION` in `GameUserSettings.cpp`, and make sure existing files survive a change.

## Personal settings

The keys above are defaults. Select **Settings** on the title screen or open the menu during play. Use Up and Down or the mouse wheel to select a row. Change values with Left and Right or the on-screen arrows. Backspace and right click go back. Menu navigation and controller buttons stay fixed.

- The number row selects weapons and grenades by position on AZERTY too, without Shift. The movement defaults stay on W, A, S and D, so rebind them to Z, Q, S and D there.
- **Key Bindings** shows 26 of the 28 actions for the current context. Click an action or press Enter, then press the desired keyboard key or mouse button. An occupied button swaps the two actions. Backspace cancels capture. Reset Bindings asks for confirmation. The wheel, system shortcuts and reserved keys are unavailable. Escape always opens the menu in standalone play. Fire, aim and reload apply on all three solo maps. The outfit binding applies on Training and Wawa. Melee applies in ProMod matches.
- **Mouse** adjusts normal look speed (5–400%), the aiming multiplier (5–200%), the scope multiplier (5–400%) and vertical inversion. Drag the sliders or use the arrows. All percentages default to 100%. For example, 150% sensitivity with a 50% multiplier gives 75% of the original turn angle at full aim. All three solo maps blend the multiplier as the sights come up. Weapons with a scope use the scope multiplier instead. It also takes the zoom into account: at 100% the picture in the scope moves about as fast as the normal view, so with a 4.5x zoom the turn angle is 22% of the normal one. Reset Mouse leaves key bindings intact.
- **Graphics** offers Low, Medium, High and Epic presets. New players start on High in a packaged build. A per-group override can result in Custom. Render scale, frame limit and V-Sync are independent. Borderless uses the desktop resolution. Launch the standalone game to use **Apply Changes**. When changing resolution or display mode, select **Keep** within 15 seconds or the previous display returns. Back discards the draft. The editor and automated tests only preview choices. **Ambient Occlusion**, **Fog and Light Rays**, **Motion Blur** and **Depth of Field** are [switches of their own](graphics.md). **NVIDIA DLSS** appears as the last row only when [NVIDIA's plugin](dlss.md) is in the build and the card supports it.
- **Crosshair** opens the [crosshair editor](#crosshair).
- **Master Volume** adjusts game audio from 0 to 100%. Mouse, key, audio and HUD changes are stored locally in GameUserSettings.ini. Changing these preferences does not change project assets.

### Crosshair

The page shows the crosshair at its real size on a dark, a middle and a bright background, and below that how far it opens after running or firing with a rifle. Every change is visible at once and saved on this PC.

| Row | Choices | Default |
| --- | --- | --- |
| Style | Off, dot, cross, cross and dot | Cross |
| Follow spread | On or off | On |
| Color | White, green, cyan, blue, yellow, orange, red, magenta | White |
| Line length | 1 to 15 | 5 |
| Line thickness | 0.5 to 6 | 1.5 |
| Gap | 0 to 15 | 3 |
| Dot size | 1 to 8 | 2 |
| Outline | Off to 2 | 0.75 |
| Opacity | 10 to 100% | 100% |

Sizes count in pixels on a 720p screen and grow with the resolution, rounded to whole pixels. The HUD scale does not change them. With **Follow spread** on, the lines stand at the edge of the area where the next shot can land, in a match and on the practice range, never closer than the gap. Off keeps them still. That changes the picture only: the shots spread just as much. The crosshair disappears while aiming. **Reset crosshair** restores the defaults.

To check input and persistence, run `CallOfProMod.UI.Settings` from the default level or Wawa. Run `CallOfProMod.UI.TrainingSettings` from the default level to check the Training range. For menu captures add `-SettingsScreens` to a rendering editor session. Images appear under `Saved/Options`. The test writes a separate temporary control profile.

### LAN playtest

Use a trusted private network. Discovery uses UDP 14001 and shows up to five matching hosts after a 2.5-second search. There is no public directory or authentication. If the network blocks broadcasts, type the host's address and game port directly. The default game port is UDP 7777. From a standalone host and two clients, check that each roster contains three players, that callsign changes appear on the other machines, and that leaving returns each client to Home. Stop hosting after the test.

## Input and layout

The first-person game mode selects `AProModHUD`. The owning controller offers input to the HUD before Enhanced Input. An open menu consumes gameplay events, flushes pressed keys and holds one move/look lock. Closing releases those locks. A held scoreboard is read-only and allows normal play. Losing focus clears held scoreboard keys.

`UI/FrontEndCanvas.cpp` uses the same row bounds for drawing and hit testing. `UI/MenuLayout.h` holds the shared 1280 by 720 grid and the number keys, and `FMenuPage` draws the parts that every page shares. The runtime module stages the title artwork, wordmark and three map previews from `Resources/FrontEnd`. It also stages three radar plates and the [weapon drawings](artwork.md#weapons). Keep these PNGs hydrated with Git LFS. The HUD loads the previews when the player first opens **Select Map**. The [scoreboard](README.md) shares its model and drawing instructions with the portable tests.

## Capture the interface

With the editor closed, run `python tools/unreal.py` from the repository root. For a rendered check in PowerShell, set `UE_ROOT` to your UE 5.9 installation and run the following command after the build.

```powershell
$project = (Resolve-Path 'CallOfProMod/CallOfProMod.uproject').Path
$report = Join-Path (Split-Path $project) ("Saved/FrontEnd/Report-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" $project -unattended -NoSound -NoSplash -RenderOffscreen -FrontEndScreens -NoP4 -NoLiveCoding "-ReportExportPath=$report" '-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.UI.FrontEnd;Quit'
```

Open `Saved/FrontEnd` inside the project to compare the title, browser, loadout, profile, settings, controls, multiplayer page, all six weapons and the loadout switch, practice roster and injected match snapshot. All captures must be fresh. Check the report for the test result. The test passes simulated key events through the player controller. Manually check the pointer at different window sizes and with a physical controller before release.

To verify map selection and the return to Training, run the command again with `-LevelScreens` in place of `-FrontEndScreens` and `CallOfProMod.UI.LevelSelection` in place of `CallOfProMod.UI.FrontEnd`. Use a fresh report directory. The six captures go to `Saved/Levels`.

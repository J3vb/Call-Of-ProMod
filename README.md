# Call Of ProMod

An original competitive first-person shooter built on Unreal Engine 5.9 for Windows. The design aims for responsive old-school movement, clear competitive sightlines and high visual quality. Players should be able to combine historical and modern equipment in environments from either era.

**Sprint 1** — Play [classic movement](docs/movement.md) on the default first-person character in `Lvl_FirstPerson`. The included Shooter and Horror variants remain examples. The [start menu](docs/ui/front-end.md) hosts [Search and Destroy, Team Deathmatch and Deathmatch](docs/match/README.md) on a [private LAN](docs/multiplayer/README.md) and selects local equipment. In [Training, Crash and Wawa solo practice](docs/art/FieldPractice.md), test all six weapons against three stationary targets. Internet matchmaking and dedicated servers remain future work.

## Download and play

For 64-bit Windows. Get the files from the [latest release](https://github.com/J3vb/Call-Of-ProMod/releases/latest). No release is published yet until that page shows one.

- **With the launcher:** unpack `CallOfProMod-Launcher.zip` and start `CallOfProMod.Launcher.exe`. It installs the game, asks where it may go and keeps it up to date.
- **Without it:** unpack `CallOfProMod-<version>.zip` and start `CallOfProMod.exe`. This copy does not update itself.

The files have no code signing certificate, so Windows may warn about an unknown publisher. Only run files from this repository's release page. The game needs the Microsoft Visual C++ runtime 14.44 or newer. For a match over the internet, the host forwards UDP port 7777 and the others use Direct Connect. Playing means accepting the [notices and terms](NOTICE.md).

## Start on Windows

Install Git with Git LFS, Python 3.11 or newer, Unreal Engine 5.9 with C++ support, and Visual Studio 2022 Build Tools 17.14 with MSVC 14.44 x64, Windows SDK 10.0.26100.0 and **.NET Framework 4.8 SDK**. The last component supplies the headers and libraries Unreal checks for SwarmInterface. VS Code is optional.

Run in PowerShell from a short parent directory.

```powershell
git clone https://github.com/J3vb/Call-Of-ProMod.git
Set-Location Call-Of-ProMod
git lfs install --local
git lfs pull
git lfs fsck
python tools/check.py
python tools/unreal.py
```

The last command builds the Win64 Development editor and game, then starts the headless automation suite. For a custom engine location, set `$env:UE_ROOT` to the UE 5.9 folder containing `Engine`. Close Unreal Editor and Live Coding for this project before building.

Open [CallOfProMod.uproject](CallOfProMod/CallOfProMod.uproject) in Unreal Editor and press **Play**. On the [start menu](docs/ui/front-end.md), choose **Play** for the current map or **Select Map** for Training, [Crash](ArtSource/Environments/Crash/README.md) or [Wawa](ArtSource/Environments/Wawa/README.md). The two reconstructed maps and their previews are [local studies](NOTICE.md#local-map-studies). Move with WASD and look with the mouse. Hold Left Shift while moving forward to sprint. Jump with Space, toggle crouch with C or prone with X and hold Q/E to lean. On all three solo maps choose Kestrel, Alder or unarmed with 1, 2 and 3. Use 6 for Harrier, 7 for Shrike, 8 for Osprey and 9 for Alder with a scope. Fire with left mouse, aim with right mouse, and reload with R. Switch outfits with B on solo Training and Wawa. Hold Tab for the [scoreboard](docs/ui/README.md) or press M for the menu. End Play with Esc. Try the [one-minute movement route and tuning guide](docs/movement.md).

The north-up minimap shows your position and view direction. Team matches add live allies, and Search and Destroy marks the objective sites. Crash solo has a static Modern squad and Heritage targets at the enemy spawn. For a live match, choose **Multiplayer**. In Search and Destroy and Team Deathmatch Blue wears the light Modern kit and Orange the dark Heritage kit.

At the Crash workshop, take the stairs through the kitchen or face the outside ladder and hold forward to climb. Release to hold a rung. You can also grab it from the air, for example with a jump from the pallets beside it: face it and hold forward. Face the ladder from the terrace and move backwards to descend. Strafe to let go.

| Working area | Entry point |
| --- | --- |
| Runtime and template C++ | [CallOfProMod module](CallOfProMod/Source/CallOfProMod/) |
| Levels and Blueprints | [First Person](CallOfProMod/Content/FirstPerson/) |
| Automated checks | [Commands, reports and CI](docs/ci.md) |
| Contributions | [Development rules](CONTRIBUTING.md) · [Security](SECURITY.md) |
| Delegation | [Agent instructions](AGENTS.md) · [12 specialist roles](docs/agents.md) |

## Rights

The [MIT license](LICENSE) covers independent project code, tests and scripts. Epic's template code, assets and derivatives are Licensed Technology under the separate [Unreal Engine agreement](LICENSES/UnrealEngine/LICENSE.txt). Third-party assets retain their own terms. Read the [file scope and provenance](NOTICE.md) before reusing or distributing anything.

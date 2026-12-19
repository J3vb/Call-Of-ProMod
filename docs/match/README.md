# Competitive matches

## Play

From Home, choose **Multiplayer** with the pointer, Right or D-pad Right. Select a host row with Up and Down. Switch the **ProMod** rules profile with Left or Right or click its toggle. Press Enter to host. Other players use **Server Browser** and the host's address and port (normally UDP 7777). Use compatible local builds on a trusted LAN. **Play Solo** still starts the regular practice range.

| Map | Mode | Players | Win condition |
| --- | --- | --- | --- |
| Crash | Search & Destroy | 5 vs 5 | First to seven rounds |
| Crash | Team Deathmatch | 5 vs 5 | First team to 50 kills |
| Crash | Deathmatch | 2 to 10 | First individual to 20 kills |
| Wawa | Deathmatch | 1 vs 1 | First individual to 10 kills |

The two team games wait for ten ready players. Wawa waits for both and resets the duel if a player leaves before the end. Respawn games have a ten-minute clock and a three-second respawn delay. A tie at expiry continues until one leader emerges. Individual Deathmatch has no team damage filter. Team modes block friendly damage. Scores stay on the final board until the host leaves.

ProMod defaults to off. In standard play use **1** for Kestrel and **2** for the iron-sight Alder. In ProMod, confirm **Assault** before joining the action. The standalone picker accepts **1** or D-pad Up. Only the server assigns a fixed Kestrel and outfit. Spec Ops and Demolitions await original weapons. Sniper awaits a scoped rifle. The team limits for those three classes are two, one and one respectively. Assault can fill the team. Individual modes have no shared class quota. Requests cannot edit the six local presets.

| Input | Action |
| --- | --- |
| Left and right mouse | Fire and aim |
| R | Reload |
| F or gamepad X | Pick up, hold to plant or hold to defuse |
| G or gamepad Y | Drop the case |
| Tab | Hold the scoreboard |
| M | Open the menu and cancel held inputs |

Look for the plus and **ALLY** or cross and **FOE** on visible players. These labels require unobstructed head and torso traces. Static site bearings help with navigation. The dropped case label needs a clear line of sight.

## Search & Destroy

Blue attacks for six rounds. Orange attacks from round seven. Roles and spawn ends swap while team scores stay put. Each player gets one life per round. The first active attacking slot carries the case. Reach A or B and hold Use for five continuous seconds. The live clock is 105 seconds. A completed plant starts a fresh 45 seconds. Defenders must hold Use for seven seconds at the armed site. Deadline ties favor expiry. Letting go, opening the menu, moving out of reach, losing sight or dying cancels progress. A new press starts from zero.

Death or departure drops a carried case to the ground. A living attacker can pick it up. Killing the last attacker after a plant leaves the fuse running. Eliminating the defense wins for the attackers. A timeout before planting or a successful defuse wins for the defenders. After a five-second result display, the next round starts once all required seats are filled. A replacement cannot revive an eliminated seat mid-round. The branch assigns seats per connection and provides no persistent player identity across reconnects.

**Solo drill** in the Multiplayer menu starts on Training or Crash with nine labeled test positions. The drill automatically transfers control to a defender after the plant. Release Use and press again to defuse. Test positions have no physical pawns. To observe detonation, let the fuse expire. Use M and **Play Solo** to return to regular practice. Crash A is near the wreck approach, B near the garden. Training uses the lanes north and south of center. These are runtime test positions and require no map edits.

## Authority and integration

The host URL selects `/Script/CallOfProMod.SearchDestroyGameMode`. The match uses the existing first-person Blueprint pawn, controller and HUD. The normal map defaults remain intact. Example host options:

```text
/Game/ProMod/Maps/Crash/Lvl_Crash?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=SD?MaxPlayers=10?ProModRules=1
/Game/ProMod/Maps/Crash/Lvl_Crash?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=TDM?MaxPlayers=10?ProModRules=0
/Game/ProMod/Maps/Wawa/Lvl_Wawa?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=DM?MaxPlayers=2?ProModRules=0
/Game/FirstPerson/Lvl_FirstPerson?game=/Script/CallOfProMod.SearchDestroyGameMode?ProModMode=SD?Practice=1
```

- [GameMode](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyGameMode.cpp) resolves controller ownership, stable slots 1–5 and 6–10, movement, sight and time. Only explicit practice enables incomplete team masks. Interaction radii are 220 cm for planting and 180 cm for pickup and defusing, with a 160 cm vertical limit.
- [MatchRules](../../CallOfProMod/Source/CallOfProMod/Match/MatchRules.h) and [RespawnRules](../../CallOfProMod/Source/CallOfProMod/Match/RespawnRules.h) consume monotonic whole server milliseconds. Only a valid repeated hold at the same site can complete. GameState replicates a public round, alive mask and synchronized deadline. Carrier and hold details go to the owner. Clients cannot submit deadlines, hit points or scores.
- [Combat](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyCombat.cpp) validates the equipped magazine, cooldown, reload, sprint, round and team. The server traces cover from its own view with the latest control rotation and intersects approximate Field pose volumes. There is no rewind. [Damage](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyDamage.h) prefers the shared Field tuning when present. Its fallback applies the player multiplier once. Health starts at 100 and recovers after five seconds, in ten-point steps every 50 ms for HP at or below 55. Keep one health owner when integrating the separate Field health and reaction component.
- [Case presentation](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyState.cpp) uses an engine cube. Replace the placeholder at `UpdateCasePresentation` with the local cosmetic `AObjectiveCase` from `Objective/ObjectiveCase.h`. Use the ground pivot at `CaseLocation`, or the nearby site during a local plant. Feed `SetPresentation(Progress, bDefusing, bArmed)` and `SetRemainingSeconds` from the local presentation tick. Only the interacting owner sees moving hands. Keep all validation in GameMode.
- The host menu uses `UProModLanServers::Host(Map, Mode, bProMod)` if available. The branch fallback opens a fixed listen URL and accepts direct connections. Advertising and build compatibility belong to the separate Servers integration.
- When `UI/Loadouts.h` is present the dedicated picker replaces the minimal one. Call `RequestClass(Id)` on the local match PlayerState and await `SelectedClass` or `bClassRejected`. In standard games call `RequestLoadout(Weapon, Outfit)` after slot assignment and on changes. Each ID must be 0 or 1. The server reads these values only on spawn. Rebuild after combining optional headers.

## Verify

Run `python tools/check.py` and `python tools/unreal.py` from the repository root with this project's editor closed. For the rendered drills use a rendering UE 5.9 editor with `-RenderOffscreen -SearchScreens` and `"-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.SearchDestroy.Drill;Quit"`. Images go to `CallOfProMod/Saved/SearchDestroy/`. The drill tests use real menu and interaction key events, with server teleports between checkpoints. They do not measure navigation time.

`CallOfProMod.SearchDestroy.FiveVsFive` uses a dedicated PIE server and ten clients on Crash. It plays through a scoring round and disconnects the carrier in round two. Add `-SearchLatency` to simulate 40 ms and 2% packet loss each way after connecting. `CrashTDMPIE` checks all 25 opposing spawn sight lines and ten clients. `CrashFFAPIE` uses three players. `DuelPIE` checks a dedicated server and two clients on Wawa. The other cases check damage, weapon timing, score limits and respawns. The portable suite covers interrupted holds, exact deadline boundaries and all 3,432 paths to seven wins.

```sh
out="$(mktemp -d)/match-tests"
module=CallOfProMod/Source/CallOfProMod
c++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -I "$module" \
    "$module/Match/MatchRules.cpp" docs/match/MatchRulesTests.cpp -o "$out" &&
"$out"
```

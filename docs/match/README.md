# Competitive matches

## Play

From Home, choose **Multiplayer** with the pointer, Right or D-pad Right. Select a host row with Up and Down. Switch the **ProMod** rules profile with Left or Right or click its toggle. Press Enter to host. Other players use **Server Browser** and the host's address and port (normally UDP 7777). All players must run the same game build. Use a trusted LAN. **Play Solo** still starts the regular practice range.

| Map | Mode | Players | Win condition |
| --- | --- | --- | --- |
| Crash | Search & Destroy | 5 vs 5 | First to seven rounds |
| Crash | Team Deathmatch | 5 vs 5 | First team to 50 kills |
| Crash | Deathmatch | 2 to 10 | First individual to 20 kills |
| Wawa | Deathmatch | 1 vs 1 | First individual to 10 kills |

The two team games wait for ten ready players. Wawa waits for both and resets the duel if a player leaves before the end. Respawn games have a ten-minute clock and a three-second respawn delay. A tie at expiry continues until one leader emerges. Individual Deathmatch has no team damage filter. Team modes block friendly damage. Free-for-all chooses a clear spawn with distance and cover from live opponents. Its final standings retain departed players. The match ends on the scoreboard. To leave or close a host use **M** and **Server Browser**.

ProMod defaults to off. Choose one of the six personal presets in **Loadout**. In standard play use **1** for Kestrel, **2** for the iron-sight Alder and **6–9** for Harrier, Shrike, Osprey or the scoped Alder. Changing the preset affects the next spawn. In ProMod, the server locks the confirmed class for the match. Press **1** for the class weapon and **2** for Harrier. Assault carries Kestrel. Spec Ops, Demolitions and Sniper carry Shrike, Osprey and scoped Alder. The team limits for those three classes are two, one and one respectively. Assault can fill the team. Individual modes have no shared class quota. Requests cannot edit the six local presets.

| Input | Action |
| --- | --- |
| Left and right mouse | Fire and aim |
| R | Reload |
| 4 and 5 | Throw frag and flash |
| F or gamepad X | Pick up, hold to plant or hold to defuse |
| G or gamepad Y | Drop the case |
| Tab | Hold the scoreboard |
| M | Open the menu and cancel held inputs |

Look for the plus and **ALLY** or cross and **FOE** on visible players. These labels require unobstructed head and torso traces. A flash suppresses world markers. Static site bearings help with navigation. The dropped case label needs a clear line of sight. See [Combat](Combat.md) for scores, cover, injury feedback and a two-player test.

## Crash starts

The [2007 strategy guide](https://www.scribd.com/document/887771978/Call-of-Duty-4-Modern-Warfare)
describes the southwest and northeast ends in TDM and the garage and apartments
for team play. These are zone references. No original spawn coordinates or
free-for-all point list were verified. Team Deathmatch and the solo shooting range
use five starts by the southwest garage and five by the northeast flats. Deathmatch
also considers two approaches by the wreck and garden, scoring distance and exposure.

Search & Destroy and its solo drill use the separate tactical overview supplied for
the local study. Attack starts by the western wrecked car, defence in the eastern
palm courtyard. The teams switch ends at halftime. The two yellow markers carry
no letters, so the north house ground floor is A and the eastern courtyard is B
in this project. The positions fit local collision, planting space and cover.
The level packages are unchanged.

## Search & Destroy

Blue attacks for six rounds. Orange attacks from round seven. Roles and spawn ends swap while team scores stay put. Each player gets one life per round. The first active attacking slot carries the case. Reach A or B and hold Use for five continuous seconds. The live clock is 105 seconds. A completed plant starts a fresh 45 seconds. Defenders must hold Use for seven seconds at the armed site. Deadline ties favor expiry. Letting go, opening the menu, moving out of reach, losing sight or dying cancels progress. A new press starts from zero.

Death or departure drops a carried case to the ground. Players with a clear view see the case on the carrier's back. A living attacker can pick it up. During the hold the operator sees the keypad. Other players see the closed or armed case. Release Use to restore the normal view and weapon. Killing the last attacker after a plant leaves the fuse running. Eliminating the defense wins for the attackers. A timeout before planting or a successful defuse wins for the defenders. After a five-second result display, the next round starts once all required seats are filled. A replacement cannot revive an eliminated seat mid-round. The server assigns seats per connection and provides no persistent player identity across reconnects.

**Solo drill** in the Multiplayer menu starts on Training or Crash with nine labeled test positions. The drill automatically transfers control to a defender after the plant. Release Use and press again to defuse. Test positions have no physical pawns. To observe detonation, let the fuse expire. Use M and **Play Solo** to return to regular practice. On Crash, find A inside the north house and B in the eastern courtyard. Training uses the lanes north and south of center. These are runtime test positions and require no map edits.

## Authority and integration

The host URL selects `/Script/CallOfProMod.SearchDestroyGameMode`. The match uses the existing first-person Blueprint pawn, controller and HUD. The normal map defaults remain intact. Use these host options for a local development session.

```text
/Game/ProMod/Maps/Crash/Lvl_Crash?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=SD?MaxPlayers=10?ProModRules=1
/Game/ProMod/Maps/Crash/Lvl_Crash?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=TDM?MaxPlayers=10?ProModRules=0
/Game/ProMod/Maps/Wawa/Lvl_Wawa?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=DM?MaxPlayers=2?ProModRules=0
/Game/FirstPerson/Lvl_FirstPerson?game=/Script/CallOfProMod.SearchDestroyGameMode?ProModMode=SD?Practice=1
```

- [GameMode](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyGameMode.cpp) resolves controller ownership, stable slots 1 to 5 and 6 to 10, movement, sight and time. Only explicit practice enables incomplete team masks. Interaction radii are 220 cm for planting and 180 cm for pickup and defusing, with a 160 cm vertical limit.
- [MatchRules](../../CallOfProMod/Source/CallOfProMod/Match/MatchRules.h) and [RespawnRules](../../CallOfProMod/Source/CallOfProMod/Match/RespawnRules.h) consume monotonic whole server milliseconds. Only a valid repeated hold at the same site can complete. GameState replicates a public round, alive mask and synchronized deadline. Only the operator receives hold progress. The server checks sight before identifying the carrier or a pending plant to another player. Each rendering client checks sight again before showing the prop. Clients cannot submit deadlines, hit points or scores.
- [Combat](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyCombat.cpp) validates the equipped magazine, cooldown, reload, sprint, round and team. The server traces from its own eye position along the view sent with the trigger pull, adds the hip spread itself and tests [body shapes](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldHitbox.h) that follow each stance. It rewinds the other players by the shooter's ping, at most 200 ms. Cover is never rewound. The owner sees and hears a shot at once, without a hit or an impact until the server reports them. See [shot handling](Combat.md#shot-handling). [Field tuning](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldTuning.h) maps the hit region and range to final player damage once. [Field health](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldHealthComponent.h) checks attribution and cover and owns health and recovery. Each spawn starts with 100 HP. Recovery starts after five seconds, in ten-point steps every 50 ms for HP at or below 55.
- [Case presentation](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyPresentation.cpp) displays a single [KITE case](Case.md) on rendering clients and the listen host. It uses the ground contact point at the site, the server drop position or the visible carrier's pawn. The local view samples the replicated hold and fuse. The actor never resolves an interaction.
- [LAN hosting](../multiplayer/README.md) uses `UProModLanServers::Host(Map, Mode, bProMod)`. Login keeps the server session's exact build check. Profile and mode come from the host URL. Clients cannot opt out at login.
- The [loadout menu](../ui/loadouts.md) calls `RequestClass(Id)` on the local match PlayerState and waits for `SelectedClass` or `bClassRejected`. In standard games it calls `RequestLoadout(Weapon, Outfit)` after slot assignment and on changes. Weapon IDs are 0–5 and outfit IDs are 0–1. The server applies these values only on spawn. If no first preset arrives in three seconds it uses Kestrel with the team outfit.

## Verify

Run `python tools/check.py` and `python tools/unreal.py` from the repository root with this project's editor closed. For the rendered drills use a rendering UE 5.9 editor with `-RenderOffscreen -SearchScreens` and `"-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.SearchDestroy.Drill;Quit"`. Images go to `CallOfProMod/Saved/SearchDestroy/`. The drill tests use real menu and interaction key events, with server teleports between checkpoints. They do not measure navigation time.

`CallOfProMod.SearchDestroy.CasePIE` uses a listen host and two clients on Crash. With `-SearchScreens` it captures first-person and observer views in `Saved/SearchDestroy/Case`. The observer moves behind cover during a plant to check that the server withdraws private sight data. After an airborne elimination the second fuse runs at three times normal world speed to exercise expiry. The server still counts 45 game seconds.

`CallOfProMod.SearchDestroy.FiveVsFive` uses a dedicated PIE server and ten clients on Crash. It plays through a scoring round and disconnects the carrier in round two. Add `-SearchLatency` to simulate 40 ms and 2% packet loss each way after connecting. `CrashTDMPIE` checks all 25 opposing spawn sight lines and ten clients. `CrashFFAPIE` uses three players. `DuelPIE` checks a dedicated server and two clients on Wawa. The other cases check damage, weapon timing, score limits and respawns. The portable suite covers interrupted holds, exact deadline boundaries and all 3,432 paths to seven wins.

```sh
out="$(mktemp -d)/match-tests"
module=CallOfProMod/Source/CallOfProMod
c++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -I "$module" \
    "$module/Match/MatchRules.cpp" docs/match/MatchRulesTests.cpp -o "$out" &&
"$out"
```

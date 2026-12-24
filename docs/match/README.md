# Competitive matches

## Play

From Home, choose **Multiplayer** or press **2**. Select a host row with Up and Down. Switch the **ProMod** rules profile with Left or Right or click its row. Press Enter to host. A number key hosts that row at once. Other players use **Server Browser** and the host's address and port (normally UDP 7777). All players must run the same game build. Use a trusted LAN. **Play Solo** still starts the regular practice range.

| Map | Mode | Players | Win condition |
| --- | --- | --- | --- |
| Crash | Search & Destroy | 1 vs 1 to 5 vs 5 | First to seven rounds. With ProMod the most of 20 rounds |
| Crash | Team Deathmatch | 1 vs 1 to 5 vs 5 | First team to 50 kills |
| Crash | Deathmatch | 2 to 10 | First individual to 20 kills |
| Wawa | Deathmatch | 1 vs 1 | First individual to 10 kills |

Wawa waits for both players and resets the duel if one leaves before the end. Respawn games have a ten-minute clock and a three-second respawn delay. A tie at expiry continues until one leader emerges. Individual Deathmatch has no team damage filter. Standard team modes block friendly damage. ProMod allows it. A team kill costs a life and earns no score. ProMod also has its own [weapon, grenade and fall damage](Combat.md#promod-values) and [movement](../movement.md#promod-matches). Every respawn picks a clear point with distance and cover from live opponents. Final standings retain departed players. To leave or close a host use **M** and **Server Browser**.

ProMod defaults to off. A standard match asks for one of the four classes or your [own loadout](../ui/loadouts.md#standard-matches), one of six personal presets. A class carries its weapon on **1** and its sidearm on **2**. With your own loadout use **1** for Kestrel, **2** for the iron-sight Alder and **6–9** for Harrier, Shrike, Osprey or the scoped Alder. With one of the [newer weapons](Weapons.md) in your preset, **1** returns to that weapon. Changing the preset affects the next spawn. In ProMod, choose a class first. Another choice applies from the next spawn if your team has room for that class. A team change keeps your class unless the new team is full for it. Press **1** for the class weapon and **2** for the sidearm. The class screen lets you [pick both](../ui/loadouts.md#promod). By default Assault carries Falcon. Spec Ops, Demolitions and Sniper carry Shrike, Osprey and Merlin. The team limits for those three classes are two, one and one respectively. Each class wears its own headgear, see [the class heads](../art/README.md#class-headgear). Assault can fill the team. Individual modes have no shared class quota. Requests cannot edit the six local presets.

## Teams, start and next match

In Search & Destroy and Team Deathmatch each player joins a team first. Each side is one faction with its own uniform, the same for every viewer and after the side switch. The host picks the [factions](#factions) and they stay for the whole match. The [Choose Team](../ui/loadouts.md#choose-team) screen opens on joining. To change later, press **M** and select **Server Browser**, then **Change Team**. A change during play costs the current life. A full team refuses it. Uneven teams can play.

- **Warm-up**: whoever joins a team spawns at once, also alone on the server. You walk, shoot and respawn after three seconds. Kills, deaths and scores do not count and there is no case. The game asks for a class first, or in standard play for a class or your own loadout.
- **Ready-up**: press **F** (gamepad **X**) in the warm-up when you want to start, and again to cancel. Once both teams have a player and everybody on a team is ready, a five-second countdown follows and the match starts from zero at the normal starts. A new arrival stops the countdown until that player is ready too. There is no time limit, so the host removes an absent player from **M** and **Server Browser**.
- Deathmatch has no warm-up. It starts by itself with two players.
- In ProMod, when only missing class choices hold up the start for 30 seconds, the server gives those players an open class.
- Between rounds the match continues as long as both teams have a player. When one side stays empty for a minute, the match resets to the warm-up.
- Fifteen seconds after the final scoreboard the next match loads. The server picks a random other map with the same mode and player limit. No mode has a second map yet, so the current map restarts with everybody connected. Team modes return to the warm-up.
- The host can remove a player from **M** and **Server Browser**. Press the row twice. The player can rejoin.

| Input | Action |
| --- | --- |
| Left and right mouse | Fire and aim |
| R | Reload |
| 4 and 5 | Throw frag and flash or smoke |
| V or gamepad right stick press | Knife attack, ProMod only |
| F or gamepad X | Pick up, hold to plant or hold to defuse |
| G or gamepad Y | Drop the case |
| Tab | Hold the scoreboard |
| M | Open the menu and cancel held inputs |

Visible teammates carry a green name with a plus and **ALLY**. An opponent shows a red name with a cross and **FOE** only while your crosshair is on them. Both labels require unobstructed head and torso traces. A flash suppresses world markers. Static site bearings help with navigation. The dropped case label needs a clear line of sight. See [Combat](Combat.md) for scores, cover, injury feedback and a two-player test.

## Bots

On a host row press **B** or gamepad **Y**, or click the bots row, to choose off, easy, normal or hard. The choice is saved and off is the default. Hosting with bots gives one player a full match. Bots appear after the first player has a seat. They fill both teams up to the limit of the map, or all ten places in Deathmatch.

- A player who joins takes the seat of a bot, and a bot returns when a player leaves. Bots don't count as players in the server browser.
- Bots walk, look, shoot, reload, pick up the case, plant and defuse. They use the same weapons, ammunition, spread and damage as players. In ProMod they play Assault. In the warm-up they walk around and fight, and they are always ready, so the match waits for the players only.
- They only see what is in front of them and not hidden by cover, smoke or a flash. They hear shots nearby and tell teammates what they see. The level changes reaction, aim and turning speed, never damage.
- They keep to the right of teammates. In a narrow passage one goes back, for a player always the bot. Nobody waits in a doorway.
- Attackers of a site beside the start of the defenders wait up to seven seconds for each other before the last stretch. Defenders do the same after a plant while there is time. When it is too late to defuse, they stay away. Bots who are two or more short and have no living player on their team also do that in about half of the rounds.
- After a plant, attackers watch the case from their posts and move in when somebody defuses it nearby.
- In the knife round they run at the enemy and strike. A team of bots alone picks its side after three seconds. With a player on the team the choice is for that player.
- They don't throw grenades, use the knife outside the knife round, climb ladders or jump over walls yet.

A map needs no preparation. The server finds the walkable places by itself in short steps during the first seconds of a match, see [BotPaths.h](../../CallOfProMod/Source/CallOfProMod/Bots/BotPaths.h). Until it knows a place, bots don't walk there. `python tools/test_bot_paths.py` checks this on the collision of Crash.

## Factions

On a host row press **T** or gamepad **X**, or click the team names, to change the factions. The choice is saved and the next map keeps it.

| Number | Blue | Orange |
| --- | --- | --- |
| 1 (default) | Marines | OpFor |
| 2 | Raven | Taiga |
| 3 | US Rangers | Germany |
| 4 | Britain | Germany |
| 5 | USSR | Germany |

The table is `Pairings` in [FieldFaction.h](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldFaction.h). It only holds uniforms that are easy to tell apart. The menu skips a pair when this build does not contain the soldiers of both sides. Factions change the look only. Weapons, classes and rules stay the same. Without teams, in Deathmatch, the outfit in your preset selects the uniform of one of the two sides. Only the Marines and OpFor have separate headgear per class.

## Crash starts

The [2007 strategy guide](https://www.scribd.com/document/887771978/Call-of-Duty-4-Modern-Warfare)
describes the southwest and northeast ends in TDM and the garage and apartments
for team play. These are zone references. No original spawn coordinates or
free-for-all point list were verified. Team Deathmatch and the solo shooting range
use five starts by the southwest garage and five by the northeast flats. Deathmatch
also considers two approaches by the wreck and garden, scoring distance and exposure.
After the first spawn, both respawn modes choose from 26 points across the map: the
ten starts, those two approaches and fourteen sheltered points.

Search & Destroy and its solo drill use the separate tactical overview supplied for
the local study. Attack starts by the western wrecked car, defence in the eastern
palm courtyard. The teams switch ends at halftime. The two yellow markers carry
no letters, so the north house ground floor is A and the eastern courtyard is B
in this project. The positions fit local collision, planting space and cover.
The level packages are unchanged.

## Search & Destroy

Blue attacks for six rounds. Orange attacks from round seven. Roles and spawn ends swap while team scores stay put. Each player gets one life per round. The first active attacking slot carries the case. Reach A or B and hold Use for five continuous seconds. The live clock is 105 seconds. A completed plant starts a fresh 45 seconds. Defenders must hold Use for seven seconds at the armed site. Deadline ties favor expiry. Letting go, opening the menu, moving out of reach, losing sight or dying cancels progress. A new press starts from zero.

Death or departure drops a carried case to the ground. Players with a clear view see the case on the carrier's back. A living attacker can pick it up. During the hold the operator sees the keypad. Other players see the closed or armed case. Release Use to restore the normal view and weapon. Killing the last attacker after a plant leaves the fuse running. Eliminating the defense wins for the attackers. A timeout before planting or a successful defuse wins for the defenders. After a five-second result display, the next round starts once both teams have a player. A replacement cannot revive an eliminated seat mid-round. The server assigns seats within the chosen team and provides no persistent player identity across reconnects.

A player who is out watches a living teammate in first person: the same aim, weapon, reload, shots and scope. Only on that screen the teammate's body makes way for the first-person arms. The server picks the teammate and moves on when that one dies. The magazine, and the keypad while the teammate plants or defuses, stay private to the teammate and are not shown. The name of the teammate and the weapon stand at the bottom of the screen, and your own crosshair setting applies to this view.

### Killcam

After a kill with a gun, the standard rules first show the last seconds through the eyes of the killer: five seconds in Search and Destroy, just under two in the warm-up and in the modes with a respawn. **Space** or the bottom face button skips it. ProMod, and so the knife round, has no killcam, and neither have grenades and falls.

- `Replays/Killcam` keeps the last seven seconds of every player in memory, 30 times per second. It holds only what this PC already received and showed. It sends nothing and asks the server for nothing. A stall of the PC of up to 1.5 seconds stays in it, and the picture glides over that moment.
- The picture stops at the death. It holds two figures, the arms of the killer and the victim. Live players, grenades, explosions, muzzle flashes with their light, the case, and new bullet holes and dust stay hidden. An effect that shows live events needs the same treatment. A smoke cloud is drawn as it was at that moment. For this a standard smoke grenade stays in the match unseen for 7.5 seconds after its cloud is gone. Windows and crates keep the look they had when the killcam began. What breaks in the meantime appears afterwards, without pieces. Fallen bodies are hidden, and a can or bottle that is hit in that time stays where it is on this PC.
- The sound stays that of the live spectator view, so steps near the killer stay unheard. The server also keeps following that view.
- The view shows what the victim's PC knew. With delay it differs a little from what the killer saw. The shots have no flash and no sound.

### ProMod rules

With ProMod on, Search & Destroy follows the match flow of [ProMod LIVE 2.20](https://github.com/promod/promod4/tree/d22de10be2625674f252be29448530220db48228). The rules are written from its settings. The project contains none of its code or files.

- **Knife round**: after the ready-up both teams play one round of 1:45 with knives only. Fire or **V** strikes. There are no grenades and no case. Kills, deaths and the result do not count. When time runs out the team with more players left wins, and an equal count goes to the defenders. The winners then have fifteen seconds to pick a side: **F** (gamepad **X**) attacks and **G** (gamepad **Y**) defends. The first press of anybody on that team decides, also from a player who is out. Without a choice Blue attacks first. Round one follows at once. The host switches the knife round off with **K** (gamepad **RB**) on the Search & Destroy row, or with a click. The choice is saved and it is on by default.
- **Half time**: the second half waits for the same ready-up as the start, without a warm-up.
- **Rounds**: all 20 rounds are played and the sides switch after ten. The match can end 10-10.
- **Strat time**: every round opens with six seconds in place without weapons. A class change in that time applies at once. The clock then starts at 1:45.
- **Case**: it lies one step in front of the first attacker at the start of each round. Any attacker picks it up with **F**.
- **Explosion**: the blast reaches 13 m. Damage falls from 200 in the centre to 20 at the edge, and solid cover blocks it. A death counts, the round result does not change.
- **Timeout**: each team has one per half. Call it from **M** and **Server Browser**. It starts before the next round and lasts five minutes, or less once everybody is ready.

Four things differ. The knife round is an addition of this project. Players wait without a pawn at half time and in a timeout. The case needs a key press to pick up. There is no overtime.

**Solo drill** in the Multiplayer menu starts on Training or Crash with nine labeled test positions. The drill automatically transfers control to a defender after the plant. Release Use and press again to defuse. Test positions have no physical pawns. To observe detonation, let the fuse expire. Use M and **Play Solo** to return to regular practice. On Crash, find A inside the north house and B in the eastern courtyard. Training uses the lanes north and south of center. These are runtime test positions and require no map edits.

## Authority and integration

The host URL selects `/Script/CallOfProMod.SearchDestroyGameMode`. The match uses the existing first-person Blueprint pawn, controller and HUD. The normal map defaults remain intact. Use these host options for a local development session.

```text
/Game/ProMod/Maps/Crash/Lvl_Crash?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=SD?MaxPlayers=10?ProModRules=1?ProModKnife=1
/Game/ProMod/Maps/Crash/Lvl_Crash?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=TDM?MaxPlayers=10?ProModRules=0
/Game/ProMod/Maps/Wawa/Lvl_Wawa?game=/Script/CallOfProMod.SearchDestroyGameMode?listen?LAN?ProModMode=DM?MaxPlayers=2?ProModRules=0
/Game/FirstPerson/Lvl_FirstPerson?game=/Script/CallOfProMod.SearchDestroyGameMode?ProModMode=SD?Practice=1
```

- [GameMode](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyGameMode.cpp) resolves controller ownership, stable slots 1 to 5 and 6 to 10, movement, sight and time. Interaction radii are 220 cm for planting and 180 cm for pickup and defusing, with a 160 cm vertical limit.
- [LobbyRules](../../CallOfProMod/Source/CallOfProMod/Match/LobbyRules.h) assigns seats and decides whether a match has opponents, waits for a class or is abandoned. The owner-only `bPickTeam` asks a client for a team. The client answers with `RequestTeam(Team)` on its match PlayerState: 0 for the smaller team, 1 for Blue and 2 for Orange. `RefusedTeam` names a full team. The server owns the seat. GameState replicates `StartsAt` for the countdown.
- [ReadyUpRules](../../CallOfProMod/Source/CallOfProMod/Match/ReadyUpRules.h) owns the ready-up of the warm-up and the ProMod pauses and timeouts. The phases `WarmUp` and `Knife` are round zero. `FRespawnRules::StartWarmUp` runs it without a score or clock in place of the match rules, and the match starts with fresh ones. `FMatchFormat` in the match rules holds the round count, strat time and case start. GameState replicates `bPaused`, `TimeoutEnds`, `TimeoutTeam` and `Timeouts`. PlayerState replicates `bReadyUp` and accepts `RequestTimeout()`. The movement component reads `IsFrozen()` on both sides, so prediction agrees with the server.
- [MatchRules](../../CallOfProMod/Source/CallOfProMod/Match/MatchRules.h) and [RespawnRules](../../CallOfProMod/Source/CallOfProMod/Match/RespawnRules.h) consume monotonic whole server milliseconds. Only a valid repeated hold at the same site can complete. GameState replicates a public round, alive mask and synchronized deadline. Only the operator receives hold progress. The server checks sight before identifying the carrier or a pending plant to another player. Each rendering client checks sight again before showing the prop. `StartKnife` and `PickSide` run the knife round, which only starts with the host option `ProModKnife=1`. Clients cannot submit deadlines, hit points or scores.
- [Combat](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyCombat.cpp) validates the equipped magazine, cooldown, reload, sprint, round and team. The server traces from its own eye position along the view sent with the trigger pull, adds the hip spread itself and tests [body shapes](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldHitbox.h) that follow each stance. It rewinds the other players by the shooter's ping, at most 200 ms. Cover is never rewound. The owner sees and hears a shot at once, without a hit or an impact until the server reports them. See [shot handling](Combat.md#shot-handling). The [weapon table](Weapons.md) holds all values. [Field tuning](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldTuning.h) maps the hit region and range to final player damage once. [Field health](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldHealthComponent.h) checks attribution and cover and owns health and recovery. Each spawn starts with 100 HP. Recovery starts after five seconds, in ten-point steps every 50 ms for HP at or below 55.
- [Case presentation](../../CallOfProMod/Source/CallOfProMod/Match/SearchDestroyPresentation.cpp) displays a single [KITE case](Case.md) on rendering clients and the listen host. It uses the ground contact point at the site, the server drop position or the visible carrier's pawn. The local view samples the replicated hold and fuse. The actor never resolves an interaction.
- [LAN hosting](../multiplayer/README.md) uses `UProModLanServers::Host(Map, Mode, bProMod, Pairing, bKnife, Bots)`. Login keeps the server session's exact build check. Profile and mode come from the host URL. Clients cannot opt out at login.
- The [loadout menu](../ui/loadouts.md) calls `RequestClass(Id)` on the local match PlayerState and waits for `SelectedClass` or `bClassRejected`. `RequestArms(Id, Weapon, Sidearm)` sets the weapon of one class and the sidearm. The server ignores a weapon of another class. In standard games `RequestLoadout(Weapon, Outfit)` takes the own loadout instead and sets `SelectedClass` to 255. Weapon IDs are the slots of the weapon table and outfit IDs are 0–1. The server applies these values only on spawn. If no choice arrives in 30 seconds, or three in the solo drill, it uses Kestrel. Team modes ignore the requested outfit and use the team kit.

## Verify

Run `python tools/check.py` and `python tools/unreal.py` from the repository root with this project's editor closed. For the rendered drills use a rendering UE 5.9 editor with `-RenderOffscreen -SearchScreens` and `"-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.SearchDestroy.Drill;Quit"`. Images go to `CallOfProMod/Saved/SearchDestroy/`. The drill tests use real menu and interaction key events, with server teleports between checkpoints. They do not measure navigation time.

`CallOfProMod.SearchDestroy.CasePIE` uses a listen host and two clients on Crash. With `-SearchScreens` it captures first-person and observer views in `Saved/SearchDestroy/Case`. The observer moves behind cover during a plant to check that the server withdraws private sight data. After an airborne elimination the second fuse runs at three times normal world speed to exercise expiry. The server still counts 45 game seconds.

`CallOfProMod.SearchDestroy.FiveVsFive` uses a dedicated PIE server and ten clients on Crash. It runs with ProMod on: warm-up, ready-up, strat time, a scoring round, a disconnected carrier, a timeout, four against five and a team change. Add `-SearchLatency` to simulate 40 ms and 2% packet loss each way after connecting. `Netcode` uses the same rules with two clients and 80 ms each way: a player who holds forward through strat time stays in step with the server, and a throw follows a turn made in the same frame. `CrashTDMPIE` plays the warm-up with a kill and a respawn, readies up, and checks all 25 opposing spawn sight lines and ten clients. `CrashFFAPIE` uses three players and waits for the restart after the final scoreboard. `DuelPIE` checks a dedicated server and two clients on Wawa. The other cases check damage, weapon timing, score limits and respawns. The portable suite covers interrupted holds, exact deadline boundaries, all 3,432 paths to seven wins, seat assignment, the warm-up, ready-up, timeouts and all 21 final ProMod scores. `python tools/check.py` runs all three programs.

```sh
out="$(mktemp -d)/match-tests"
module=CallOfProMod/Source/CallOfProMod
c++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -I "$module" \
    "$module/Match/MatchRules.cpp" docs/match/MatchRulesTests.cpp -o "$out" &&
"$out"
c++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -I "$module" \
    "$module/Match/LobbyRules.cpp" "$module/Match/MatchRules.cpp" "$module/Match/RespawnRules.cpp" docs/match/LobbyRulesTests.cpp -o "$out" &&
"$out"
c++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -I "$module" \
    "$module/Match/ReadyUpRules.cpp" "$module/Match/MatchRules.cpp" docs/match/ReadyUpRulesTests.cpp -o "$out" &&
"$out"
```

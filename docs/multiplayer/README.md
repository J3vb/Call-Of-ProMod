# Play on a private LAN

1. Use the same game build on both machines. Start online. Open **Server Browser**
   from Home or press **M** during play to reach the menu.
2. The host chooses **Host a Game**, then a map and mode from the list. Left or
   Right switches the ProMod rules. The game remembers that choice. A Development
   game also accepts the console commands below.
3. Other players select **Refresh LAN**, wait about 2.5 seconds and choose the
   matching row. Check map, mode, occupancy, ProMod profile and address.
   Refresh again to pick up arrivals, departures and stopped servers.
4. If broadcasts are unavailable, select **Direct Connect** and type the host's
   numerical IPv4 address and game port, or paste them with **Ctrl+V**. The game
   remembers the last address. The default is UDP 7777. Use the actual
   port shown in the host's browser. `127.0.0.1:7777` works only on the host PC.
5. In game, **M → Server Browser** shows the live lobby. Hold **Tab** during play
   for the roster. **Disconnect** in the menu returns one client to Home. For the
   host it ends the match for everyone. It asks for confirmation first. The server
   page has the same choice as **Leave Server** or **Stop Hosting**. There is no host migration.
6. In Search & Destroy and Team Deathmatch, choose a [team](../match/README.md#teams-start-and-next-match)
   after joining. **Change Team** on the server page reopens that screen. The host
   can remove a player there with two presses on their row.

The launcher puts every version in its own folder, so Windows Firewall asks again after an
update. Allow the game there. A refusal blocks that version until you change the firewall rule.

If something goes wrong in a match, use the [match log](../game-diagnostics.md#trace-a-problem-in-a-network-match)
of the host and of the player with the problem.

| Development console command | Game |
| --- | --- |
| `ProMod.Host Wawa DM OFF` | One-on-one Deathmatch |
| `ProMod.Host Crash SD ON` | Five-on-five Search & Destroy |
| `ProMod.Host Crash TDM OFF` | Team Deathmatch |
| `ProMod.Host Crash DM ON` | Deathmatch |

Use `ON` or `OFF` with any row. ProMod defaults to off. A number from 1 to 5
after it selects the [factions](../match/README.md#factions), such as
`ProMod.Host Crash SD ON 3`. Add `KNIFE` after that number for a
[knife round](../match/README.md#promod-rules). A last number from 1 to 3 adds
[bots](../match/README.md#bots), such as `ProMod.Host Crash SD ON 1 KNIFE 2`
or, without a knife round, `ProMod.Host Crash SD ON 1 2`. Without ProMod one more
number sets the [weather](../../ArtSource/Environments/Crash/README.md#weather) of
Crash: 1 sunrise, 2 night, and 3 more for rain (3 at midday, 4 at sunrise,
5 at night), such as `ProMod.Host Crash SD OFF 1 0 2`. `ON` and `OFF` select
the server rules profile independently of the mode. The lobby opens on the
playable map. The competitive game mode controls when the round begins.

Discovery uses local UDP broadcasts on 14001 with up to five results. Use a
trusted private IPv4 network. Discovery is unauthenticated and there is no
public directory, account service, port forwarding or automatic internet
discovery. A VPN or multiple adapters can interfere with broadcasts.
The host advertises its home network address ahead of common VPN and virtual
machine adapters. Direct connect needs a reachable address, such as the
host's VPN address on a shared VPN. A player who drops out without leaving
frees the seat after about 20 seconds and can then rejoin. If the builds differ, update both
installations before retrying.

## Integration contract

Use the game instance's `UProModLanServers` in `Servers/ProModLanServers.h`.
`Host(const FString& Map, const FString& Mode, bool bProMod = false, int32 Pairing = 0, bool bKnife = false)` accepts these combinations.

| Map | Mode | Player limit including host | Package |
| --- | --- | ---: | --- |
| Wawa | DM | 2 | /Game/ProMod/Maps/Wawa/Lvl_Wawa |
| Crash | SD | 10 | /Game/ProMod/Maps/Crash/Lvl_Crash |
| Crash | TDM | 10 | /Game/ProMod/Maps/Crash/Lvl_Crash |
| Crash | DM | 10 | /Game/ProMod/Maps/Crash/Lvl_Crash |

The host opens the package with `?listen?LAN?ProModMode=SD?MaxPlayers=10?MaxSpectators=0?ProModRules=1`
for Crash Search & Destroy with ProMod enabled. It selects the native
`/Script/CallOfProMod.SearchDestroyGameMode` when integrated. In the base
checkout, the map's original game mode runs and only the networking layer
is present. Read `ProModMode` and `ProModRules` from the server's
`InitGame` options. Never take the mode from a joining player.
`ProModBots` from 1 to 3 adds [bots](../match/README.md#bots). Training stays
offline. The match code owns teams, spawns, round start, scoring and damage.

`Refresh()` discovers hosts. When `IsBusy()` clears, use `NumServers()` and
`ServerLabel(Index)`. `Join(Index)` and `Connect(IPv4[:port])` travel by endpoint
only. `GetStatus()` supplies the connected lobby summary. `Leave()` disconnects
the client or stops hosting. Home can display `GetLastError()` after connection
loss. A new attempt clears the last error. `OpenNextMap()` travels the running
host to a random other map in the table above with the same mode and player
limit. It returns false without one. A replicated component on GameState
supplies the lobby preset even on direct connections. PlayerState supplies the
live count. Neither the LAN row nor the client's URL grants a slot or a team.

## Release identity

The single source is [GameVersion.txt](../../GameVersion.txt) at the repository
root. Use one ASCII line `major.minor.patch.build` with a final LF or CRLF
optional. Each of the first three numbers is 0 through 9999, the last is
1 through 999999999. No leading zeroes, spaces, prefix or suffix. Assign a
new, increasing build number to each distinct distributed build. Never reuse
one for different packages. The launcher manifest and CI must compare the
full value exactly, including the fourth field. The initial value is `0.1.0.1`.
UnrealBuildTool tracks the file as an external dependency and embeds the value
in the game module at compile time. Editing an installed text file cannot
change the running version.

The launcher can pass `-ProModExpectedBuild=0.1.0.1`. A mismatch or
`-ProModOffline` disables the browser's network operations and Unreal network
travel for this process. A development launch can omit both flags.

The beacon validates Unreal's network version and the complete compiled
version bytes. Old or malformed replies never become joinable. Unreal includes
the version in its network checksum. The client also supplies the compiled
`ProModBuild` on pending connections, including `open` and reconnect. The server
checks the exact value during login approval before spawning a player. Keep
the base game mode's session class and call the parent login checks when
integrating another mode. This enforces release compatibility among ordinary
builds. It cannot verify the integrity of a deliberately modified client.

## Verification

For a whole match with several players on one PC, run the
[automatic play test](playtest.md).

Run `python tools/check.py` and `python tools/unreal.py`. Check the fresh report
for `CallOfProMod.Servers.Browser` and `CallOfProMod.Servers.Lobby`. For rendered
PIE use the [front-end capture procedure](../ui/front-end.md#capture-the-interface)
with `-ServerScreens` and the filter `CallOfProMod.Servers`. The three images in
`Saved/Servers` exercise simulated packets and real menu input.

For actual sockets run separate Development editor binaries with the project
path and `-game -unattended -Multiprocess -NullRHI -NoSound -NoLiveCoding -LanProbe`.
Give each process its own absolute `-AbsLog` path. The probe exists only in
editor development tests. Its arguments are role, local game port and lifetime
in seconds. It leaves three seconds before exiting. Wait for the host log to
show its actual game port before launching clients.

| Process | Additional arguments |
| --- | --- |
| Host | `-port=19349 -ExecCmds="ProMod.Host Crash SD ON,ProMod.LanProbe Host 19349 60"` |
| Direct client | `-ExecCmds="ProMod.LanProbe Direct 19349 70"` |
| Browser client | `-ExecCmds="ProMod.LanProbe Browser 19349 20"` |
| Refresh only | `-ExecCmds="ProMod.LanProbe Scan 19349 8"` |

Confirm three local players across processes, the host's 1 → 2 → 3 → 2
population and the remaining client's return to Home when the host stops.
Scan before and after the stop. Use the `Console` role to exercise `open`.
Use `Missing` and `Wrong` instead of `Direct` to omit or alter the login
build while retaining the same Unreal checksum. Both should produce a
server-side pre-login rejection with no player added. For Wawa, check that
the second remote player cannot join a full duel.

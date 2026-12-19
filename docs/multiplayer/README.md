# Listen server contract

Use the game instance's `UProModLanServers` in `Servers/ProModLanServers.h`.
`Host(const FString& Map, const FString& Mode)` accepts these fixed combinations.

| Map | Mode | Player limit including host | Package |
| --- | --- | ---: | --- |
| Wawa | DM | 2 | /Game/ProMod/Maps/Wawa/Lvl_Wawa |
| Crash | SD | 10 | /Game/ProMod/Maps/Crash/Lvl_Crash |
| Crash | TDM | 10 | /Game/ProMod/Maps/Crash/Lvl_Crash |
| Crash | DM | 10 | /Game/ProMod/Maps/Crash/Lvl_Crash |

The host opens the package with `?listen?LAN?ProModMode=SD?MaxPlayers=10`
(example for Crash Search & Destroy). Read `ProModMode` from the server's
`InitGame` options. Never take the mode from a joining player. Training stays
offline. The match code owns teams, spawns, round start, scoring and damage.

`Refresh()` discovers hosts. When `IsBusy()` clears, use `NumServers()` and
`ServerLabel(Index)`. `Join(Index)` and `Connect(IPv4[:port])` travel by endpoint
only. `GetStatus()` supplies the connected lobby summary. `Leave()` disconnects
the client or stops hosting.

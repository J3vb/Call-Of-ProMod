# Optional match to HUD integration

The HUD builds independently with `ProMod::FHudInput`. Use the [standalone tests and preview](README.md) on the UI branch alone. The following integration target requires both features in the compiler's include path. It links the real rules with the same presentation model used by Unreal. Either feature can land first. In matches `AProModHUD::RefreshMatch` already feeds the replicated snapshot through this adapter.

`UI/MatchHudAdapter.h` defines `ProMod::MakeHudInput` when `Match/MatchSnapshot.h` is available. It maps the snapshot into two stable score columns, preserves roster order within each team, translates enum values explicitly and checks the five-player capacity at compile time. Include the adapter only at the boundary that receives match state.

Run the optional test from the repository root with a C++17 compiler.

```sh
module=CallOfProMod/Source/CallOfProMod
mkdir -p CallOfProMod/Saved
c++ -std=c++17 -Wall -Wextra -Werror -pedantic -I"$module" \
    "$module/Match/MatchRules.cpp" tools/ui_preview/MatchIntegration.cpp -o CallOfProMod/Saved/match-hud
./CallOfProMod/Saved/match-hud
```

With a Visual Studio Developer PowerShell, use an output directory outside the source tree.

```powershell
$module = "CallOfProMod/Source/CallOfProMod"
cl /nologo /std:c++17 /EHsc /W4 /I"$module" "$module/Match/MatchRules.cpp" tools/ui_preview/MatchIntegration.cpp /Fo"$env:TEMP\\" /Fe"$env:TEMP\match-hud.exe"
if ($LASTEXITCODE -eq 0) { & "$env:TEMP\match-hud.exe" }
```

The test fills both rosters and checks what player 1 sees through seven rounds. A defuse on B with one millisecond left counts once, five timeouts lead to a side swap, and an activation on A expires for an Orange 7–0 win. The same snapshot renders an eliminated attacker and a living defender with a shared clock and objective. The expected last line is `PASS match to HUD: two player views, 7 rounds, both sites and side swap`.

## Runtime boundary

The server owns a single rules instance per match. A game adapter must validate requests, resolve player IDs from trusted ownership and advance server time. Publish a coherent copy of the snapshot with a monotonically increasing revision for that match. Carry the fields through a replicated Unreal type. The portable C++ struct has no reflection or replication hooks.

Clients should reject old revisions, convert the received fields back to a snapshot, and call `Display->PresentMatch(ProMod::MakeHudInput(Snapshot), LocalPlayerId)` on the game thread using their own local player ID for highlighting. A spectator can use ID zero. Each local player gets a separate HUD. Score, phase, alive state and site always come from the server. An overlay or local countdown must never settle a round.

Verify in a separate test game mode with one server and two clients before enabling this in play. Compare scores and roles on both clients through halftime, repeat an action under lag, and reconnect during an active site. Check that the reconnecting player sees the current clock and alive state without a respawn. The portable test does not exercise transport, authentication, drawing or input.

# Search & Destroy match rules

[MatchRules.h](../../CallOfProMod/Source/CallOfProMod/Match/MatchRules.h) exposes one portable C++17 rules object per match. The server owns it. Presentation code can read a copy of [MatchSnapshot.h](../../CallOfProMod/Source/CallOfProMod/Match/MatchSnapshot.h). These files add no Unreal dependencies or startup hooks. The template game mode still runs until a separate integration wires up the server and presentation.

## Play a round

The server assigns ten distinct nonzero player IDs to Blue and Orange, five each. The roster locks when round 1 starts. Blue attacks in rounds 1–6. Orange attacks from round 7 through the possible 6–6 decider. Scores follow the teams across the swap. First to seven wins.

```cpp
#include "Match/MatchRules.h"

ProMod::FMatchRules Rules;
for (unsigned Id = 1; Id <= 10; ++Id)
{
    Rules.AddPlayer(Id, Id <= 5 ? ProMod::ETeam::Blue : ProMod::ETeam::Orange);
}
Rules.StartRound(1, 0);
Rules.Plant(1, 1, ProMod::ESite::B, 500);
Rules.Eliminate(1, 1, 1200);
const auto View = Rules.Snapshot(); // B remains active with 39,300 ms left.
Rules.Defuse(1, 6, ProMod::ESite::B, 1700); // Orange scores.
Rules.StartRound(2, 6000); // Only the next round restores eliminated players.
```

All commands return a boolean indicating acceptance. The last argument of each timed command is **absolute, monotonic server time in milliseconds**. Call `AdvanceTo(NowMs)` on ticks or scheduled deadlines even when no actions arrive. Sending the same timestamp twice costs no extra time. An action for the current round processes the clock before validation, so a failed action can still settle an expired round. Read the resulting state even on rejection.

| Phase | Server behavior |
| --- | --- |
| Waiting | Accept team assignments until both sides are full. Start explicitly with round 1. |
| Live | Attackers have 90 seconds to plant at A or B. Losing the last player loses the round. Timeout awards defense. |
| Planted | Replace the live clock with 40 seconds. A living defender can defuse at the active site. Attackers win on expiry or the loss of all defenders. An attacker wipe leaves the timer running. |
| RoundOver | Keep the winner, result and final player statuses. Clear the active site and clock. The server schedules the next numbered round. |
| MatchOver | Final score and winner are immutable. Construct a fresh instance for a new match. |

Deadline ties favor expiry. Other same-millisecond actions use server dispatch order. A round ends once, even when notifications are duplicated. The expected round number rejects delayed actions from earlier rounds. Plant and defuse represent completed, validated interactions. No spatial checks, interaction durations or equipment rules are simulated here.

## Connect to Unreal 5.9

1. In a future competitive `AGameModeBase` subclass, own a private `ProMod::FMatchRules` instance on the authority, called serially on the game thread. Map authenticated players to stable match IDs and choose teams on the server. Start only with ten present players. Use one server clock origin for the match and convert to whole milliseconds once per dispatch. Schedule a wakeup for the current deadline and reschedule after an accepted plant.
2. Use the owning connection for objective requests. Resolve the ID from its authenticated player state. Rate-limit and validate session, round, request sequence, site overlap and any hold duration on the server. Pass the original round token through to the rules. Clients never supply authoritative time, eliminations, roster or scores. Reject duplicate sequence numbers, including retries of previously invalid requests. Only server gameplay events may call `Eliminate`.
3. Block automatic pawn respawns until the next successful `StartRound`. On disconnect during play, eliminate the player's current slot and reserve it. A returning owner spectates until the next round. Wait for the full roster before restarting. A permanent departure requires a host policy such as match cancellation.
4. Copy the snapshot into a replicated `USTRUCT` on `AGameStateBase`. The portable struct itself has no Unreal reflection. Publish a coherent update on transitions and deaths with a match ID, increasing revision and deadline expressed in synchronized server time. Deliver the latest snapshot on join, and ignore stale revisions. Use `OnRep` for remote viewers and the same presentation function on the listen server. Derive a display countdown from synchronized time, clamped to zero. Clients never decide that expiry awarded a point.
5. On a Windows UE 5.9 host, test a server with two connected clients and eight server-controlled test slots. Confirm owner, remote viewer and server agree after planting, disconnecting, defusing, swapping sides and closing a match. Repeat under latency and packet loss. Verify that late requests, retries and reconnects neither award twice nor restore an eliminated player. This is a manual integration check once the bridge exists.

## Run the portable tests

On Linux, `python tools/check.py` discovers `tools/test_match_rules.py` and runs the C++17 suite on the hosted runner. To run it directly from the repository root with GCC or Clang, use the following command. The output goes to a new temporary directory.

```sh
out="$(mktemp -d)/match-tests"
module=CallOfProMod/Source/CallOfProMod
c++ -std=c++17 -Wall -Wextra -Wpedantic -Werror -I "$module" \
    "$module/Match/MatchRules.cpp" docs/match/MatchRulesTests.cpp -o "$out" &&
"$out"
```

The standalone test entry point lives outside the Unreal module. It checks team capacity, eligibility, stale and duplicate events, deadline boundaries, both team wipes before and after a plant, and every one of the 3,432 first-to-seven win sequences. It exits nonzero on the first failure, including in release mode.

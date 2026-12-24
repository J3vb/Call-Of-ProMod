# Competitive HUD

`AProModHUD` draws the scoreboard for the owning player. Hold **Tab** or **Gamepad Special Left** during play to see the current roster. Release to hide it. All [menu screens](front-end.md) hide the board.

The two teams share aligned columns for score, kills, assists, deaths and ping. Each team keeps its vertical position at halftime. Distinct insignia and text identify the teams and their roles. An outline marks the local player in the highlight color chosen in Player Profile. It defaults to amber. The clock rounds positive fractions up and highlights the last ten seconds.

## During play

The HUD draws straight on the world. Text has a shadow, labels over the open world and the crosshair have a dark edge, and the corners get a soft dark gradient, so there are no panels and the centre stays free. The layout follows the corners that ProMod players know. All drawings, colors and code are our own.

| Corner | Content |
| --- | --- |
| Top left | Radar around the player, north up, with a compass line above it. A site outside the window waits at its edge. An enemy who fires shows as a red dot where the shot was fired, for 2.5 seconds; outside the window there is no dot |
| Bottom left | The last four kills, the score of both teams with a square per round needed to win, the clock, the round and the role or active site |
| Bottom right | Players alive, one mark per round in the magazine, ammunition, reserve, weapon and the grenades still carried with their keys |

The clock is white, turns amber in the last minute and orange with tenths in the last 30 seconds. A bar marks the own team. Health has no number. The red screen edge shows it. Practice shows the radar and the weapon corner only.

A kill line shows the killer, the weapon and the victim for six seconds, and underlines the local player. Every weapon has [its own mark](artwork.md#weapons). The knife shows **KNIFE**, a grenade shows **GRENADE** and a fall or an own grenade shows **DIED**. Leaving or changing teams shows nothing. The server adds a line when it accepts a death and replicates the names with it. The weapon is the one in the hand of the killer at that moment.

## Practice

Practice hides the scores, objectives, clock and attacking roles. Its two panels group players by replicated player ID. They do not assign teams. Open slots stay empty and unavailable stats display a dash. The example match is never used as a fallback for missing live data.

## Try the layout without Unreal

From the repository root, build the standalone C++17 tests and SVG preview. They work with or without the competitive rules installed. Both use the same `UI/HudModel.h` and `UI/HudLayout.h` as the runtime HUD.

```sh
set -e
module=CallOfProMod/Source/CallOfProMod
out=CallOfProMod/Saved/UI
mkdir -p "$out"
c++ -std=c++17 -Wall -Wextra -Werror -pedantic -I"$module" tools/ui_preview/HudTests.cpp -o "$out/tests"
"$out/tests"
c++ -std=c++17 -Wall -Wextra -Werror -pedantic -I"$module" tools/ui_preview/Preview.cpp -o "$out/preview"
for screen in play board menu; do
    "$out/preview" "$screen" > "$out/$screen.svg"
done
```

Open the three SVGs in a browser. The rendered automation test and the SVG preview use `ProMod::ExampleScoreboard()` for round eight with a 4–3 score, Orange attacking B, four Blue and three Orange players alive, three kill lines, a Kestrel with 24 rounds and Blue player 102 (Kestrel) viewing the HUD. The SVG uses a geometric backdrop and a system font. The `menu` example exercises the portable controls, while the [runtime menu](front-end.md) handles player input in Unreal.

The tests cover timer boundaries, clock colors, kill lines, large magazines, slots, spectator state, navigation, names, missing data, signal levels, palette contrast and bounds across four resolutions, three scale settings and three overlays. They also check column order and label spacing on the populated scoreboard. See the [optional integration test](integration.md) for a match played through the actual rules.

On Linux and other hosts with a C++17 compiler named `c++`, `python tools/check.py` discovers `tools/test_competitive_hud.py`, builds the standalone tests and checks all three SVG modes. The adapter test is skipped when the optional match implementation is absent. When both features are present, the same command also exercises the adapter against the real rules.

## Supply a competitive snapshot

The HUD accepts a read-only `ProMod::FHudInput` on the game thread. Fill the Blue and Orange columns with current scores and up to five unique player IDs and alive flags each. Zero reserves an empty row. Supply the phase, active site, round number, remaining milliseconds, attacking side and winner from the latest accepted state. The [optional adapter](integration.md) maps the competitive rules into this input.

Each `FHudSlot` also accepts a UTF-8 name and independent optional integers for `Score`, `Kills`, `Assists`, `Deaths` and `Ping`. Fill these from trusted statistics when available. The basic rules snapshot supplies only IDs and alive flags per player. The display caps names at 20 code points, drops line breaks and directional overrides, and falls back to the player ID. A measured zero remains visible. A negative ping is treated as unknown. Four signal bars represent under 40 ms, three under 75 ms, two under 120 ms and one 120 ms or above.

Here is a minimal fixture for a test mode with an owning `APlayerController& LocalPC` after the HUD exists.

```cpp
if (AProModHUD* Display = Cast<AProModHUD>(LocalPC.GetHUD()))
{
    ProMod::FHudInput Input;
    Input.Round = 1;
    Input.Phase = ProMod::EHudPhase::Live;
    Input.RemainingMs = 90000;
    Input.Blue.Slots[0] = {101, true, "Finch", 0, 0, 0, 0, 24};
    Input.Orange.Slots[0] = {201, true};
    Display->PresentMatch(Input, 101);
}
```

Use the local player's assigned roster ID, or zero to spectate. Resend current state when the HUD is recreated. Deliver an update on each displayed second and gameplay change. The display retains its last snapshot until refreshed. The [adapter contract](integration.md) covers ordering and replication. The HUD has no game-rule instance, RPC, player-name service or timer of its own.

## Verify in Unreal Engine 5.9

1. Build both Win64 targets and run automation with `python tools/unreal.py`. In a test session with the adapter attached, verify the opening roster, a side swap, both objective sites, a local elimination and the final score on two clients.
2. In PIE, test a 4:3 viewport, 16:9 at 720p and 2160p, and 21:9. Inspect actual font clipping, scale changes, contrast over bright and dark scenes and the empty center in play.
3. Check keyboard, mouse and controller navigation. Hold the roster, open the menu, release the roster key and check that the menu remains. Change scale, resume and check the new size by holding Tab. Verify menu keys never move the character and gameplay regains movement and look. Recreate the HUD and check that the selection resets and no other local player's overlay changes.

The portable suite and static previews cannot verify UHT, canvas rendering, physical input or network delivery.

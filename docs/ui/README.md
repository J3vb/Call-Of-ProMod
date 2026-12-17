# Competitive HUD

`AProModHUD` draws a compact round strip, a five-slot roster for each side and a live match menu on the owning player's Unreal canvas. Team names, side labels, scores, local player markers and status text remain legible without relying on team colors. The center stays open during play. Each lit bar represents one living player. The clock rounds positive fractions up and highlights the last ten seconds.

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

Open the three SVGs in a browser. The example in `tools/ui_preview/Preview.cpp` uses round eight, a 4–3 score, Orange attacking B, four Blue and three Orange players alive and Blue player 102 viewing the HUD. The preview uses a geometric backdrop and a system font. Unreal measures its own font against each label's width and height. The tests cover timer boundaries, slots, spectator state, navigation, palette contrast and bounds across four resolutions, three scale settings and three overlays. See the [optional integration test](integration.md) for a match played through the actual rules.

On Linux, `python tools/check.py` discovers `tools/test_competitive_hud.py`, builds the standalone tests and checks all three SVG modes with a C++17 compiler. The adapter test is skipped when the optional match implementation is absent. When both features are present, the same command also exercises the adapter against the real rules.

## Attach to a game mode

The existing game module already depends on Engine and InputCore. Use a separate test or competitive game mode, leaving the template's default mode untouched. Set its HUD class to `AProModHUD` in the class defaults, or include `UI/ProModHUD.h` and set `HUDClass = AProModHUD::StaticClass();` in its constructor.

The HUD accepts a read-only `ProMod::FHudInput` on the game thread. Fill the Blue and Orange columns with current scores and up to five player IDs and alive flags each. Zero reserves an empty row. Supply the phase, active site, round number, remaining milliseconds, attacking side and winner from the latest accepted state. The [optional adapter](integration.md) maps the competitive rules into this input.

Here is a minimal fixture for a test mode with an owning `APlayerController& LocalPC` after the HUD exists.

```cpp
if (AProModHUD* Display = Cast<AProModHUD>(LocalPC.GetHUD()))
{
    ProMod::FHudInput Input;
    Input.Round = 1;
    Input.Phase = ProMod::EHudPhase::Live;
    Input.RemainingMs = 90000;
    Input.Blue.Slots[0] = {101, true};
    Input.Orange.Slots[0] = {201, true};
    Display->PresentMatch(Input, 101);
}
```

Use the local player's assigned roster ID, or zero to spectate. Resend current state when the HUD is recreated. Deliver an update on each displayed second and gameplay change. The display retains its last snapshot until refreshed. The [adapter contract](integration.md) covers ordering and replication. The HUD has no game-rule instance, RPC, player-name service or timer of its own.

## Local controls

| Action | Keyboard | Gamepad |
| --- | --- | --- |
| Hold for team rosters | Tab | Special Left |
| Toggle match menu | M | Special Right |
| Move selection | Up or Down | D-pad Up or Down |
| Select | Enter | D-pad Right |
| Close menu or pinned roster | Backspace | D-pad Left |

**Resume** closes the menu. **Team rosters** pins the scoreboard until closed. **Interface scale** cycles through 100%, 115% and 130% for the current HUD instance. The menu takes priority over a held roster key.

This keyboard and gamepad overlay leaves the viewport focused and gameplay active. It polls the local controller during drawing, consumes no inputs and creates no widgets or listeners to clean up. Avoid conflicting bindings when enabling it. For modal controls or remapping, route the same `FHudControls` commands through the project's input owner. Mouse and touch navigation are outside this implementation.

## Verify in Unreal Engine 5.9

1. Build both Win64 targets and run automation with `python tools/unreal.py`. In a test session with the adapter attached, verify the opening roster, a side swap, both objective sites, a local elimination and the final score on two clients.
2. In PIE, test a 4:3 viewport, 16:9 at 720p and 2160p, and 21:9. Inspect actual font clipping, scale changes, contrast over bright and dark scenes and the empty center in play.
3. Exercise both control columns. Hold the roster, open the menu, release the roster key and check that the menu remains. Cycle scale, pin and close the roster, then resume. Verify movement and look still work and the cursor and input focus are unchanged. Recreate the HUD and check that the selection resets and no other local player's overlay changes.

The portable suite and static previews cannot verify UHT, canvas rendering, physical input or network delivery.

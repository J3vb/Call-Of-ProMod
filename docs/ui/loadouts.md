# Loadouts and class selection

## Standard

Open **Loadout** from Home. Click one of the six presets or use Up / Down and Enter to make it active. Right on a preset selects it and moves to its editor. Only the preset marked **Active** changes when you edit a field. Names and equipment save locally as you confirm them.

| Action | Mouse and keyboard | Controller |
| --- | --- | --- |
| Pick a preset | Click or Enter | Bottom face button |
| Move between rows | Hover, wheel, Up / Down | D-pad Up / Down |
| Edit the selected preset | Click a field or press Right on its row | D-pad Right |
| Rename | Type 1–16 characters, Enter to save, right click to cancel | Up / Down changes a character, Right adds, Left erases, bottom saves, right cancels |
| Change starting weapon or outfit | Click the row, Enter or Left / Right | Bottom face button or D-pad Left / Right |
| Return | Back, Backspace or right click | Right face button |

Use A–Z, digits, spaces, hyphens and underscores. Letters become uppercase. Leading and trailing spaces are trimmed. An empty name cannot replace an existing one.

Each preset holds one starting rifle and an independent outfit. All four combinations of Kestrel or Alder with Modern or Heritage work in solo Training and Wawa. Two presets can share gear and still have different names. The Kestrel is automatic. The Alder is a bolt-action rifle with iron sights.

The first **Play** equips the active choice. During play it applies on a new spawn or a fresh Field map. **Resume** and choosing the current map leave the live weapon, outfit, magazine and reserve alone. The regular gameplay bindings still work and do not rewrite a preset. Solo Crash and the original LAN preview use the older template slots until Field equipment is available there. Those slot IDs have a different meaning.

## ProMod

ProMod is a server rule for a match. With it enabled, **Choose Class** replaces the preset editor. Joining opens this screen automatically. Select a class and wait for confirmation. A rejection or timeout allows another request. A confirmed class is locked for the match. Class selection never writes personal presets.

| Class | Team limit | Current equipment |
| --- | --- | --- |
| Assault | Team size | Kestrel |
| Spec Ops | 2 | Unavailable until an SMG is available |
| Demolitions | 1 | Unavailable until a shotgun is available |
| Sniper | 1 | In development, requires a scoped rifle |

Free-for-all and duel have no shared quota. Team counts are a preview. The server checks availability, membership and limits at request time. There are no perks or skills in either profile.

## Integration

- `CallOfProMod.Loadouts` in GameUserSettings.ini contains `Active` (0–5) and per-slot `NameN`, `WeaponN` and `OutfitN`. Invalid fields fall back individually. The existing profile, preview slots and desktop bindings keep their own keys.
- `AProModHUD::GetActiveLoadout()` returns a local `ProMod::FLoadoutChoice`. Standard requests contain only weapon (0 Kestrel, 1 Alder) and outfit (0 Modern, 1 Heritage). The server must reject other IDs and apply a valid request only on a new life. Names, preset numbers and ammunition never cross this interface.
- When `Match/SearchDestroyState.h` is present, the HUD reads `ASearchDestroyGameState::bProMod` independently of the mode. It calls `ASearchDestroyPlayerState::RequestLoadout` for Standard and `RequestClass` for ProMod. The server owns the final kit. Confirm with `SelectedClass` and report rejection through `bClassRejected`. Practice-only builds have no match RPCs.
- On integration, verify that the controller passes menu input to the HUD even before possession. Drop any temporary class shortcuts. Check both profiles with two users, including a rejected request, a late join and a respawn. Enable each future class on both sides only when its matching weapon is ready.

## Verification

Run `python tools/check.py` and `python tools/unreal.py`. The `CallOfProMod.UI.Loadouts` test opens PIE on Training, edits all six slots through controller input, checks equipped meshes and ammunition, travels to Wawa and exercises the class screen with injected server snapshots. These snapshots exercise the UI only.

For a rendered run, follow [the front-end capture procedure](front-end.md#capture-the-interface) with `CallOfProMod.UI.Loadouts` and `-LoadoutScreens`. This adds a mouse pick and writes images under `Saved/Loadouts`. Add `-LoadoutWrite=<32 hex digits>` with a fresh GUID, then run that test in a second editor process with `-LoadoutRead=<same digits>` to verify startup from the isolated profile. Readback removes the temporary file. The editor's user profile is never the test destination. Use `-LoadoutNetwork` separately to run a dedicated practice server and two PIE clients on port 28538 and check local selection isolation.

## Design references

Infinity Ward described five named, persistent Create-a-Class slots for different maps and play styles in a [2007 interview](https://www.shacknews.com/article/48430/call-of-duty-4-modern). The [ProMod LIVE class binds](https://github.com/promod/promod4#readme) support fast role selection. The [class defaults](https://github.com/cod4mw/promod/blob/master/maps/mp/gametypes/_promod.gsc#L15-L18) and [public rules](https://github.com/cod4mw/promod/blob/master/promod_ruleset/custom_public.gsc#L74-L78) use limits of 64, 2, 1 and 1. The first is effectively unrestricted on a five-player team.

This project uses six immediately available presets and its own Field illustrations and code. Future additions could include an independent sidearm slot, a rebindable melee action and server-approved equipment choices by role. The [original PC manual](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/7940/manuals/manual_en.pdf) assigned melee to V. Here the existing outfit binding stays intact.

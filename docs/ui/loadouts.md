# Loadouts and class selection

## Standard

Open **Loadout** from Home. Press **1** to **6**, click a preset or use Up / Down and Enter to make it active. Right on a preset selects it and moves to its weapon, outfit and name. Only the preset marked **In use** changes when you edit a field. Names and equipment save locally as you confirm them.

| Action | Mouse and keyboard | Controller |
| --- | --- | --- |
| Pick a preset | 1 to 6, click or Enter | Bottom face button |
| Move between rows | Hover, wheel, Up / Down | D-pad Up / Down |
| Edit the selected preset | Click a field or press Right on its row | D-pad Right |
| Rename | Type 1–16 characters, Enter to save, right click to cancel | Up / Down changes a character, Right adds, Left erases, bottom saves, right cancels |
| Change starting weapon or outfit | Click the row, Enter or Left / Right | Bottom face button or D-pad Left / Right |
| Return | Back, Backspace or right click | Right face button |

Use A–Z, digits, spaces, hyphens and underscores. Letters become uppercase. Leading and trailing spaces are trimmed. An empty name cannot replace an existing one.

Each preset saves one [Field weapon](../match/Weapons.md) and either outfit. The list shows every weapon with an imported model. All of them work in solo practice on Training, Crash and Wawa. Two presets can share gear and still have different names. Existing weapon IDs are preserved.

Crash solo shows the player and squad in Modern kit. In Search and Destroy and Team Deathmatch Blue wears Modern kit and Orange wears Heritage for every viewer, even after a side switch. These rules preserve the saved outfit for Deathmatch and solo Training or Wawa.

The first **Play** equips the active choice. During play it applies on a new spawn or a fresh Field map. **Resume** and choosing the current map leave the live weapon, outfit, magazine and reserve alone. The regular gameplay bindings still work and do not rewrite a preset.

## ProMod

ProMod is a server rule for a match. With it enabled, **Choose Class** replaces the preset editor. Joining opens this screen automatically. Press **1** to **4** to choose a class at once, or use the arrows and Enter, the mouse or a controller. The page closes when the server agrees. A full class shows who holds it. A rejection or timeout allows another request. Choose another class later from the same page. It applies from your next spawn while your team has room for it. Class selection never writes personal presets.

Each class has its own weapons. Change the weapon with Left / Right on the class row, D-pad Left / Right or the arrows beside its name. The **sidearm** on the right works the same way and counts for all classes. The game saves both choices. A change during strat time applies at once, any other change from the next spawn.

| Class | Team limit | Weapons, default first |
| --- | --- | --- |
| Assault | Team size | Falcon, Kestrel, Heron, Raven, Egret, Ibis, Jay |
| Spec Ops | 2 | Shrike, Swift, Dipper |
| Demolitions | 1 | Osprey, Nightjar |
| Sniper | 1 | Merlin, Linnet |
| Sidearm for every class | — | Harrier, Wren, Martin, Dove |

A default is always there. The other weapons appear once their model is in the game. During play press **1** for your primary and **2** or **6** for your sidearm. Free-for-all and duel have no shared quota. Team counts are a preview. The server checks availability, membership and limits at request time. There are no perks or skills in either profile.

Every class carries one frag and one special grenade. Switch it between **flash** and **smoke** at the bottom right of the class page with a click, Enter or Left / Right. The choice applies to every class, stays saved on your PC and starts with your next life, or at once during strat time.

## Choose team

Search and Destroy and Team Deathmatch open **Choose Team** before the class or loadout. It lists the players on both [factions](../match/README.md#factions), by default **Marines** (Blue) and **OpFor** (Orange), and the open places. Press **1** or **2** for a team and **3** for **Automatic**, which joins the smaller team. A full team cannot be chosen. If the last place goes to somebody else first, the page asks again.

**Back** leads to Home without a seat, so Settings and **Leave Server** stay reachable. **Resume** returns to the team page. The server decides every request, as described in the [match guide](../match/README.md).

## Integration

- `CallOfProMod.Loadouts` in GameUserSettings.ini contains `Active` (0–5), per-slot `NameN`, `WeaponN` and `OutfitN`, and for ProMod `Class0`–`Class3`, `Sidearm` and `Smoke` (0 or 1). Invalid fields fall back individually. The existing profile, preview slots and desktop bindings keep their own keys.
- `AProModHUD::GetActiveLoadout()` returns a local `ProMod::FLoadoutChoice`. Standard requests contain only weapon (a slot of the [weapon table](../match/Weapons.md)) and outfit (0 the Blue faction, 1 the Orange faction). The server must reject other IDs and apply a valid request only on a new life. Names, preset numbers and ammunition never cross this interface.
- When `Match/SearchDestroyState.h` is present, the HUD reads `ASearchDestroyGameState::bProMod` independently of the mode. It calls `ASearchDestroyPlayerState::RequestLoadout` for Standard and `RequestClass`, `RequestArms` and `RequestSpecial` for ProMod. The server checks that a weapon belongs to its class. The server owns the final kit. Confirm with `SelectedClass` and report rejection through `bClassRejected`. Practice-only builds have no match RPCs.
- On integration, verify that the controller passes menu input to the HUD even before possession. Drop any temporary class shortcuts. Check both profiles with two users, including a rejected request, a late join and a respawn. Enable each future class on both sides only when its matching weapon is ready.

## Verification

Run `python tools/check.py` and `python tools/unreal.py`. The `CallOfProMod.UI.Loadouts` test opens PIE on Training, edits all six slots through controller input, checks equipped meshes and ammunition, fires the saved Kestrel on Crash, travels to Wawa and exercises the class and team screens with injected server snapshots. These snapshots exercise the UI only.

For a rendered run, follow [the front-end capture procedure](front-end.md#capture-the-interface) with `CallOfProMod.UI.Loadouts` and `-LoadoutScreens`. This adds a mouse pick and writes images under `Saved/Loadouts`. Add `-LoadoutWrite=<32 hex digits>` with a fresh GUID, then run that test in a second editor process with `-LoadoutRead=<same digits>` to verify startup from the isolated profile. Readback removes the temporary file. The editor's user profile is never the test destination. Use `-LoadoutNetwork` separately to run a dedicated practice server and two PIE clients on port 28538 and check local selection isolation.

## Design references

Infinity Ward described five named, persistent Create-a-Class slots for different maps and play styles in a [2007 interview](https://www.shacknews.com/article/48430/call-of-duty-4-modern). The [ProMod LIVE class binds](https://github.com/promod/promod4#readme) support fast role selection. The [class defaults](https://github.com/cod4mw/promod/blob/master/maps/mp/gametypes/_promod.gsc#L15-L18) and [public rules](https://github.com/cod4mw/promod/blob/master/promod_ruleset/custom_public.gsc#L74-L78) use limits of 64, 2, 1 and 1. The first is effectively unrestricted on a five-player team.

This project uses six immediately available presets and its own Field illustrations and code. The [original PC manual](https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/7940/manuals/manual_en.pdf) assigned melee to V. ProMod matches use that key too, and the outfit switch moved to B. An older profile that still has the outfit on V changes in the same way.

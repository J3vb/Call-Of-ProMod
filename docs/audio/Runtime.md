# In-game audio

## Source to mixer

The editor and game targets read the five `ArtSource/Audio/*/manifest.json` files in [the module rules](../../CallOfProMod/Source/CallOfProMod/CallOfProMod.Build.cs). UnrealBuildTool copies only those manifests and their listed WAVs into the ignored project directory `Binaries/ProModAudio`. The target receipts mark those files UFS for staging. Rebuild the target after a source or manifest edit. No import commandlet, developer packages or machine-specific settings are needed. Do not commit the copies. Keep the original [bank records and project notice](README.md#provenance) with the sources.

The first local controller loads the five banks through Unreal's file manager. The loader accepts the generators' 44-byte PCM16 WAV layout at 48 kHz, with one channel for spatial clips. The 421 clips occupy 28,741,542 bytes of PCM. Local worlds can share that memory. Each listener shuffles takes independently and each active voice reads from its own cursor. A missing or invalid clip logs a warning and stays silent. The other clips still play, and the next map tries the failed clip again. The existing per-device game volume remains the master. There is no system-volume control, voice input or audio capture in the game target.

## Observable events

* Movement samples resolved pawns once per listener outside prediction and replay. It uses distance projected onto ground velocity, with a bound for irregular network updates. A new pawn must establish ground before emitting a contact. No audio RPCs, animation notifies or input edges drive steps. Simulated proxies use the existing resolved sprint, crouch and prone states. Under packet loss the observer's contact count can differ at stride boundaries. The mix admits ten movement voices and divides the original gain budget when more than four overlap.
* Walking uses 163.3 cm per contact, sprinting 185.3 cm, crouching 106 cm and crawling 62 cm. The spatial limits are 22 m for walking and takeoff, 32 m for sprinting and landing, and 6 m for soft steps and crawling. Own steps use one centered perspective. A prone player moving along the ground makes a fabric contact. There is no silent-movement option. Holding a stance at rest is silent.
* A short floor query on each shoe contact identifies stone, gravel, metal and wood. Footsteps share the [material classification](../../CallOfProMod/Source/CallOfProMod/Effects/Impacts/FieldImpactSubsystem.cpp) with impacts. When a floor contact supplies no material, [footsteps](../../CallOfProMod/Source/CallOfProMod/Audio/Footsteps.cpp) can fall back to the known mesh and upward normal. Unidentified floors use concrete.
* The solo range on Training, Crash and Wawa plays a public shot and a separate local mechanism, one owner dry click on a fresh press, handling, a confirmed target hit and a material-specific world impact on cover. Reloads, bolts and pumps play [separate contacts](Weapons/README.md#reloads-bolts-and-pumps) at the moments of the weapon clip, whatever time the action takes. On a client they allow for the time since the server started the action. A shot that ends a shell-by-shell reload drops the rounds that no longer go in and moves the closing contacts forward. Practice cancellation stops the handling stream.
* The HUD resolves one menu cue after an input outcome. Menus do not start music. Harrier, Osprey and Shrike each use their own synthesized sounds. Both Alder variants share their original cues. The optional music stays in the bank. During active play one stereo bed loops per map. Training uses Room, Wawa uses Courtyard and Crash uses Rooftops. No map changes or synthetic enemy positions are needed.

## Multiplayer boundary

[GameAudio.cpp](../../CallOfProMod/Source/CallOfProMod/Audio/GameAudio.cpp) observes the server game state. The adapter samples the public round state once per listener, including on the listen host. It reads private hold progress solely from the local controller's player state. Only a public planted position can emit a case tick. The local operator hears the seven pad contacts in forward or reverse order. A missing position, an ambiguous carry transition or a cancelled hold never causes a remote cue. The audio code cannot start a hold, confirm a plant, award a kill, spawn an actor or change a result.

In multiplayer, the server sends the accepted weapon slot and first public scenery contact in a single cosmetic shot multicast. Rebuild both peers from the same game version after this change. Each listening world plays one spatial shot and the owner alone hears the mechanism. No one receives an exit point or hidden victim through these cues.

Both practice and match shots use the [impact subsystem](../impacts.md). One short trace on the original mesh resolves the visible triangle within 24 cm of the blocker. Its material and normal drive both the decal and one spatial cue. The court floor sounds like sand. Plaster and other hard surfaces use stone, and a door frame can use wood even if it shares a collision box with a metal door. A sky, disabled receiver or invisible boundary without a nearby visible triangle has no impact cue. No additional target search is performed.

Only a server-confirmed hit callback plays the private hit tone. A rise in the listener's own replicated kill count adds the elimination cue. The [combat rules](../match/Combat.md) suppress both the tone and the visual hit marker on ProMod penetration. A surviving victim hears a separate injury cue on health loss. The critical breathing and grenade burst bypass the mixer at fixed volumes. Breathing sits near the level of your own footsteps, and a close grenade about 6 dB above a shot. The previous carrier hears a confirmed drop, the new carrier a pickup and the operator a cancelled hold. A respawn plays a private cue in the respawn modes. These cues come from the listener's own replicated state and never on a late join or a new round. Other players' reloads and empty clicks stay silent.

## Verification

Run the repository checks and the Win64 runner described in [CI](../ci.md). The regular run disables audio. The tests under `CallOfProMod.Audio.` exercise staged PCM, surfaces and movement, case transitions and a dedicated server with two clients.

For the additional silent stereo pass, use the built `UnrealEditor-Cmd` with the project descriptor, a fresh report directory and these arguments. Start it with no visible console. Leave the system volume unchanged. Do not add `-NullRHI`. Without rendering `SearchDestroy.CasePIE` misses the case tick for both players.

```text
-unattended -RenderOffScreen -NoSplash -NoP4 -NoLiveCoding -DeterministicAudio -MuteAudio -UseFixedTimeStep -FPS=60 "-ExecCmds=Automation RunTests StartsWith:CallOfProMod.Audio.+CallOfProMod.Equipment.FieldPractice+CallOfProMod.Wawa.FieldPractice+CallOfProMod.Crash.FieldPractice+CallOfProMod.Crash.Arsenal+CallOfProMod.SearchDestroy.CasePIE+CallOfProMod.Match.CombatView+CallOfProMod.Impacts.Wawa+CallOfProMod.Impacts.Crash;Quit"
```

The test checks separate non-realtime devices and reads the observer's stereo submix before final muting. Inspect the network case's automation entries. A dedicated server and two PIE clients cover all four gaits, standing and prone silence, left and right mono contacts, four and ten aligned contacts, all three distance limits and occlusion. The Training and Wawa cases compare accepted mixer starts against practice shot, hit, magazine, bolt, dry-fire, menu and ambience events.

In the Wawa duel the first shot crosses a pine crate. Each client should hear the wood, only the victim should hear injury, and neither should hear a hit marker. A subsequent direct hit should confirm only to the shooter. The muted test checks one flash burst per client and a private breathing voice at 22 HP that releases on elimination. The Crash case test checks a listen host, two clients, cancelled holds, private keys, defusal and expiry.

The Wawa impact case checks sand, wood, metal and silence above the wall. The Crash impact case checks a vertical wall plus plaster, timber trim and a metal door on one shop mesh. The deterministic pass counts accepted mixer starts for each material.

These checks do not certify human localization, perceived loudness, native headphone spatialization, hardware cost or ten real network clients. Check those separately before tuning the trial limits. Before distribution compare both target receipts and packaged UFS contents against the source manifests and check launch, travel, master mute and loop teardown in the packaged game.

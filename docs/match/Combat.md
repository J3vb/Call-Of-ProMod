# Combat playtest

Use the same compiled version on every machine. Version `0.1.0.2` added replicated combat state. The [audio integration](../audio/Runtime.md) requires `0.1.0.3` because the shot message now includes the weapon slot. Build `0.1.0.4` enables the six Field weapons in solo Crash and updates the replicated loadout and weapon state. No downloadable package is produced by these tests.

## Two-player route

1. In **Multiplayer**, host Wawa Deathmatch with **ProMod** on. Join from the second client and confirm **Assault** on both. For a solo check use **Play Solo** on Training, Crash or Wawa. The solo range replenishes thrown equipment after five seconds. Match spawns grant one of each.
2. Throw a **flash** with **5**. Compare looking at it, turning away and standing behind a solid wall. Everybody in range sees only white at first, longest when close and facing it. The thrower can also be flashed. World labels disappear during exposure. Skip this step if sensitive to bright flashes.
3. Fire a single close Falcon headshot. At 22 HP, the victim should see a pulsing edge, hear breathing locally and see a two-second red arc pointing back to the source as they turn. The centre stays clear. The arc reports the incoming bearing when hit and does not track the shooter. The standard Alder has iron sights. The scoped variant masks the periphery and clips player and dropped-case indicators to the lens.
4. Stop firing. After five uninterrupted seconds, health above 55 returns to 100. At 55 or less, recovery adds 10 every 50 ms starting at that same deadline. Another hit restarts the delay. Breathing stops at 35 HP, death or loss of the pawn. Death requires a new life.
5. On the next exchange finish the kill. The shooter sees **+5**. **Tab** shows the lasting score, kills, assists and deaths. Try a **frag** with **4** after respawn. Both throw keys can be reassigned in Controls. **F** and **G** remain available for the case.

## Scoring

| Personal award | ProMod | Standard S&D, board / popup | Standard TDM | Standard DM and duel |
| --- | ---: | ---: | ---: | ---: |
| Kill including a headshot | 5 | 5 / 50 | 10 | 5 |
| Assist in team modes | 3 | 2 / 20 | 2 | — |
| Completed plant or defuse | 3 in S&D | 10 / 100 | — | — |

The owner sees a running sum for quick events within 1.05 seconds of the previous award. Three rapid ProMod kills display **+15**. The Standard S&D popup uses an XP-style scale. It does not create persistent XP. Each other damaging teammate contributes at most one assist per victim until full recovery, departure or a new life. Team victory conditions use rounds in S&D (+1 for the winning side) and kills in respawn games. There is no flat personal round bonus.

## Server rules and tuning

- [Shots](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldShot.cpp) can pass through **one** wall or prop and, with a rifle or sniper rifle, through up to two bodies to reach a third. The longest way through, in cm:

  | Weapon | Wood | Stone, plaster, brick | Metal |
  | --- | --- | --- | --- |
  | Sniper and bolt-action rifles | 60 | 40 | 12 |
  | Other rifles and machine guns | 40 | 30 | 8 |
  | SMGs and pistols | 20 | 10 | 3 |
  | Shotguns | 0 | 0 | 0 |

  The pine crate, pine step and pallets are hollow: every weapon gets through them, up to 220 cm. A bullet that comes out of a wall leaves a mark and dust on the far side.

  Sand, earth, gravel, snow and sandbags stop everything. A wall halves the damage, rounded down, capped at 80. A sniper or bolt-action bullet keeps full damage behind a body, another rifle half. SMG, pistol and shotgun bullets stop in the first body. Window glass stops nothing. Direct hits confirm with a marker. A hit through a wall confirms in Standard and on the range. ProMod hides that marker. A confirmed kill still scores. The depths are a first guess, not measured in CoD4.
- [Throws](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldGrenadeTuning.h) leave the hand like in CoD4 in both modes, with the CoD4 speed and gravity: up to about 35 m to the first landing on flat ground. Holding the key does not throw further. The fuses of the standard game are a first tuning pass, ProMod uses [its own values](#promod-values). The server validates timing, inventory, spawn, stance and action state and simulates flight and bounce. In a standard match and on the range the [surface decides](#bounce-and-roll) how far a grenade bounces and rolls. A client draws an even flight between the positions it receives, up to 40 ms behind the server. A frag bursts after 2.15 s, a flash after 1.45 s. New throws are blocked during sprint, reload, case interaction and the 0.6 s throw interval. An active throw expires if its owner dies, disconnects or changes round. A ProMod throw stays live when its owner dies and only ends with the round or the connection. A subsequent case interaction leaves an existing fuse active.
- World geometry blocks blasts, including penetrable wood. Characters do not shield others. Standard frags damage enemies and solo targets, never the thrower or an ally. ProMod frags hurt everybody in range, including the thrower. A kill on an enemy still scores after the thrower died, a kill on yourself or an ally never does. Flash strength uses view direction, distance and cover and is [the same in both modes](#flash-burst). The server sends flash exposure, charge counts, score popups and injury direction only to the owner.
- [Feedback](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldFeedback.cpp) synthesizes breathing locally. No hand animation, stun or controller throw binding is included.

## Hit marker

- The server confirms damage from a bullet, a knife attack or a frag to the player behind it. That player alone sees a white cross around the crosshair for half a second and hears the hit tone. One trigger pull, attack or blast gives one marker, however many pellets or players it hit. A miss never shows anything, not even for a moment.
- In Standard and on the range a kill shows a larger, thicker red cross. ProMod shows the same white cross for both, and none through cover.
- A flash and smoke give no marker. Neither does your own frag on yourself, nor a frag that bursts after its thrower died. A ProMod kill with it still scores.
- [RenderHitMarker](../../CallOfProMod/Source/CallOfProMod/UI/HudLayout.h) draws it, apart from the crosshair and its settings.

## Shot handling

These rules apply to every network match. The solo range has the same spread and view kick as standard matches, but keeps the capsule bands of its targets.

- **Fire rate.** A held automatic weapon carries the rest of each frame into the next shot. The magazine empties equally fast on a 30 or a 144 fps host. A click up to 100 ms early still counts. A trigger held during sprint fires 100 ms after the sprint ends. In ProMod fire, aim, reload and a throw end the sprint themselves, and the weapon is up after 300 ms. An empty weapon clicks for its owner.
- **Spread.** The [weapon table](Weapons.md) lists the hip cone per weapon and stance. Shots and walking widen it, waiting narrows it. Fully raised sights are exact, except for the shotguns in ProMod. ProMod matches use the reference numbers. Standard matches use the same cones for rifles, submachine guns, sidearms and scoped rifles. The cones of the machine guns, the Bittern and the bolt rifles without a scope are estimates, and the shotguns keep a fixed ring. The server rolls every pellet.
- **View kick.** Every shot pushes the view up or down and to either side by a random speed and then lets it drift back. Held fire climbs, because the next shot comes before the view is back. Raised sights do not soften it, except on the sniper and bolt-action rifles. ProMod matches use the reference numbers. The solo range and standard matches use the same numbers for the guns that ProMod has, with a softer brake for the slower Kestrel and Falcon. The kick of every other gun is an estimate. Only the kick itself is given back, so mouse movement stays with the player.
- **Body shapes.** The server hits a head, neck, chest, stomach, two arms and two legs that follow every clip of the [visible body](../art/Body.md#hit-shapes), the stride, raised sights, both leans and the vertical aim. The size of the head follows the headgear of the soldier. A line through an arm into the chest counts as the chest. The capsule only handles movement and blasts.
- **Delay.** The server keeps 300 ms of body poses per player. It tests a shot against the moment the shooter saw, based on ping, and never blends across a teleport. A player who just reached cover can therefore still be hit for up to 200 ms.
- **Own shots.** Clients play their own flash, sound and kick at once. Ammunition, hits and impacts wait for the server. Other players see raised sights, vertical aim and low leans on the body.
- **Sent with a shot.** Before a shot or a throw the client first sends the step that it was still holding back, so the server uses the same position. Both carry the view of that moment. A confirmed hit is resent when its packet gets lost.

## ProMod values

With ProMod on, weapons, grenades, falls and [movement](../movement.md#promod-matches) follow [ProMod LIVE 2.20](https://github.com/promod/promod4/tree/d22de10be2625674f252be29448530220db48228). Standard matches and the solo range keep their own values. The numbers come from its weapon and rule settings. The project contains none of its code or files.

| Weapon | Magazine and reserve | Damage to the chest | Full until, lowest from | Seconds per shot | Reload |
| --- | --- | --- | --- | ---: | --- |
| Falcon | 30 + 180 | 56 to 42, head 78 | 38.1 m, 50.8 m | 0.085 | 2.5 s, empty 3.25 s |
| Kestrel | 30 + 180 | 42 to 28, head 58 | 38.1 m, 50.8 m | 0.07 | 2.03 s, empty 2.36 s |
| Heron, bursts of three | 30 + 180 | 56 to 42, head 78 | 38.1 m, 50.8 m | 0.065 | 2 s, empty 2.37 s |
| Raven | 30 + 180 | 56 to 42, head 78 | 38.1 m, 50.8 m | 0.1 | 2.75 s, empty 3.5 s |
| Egret | 20 + 120 | 56 to 42, head 78 | 38.1 m, 50.8 m | 0.1 | 2.75 s, empty 3.75 s |
| Ibis | 30 + 180 | 42 to 28, head 58 | 38.1 m, 50.8 m | 0.08 | 2.1 s, empty 2.97 s |
| Jay | 20 + 120 | 70 to 56, head and neck 105 | 38.1 m, 50.8 m | 0.1 | 2.5 s, empty 3.06 s |
| Shrike | 30 + 180 | 98 to 9, stomach 84, limbs 70 | 0 m, 38.1 m | 0.078 | 2.5 s, empty 3.25 s |
| Swift | 30 + 180 | 98 to 9, stomach 84, limbs 70 | 0 m, 38.1 m | 0.075 | 2.33 s, empty 3.3 s |
| Dipper | 32 + 192 | 42 to 28, head 58 | 19.1 m, 25.4 m | 0.063 | 2.4 s, empty 3.5 s |
| Osprey, 8 pellets | 7 + 56 | 56 to 14 per pellet, none beyond | 7.6 m, 12.7 m | 0.75 | 0.57 s per shell |
| Nightjar, 8 pellets | 4 + 40 | 42 to 14 per pellet, none beyond | 7.6 m, 15.2 m | 0.2 | 0.57 s per shell |
| Merlin | 5 + 40 | 441, limbs 98 | any distance | 1.05 | 0.43 s per round |
| Linnet | 4 + 32 | 441, limbs 98 | any distance | 1.05 | 0.43 s per round |
| Harrier | 7 + 42 | 70 to 42, head 98 | 8.9 m, 30.5 m | 0.1 | 1.96 s, empty 2.1 s |
| Wren | 15 + 90 | 56 to 28, head 78 | 6.4 m, 12.7 m | 0.1 | 1.63 s, empty 1.92 s |
| Martin | 12 + 72 | 56 to 28, head 78 | 11.4 m, 25.4 m | 0.1 | 1.63 s, empty 1.92 s |
| Dove | 8 + 64 | 56 to 28, head 78 | 8.9 m, 22.9 m | 0.1 | 1.63 s, empty 1.92 s |

- **Choice.** Each class keeps to its own weapons, and every class can carry any of the sidearms. See [the classes](../ui/loadouts.md#promod) and [all weapons](Weapons.md).
- **Reload.** A magazine counts at 1.5 s, or 1.77 s for the Swift, 2.2 s for the Dipper, 1.43 s for the Harrier and 1.2 s for the other sidearms. Switching weapons after that moment keeps it. The shotguns and the sniper rifles load one round at a time after a short opening. Fire stops the loading after the round in hand.
- **Frag.** Bursts after 3.5 s. Damage runs from 270 to 67.5 over 6.5 m.
- **Flash.** Bursts after 1.5 s. Reach and duration are in [flash burst](#flash-burst).
- **Smoke.** Takes the place of the flash when a player [chooses it](../ui/loadouts.md#promod). It opens after one second, once the canister lies still, and after four seconds at the latest. See [smoke](#smoke).
- **Melee.** 135 damage, so one attack kills. The next action waits 0.8 s. See [melee](#melee).
- **Ladder.** Weapons stay down on a ladder: no shots, sights, reloads, weapon switches or knife attacks. Grenades still work. The settings do not describe this. It follows [a description of the game](https://www.tvtropes.org/pmwiki/pmwiki.php/Main/LadderPhysics).
- **Falls.** Damage starts at a drop of 3.6 m and kills from 8.9 m. The server measures the drop from the highest point of the fall. A deadly fall counts as a death without a score.

These parts are estimates because the settings do not describe them: how a flash fades, the pause after a Heron burst, the moment the first shell is in, pellets that stop at the end of their falloff, how grenades bounce, the weapon switch time, the size and duration of the smoke, waiting for the canister to lie still, and the reach and width of a melee attack. Silencers are not in the game yet.

### Glass and crates

Breakable windows, small crates and cartons work the same in both modes, see [Impacts](../impacts.md#things-that-break). A bullet keeps its path and damage through glass, and a frag first checks its victims before it breaks a crate they hide behind. This is on purpose not a ProMod rule.

### Bounce and roll

- [FieldGrenadeFlight](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldGrenadeFlight.h) runs on the server only, so everybody gets the same landing place. It uses no chance: the same throw always lands the same way.
- **Standard and range.** Steel throws a grenade back most, then stone, wood and loose ground such as sand. After a few bounces it rolls until it lies still. Flat steel carries it no further than stone. A flat throw onto a car roof or a container skids off the edge instead of stopping there. It keeps rolling down a steep slope. The round frag rolls further than the flash. These numbers are a first tuning pass.
- **ProMod.** Bounces the same on every surface, as before. The settings do not describe it.
- **Picture, both modes.** Each PC turns the model itself: head over heels in the air, on its side while rolling. This never moves the grenade.
- Test `CallOfProMod.Field.GrenadeFlight` covers all of this except how it looks.

### Falling bodies and loose things

- Only in standard matches and on the solo range. ProMod keeps the clip of the fall and nothing moves there.
- Each PC works this out for itself and it only changes the picture. A body or a can never stops a player, a bullet or a grenade, and no two players see exactly the same. Chairs, tables and other cover stay where they are.
- [FieldCorpse](../../CallOfProMod/Source/CallOfProMod/Effects/Physics/FieldCorpse.cpp) takes over 0.18 s after a death. Until then the clip plays. The body falls away from the attacker or the explosion, bends over steps and edges, and its weapon drops beside it. The capsules and joints are made in code from the bones, so a new faction needs no physics asset.
- [FieldPhysics](../../CallOfProMod/Source/CallOfProMod/Effects/Physics/FieldPhysics.cpp) keeps the budget per PC: four bodies and twelve moving things. Bodies further than 60 m away keep the clip. A body stops moving after at most 5 s and goes after 8 s once it is out of view, after 20 s in any case. A thing that lies still has no physics any more. A new round clears the bodies and puts everything back.
- The cans and bottles are level actors with the tag `FieldLoose`, a movable static mesh with a simple shape. Any level can have them. [dressing.py](../../ArtSource/Environments/Crash/dressing.py) places those of Crash.
- Test `CallOfProMod.Field.Physics` drops a body of every faction and starts a new round. Other automated tests keep the clip.

### Frag burst

- Both modes show the same burst: a white flash, a ball of fire that turns into dark smoke, thrown up earth, a ring of dust over the ground, glowing splinters, flying lumps, light on the surroundings and a burnt spot. The smoke thins out quickly and is gone after 2.8 s, so it does not replace a smoke grenade. The burnt spot fades after 14 s. Damage and range have nothing to do with the picture.
- [FieldBlast](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldBlast.cpp) draws it on each PC, from the replicated burst of the grenade. It is created hidden at the throw, so the burst does not have to create or load anything. The materials load with the game, and one hidden burst at the start of each map lets the engine prepare their shaders before the first throw. The dedicated server never has one. The place decides the random numbers.
- One cube with the unlit material `M_FieldBlast` marches through the burst for every pixel, up to the scenery. Six directions are measured at the burst: a straight wall, a ceiling or the ground keeps the cloud on its own side. A slanted wall does not. In the air there is no dust, earth or burnt spot. The light follows the strength of the sun in the map.
- The view of a player within 15 m shakes for less than a second. It rolls by at most 3 degrees and moves by at most 3 cm per axis. It never turns up or sideways, so the crosshair keeps pointing where the shot goes.
- [field_blast.py](../../tools/art/field_blast.py) authors the four materials as the only packages under `/Game/ProMod/Weapons/Field/Blast`. Run it like the [impact generator](../impacts.md#artwork-and-regeneration) and add the packages to Git LFS. Delete the old packages first when the script has changed.
- `CallOfProMod.Field.Blast` with `-BlastScreens` saves the burst at nine moments under `Saved/Blast` and logs the milliseconds per frame with and without it at each moment.

### Flash burst

- Both modes blind by the ProMod numbers: up to 5 m a flash lasts six seconds when you look at it and three when you look away, and that drops evenly to nothing at 20.3 m. Below a quarter of a second nothing happens. During the first half of that time the view is completely white, then it comes back. A weak flash is shorter, never paler. That half is an estimate.
- Light needs a free line from the burst, or from 40 cm above it, to the eyes. So a kerb or a low crate beside the grenade does not stop it, and a wall does.
- The picture is a second kind of [frag burst](#frag-burst) with its own numbers in [FieldBlast](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldBlast.h): a white ball of light with rays, white light on everything within 26 m that casts shadows, white sparks, a small burnt spot and pale smoke that is gone after 2.2 s. The view shakes less than with a frag.
- [field_flashbang.py](../../tools/art/field_flashbang.py) authors `M_FieldFlashbang` and `M_FieldFlashSpark` as the only packages under `/Game/ProMod/Weapons/Field/Flashbang`, in the same way as the frag. `CallOfProMod.Field.FlashBlast` with `-BlastScreens` saves the pictures.

### Smoke

- The server stores one origin and one start time per cloud and replicates both. [FieldSmoke](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldSmoke.cpp) derives size and thickness from them without randomness, so every player gets the same cloud, also after joining late. Four large puffs carry it and four small ones break up the outline. It reaches about 4 m from the canister and lasts 12 s, including 1.5 s to grow and 2.5 s to fade. The next round starts with clear air.
- Each client draws the cloud with one cube and the unlit material `M_FieldSmoke`. It works out for every pixel how much smoke lies between the eye and the scenery, with the same formula as the rule for names, so the view from within is right too. Noise from the place in the cloud and its age adds moving lumps, equal for everybody. They only make a puff wider, by at most 12%, so the picture hides at least what the formula hides. Names disappear up to the outside of the lumps. The colour never uses the distance to the scenery: that would draw the outline of a player in the smoke. Quality presets do not change it, and it divides by the exposure to show the same grey in every map. Local Fog Volumes drew nothing in the first test.
- [field_smoke.py](../../tools/art/field_smoke.py) authors that material as the only package under `/Game/ProMod/Weapons/Field/Smoke`. Run it like the [impact generator](../impacts.md#artwork-and-regeneration) and add the package to Git LFS. Delete the old package first when the script has changed.
- Names, the dropped case label and site labels disappear behind smoke by the same formula. The cloud has no collision. It passes through thin walls and never stops a bullet.
- **Standard matches** can carry smoke too, [chosen on the class page](../ui/loadouts.md#standard-matches). The canister flies like a flash there, and the cloud reacts. ProMod smoke never changes, as in the original.
- **Shots** leave a tunnel of 26 cm around the path of the bullet, from the eye to the first thing it hits. A shotgun leaves one tunnel of 45 cm. The smoke closes it in 1.2 to 1.4 s. A second shot along the same line keeps it open.
- **A frag** blows a ball of 3.2 m out of a cloud it can reach without a wall in between. The smoke flows back in 4.5 s. A flash does nothing.
- The server decides every gap from its own trace and replicates the kind, the two ends and the start time, at most twelve per cloud. A thirteenth takes the place of the gap that would close first. Size follows from the kind and the age on the server clock, so every player gets the same gap at the same time. The shooter sees it after one round trip.
- `FieldSmoke::Depth` leaves out the part of a view inside a gap, so names and [bots](README.md) follow the picture. The material does the same for every pixel. Its rough edge only makes a gap wider, never narrower. Without gaps the picture is the same as before.
- The sizes and times are our own choice, to tune by playing.

### Melee

- **V** or a press on the right stick asks the server for an attack. The server checks the round, the life, the case and the 0.8 s pause. It looks for a body within 1.63 m along five rays, with the same [delay correction](#shot-handling) as a shot, and stops at any cover. There is no lunge.
- An attack ends a sprint and interrupts a reload or bolt. Friendly fire follows the ProMod rules. Standard matches and the solo range have no melee. In the [knife round](README.md#promod-rules) nothing else works, and the fire button strikes too. Everybody holds the knife instead of a weapon there, until round one.
- The left hand slashes with the Nuthatch knife while the right hand pulls the weapon aside. The owner and other players see the same [clip](../art/WeaponClips.md#knife-attack). The body of the attacker also steps forward, winds its chest up to the left and turns it along with the slash. A weapon without clips of its own shows a plain thrust, see [FieldMelee](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldMelee.cpp).

## Automated checks

Run `python tools/check.py --hydrated` and `python tools/unreal.py`. In addition to the health, settings and 5v5 tests, run the editor command executable with the project, `-unattended -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -CombatScreens -ExecCmds="Automation RunTests CallOfProMod.Match.CombatView;Quit"` to save the two-client Wawa sequence under `Saved/CombatView`. `-SmokeGapScreens` with `CallOfProMod.Field.SmokeGaps` saves the cloud whole, after a shot, after a frag and with twelve gaps under `Saved/SmokeGaps`, and logs the milliseconds per frame without smoke, with a whole cloud and with twelve gaps. It measures at 100 and at 200 percent render scale, because an offscreen window stays small. `-SmokeScreens` with `CallOfProMod.Field.SmokeMelee` saves pictures under `Saved/SmokeMelee`: the view without smoke, into the cloud on Low, Medium, High and Epic (`Smoke0.png` to `Smoke3.png`) the whole cloud from 15 m (`Wide.png`), the view from within, and an attack: early (`MeleeSeen.png`) and at the end (`MeleeEnd.png`) as the opponent sees it, and as the attacker sees it (`Melee.png`). The test compares the pixels: the opponent must disappear, the own weapon must stay clear outside the cloud, and every level must look like Low. The log also gives the milliseconds per frame with and without the drawn cloud, from outside and from within. Do not commit the screenshots. The automated runs do not establish playback quality. Check breathing, attenuation, throw timing and readability during a live session.

## Behaviour references

The [ProMod class rules](https://github.com/cod4mw/promod/blob/d22de10be2625674f252be29448530220db48228/maps/mp/gametypes/_class.gsc#L21-L40) support one frag and either flash or smoke. Stun is absent from that selection. See also the [competitive settings](https://github.com/cod4mw/promod/blob/d22de10be2625674f252be29448530220db48228/promod/comp.gsc#L118-L147), [score rules](https://github.com/cod4mw/promod/blob/d22de10be2625674f252be29448530220db48228/maps/mp/gametypes/_rank.gsc), [damage overlay](https://github.com/cod4mw/promod/blob/d22de10be2625674f252be29448530220db48228/maps/mp/gametypes/_healthoverlay.gsc) and [standard S&D](https://github.com/cod4mw/CoD4-Mod-Tools/blob/95c76d6a470bea43fdd5ab591afe8475fac7699d/raw/maps/mp/gametypes/sd.gsc#L276-L284). This project implements its own timings, traces, graphics, scoring presentation and sounds.

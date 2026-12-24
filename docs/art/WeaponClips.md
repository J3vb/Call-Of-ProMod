# Hands and weapon clips

Each weapon can bring its own hold, shot and reload. The clips tell where both hands sit on the weapon, how the
fingers bend and how the weapon moves. The stance, the aim, the lean and the crawl stay with the shared clips, so one
reload works standing, crouched and prone, for the owner and for other players.

A weapon without a `Hold` clip keeps the shared hands and the older reloads.

## Names

`AS_FieldFP_<Weapon>_<Action>` moves the arms and `AS_<Weapon>_<Action>` the weapon. Both have the same length.
`<Weapon>` is the model name in the weapon table. Sources go in `ArtSource/Weapons/Clips/<Weapon>`, packages in
`/Game/ProMod/Animations/Field`.

| Action | Plays | Speed |
| --- | --- | --- |
| `Hold` | Whenever nothing else does. Required, one frame is enough | |
| `Fire` | At a shot, from the start again at the next one | Its own, 60 fps |
| `FireLast` | At the last round. The weapon keeps the last frame until it is reloaded | Its own, 60 fps |
| `Cycle` | Shot plus bolt or pump, for a weapon that needs one after each shot | Fitted to the time in the table |
| `Reload` | Reload with rounds left | Fitted to the table |
| `ReloadEmpty` | Reload from empty. Without it `Reload` plays | Fitted to the table |
| `ReloadStart`, `ReloadRound`, `ReloadEnd` | Loading round by round, all three needed | `FRounds` in the table |
| `Draw` | When the weapon comes up | Its own |

A rifle with a separate scope first looks for `<Weapon>Scoped_<Action>`. That keeps a hand clear of the scope.

Clips are in place. The weapon always returns to the hold. Its movement is read from the first frame of `Hold`.

The clips themselves are written in [tools/art/handling](../../tools/art/handling/README.md), one file per weapon. After a change
in `holds.json`, export the clips of that weapon again.

The reload sounds follow the moments in those files. After a change of an `event` or of the length of a clip, run
`python -m tools.audio_weapons moments`, see [Reloads, bolts and drawing](../audio/Weapons/README.md).

## Hands

`tools/art/holds.json` holds the grip of both hands for every weapon: the wrist and the curl of each finger.
`holds.py` finds it by closing the fingers around the mesh, and keeps the left hand in front of the magazine.
`grips.py` reads it for the clip tools. Run `holds.py` again when a model changes shape near a hand.

The owner never sees the shoulders. Each one slides so that its arm keeps an easy bend and always reaches the weapon.
`grips.shoulder` and `FieldHands::Shoulder` hold the same numbers. Change both, or the elbows move in the game.

[FieldHands](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldHands.cpp) lays the hands over the pose of the
stance and solves both arms. It refuses a clip when its finger bones have another length than those of the operator,
and says so in the log. Meshes and clips from different versions of the hand do not mix.

## Place and size on the screen

The clips hold every weapon at the same place. `FieldTuning::Closer` brings it from there to the eye of the owner, so that
it looks as large as in the classics. `HipLens` and `AimLens` set the lens for the hands and the weapon. With raised sights
it narrows together with the lens for the world, so the sights grow. Both lenses and the sight share the middle of the
screen: the tip points at the same spot at every size. The size only changes the picture of the owner, never a shot.

`Close` in the weapon table takes a share of that distance. Use less than one for a weapon with large parts near the eye,
or with an arm that crosses the view in its reload. Such a weapon moves back while it is reloaded. Parts within 8.3 cm of
the eye are cut off.

The sight height of a model decides how high the owner holds it. `CarryRight` and `CarryDown` in the weapon table move a
weapon out of the view while it is not aimed, for a magazine that stands beside or above it. It comes back up for a
reload.

The shared clips `Walk` and `Sprint` hold a weapon too low for this view. `ViewAdjustment` in
[FieldView.cpp](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldView.cpp) raises it: a little below its resting place
while walking, low and across the body while sprinting. `RunDown` lowers one weapon further, for a part that would stand
in the middle of the view. Weapons with a scope share one value.

## Climbing

`AS_FieldFP_Mantle` belongs to all weapons. The left hand takes the edge, pushes down and returns, while the right hand
keeps the hold of the weapon. [mantle_motion.py](../../tools/art/mantle_motion.py) writes it, `build_body.py` exports it.
The game stretches it over the climb with `UFieldView::SetMantle`. Without the clip the weapon is only lowered.

## Knife attack

`AS_FieldFP_Melee` also belongs to all weapons and lasts as long as the attack, 0.8 s. The left hand slashes from the
upper left to the lower right and returns. [knife_motion.py](../../tools/art/knife_motion.py) writes it and
`build_body.py` exports it. `UFieldView::SetKnife` lays the left hand and the movement of the weapon over its own hold,
for the owner and for others. The game draws `SM_Nuthatch` in the hand from 6% to 60% of the clip, so it goes away below
the view. After a change of the grip in `knife_motion.py`, copy the numbers that `build_body.py` prints to `KnifePlace`
in [FieldView.cpp](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldView.cpp). Without the clip the weapon only thrusts.

In the knife round `UFieldView::SetKnifeOnly` keeps the knife in the left hand between attacks, in the pose of 16% of the
same clip but lower, and hides the weapon. An attack then returns to that guard. The right hand waits below the view.

## Import

1. Run `tools/art/update_field.py` for the operators. It also renews the reference pose of the skeleton.
2. Import the weapon meshes. Some clips use loose parts such as `round`, `cover` or `handle`.
3. Run `tools/art/import_clips.py`. It refreshes the shared clips and those of every weapon with an imported mesh.
4. Run `CallOfProMod.Equipment.FieldHands` and `CallOfProMod.Equipment.FieldPractice`.

Then look at each weapon as the owner and from a second client: hold, shot, empty weapon, both reloads and the draw.

# Shots

[Sources and licence](../../../ArtSource/Audio/Shots/README.md) ·
[Authoring tools](../../../tools/audio_weapons/shots/)

Every weapon has its own shot. It is made from recordings of real guns, chosen by calibre, barrel and action.

## What the game plays

| Clip | Heard by | What it is |
| --- | --- | --- |
| `Shots.<Gun>.World` | Everybody close by | The report, without any echo |
| `Shots.<Gun>.Local` | Only the shooter | Working parts and the knock of the stock |
| `Shots.<Gun>.Far` | Others from 25 m | The same gun from a street away |
| `Shots.<Gun>.Dry` | Only the shooter | The trigger on an empty chamber |
| `Shots.Tail<Kind>.Outdoor`, `Indoor` | Others | What the street or the room answers |
| `Shots.Tail<Kind>.OutdoorOwn`, `IndoorOwn` | Only the shooter | The same in stereo |

Between 25 and 60 m the close report fades into the far one. Shots carry 120 m, as before, and there is no delay
for the speed of sound: a shot must not give less information than the hit.

Guns of about the same power share a tail: pistol, SMG, carbine, rifle, heavy or shotgun. A gun file names its
kind. The next shot of the same weapon fades the tail before it, so a burst ends in one roll.

`IsIndoor` looks up in five directions for 8 m. Four closed ones make a room.

A weapon without a gun file borrows the shots of its stand-in in the weapon table.

## Change or add a gun

A gun is one short file in `tools/audio_weapons/shots`, with the model name in lower case.
[recipe.py](../../../tools/audio_weapons/shots/recipe.py) explains every field. Then:

```powershell
python -m pip install numpy
python -m tools.audio_weapons.shots build Falcon
python -m tools.audio_weapons.shots check
python -m tools.audio_weapons.shots preview Falcon
```

`build` fetches only the recordings that the gun files name, into the ignored `CallOfProMod/Saved` folder. It
renders what is missing and the guns you name. `Tails` renders all tails again, `All` everything. The committed
WAVs are leading: another machine may differ in the last bit, so do not render guns you did not change.

`check` measures the clips. It fails on a wrong level, on two takes that are nearly the same and on a gun that
gets too loud at its own rate of fire. It also prints which guns sound most alike.

`preview` writes a WAV for each gun in `CallOfProMod/Saved/AudioPreview`: outside, inside and from far.

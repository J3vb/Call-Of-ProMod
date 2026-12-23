# Reloads, bolts and drawing

[Sources and licence](../../../ArtSource/Audio/Weapons/README.md) ·
[Authoring tools](../../../tools/audio_weapons/reloads/) ·
[Shots](../Shots/README.md)

Every weapon has its own reload, made from recordings of magazines, bolts, slides and cartridges of real guns.

## Reloads, bolts and pumps

A reload is not one recording. It is a row of contacts, each a short clip:

| Contact | Heard when |
| --- | --- |
| `MagazineOut`, `MagazineIn` | The magazine comes free and seats |
| `BoltOpen`, `BoltClosed` | A bolt, slide, charging handle or pump stops at the back and in front |
| `ClipIn`, `RoundsIn` | A clip lands on the rifle and its rounds go down |
| `ClipOut` | The empty steel clip flies out and rings |
| `RoundIn` | One cartridge or shell goes in |
| `CoverOpen`, `BoxOut`, `BoxIn`, `CoverShut` | The belt of a machine gun is changed |
| `BarrelOpen`, `CasesOut`, `BarrelShut` | A revolver tips open, drops its empty cases and shuts |
| `Draw` | The weapon comes up: sleeves, and something on the gun that rattles |
| `Weapons.Common.Holster` | The last weapon goes away on a switch, 7/30 s before `Draw` |

Clips are named `Weapons.<Gun>.<Contact><two digits>`. There are two takes of most contacts and four of bolts,
pumps and single rounds, because those repeat quickly.

Every clip strikes 200 ms after its first sample. The game starts it that much early, so the slide before a
contact is heard as well. [HandlingPlan.h](../../../CallOfProMod/Source/CallOfProMod/Audio/HandlingPlan.h) holds
the same number and a test compares them.

The moments come from the weapon clips. Each file in `tools/art/handling/guns`
names them with `event`, in seconds of its clip:

```powershell
python -m tools.audio_weapons moments
```

This writes `HandlingMoments.inl` with each moment as a share of the clip.
A clip that the game stretches to the time in the weapon table takes its
sounds along, without a change of pitch. Run it after a change of the clips.
The repository checks fail when the table is behind. Weapons without clips of
their own follow the first Kestrel and Alder animations.

A weapon that needs a contact without having it, because it still moves like its stand-in, borrows the one of the
stand-in.

You hear your own weapon in both ears. Others hear it softly at the shooter, up to 12 m and muffled behind a wall.
Drawing and empty clicks are only for yourself.

## Change or add a gun

The guns are rows in [modern.py](../../../tools/audio_weapons/reloads/modern.py) and
[older.py](../../../tools/audio_weapons/reloads/older.py).
[recipe.py](../../../tools/audio_weapons/reloads/recipe.py) explains every field. A place is a recording and the
milliseconds of the contact in it: `D_4:1288`. A lower pitch makes a bigger, heavier part. Then:

```powershell
python -m pip install numpy
python -m tools.audio_weapons.reloads build Falcon
python -m tools.audio_weapons.reloads check
python -m tools.audio_weapons.reloads preview Falcon
```

`build` needs ffmpeg and hydrated Git LFS files. It fetches only the recordings that the guns name, into the ignored
`CallOfProMod/Saved` folder, and renders what is missing and the guns you name. `All` renders everything. The
committed WAVs are leading: another machine may differ in the last bit, so do not render guns you did not change.

`check` measures the clips. It fails on a wrong level, on a contact that is not at its moment, on two takes that are
nearly the same and on two guns that sound the same. `preview` writes a WAV for each gun in
`CallOfProMod/Saved/AudioPreview` with all its contacts in the order of a reload.

A new kind of contact needs a name in `CONTACTS` in `recipe.py` and in `EContact` in `HandlingPlan`, and a row for
every gun that uses it.

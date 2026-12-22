# Weapon handling guide

Reloads, bolts and switching. Shots are described in [their own guide](../Shots/README.md).

[Sources and provenance](../../../ArtSource/Audio/Weapons/README.md) ·
[Manifest](../../../ArtSource/Audio/Weapons/manifest.json) ·
[Authoring tools](../../../tools/audio_weapons/)

The game plays these sources through its [runtime mixer](../Runtime.md). The
commands below only check and preview the files. They change no map, loadout,
mix setting or runtime trigger.

## Audition

From a hydrated Git LFS checkout at the repository root, use Python 3.11+
with its standard library. The commands never play audio.

```powershell
python -m tools.audio_weapons check
python -m tools.audio_weapons preview
python -m unittest tools.audio_weapons.test_bank -v
```

The first command measures the actual source WAVs and writes
`Weapons_Measurements.csv` in the ignored `CallOfProMod/Saved/AudioPreview/`
folder. It checks format, inventory, the strike of every contact,
DC offset, silent spans at −60 dBFS, levels, endpoints and absolute
zero-lag correlation within each group. The last command also works
with LFS pointers in place of hydrated WAVs.

The preview command renders stereo listening copies with matching text
cue sheets in the same folder. Start at a low monitoring level. Each file
uses one constant gain for a −7.33 dBFS sample peak.

| File | Listening points in seconds |
| --- | --- |
| `Weapons_Handling.wav` | 0.25 and 2.33 Magpie. 5.06 Merlin round by round. 8.27 Kestrel from empty. 10.80 Grouse with cover and box. |

Use `python -m tools.audio_weapons build` only when intentionally replacing
all generated WAVs and the manifest. Each take uses a stable seed from the
weapon, action and variant. The original renders used CPython 3.12.10.
Run the checks again after editing, inspect `git lfs status`, then validate
staged payloads with `python tools/check.py --hydrated`. Keep previews local.

## Routing and timing

The mono WAVs are non-looping PCM16 at 48 kHz. Select a take by
`Weapons.<weapon>.<action><two digits>`. Shuffle within each group and
avoid repeating the last choice at the boundary.

Each of the first five weapons has two `Switch` and two `Equip` takes. Use `Equip`
for a 9-frame raise or the incoming weapon's `Switch` for a 14-frame swap
at 30 Hz. The handover falls at frame 7.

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

The Kestrel, Alder, Harrier and Shrike have their own magazine and bolt
contacts, the Osprey its own shell and pump. `Weapons.Common` holds the rest
for every weapon. There are three takes of each and four of `RoundIn`.

Every clip strikes 200 ms after its first sample. The game starts it that much
early, so the slide before a contact is heard as well.
[HandlingPlan.h](../../../CallOfProMod/Source/CallOfProMod/Audio/HandlingPlan.h)
holds the same number and a test compares them.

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

To add a contact, give it a name in `CONTACTS` and a recipe in
[bank.py](../../../tools/audio_weapons/bank.py), add it to `EContact` in
`HandlingPlan` and run `build`.

Before enabling playback, check owner and remote listeners in a rendered
session. Compare unoccluded, covered and distant shots, test cancellation
and full magazines, and listen for masking of footsteps and objectives.
Exercise a host and two clients under delay, including switch and respawn.
Deduplicate predicted and confirmed events by shot or action identity and
retire the corresponding procedural cues when connected. The preview
cannot establish listener routing, attenuation, network behavior or final
headroom in Unreal.

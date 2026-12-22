# Weapon listening guide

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
zero-lag correlation within each group. It bounds sample peaks for all
choices of world and owner takes, including overlapping tails at the
listed cadence. That bound excludes other players, separate mechanisms,
effects, codec changes and unscheduled bursts. The last command also works
with LFS pointers in place of hydrated WAVs.

The preview command renders stereo listening copies with matching text
cue sheets in the same folder. Start at a low monitoring level. Each file
uses one constant gain for a −7.33 dBFS sample peak. The spaces use synthetic
delayed, filtered returns and illustrative panning. Training has short
returns, Wawa a more distinct courtyard reflection and Crash a later return.
These are listening hypotheses. Crash still needs a Field playback route on
the source revision used here.

| File | Listening points in seconds |
| --- | --- |
| `Weapons_Field.wav` | 0.25 Kestrel and 1.70 Alder, dry vs owner. 3.92 switch and Training burst. 5.58 dry trigger and reload. 7.46 Wawa left and right. 9.78 Alder handling. 13.30 Crash exchange. |
| `Weapons_Studies.wav` | 0.25 Harrier. 3.55 Shrike. 8.42 Osprey. 10.80 shells, then the pump. 13.12 Crash exchange. |
| `Weapons_Handling.wav` | 0.25 and 2.33 Magpie. 5.06 Merlin round by round. 8.27 Kestrel from empty. 10.80 Grouse with cover and box. |
| `Weapons_AB.wav` | Two owner shots each without spatial effects. 0.25 Kestrel, 2.40 Alder, 4.55 Harrier, 6.70 Shrike, 8.85 Osprey. |

Use `python -m tools.audio_weapons build` only when intentionally replacing
all generated WAVs and the manifest. Each take uses a stable seed from the
weapon, action and variant. The original renders used CPython 3.12.10.
Run the checks again after editing, inspect `git lfs status`, then validate
staged payloads with `python tools/check.py --hydrated`. Keep previews local.

## Routing and timing

All 178 mono WAVs are non-looping PCM16 at 48 kHz. Select a take by
`Weapons.<weapon>.<action><two digits>`. Shuffle within each group and
avoid repeating the last choice at the boundary. Keep the original gain
relationships. Use a single dry `ShotWorld` for every listener and add one
`ShotLocal` only for the shooter. The latter supplies close mechanical
movement and stock or grip vibration. Keep it centered and out of the
world reverb send. The world layer contains no listener, room or impact.
Use one `Dry` on a new empty press for the owner only.

| Weapon | World takes | Character | Shot spacing |
| --- | ---: | --- | ---: |
| Kestrel | 8 | Sharp vented crack and brisk return | 100 ms |
| Alder | 5 | Low report, bright edge and a separate bolt | 1,033⅓ ms |
| Harrier study | 5 | Short heavy report and exposed slide | 310 ms |
| Shrike study | 8 | High, tight rasp with little sustain | 75 ms |
| Osprey study | 5 | Ragged attack, rolling bass and separate pump | 960 ms |

Each weapon adds four `ShotLocal`, three `Dry`, two `Switch` and two
`Equip` takes. All handling except the empty press is spatial. Use `Equip`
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

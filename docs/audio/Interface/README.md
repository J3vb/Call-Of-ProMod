# Menu audio

[Source and provenance](../../../ArtSource/Audio/Interface/README.md) · [Manifest](../../../ArtSource/Audio/Interface/manifest.json)

The sound follows the plain ProMod look of the HUD: short dry clicks, with weight only when something was decided. Everything is built from recordings, which the source library lists as CC0, of switches, latches, cloth, drums and low strings. The [front end](../Runtime.md) plays every cue in this bank. All effects are mono, 48 kHz PCM16 and private to the local player.

| Cue under `Interface.Menu` | Takes | Longest | Peak dBFS | Plays on |
| --- | ---: | ---: | ---: | --- |
| `Navigate` | 4 | 40 ms | -14 | Another menu row |
| `Select` | 3 | 100 ms | -12 | Open a page or change a loadout choice |
| `Confirm` | 2 | 270 ms | -11 | Change a setting or commit an edit |
| `Cancel` | 2 | 200 ms | -13 | Back out, discard or cancel capture |
| `Error` | 2 | 220 ms | -11 | Invalid input, or a class or team that cannot be chosen |
| `Connect` | 2 | 750 ms | -12 | Start a join or direct connection |
| `Team` | 2 | 630 ms | -9 | Ask the server for a team |
| `Class` | 3 | 550 ms | -11 | Ask the server for a class |

`Interface.Music.Staging` is a stereo loop of 38.4 s, 16 bars at 100 beats per minute. It plays in the main menu only. It stops when a level starts and never plays in a pause menu or a match.

## Rebuild and listen

From the root:

```powershell
python tools/audio_interface/render.py
python tools/audio_interface/render.py --write
python -m unittest discover -s tools -p test_interface_audio.py
```

The first command writes `Interface.wav` and `Interface_Staging.wav` to the ignored `CallOfProMod/Saved/AudioPreview/` folder. `--write` replaces the bank and its manifest. Nothing plays by itself. [score.py](../../../tools/audio_interface/score.py) holds the recipes.

The build needs Python 3.11+, numpy, git and ffmpeg. It fetches the pinned recordings once into the ignored `CallOfProMod/Saved/AudioLibrary/` folder, or uses `--library`, and checks their SHA-256. The tests need only the standard library.

## Rules

- One cue per outcome. The HUD compares its state before and after an input, so nested actions make one sound.
- No sound on hover, drawing, slider motion, typing or LAN polling. Held navigation is limited to one click per 100 ms.
- `Connect`, `Team` and `Class` confirm the request, not the answer of the server.
- The bus holds two voices at full gain and a third at a shared level, so a click over the music and an earlier click does not cut either.

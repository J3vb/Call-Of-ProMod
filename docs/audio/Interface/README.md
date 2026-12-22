# Menu audio

[Source and provenance](../../../ArtSource/Audio/Interface/README.md) · [Manifest](../../../ArtSource/Audio/Interface/manifest.json)

The sound follows the plain ProMod look of the HUD: a short dry click, and a clean tone only when something was decided. The [front end](../Runtime.md) plays every cue in this bank. All effects are mono, 48 kHz PCM16 and private to the local player.

| Cue under `Interface.Menu` | Takes | Longest | Peak dBFS | Plays on |
| --- | ---: | ---: | ---: | --- |
| `Navigate` | 4 | 40 ms | -15.5 | Another menu row |
| `Select` | 3 | 100 ms | -12.5 | Open a page or change a loadout choice |
| `Confirm` | 2 | 320 ms | -12 | Accept a setting or commit an edit |
| `Cancel` | 2 | 200 ms | -13 | Back out, discard or cancel capture |
| `Error` | 2 | 220 ms | -13 | Invalid input, or a class or team that cannot be chosen |
| `Connect` | 2 | 670 ms | -13 | Start a join or direct connection |
| `Team` | 2 | 560 ms | -10 | Ask the server for a team |
| `Class` | 3 | 380 ms | -11 | Ask the server for a class |

`Interface.Music.Staging` is a stereo loop of 38.4 s, 16 bars at 100 beats per minute. It plays in the main menu only. It stops when a level starts and never plays in a pause menu or a match.

## Rebuild and listen

From the root, with Python 3.11+ and its standard library:

```powershell
python tools/audio_interface/render.py
python tools/audio_interface/render.py --write
python -m unittest discover -s tools -p test_interface_audio.py
```

The first command writes `Interface.wav` and `Interface_Staging.wav` to the ignored `CallOfProMod/Saved/AudioPreview/` folder. `--write` replaces the bank and its manifest. Nothing plays by itself.

## Rules

- One cue per outcome. The HUD compares its state before and after an input, so nested actions make one sound.
- No sound on hover, drawing, slider motion, typing or LAN polling. Held navigation is limited to one click per 100 ms.
- `Connect`, `Team` and `Class` confirm the request, not the answer of the server.
- The bus holds two voices at full gain and a third at a shared level, so a click over the music and an earlier click does not cut either.

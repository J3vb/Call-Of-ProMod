# Match sound cues

[Source notice](../../../ArtSource/Audio/Match/README.md) · [Manifest](../../../ArtSource/Audio/Match/manifest.json) · [Runtime](../Runtime.md)

Mono one-shots at 48 kHz PCM16. Everything is built from recordings, which the source library lists as CC0, of real drums, metal, explosions, a cello, a trumpet and a microwave buzzer. Cues that carry a meaning have one take, because a player learns them. Contacts, hits and injuries vary per take. A D chord means good news. B flat means bad news.

| Cue under `Match` | Takes | Longest | Peak dBFS | Who hears it, and when |
| --- | ---: | ---: | ---: | --- |
| `Round.Ready` | 1 | 180 ms | -13 | The listener readies up |
| `Round.Countdown` | 1 | 140 ms | -12 | Each of the last three seconds before a match, or before a frozen round goes live |
| `Round.Start` | 1 | 1400 ms | -7 | A Search & Destroy round goes live |
| `Round.Warning` | 1 | 190 ms | -14 | Thirty seconds left on the round clock |
| `Round.LastAlive` | 1 | 2300 ms | -9 | The last teammate of a living listener falls. Search & Destroy with standard rules |
| `Round.Won` | 1 | 1800 ms | -8 | Round won. Also the end of a won ProMod match |
| `Round.Lost` | 1 | 2000 ms | -8 | Round lost. Also the end of a lost ProMod match |
| `Round.End` | 1 | 1440 ms | -8 | A drawn result, or a listener without a team |
| `Case.Pickup` | 3 | 420 ms | -11 | New carrier only |
| `Case.Drop` | 3 | 640 ms | -9 | Previous carrier only |
| `Case.Key` | 7 | 130 ms | -13 | Operator only, one fixed take per pad |
| `Case.Cancel` | 1 | 210 ms | -13 | Operator only, on an interrupted hold |
| `Case.Armed` | 1 | 1430 ms | -8 | Everybody, on a confirmed plant |
| `Case.Tick` | 1 | 80 ms | -11 | From the planted case, once per second |
| `Case.Urgent` | 1 | 80 ms | -11 | From the planted case, twice per second in the last ten |
| `Case.Critical` | 1 | 70 ms | -11 | From the planted case, four times per second in the last five |
| `Case.Defused` | 1 | 1650 ms | -8 | Everybody |
| `Case.Expired` | 2 | 3660 ms | -5 | Everybody. This is the blast itself |
| `Combat.Hit` | 4 | 60 ms | -10 | Shooter only, on a confirmed hit |
| `Combat.Elimination` | 3 | 380 ms | -8 | Killer only |
| `Combat.Damage` | 4 | 250 ms | -9 | Injured player only |
| `Respawn.Ready` | 2 | 350 ms | -13 | Owner only, back in play after a death |
| `Deathmatch.Start` | 1 | 810 ms | -8 | Individual play goes live |
| `TeamDeathmatch.Start` | 1 | 1270 ms | -8 | Team play goes live |
| `Result.Win` | 1 | 3580 ms | -7 | Match won with standard rules |
| `Result.Loss` | 1 | 4200 ms | -7 | Match lost with standard rules |

## ProMod rules

A ProMod match ends with the short round cue in place of the result music, and nothing announces the last living player. The countdown, the thirty second warning and every case cue are the same in both modes. There is no announcer voice in any mode.

## Timing and privacy

- The [round audio](../../../CallOfProMod/Source/CallOfProMod/Audio/RoundAudio.cpp) reads the public round state and the listener's own state. It never uses a carrier position or another player's hold.
- The fuse and the countdown keep the lowest value they passed, so a corrected clock cannot repeat a beat. A late join starts silently.
- The case ticks from its public planted position and fades out at 25 m. Cover dampens it.
- The round result waits 0.9 s after a defusal and 1.4 s after the blast.
- The blast plays at the level of a gunshot beside the listener. All other cues use the Match bus.
- Key contacts follow the seven KITE contacts at hold progress `0.12 + i * 0.82 / 6`, with pads `06 01 05 03 07 02 04` for a plant and the reverse for a defusal.
- `Combat.Hit` stays under 85 ms, the shortest gap between two shots.

## Rebuild and listen

```powershell
python tools/audio_match/render.py
python tools/audio_match/render.py --write
python -m unittest discover -s tools -p test_match_audio.py
```

The first command writes three reels with a list of onsets to the ignored `CallOfProMod/Saved/AudioPreview/` folder: a full round, combat and results, and an expired fuse. `--write` replaces the bank and its manifest. [score.py](../../../tools/audio_match/score.py) holds the recipe of every cue.

The build needs Python 3.11+, numpy, git and ffmpeg. It fetches the pinned recordings once into the ignored `CallOfProMod/Saved/AudioLibrary/` folder, or uses `--library`, and checks their SHA-256. The tests need only the standard library.

Offline checks cannot judge taste, masking by gunfire or loudness on real speakers. Listen in a match before changing a level.

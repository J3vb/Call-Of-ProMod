# Match sound cues

[Source notice](../../../ArtSource/Audio/Match/README.md) · [Manifest](../../../ArtSource/Audio/Match/manifest.json) · [Runtime](../Runtime.md)

Mono one-shots at 48 kHz PCM16. Tones that carry a meaning have one take, because a player learns them. Contacts, hits and injuries vary per take. D and A mean good news. F and B flat mean bad news.

| Cue under `Match` | Takes | Longest | Peak dBFS | Who hears it, and when |
| --- | ---: | ---: | ---: | --- |
| `Round.Ready` | 1 | 210 ms | -14 | The listener readies up |
| `Round.Countdown` | 1 | 100 ms | -15 | Each of the last three seconds before a match, or before a frozen round goes live |
| `Round.Start` | 1 | 560 ms | -10 | A Search & Destroy round goes live |
| `Round.Warning` | 1 | 240 ms | -14 | Thirty seconds left on the round clock |
| `Round.LastAlive` | 1 | 1770 ms | -11 | The last teammate of a living listener falls. Search & Destroy with standard rules |
| `Round.Won` | 1 | 570 ms | -10 | Round won. Also the end of a won ProMod match |
| `Round.Lost` | 1 | 630 ms | -10 | Round lost. Also the end of a lost ProMod match |
| `Round.End` | 1 | 570 ms | -10 | A drawn result, or a listener without a team |
| `Case.Pickup` | 3 | 300 ms | -12 | New carrier only |
| `Case.Drop` | 3 | 360 ms | -11 | Previous carrier only |
| `Case.Key` | 7 | 100 ms | -15 | Operator only, one fixed take per pad |
| `Case.Cancel` | 1 | 200 ms | -14 | Operator only, on an interrupted hold |
| `Case.Armed` | 1 | 1500 ms | -10 | Everybody, on a confirmed plant |
| `Case.Tick` | 1 | 80 ms | -13 | From the planted case, once per second |
| `Case.Urgent` | 1 | 80 ms | -13 | From the planted case, twice per second in the last ten |
| `Case.Critical` | 1 | 80 ms | -13 | From the planted case, four times per second in the last five |
| `Case.Defused` | 1 | 920 ms | -10 | Everybody |
| `Case.Expired` | 2 | 2430 ms | -5 | Everybody. This is the blast itself |
| `Combat.Hit` | 4 | 50 ms | -13 | Shooter only, on a confirmed hit |
| `Combat.Elimination` | 3 | 320 ms | -10 | Killer only |
| `Combat.Damage` | 4 | 180 ms | -11 | Injured player only |
| `Respawn.Ready` | 2 | 170 ms | -14 | Owner only, back in play after a death |
| `Deathmatch.Start` | 1 | 500 ms | -10 | Individual play goes live |
| `TeamDeathmatch.Start` | 1 | 610 ms | -10 | Team play goes live |
| `Result.Win` | 1 | 2600 ms | -8 | Match won with standard rules |
| `Result.Loss` | 1 | 2700 ms | -8 | Match lost with standard rules |

## ProMod rules

ProMod mode uses tones only. A match ends with the short round cue in place of the result music, and nothing announces the last living player. The countdown, the thirty second warning and every case cue are the same in both modes. There is no announcer voice in any mode.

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

The first command writes three reels with a list of onsets to the ignored `CallOfProMod/Saved/AudioPreview/` folder: a full round, combat and results, and an expired fuse. `--write` replaces the bank and its manifest. The seed is the cue name, so a new take leaves the others unchanged.

Offline checks cannot judge taste, masking by gunfire or loudness on real speakers. Listen in a match before changing a level.

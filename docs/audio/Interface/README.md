# Lockyard menu audio

[Source and provenance](../../../ArtSource/Audio/Interface/README.md) ·
[Manifest](../../../ArtSource/Audio/Interface/manifest.json)

These are source assets. The [front end](../Runtime.md) plays the menu effects. The game does not play the music.
Every file is a non-spatial 48 kHz PCM16 one-shot. The menu effects are mono.
The optional stereo miniature has a separate music control in the proposed mix.

## Audition

From the repository root with Python 3.11+ and Git LFS hydrated, run
`python tools/audio_interface/verify.py` to check the sources without writing audio.
To regenerate the WAVs and manifest and prepare both listening reels, run

```powershell
python tools/audio_interface/render.py
python tools/audio_interface/verify.py --previews
```

Open `Interface.wav` in the ignored `CallOfProMod/Saved/AudioPreview/` folder
for effects alone. `Interface-Lockyard.wav` uses identical timings with music.
`Interface.txt` lists individual takes. Both reels last 8.8 s. Only the reels
add 4 dB to the effects. No script plays audio or changes system volume.

| First onset | Cue under `Interface.Menu` | Length | Peak dBFS | Suggested use |
| ---: | --- | ---: | ---: | --- |
| 0.24 s | Navigate01–04 | 66 ms | −16 | A deliberate move to a different menu row |
| 1.18 s | Select01–03 | 136 ms | −12.5 | Open a page or change a loadout choice |
| 2.12 s | Confirm01–02 | 325 ms | −12 | Accept a setting or commit an edit |
| 2.81 s | Cancel01–02 | 197 ms | −14 | Back out, discard or cancel capture |
| 3.40 s | Error01–02 | 267 ms | −13 | Reject invalid input or report a failed join once |
| 4.11 s | Connect01–02 | 435 ms | −13 | Start a valid join or direct connection |

At 5.00 s the reel exercises four changes 120 ms apart, followed by alternate
takes. `Interface.Music.Lockyard` starts at 0.00 s on the second reel and peaks at
−18 dBFS. The two phrases place felted wire above a bowed bass with scattered
raindrops and short stereo reflections.

## Integration notes for the audio owner

- Route to the local player only. Disable spatialization, attenuation, replication
  and looping. Respect master mute and separate effects and music levels.
  Keep the music opt-in before entering play. Fade it out on dismissal or travel.
  Never start it on pause, resume, client arrival or during a competitive round.
- Choose one cue per outcome in the HUD. A nested `Activate` → `Back` or
  `Join` → `Connect` must not produce two sounds. Do not trigger on pointer hover,
  drawing, slider motion, per-character input, LAN polling or unchanged values.
  Commit a slider change on release. Suppress held input repeats within 100 ms
  and shuffle takes without immediate repeats. Keep at most two effects active.
- `UProModLanServers::Connect` accepting a request is the start of an attempt.
  The pending network callback can also set `Joining`. Do not play again there.
  Connection success depends on later travel. Avoid treating a refresh, a busy
  service or the start cue as proof that the player joined.
- After integration, check pointer, keyboard and controller in audible PIE.
  Exercise invalid input, a failed connection, rapid loadout changes, mute
  and map travel. Verify on a listen server with two clients that menu feedback
  stays private and never doubles on the host. Check the mix under gameplay.

## Offline evidence

The verifier checks format, inventory, non-spatial and loop flags, boundary
samples, DC offset, peak and RMS, leading and trailing silence below −60 dBFS,
and zero-lag correlation within each action. It also checks both reels against
the delivered PCM when requested. A bound for the two loudest different
effects plus the music at unity is −4.0 dBFS before any bus processing.

FFmpeg `ebur128=peak=true:dualmono=true` measured −26.7 LUFS and −7.9 dBTP
for the dry mono reel interpreted as dual mono, −25.8 LUFS and −7.5 dBTP for
the stereo reel, and −30.9 LUFS and −18.0 dBTP for music alone.
These are offline figures. They do not establish listening comfort, in-game
balance, speaker translation or codec behavior.

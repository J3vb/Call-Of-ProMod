# Environment listening guide

The [manifest](../../../ArtSource/Audio/Environment/manifest.json) maps 44
IDs to files relative to the manifest. See [source and rights](../../../ArtSource/Audio/Environment/README.md).
The set contains no Unreal packages, playback code or footfalls.

| Stereo bed | Duration | Target per channel | Independent mono details |
| --- | ---: | ---: | --- |
| `Environment.Courtyard.Air` | 23 s | −36 dBFS RMS | Bird01–03, short calls between leaf swells |
| `Environment.Rooftops.Traffic` | 29 s | −36.5 dBFS RMS | Canvas01–03, cloth catching a gust |
| `Environment.Training.Room` | 19 s | −38 dBFS RMS | Vent01–03, pressure release and grille movement |

For each of `Metal`, `Stone`, `Sand` and `Wood`, use `Contact01` through
`Contact04` for lighter object touches and `Impact01` through `Impact04`
for forceful strikes. For example, `Environment.Wood.Impact03` has the
resonance of a board and short splinter sounds. Metal has a loose fixing,
stone sheds chips and sand scatters a spray of grains.

## Local playback

From the repository root with Python 3.11+ and the LFS WAVs present, run

```text
python tools/audio_environment/verify.py
python tools/audio_environment/preview.py
```

The second command creates listening mixes in ignored
`CallOfProMod/Saved/AudioPreview/`. Nothing plays automatically. The gains
below are uniform within each preview and apply only to that preview.

| File | Listening order | Gain |
| --- | --- | ---: |
| `Environment_Contrast.wav` | 0–4 s metal and stone dry, 4–7 s courtyard alone with the wrap at 6 s, 7–11 s identical takes over that bed | +3 dB |
| `Environment_Spaces.wav` | Courtyard at 0 s, rooftops at 7 s, training at 14 s. The wrap is 1.5 s into each scene, followed by three detail takes | +11 dB |
| `Environment_Surfaces.wav` | Metal at 0 s, stone at 5 s, sand at 10 s, wood at 15 s. Four contact and impact pairs per material | +4 dB |

To **replace the source WAVs and manifest** from the original synthesis
parameters run `python tools/audio_environment/render.py`. Use a clean
checkout or preserve any local edits first. Repeat both checks above.
Rendering uses the Python standard library. Seeds are stable per scene
or take. Compare bytes on the same Python build and platform.

The verifier checks the expected cue list, file layout, PCM16 at 48 kHz,
channels, durations, DC offset, sample peaks and quiet edges. It compares
the first 120 ms of each variant above −60 dBFS with the others in the
same group. For each bed it measures stereo correlation, quiet blocks,
the raw last-to-first sample jump versus the 99.9th percentile of internal
steps, and the RMS range of 50 ms windows before, across and after the
join. These measurements apply to the uncompressed source.

## Listening in engine after integration

- Preserve the source gain, rate and channel count on import. Loop each
  stereo bed once per local listener with spatialization off. Crossfade
  between spaces. Keep the separate mono details sparse and irregular.
- Spatialize each mono event at its source. Use distance attenuation and
  avoid repeating the last variant in a group. Keep contact and impact
  mutually exclusive for a single strike. Leave room for directional
  gameplay cues and drop the incidental details first in a busy mix.
- In PIE, listen in stereo and mono through several wraps of each cooked
  bed. Walk past an emitter and check near, far and occluded playback.
  Compare quiet movement and objective cues with the bed on and off.
  With a host and two clients, check each strike is heard only once per
  listener in range. These checks require the separate runtime integration.

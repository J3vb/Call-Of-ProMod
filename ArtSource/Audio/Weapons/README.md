# Weapon handling sources

These are the reloads, bolts and switches. The shots come from recordings and have
[their own bank and source list](../Shots/README.md).

The Call Of ProMod audio team created these original synthetic one-shots
with Codex for this project. The [generator](../../../tools/audio_weapons/)
starts from seeded noise, pressure pulses and damped resonances. It layers
those signals, filters low frequencies, rounds transients, fades edges
and quantizes directly to mono PCM16 at 48 kHz. The Field animation curves
inform timing only. No recordings, external samples, game audio, impulse
responses, map data, voices or private metadata are included.

The authors prepared these WAVs and the [cue inventory](manifest.json)
for inclusion and review in the Call Of ProMod repository. The existing
[project notice](../../../NOTICE.md) covers the original generator scripts.
This note grants no new license to the audio. No third-party sample terms
or attribution requirements apply. Confirm applicable permissions with the
project owner before separate redistribution or reuse.

Keep the lowercase `.wav` files in Git LFS under the existing root attributes.
Paths in the manifest are relative to this directory. See the
[listening guide](../../../docs/audio/Weapons/README.md) for regeneration
and timing.

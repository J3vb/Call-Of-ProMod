# Movement foley

The [bank](../../../ArtSource/Audio/Movement/manifest.json) contains 131 dry, spatial
one-shots in mono PCM16 at 48 kHz. Each ID selects one complete contact or gesture.
The [provenance note](../../../ArtSource/Audio/Movement/README.md) records how the
sources were made. There are no loops or engine packages in the bank.

| Family after `Movement.` | Action and inclusive variation numbers |
| --- | --- |
| Concrete, Wood, Metal, Gravel | Walk01–06, Sprint01–06, Soft01–06, Stop01–03, Jump01–03, Land01–04 |
| Gear | Shift01–04 |
| Stance | Crouch01–03, Prone01–03, Crawl01–06, Rise01–03 |

## Rebuild and audition

Run from the repository root with Python 3.11 or later. The first command overwrites
the managed WAVs, manifest and previews. The second runs the checks without writing
audio and also works on a checkout containing only Git LFS pointers.

```powershell
python -m tools.audio_movement.render
python -m unittest -v tools.audio_movement.test_bank
```

The ignored folder `CallOfProMod/Saved/AudioPreview/` contains the following stereo
auditions and a matching `.txt` timeline for each. Start at a comfortable listening
level. All use the same +3.5 dB monitor gain with equal-power panning. The quieter
stance passage retains the source level difference. No script starts playback.

| File | Cues in seconds | Integrated / true peak |
| --- | --- | --- |
| Movement.wav | Concrete 0.18, wood 2.26, metal 4.34, gravel 6.42, full walk 8.66, passing sprint 9.99, stop 14.27, jump 14.97, land 15.80, gear 16.65 | −24.3 LUFS / −4.7 dBTP |
| MovementStance.wav | Walk 0.18, crouch 1.15, soft steps on each surface 1.62 / 3.06 / 4.50 / 5.94, prone 7.44, crawl 8.16, rise 11.30, gear 11.95, walk 12.63 | −31.7 LUFS / −9.5 dBTP |
| MovementTraversal.wav | Sprint, jump, land, step and brake on concrete 0.15, wood 3.32, metal 6.49, gravel 9.66 | −23.5 LUFS / −4.5 dBTP |

## Playback proposal for the mix owner

- Preserve the mono sources and their gain differences on import. Disable looping.
  Keep direction, distance and room response in the game. Use a single emitter at
  the contact point for each event, including for the local player.
- Advance gait by horizontal distance on the ground. The [Field cycles](../../art/README.md)
  give 163.33 cm per contact at 490 cm/s and 185.33 cm at 695 cm/s, or 333 and 267 ms.
  Choose a variant from a shuffled set per pawn, surface and action. Avoid repeating
  the previous variant on a refill. The heel and sole are already in one file.
- Use the actual takeoff and ground contact for Jump and Land. A level jump takes
  about 0.827 s in the [movement preset](../../movement.md). Replace a coincident
  step with Land or Stop. Land already includes a short equipment movement.
  Suppress duplicate camera, body and network correction events.
- Play stance changes only when accepted. Standing from a low pose can consume the
  jump request. Use Crawl instead of shoe impacts when prone. Soft is available
  for quiet movement. Audibility rules remain a gameplay decision.
- Initial mix targets agreed with the spatial audio owner use full level through 1 m
  and linear attenuation to zero at 22 m for Walk, Stop and Jump, 32 m for Sprint
  and Land, and 6 m for Soft, Gear and Stance. These values are proposals for PIE.

## Offline evidence and remaining checks

The tests compare each seeded render with its WAV or checked-out LFS pointer, check
the manifest, edges, DC offset, adjacent sample changes and preview levels.
The sources span 154.2–489.5 ms. At −60 dBFS the longest lead and tail are
11.7 and 32.0 ms. The highest sample is −6.83 dBFS. Within an action and
surface the largest energy spread is 1.26 dB and maximum absolute zero-lag
normalized waveform correlation is 0.423. These measures cannot establish
perceived realism. FFmpeg's `ebur128=peak=true` measured −6.8 dBTP across
the concatenated sources and the preview levels above.

Four aligned sprint contacts at unity, one per surface, can sum to **+2.32 dBFS**
before attenuation. Allow headroom on the mix bus and check other combinations,
including multiple players on the same material and simultaneous weapon sounds.
The offline previews have no runtime spatialization. A listening pass in PIE still
needs to verify material recognition, direction, masking, distance falloff and
duplicate or missed contacts with a host and two clients under latency.

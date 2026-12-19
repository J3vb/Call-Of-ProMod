# Environment audio provenance

The Call Of ProMod project authored this original set with Codex for use
and review in Call Of ProMod. The [manifest](manifest.json) lists all 44
source WAVs in this folder. They are tracked using Git LFS under the existing
`*.wav` rule. Fetch the payloads before auditioning or validating them.

[The generator](../../../tools/audio_environment/render.py) uses seeded
noise, filters, damped oscillators, envelopes and layered grains. It adjusts
pitch, timing and dynamics per take, folds overlapping tails into the stereo
beds, fades and trims the mono tails and writes 48 kHz PCM16. All sources
are synthetic. No external samples, user recordings, voices, game audio,
engine content, map assets or third-party impulse responses were used.
There is no third-party sample attribution requirement.

These sources are intended for inclusion in the project's repository.
See the [project notice](../../../NOTICE.md) for existing terms, including
the terms covering the original scripts. This note grants no new license
for the WAVs or independent redistribution. Keep this provenance with the
set and confirm reuse terms with the project owner before distributing
it separately. Local listening mixes are excluded from the source set.

See [listening notes and checks](../../../docs/audio/Environment/README.md).

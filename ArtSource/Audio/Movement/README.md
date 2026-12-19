# Movement source and provenance

The Call Of ProMod movement audio team authored these sounds with Codex for this project.
Every WAV in this folder comes from the original Python [foley generator](../../../tools/audio_movement/foley.py).
The cue ID seeds each performance. Band-limited noise, short damped vibrations and
staggered contacts simulate boots, loose stones, fabric and hardware. Processing
includes level matching, a softer tread for careful movement, a 1 dB gravel trim,
peak rounding, edge fades and PCM conversion.

The generator uses no recordings, game audio, sample packs, external synthesis
services or third-party assets. The files contain PCM samples and the basic WAV
header only. There are no third-party sample credits or sample license obligations.

The [repository notice](../../../NOTICE.md) covers the original scripts. This note
grants no new rights in the WAVs. Any public sharing or redistribution of these
assets is subject to the project owner's authorization.

Git LFS tracks the lowercase `.wav` files. The [manifest](manifest.json) uses
paths relative to this directory. See the [rebuild and listening guide](../../../docs/audio/Movement/README.md).

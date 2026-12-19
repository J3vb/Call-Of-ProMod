# Match source notice

The Call Of ProMod project authored these 52 original cues with Codex for Search & Destroy, Deathmatch and Team Deathmatch. The complete source is [render.py](../../../tools/audio_match/render.py). Each take starts from silence and uses damped oscillators, seeded noise, filtering and envelopes. Edits consist of layering, tuning, balancing, fading and quantizing to mono PCM16 at 48 kHz. No recordings, external samples, voices, game audio, sound libraries or third-party assets went into the files.

The repository [notice](../../../NOTICE.md) covers the independent generator under the existing [MIT license](../../../LICENSE). Retain that license and its copyright notice when redistributing the code. No third-party sample terms or credits apply. This source notice grants no new license to the rendered audio. Project submission includes these original sources and WAVs. Confirm the project's audio terms with the owner before separate redistribution.

Git LFS stores the lowercase `.wav` files. [manifest.json](manifest.json) lists paths relative to this folder. See the [audition and routing guide](../../../docs/audio/Match/README.md) for reproduction, import, measurement and listener rules.

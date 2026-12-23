# Environment

[Sources and licence](../../../ArtSource/Audio/Environment/README.md) · [Authoring tools](../../../tools/audio_world/)

| Family after `Environment.` | Cues and takes | When |
| --- | --- | --- |
| Stone, Metal, Wood, Sand, Glass, Fabric, Snow | Impact 6, Contact 4 | A bullet in that material. The game does not play Contact yet |
| Bullet | Crack 6, Whiz 6, Ricochet 8 | A fast or a slow bullet close to the ear, and a flat hit on stone or metal |
| Frag, Flash | Burst 4, Far 3 | Close by, and from 35 m |
| Flash | Ringing 1 | Only for the player who was flashed |
| Grenade | Throw 4, BounceHard, BounceMetal, BounceWood and BounceSoft 5 each | |
| Smoke | Release 2 | The canister opens, heard within 25 m |
| Courtyard | Air, Bird 6 | Wawa: wind in the bushes, calls every now and then |
| Rooftops | Traffic, Canvas 6 | Crash: wind over the roofs, cloth in a gust |
| Wreck | Fire | Crash: the burning helicopter, heard within 18 m |
| Training | Room, Vent 6 | Ventilation, and its metal |

Air, Traffic and Room are stereo loops. They stay quiet and lose their treble, so steps stand out. Fire is a mono loop at the wreck, softer than steps. The rest is mono.

An impact has the snap of the bullet, the struck material, a low thud and falling debris.

The recipes are in [environment.py](../../../tools/audio_world/environment.py). The commands are the same as for
[movement](../Movement/README.md#change-a-sound).

# Movement

[Sources and licence](../../../ArtSource/Audio/Movement/README.md) · [Authoring tools](../../../tools/audio_world/)

| Family after `Movement.` | Cues and takes |
| --- | --- |
| Concrete, Wood, Metal, Gravel, Sand, Dirt, Snow | Walk 8, Sprint 8, Soft 6, Stop 3, Jump 3, Land 4 |
| Ladder | Mount 3, Rung 8 |
| Climb | Grab 4, Over 4. Not played yet |
| Stance | Crouch 4, Prone 4, Rise 4, Crawl 6 |
| Gear | Shift 6, cloth and pouches at the start of a sprint |
| Body | Hit 6, Fall 5, HardLand 3 |
| Melee | Swing 4, a knife attack, heard within 12 m |

All cues are mono one-shots at 48 kHz. `Stop` is in the bank but the game does not play it yet.

A step has three layers: a recorded shoe on that surface, the weight of a heavy boot under it and a little gear.
Every surface has the same loudness per gait, so nobody hears an enemy better because of the floor. The game decides
the range: 22 m for walking and jumping, 32 m for sprinting and landing and 6 m for soft steps, stances and gear.

## Change a sound

The recipes are in [movement.py](../../../tools/audio_world/movement.py). They need numpy, scipy and soundfile. The
repository checks do not.

```text
python -m tools.audio_world build Snow.Walk Snow.Sprint
python -m tools.audio_world check
python -m tools.audio_world preview
```

`build` downloads the recordings to the ignored folder `CallOfProMod/Saved/WorldRecordings`, renders the named families
and whatever is missing, and writes the manifest and `Sources.csv`. The committed WAVs are the source of the game. A render
on another machine can differ in the last bit.

A new recording first gets a row in [recordings.csv](../../../tools/audio_world/recordings.csv). `check` measures peaks,
edges, silence before the contact, the spread between takes and surfaces, and whether two takes are too much alike.
`preview` writes listening mixes to `CallOfProMod/Saved/AudioPreview`. Nothing plays by itself.

Measurements do not tell whether a sound is right. Listen, and check direction and distance in the game.

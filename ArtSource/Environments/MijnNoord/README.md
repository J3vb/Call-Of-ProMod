# MijnNoord | winter coal mine model set

A kit of loose models for a coal mine and workers' town in the snow, around 1944. Our own designs in the look of our Crash: no building, layout or texture comes from another game. It holds no level. Every model starts with `MijnNoord_`, so searching for that name in Blender or Unreal finds them all.

| Group | Models |
| --- | --- |
| Landmarks | WindingTower (tower, wheels, stays and ropes are separate), Chimney |
| Mine buildings | EngineHouse*, LampHouse*, ShaftHouse*, ShaftCage, SortingHall (walk underneath), ConveyorBridge, two trestles, ConveyorLow, CoalBunker |
| Rails | Track 8 m and curve, mine track 4 m and curve, Turntable, BufferStop, three mine carts, MineLoco, four wagons |
| Town | RowHouse A, B and C (closed), RowHouse_Open*, RowHouse_Ruin*, yard walls, fences, Shed, Privy |
| Cover | Sandbags, coal heaps, pit props, crates, powder crates, oil drums, pipe stack |
| Snow | SnowField, TroddenYard, SnowRoad, heaps, banks, drifts, icicles |
| Nature, Yard, Walkways, Vehicles | Spruces, bare tree, bush, lamps, pole, pump, cart, sledge, signs, brazier, gantry and stair at 3 m, Lorry |

`*` Players can enter. These buildings are split into walls, floors, roof and snow with one shared origin: place all parts at the same spot. `sets` in `layout.json` lists the parts of each model.

## Placement

- Row houses are 6 m wide and join side to side. Yard walls and tracks are 4 or 8 m long.
- A conveyor bridge starts at its origin and climbs 2.4 m over 8 m, so the next piece goes at +8 m and +2.4 m.
- Wagons stand 0.10 m and mine carts 0.19 m above the height of their track.
- Lamps, lit windows and the brazier only glow. Add a light in the level: for YardLamp at 4.5 m high, 1 m in front of the post.
- 15 models have no collision on purpose, so players and bullets pass through them: the wheels and ropes of the winding tower, the separate `_Snow` parts of buildings, railway and mine track, icicles and the bush. The roofs and walls under the snow do have collision.

## Build

```
python -B ArtSource/Environments/MijnNoord/check.py
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/MijnNoord/studio.py
python ArtSource/Environments/MijnNoord/render.py -- OUT 24 1400 corner,street
```

`check.py` needs no Blender. It checks names and collision boxes, looks for surfaces that would flicker, and walks a player-sized shape through the open buildings, the ruin, the stairs and the gantry. `studio.py` writes `MijnNoord.blend` with all models as Blender assets, and the FBX files, textures and `layout.json` to `CallOfProMod/Saved/MijnNoord/Export`. `render.py` needs Python with `bpy` 5.3 and makes the pictures; `build.py` lists the views.

`unreal_import.py` puts the models in `/Game/ProMod/Maps/MijnNoord`. Run it like `Crash/unreal_map.py` (see the [Crash README](../Crash/README.md#rebuild-in-a-disposable-copy)) and check for `MIJNNOORD IMPORTED`. It refuses to overwrite existing packages. It ran in Unreal 5.9 on Windows; the 234 imported packages are in `CallOfProMod/Content/ProMod/Maps/MijnNoord`. To import again, remove that folder first.

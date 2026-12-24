# Sluisdorp | village asset set

Loose models for a WW2 village on a canal in Western Europe. It is a set to build maps with, not a map. Every model name starts with `Sluisdorp_`. The designs are our own, in the style of our Crash: same tools, same light, same muted colours. No building, statue or layout is taken from another game.

`Sluisdorp.blend` holds all models with packed textures, one row per group. Each model is marked as an asset, so the file can be added as a library in Blender's Asset Browser.

## Contents

| Group | Models |
| --- | --- |
| Houses | StepGable (bakery), Cafe, LockHouse, Ruin and CottageRuin can be entered. RowBrick, RowPlaster and RowYellow are closed and meant for the edges of a map |
| Farm | Farmhouse, Barn, CartShed, PigPen |
| Church | Nave, tower, spire, bell, altar, pew, rubble and four graves |
| Landmarks | Mill (closed, separate cap and sails), WaysideChapel |
| Canal | Quays, lock head and gates, DrawBridge, ArchBridge, FootBridge, water, bed, Barge, RowBoat, Bollard, MooringPost |
| Defences | Sandbags, Hedgehog, BarbedWire, WireFence, LogBarrier, RoadBlock, crates, JerryCans, BurntLorry |
| Walls | GardenWall and GardenWallWhite with hole, dip and end, LowWall, StoneWall, GatePillar, IronGate, IronFence, PicketFence |
| Rubble | Small, large, bricks, fallen wall, Crater |
| Street | Carts, barrels, hay, pump, well, lamp, signpost, poster column, café and house furniture, Bicycle |
| Nature | Poplars, pollard willows, apple tree, shattered tree, hedges, bush, reeds, grass, ivy, leaves |
| Ground | Setts, grass and mud tiles, pavement, dirt track |

## Placing

- One unit is one metre. Fronts face -Y and ground is at zero.
- Buildings to enter are split in `_Walls`, `_Floors` and `_Roof`, so each can light and cull on its own. Give all parts the same position and rotation. Parts with a pivot of their own are listed with their offset in `ASSEMBLY` in `village.py`: the church tower stands 12 m in front of the nave, the mill cap and sails sit on the tower.
- Walls and quays are 4 m long. The quay face looks to -Y with land behind it. The water is at -1.3 m, the bed at -2.6 m. The canal is 6 m wide. The lock head replaces two quays on both banks.
- The cap of the mill turns around Z, the sails around their own Y axis.
- These have no collision on purpose: water, spire, bell, mill cap and sails, ruin rafters, ladder, bicycle, fallen chair, loose sandbags, loose bricks, dirt track, bush, reeds, grass, ivy and leaves. Players and bullets pass through them.
- `Crater` has no boxes. Its own mesh is the collision, so the 0.5 m rim stops players and shots. Lying behind it in the game is not tested yet.
- The ladders are models only. The game's climbing code knows one fixed ladder in Crash, so the first floor of the church tower cannot be reached yet.
- Sandbag walls are about 1 m high. Hedges hide a player and have collision; bullets are not treated differently by the model.

## Files

`masonry.py` cuts walls and roofs with real openings, `finishes.py` makes the textures from noise, and `houses.py`, `landmarks.py`, `farm.py`, `canal.py`, `defences.py`, `props.py` and `nature.py` hold the models. `village.py` joins them. `showcase.py` is a display scene for pictures only. Shared geometry, plaster, metal and wood come from the Crash and Wawa folders.

## Build

With Blender 5.3 on PATH, from the repository root:

```powershell
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/Sluisdorp/verify.py
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/Sluisdorp/studio.py -- export blend
```

The FBX files, textures and `layout.json` go to `CallOfProMod/Saved/Sluisdorp/Export`. Pictures: add `shot=Cafe,Barn@200` (the number turns the camera, `GardenWall!` leaves out the variants) or `scene=all`, with `width=1600 samples=24`.

`verify.py` looks for overlapping surfaces and walks a player-sized shape through the open buildings and over two bridges, stairs included. It approximates a walking player and does not replace a test in Unreal.

## Import into Unreal

Export first and close the editor. Set `$editor` and `$project` as in the [Crash notes](../Crash/README.md#rebuild-in-a-disposable-copy).

```powershell
$script = Join-Path $env:TEMP ("Sluisdorp_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item ArtSource/Environments/Sluisdorp/unreal_import.py -Destination $script
& $editor $project -run=pythonscript "-script=$script" -EnablePlugins=PythonScriptPlugin -unattended -AllowCommandletRendering -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

Check for `SLUISDORP READY`. It creates `/Game/ProMod/Sets/Sluisdorp` and refuses to overwrite an existing set. The 299 packages in `CallOfProMod/Content/ProMod/Sets/Sluisdorp` come from this import. All assets loaded and the triangle counts matched the export. Walking through the set in the game and frame rate are not tested yet.

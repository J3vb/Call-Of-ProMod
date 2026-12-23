# Farmland | loose models for rural maps

115 models of a modern farm and an overgrown village: farmhouses, barns, greenhouses, silos, tractors, fences, hay, a dry stream with bridges, trees, hedges, tall grass and crops. There is no level here. All designs are our own and follow no building or layout of another game. They share the light, palette and build method of [Crash](../Crash/README.md).

Every model, material and texture name starts with `Farmland_`, so a search for that word in the Content Browser finds the whole set. The meshes sit in one folder per group: Houses, Barns, Greenhouses, Silos, Machines, Fences, Hay, Yard, Interior, Ground, Trees, Shrubs, Grass and Crops.

## Placing

- The pivot is on the ground. Buildings and props face -Y in Blender, machines point to -X.
- Buildings you can enter come as separate models with one pivot, for example `Farmland_BarnTimber_Walls`, `_Loft` and `_Roof`. Give all parts the same position. Walls are at least 10 cm thick and floors and roofs are separate, which keeps daylight out.
- Stream and track pieces are 8 m long or a 45 degree bend, and share one cross-section at both ends. The turf edge of a stream piece is at ground level and the bed is about 1.2 m lower, so leave a hole of 6 m wide in the ground. `Farmland_StreamRamp` lets players walk in. `Farmland_GroundTile` is a flat piece of 8 x 8 m.
- 17 models have no collision on purpose, so players and shots pass through: all grass and crops (pumpkins too), the three bushes, `Farmland_IvyPanel` and the thin `Farmland_GardenTools`. Hedges, trees and rocks block.
- Glass is a closed, dusty surface. Broken panes are open.

## Files

- `kit.py` holds the palette and the wall, roof, window, stair and leaf builders, on top of Wawa's `geometry.py`. `materials.py` adds stone, bark, turf, soil, straw, pebble and foil to Wawa's `surfaces.py`. No photos or outside files are used.
- `houses.py`, `barns.py`, `machines.py`, `props.py` and `nature.py` build the models. `catalogue.py` lists them with the preview scenes.
- `Farmland.blend` holds every model with packed textures, marked as assets.

## Build and check

```powershell
python -B ArtSource/Environments/Farmland/verify.py
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/Farmland/studio.py -- export blend
```

`pip install bpy` works in place of Blender: run `studio.py` with that Python. Add `render` for the previews, with `views=barn,trees` for a few. Exports and previews go to `CallOfProMod/Saved/Farmland`.

`verify.py` walks a player of the game's size through the collision boxes: through the doors, up the stairs, over the bridges and down into the stream. It does not judge jumping or real Unreal physics.

## Import into Unreal

Close the editor, run the export above and use the same command as for [Crash](../Crash/README.md#update-the-included-level) with `Farmland/unreal_import.py`. The assets land in `/Game/ProMod/Sets/Farmland`. Check for `FARMLAND READY`. The script stops if that folder already holds assets, so remove the folder first to import again.

The imported packages are included: 115 meshes, 75 materials and 125 textures. They load without errors and the triangle counts match the export. No level uses them yet, and the frame cost of the trees and grass is not measured.

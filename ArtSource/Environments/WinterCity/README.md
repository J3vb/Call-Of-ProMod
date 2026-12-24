# WinterCity | loose models of a shelled city in winter

Our own designs in the look of our Crash: blocks of flats, shops, broken walls, rubble, a tram, obstacles and street furniture under snow. The set is not a map and follows no building, statue or layout of another game. Every model name starts with `WinterCity_`.

- `catalogue.py` lists the models with the camera for their picture.
- `buildings.py`, `walls.py`, `rubble.py`, `defences.py`, `street.py` and `tram.py` build them.
- `masonry.py` holds the tools for broken brick, flaked plaster, torn floors and heaps. `snow.py` holds the snow shapes.
- `textures.py`, `frost.py` and `palette.py` make the surfaces. `frost.py` and `scene.py` are copies from the MijnNoord set, so both winter sets have the same snow.
- `WinterCity.blend` holds every model next to each other, with packed textures. It is a copy of what `export` makes.
- `verify.py` checks size, collision and the routes through the models you can enter. It needs only Python and NumPy.

Buildings and the tram are split into pieces with one shared origin, such as `WinterCity_FlatCorner_WallS`. Place all pieces of a model at the same position. Each piece has its own light data in Unreal, which keeps the rooms from going dark. One tram rail piece is 8 m long.

## Build

```powershell
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/WinterCity/studio.py -- textures
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/WinterCity/studio.py -- export
blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/WinterCity/studio.py -- render label only=TramWreck
```

`textures` must run first. The files go to `CallOfProMod/Saved/WinterCity`: FBX files, textures and `set.json` in `Export`, and `WinterCity.blend` with every model next to each other. The word `label` needs Pillow.

`unreal_import.py` brings the export into `/Game/ProMod/Sets/WinterCity`. Run it like the Crash importer, with the editor closed. The import of 22 December 2026 made the 215 packages in this repository: 65 meshes, 53 materials and 97 textures. They load without errors. The set has not been placed in a level or played yet.

Three pieces of the tram have no collision boxes of their own. The boxes of `WinterCity_TramWreck_Body` cover the roof and the space above the axles, and the snow is only for the eye. So always place the body together with the other pieces.

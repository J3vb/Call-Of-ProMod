# Haven | harbour and industry set

109 loose models to build maps with. There is no level here. Every model starts with `Haven_`, in Unreal `SM_Haven_`. All shapes are our own designs, made in code, in the materials and proportions of our Crash map. They do not follow a building or floor plan from another game. No photos, scans or outside files are used.

| File | Models |
| --- | --- |
| `freight.py` | containers, trucks, trailer, forklift |
| `yard.py` | pallets, crates, reels, stacks, barriers, racks, clutter |
| `quay.py` | quay edge, moorings, rails, jetty, tug, quay crane |
| `plant.py` | tanks, silo, pipes, machines, walkways, lights |
| `buildings.py` | warehouse, shed, office, cabin, gatehouse, pump house, furniture |
| `fences.py` | fences, gates, yard walls, sign |

`kit.py` holds the colours and shared shapes. The kit classes and textures come from `../Wawa` and `../Crash`.

## Putting them together

- Units are metres, ground is at zero, the long side runs along X and the front faces -Y. Vehicles face -X.
- Warehouse, Shed and Office come as separate walls, floor and roof (the office also has an upper floor and stairs). Give all parts of one building the same position. The four `Crane_` parts share a position too; turn House, Boom and Hook together.
- Quay pieces are six metres long, water lies on -Y and the wall goes 3.4 m down. Fence and concrete panels are three metres. Pipe sections are flush on both ends; `Pipes_Riser` goes from the low lines to `Pipes_Bridge`.
- Walkways lie three metres up. The trailer deck is at 1.27 m, for a container on top.
- Players can enter the open and tunnel containers, warehouse, shed, office, site cabin and gatehouse. The pump house is closed. The left warehouse door and the hole in the fence need a crouch.
- `Cone`, `Chair`, `WallLamp`, `Cleat`, `CraneRail_6m` and `Track_6m` have no collision on purpose, so players do not snag on them. Do not use them as cover.
- Water is not part of the set. Ladders need a climb volume in the game, as on Crash.

## Commands, from the repo root

```
python ArtSource/Environments/Haven/verify.py
python ArtSource/Environments/Haven/studio.py -- export blend
python ArtSource/Environments/Haven/studio.py -- shots=all scene=all
```

`verify.py` needs only Python. It checks names, collision, faces of two materials in one plane, and 17 walking routes. `studio.py` needs `pip install bpy` or Blender 5.3 and writes to `CallOfProMod/Saved/Haven`. For Unreal, run `unreal_import.py` with `-ExecutePythonScript` in the full editor after the export. It fills `/Game/ProMod/Sets/Haven` and leaves levels alone.

The imported packages are in `CallOfProMod/Content/ProMod/Sets/Haven`: 109 models, 42 materials and 73 textures. Walking through the buildings and performance have not been tested in the game yet. `scene.py` is a sample for pictures, no playable map.

# Lockyard kit and asset register

![A slate-roofed brick mill and the pedestrian bridge seen from A](mill.png)

The mill is the visual target for the first pass. Look for the clock and stepped gable from the southern approach, then the teal wheel against the red brick. Limestone pier caps, a graduated gauge, iron trusses, copper downpipes, worn paving and a darker waterline give the bridge scale at eye height. The highest detail belongs beyond the play boundary. The open ground around A keeps a crouching player visible.

![Oblique view of the village, canal and loading yard](overview.jpg)

Both images are Blender Cycles renders of the authored geometry. Unreal shares the transforms, palette and kit. Its surface graphs and lighting are independent. The grove, far terrain, flat interiors and other streets remain prototype art. The blockout contains only the gameplay shapes, site markers and water.

## Build with the kit

Source lives in [tools/maps/lockyard](../../../tools/maps/lockyard/). The JSON interchange uses centimetres, centre pivots, full XYZ dimensions and Unreal pitch/yaw/roll in degrees. Only unrotated boxes have collision. Add a named hull before dressing a prop. The offline analyzer, plan, renderer and Unreal placement script all read these dimensions.

| Module | Original work | Reuse contract |
| --- | --- | --- |
| [kit.py](../../../tools/maps/lockyard/kit.py) | Palette and box, cylinder, sphere and rectangle helpers | `block` takes plan corners, height and base. `box` takes a centre and full extents. It is decorative unless `solid=True`. |
| [layout.py](../../../tools/maps/lockyard/layout.py) | Foundations, lock chamber, gatehouses, stair flights, dock, corner returns, open rooms and painted site signs | Compose walls edge to edge. Use `passage` for two doors, beams, roof, shutters and a window. Steps rise in 20 cm increments. Site plates attach to the two cargo cores. |
| [architecture.py](../../../tools/maps/lockyard/architecture.py) | Terrace, shed, factory and mill families | `building` takes a footprint, eave, street face, style and seed. Each sealed building has one blocking hull. `Front` provides local wall panels, windows, doors and dual pitched roofs. |
| [quay.py](../../../tools/maps/lockyard/quay.py) | Iron wheel and paddles, gates, bridge reinforcement, lamps, bollards, crates, poplars, rushes and towpath | Add `bridge` to a matching solid deck and parapets. `crate` dresses an existing box. Trees and water machinery stay outside traversal. Swap lamps, hardware and dressing independently of the hulls for later eras. |
| [surfaces.py](../../../tools/maps/lockyard/surfaces.py) | Shared opaque materials, world-space courses and grain, shallow animated ripple normals | The village uses procedural custom nodes. Flat retains colour, roughness, metallic and emission. No imported texture maps. |
| [render.py](../../../tools/maps/lockyard/render.py) | Offline camera, sky, original procedural weathering, stone courses, wet patches and water | Converts centimetres to metres and negates Y. Cycles uses a 4 mm edge bevel and a soft six-degree sun. The GLB uses flat base colours without the bevel. |

## Reproduce the views

Blender 4.3.2 in background mode was used for these views. The optional GLB is a single review mesh in metres with no collision or gameplay actors. Generate Unreal from the authoring data so that each solid remains editable. Example commands from the repository root with Blender on PATH follow.

```powershell
python -m tools.maps.lockyard --preset village
$dir = 'CallOfProMod/Saved/Lockyard/village'
$render = 'tools/maps/lockyard/render.py'
blender -b --factory-startup --python-exit-code 1 --python $render -- "$dir/scene.json" --eye 815 -1970 355 --target -355 -3620 440 --lens 21 --width 1680 --height 1050 --samples 64 --output "$dir/mill.png"
blender -b --factory-startup --python-exit-code 1 --python $render -- "$dir/scene.json" --eye 1800 6000 17100 --target 0 -160 0 --ortho 16100 --width 1504 --height 1184 --samples 26 --output "$dir/overview.jpg" --glb "$dir/Lockyard.glb"
```

## Provenance

The Call Of ProMod project authored all new shapes, transforms, shaders, signs, drawings and renders for Lockyard. The [MIT notice](../../../LICENSE) applies to these original sources and illustrations. No third-party art, games, reference pixels, model libraries, HDRIs or font binaries were imported. SVG labels resolve a local sans-serif font. The renderer uses Blender as a tool and redistributes no Blender software.

Unreal resolves Cube, Cylinder and Sphere by reference under `/Engine/BasicShapes` and uses the existing project's game mode. Epic supplies these under the [Unreal Engine agreement](../../../LICENSES/UnrealEngine/LICENSE.txt). No modified or copied engine meshes are shipped here. Follow [NOTICE.md](../../../NOTICE.md) for engine-derived content. Keep binary previews and any future approved source packages in Git LFS.

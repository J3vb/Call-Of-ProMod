# Local level reference atlas

Use the [intake sheet](intake.md) to record evidence before choosing modules. Run the atlas on an existing, trusted team scene with packed textures and a matching placement manifest. It measures the current model. A visual match alone cannot verify the dimensions of a source reference.

## Run

From the repository root with Python 3.11+ and Blender 5.3 available, place the private input list under the ignored `CallOfProMod/Saved/` directory and run

```powershell
python -B -m tools.level_reference CallOfProMod/Saved/surveys.json --blender blender
```

Pass a full path instead of `blender` if needed. CPU is the default. Add `--optix` for a supported NVIDIA device. The utility opens each scene in a fresh background process with script auto-execution disabled. Use only trusted inputs. It does not invoke any asset generator or importer. A Git LFS pointer needs the payload in the local cache. The utility checks its size and SHA-256, copies it to temporary storage and leaves the pointer in place.

Each run prints a new directory under `CallOfProMod/Saved/LevelReference/`. Open its `index.html` locally. Compare **Ortho**, **Overlay** and **Plan**, select a camera thumbnail and change the sightline. Follow the links to the full PNG, standalone SVG, measurements and triangle hits. The final index appears only after both scene checks and rendering succeed for every entry. Inspect the individual `blender.log` files on failure. Keep the whole directory private, including logs, captures, geometry data and manifests. Consult [NOTICE.md](../../NOTICE.md) before considering any other use.

## Input list

The following example illustrates the format with arbitrary test values. Paths resolve relative to the list. Use a short source ID without personal paths. Replace the sample facts with measured data.

```json
[
  {
    "name": "Fixture",
    "scene": "Fixture.blend",
    "placement": "layout.json",
    "source": "Fixture.blend",
    "use": "Internal review only. Record author, rights and credits in the intake.",
    "plan": {"center": [0, 0], "pixels": [1440, 960], "ppm": 40, "grid": 5},
    "edge": [[-10,-8], [10,-8], [10,8], [-10,8]],
    "view_pixels": [1280,720],
    "probes": [["Along X", [-4,0,1.64], [4,0,1.64]]],
    "notes": {
      "category": "Calibration",
      "measured": "Model perimeter measured in metres.",
      "estimated": "Surface colour from a single view.",
      "missing": "Reverse view at floor height."
    }
  }
]
```

`placement` accepts a JSON file or the equivalent object. The project layout convention uses the following fields.

| Field | Format |
| --- | --- |
| `assets` | Dictionary by mesh key. Each entry has `group`, ordered material `slots` and `boxes`. Each local box is `[[cx,cy,cz],[width,depth,height],yaw]` with full dimensions. An empty list means no simple collision. Use per-object `source` and `use` for exceptions to the common provenance. |
| `layout` | Instances in source order, each `[key,[x,y,z],yaw]`. Blender mesh data must be named `SM_<key>`. Use unit scale, world transforms, no parents and only Z rotation. |
| `starts` | List of `[x,y,yaw]` in practice start order. No team assignments inferred. |
| `materials` | Dictionary of surface definitions by slot. Include source IDs and any usage limits. |
| `cameras` | Each `[id,[x,y,z],yaw,pitch,horizontalFov]` identifies a matching perspective camera. Names ending in `Plan` are skipped. The atlas creates its own orthographic camera at Z 90 m. |

Use unique ASCII letters, digits, underscores and hyphens for study and camera IDs. Reserve `overhead` for the plan. Use a plain static scene with square pixels, no compositor or sequencer, and a landscape or square frame. Give perspective cameras zero shift and horizontal or auto sensor fit. Blender Euler angles in degrees are `(90 + pitch, 0, yaw - 90)`. Metres use +X east, +Y north and +Z up. Heading starts at +X and increases towards +Y.

## Check the result

- `edge` is the ordered perimeter. Its bounding dimensions should fit inside the frame. `ppm` is native pixels per metre and `grid` is metres per cell. For centre `(cx,cy)`, project each point to `(width/2 + (x-cx)*ppm, height/2 - (y-cy)*ppm)`. Check two independent spans and a third off-axis landmark. Do not calibrate on an elevated roof in a perspective view.
- `plan.labels` optionally lists asset keys to label at their pivots. `plan.limits` marks boundary keys. The `Cover` group displays box top Z. Teal boxes intersect Z 1.64 m and amber boxes end below it. The ground band omits boxes ending at or below 0.10 m and those starting above 1.64 m. Use a separate measured section for upper floors.
- Each probe is a label and two XYZ endpoints. Compare the first yawed box and first evaluated Blender triangle on the same finite segment. The default standing, crouched and prone eyes are 1.64, 1.04 and 0.48 m **above the local floor** in [the character defaults](../../CallOfProMod/Source/CallOfProMod/CallOfProModCharacter.h). Test at least one blocked and one clear segment. Rails, glass and decorative wires can differ from collision. Validate traversal and gameplay independently in PIE when changing a level.
- `survey.json` records the scene hash, object provenance, world boxes, camera poses and ordered rays. Each world box stores placement index, centre XYZ, half extents XYZ and yaw. In `render.json`, `hits[i]` corresponds to `rays[i]`. A null result means no intersection along that segment. The identifiers in the source files remain the authority for material provenance.
- Run `python -B -m unittest tools.level_reference.test_reference -v` for synthetic checks without a scene. The normal repository check discovers the same tests.

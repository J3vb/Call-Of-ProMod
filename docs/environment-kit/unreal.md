# Verify a shared environment kit in Unreal 5.9

This is a local import rehearsal for original team modules. It creates a disposable content-only project in this checkout's ignored `CallOfProMod/Saved/EnvironmentImport/<slot>` folder. Every mesh, material and texture gets one package directly under `/Game/ProMod/Environments/Shared` inside that project. Two temporary arrangements share those assets. No level is saved. The game project, editor preferences and [general asset pipeline](../asset-pipeline/README.md) keep their current settings.

## Reproduce from a clean checkout

Use a trusted Windows checkout, Python 3.11+, Blender 5.3 and an installed UE 5.9 with Python Editor Script Plugin and Editor Scripting Utilities. Run from the repository root. Set `--engine` to the UE installation folder if automatic discovery fails. Run one command at a time and keep the disposable project closed.

1. Generate the small original test delivery once. The script refuses to overwrite an existing export.
2. Run the read-only plan. Review the objects, dimensions, files, rights and source hashes. A declaration requires human verification. Use only a known team export.
3. Substitute the printed `plan_sha256` below. Reuse exactly the same files for the second import. A fresh Blender export can change FBX timestamps and thus its digest.

```powershell
blender --background --factory-startup --python-exit-code 1 --python tools/environment_import/fixture.py
python -m tools.environment_import --input FixtureInput
python -m tools.environment_import --input FixtureInput --slot Fixture --apply REVIEWED_SHA256
python -m tools.environment_import --input FixtureInput --slot Fixture --apply REVIEWED_SHA256 --render
```

Expect 2 meshes, 2 shared materials and 6 textures. The first run creates 10 packages. The second loads 10, verifies their bindings and compares SHA-256 for every package before and after the editor process. Each run checks 4 simple collision boxes and places 4 temporary StaticMeshActors. The off-centre jib support checks handedness. Use `python -m unittest discover -s tools -p test_import.py -v` for portable validation without Blender or UE.

## Use the full library

Generate the original kit with the team's Blender tools when available. Run `blender -b --factory-startup --python-exit-code 1 -P tools/environment_kit/build.py` and verify the result with the same command using `tools/environment_kit/verify.py`. The standalone fixture above works independently.

```powershell
python -m tools.environment_import
python -m tools.environment_import --slot Shared --apply REVIEWED_SHA256
python -m tools.environment_import --slot Shared --apply REVIEWED_SHA256 --render
```

The default delivery is `ArtSource/Environments/Shared/Export/manifest.json`. For a private copy under Saved, use `--input LibraryInput` to read that same relative path below `CallOfProMod/Saved/EnvironmentImport/LibraryInput`. Use a separate output slot. The commandlet refuses changed sources or declarations for existing names. Review a new plan in a fresh slot after an intentional revision.

Each apply prints its private run directory. Review `verified.json` for measured mesh bounds, triangles, slots, collision counts, placements and package hashes. `blocked_at_center_cm` lists which of 48, 104 and 164 cm intersect a simple box along the local Y axis at X = 0. This geometric check does not simulate a player or weapon trace.

`--render` adds an offscreen GPU capture in `preview.png`. The first run may spend several minutes compiling shaders. Inspect both rows and each opening. The default NullRHI pass checks data and skips shader compilation. Test gameplay, traversal and rendering cost separately before level integration.

## Delivery format

Use UTF-8 JSON with version 1, units `cm`, `grid_cm` 10 and nonempty materials and meshes arrays. [The fixture](../../tools/environment_import/fixture.py) is an executable example.

- One `SM_EK_` name per module, matching the FBX stem. Export one visible mesh per file, -Y forward and Z up with applied scale. Blender metres become centimetres through FBX. Legacy FBX import uses unit conversion, uniform scale 1 and scene conversion off. It mirrors X. Use a bottom-centre pivot, nominal dimensions on the grid and separate actual bounds including trim.
- Give solid objects one or more axis-aligned `UBX_<mesh>_00` boxes. List each Blender-space centre and full size in centimetres. The importer checks box dimensions, positions and pivot against the declaration within 0.35 cm. Openings need multiple boxes. A fence with one solid movement box can still show gaps. Review traces separately.
- Reference exact `M_EK_` names from each mesh. Declare linear base colour, roughness and metallic values in [0, 1]. Final surface values come from tiled base colour (sRGB), DirectX normal and packed ORM (linear ambient occlusion, roughness, metallic in RGB). Use flat `T_*.png` names alongside the manifest. Reuse one filename for a shared texture with the same role.
- Each module and surface carries author, origin, license, redistribution, modifications and attribution. Start the author with Call Of ProMod and the source description with Original or Team original. The surface declaration covers its maps. Use `Internal project use only` or `Internal project testing only` for the license and `local-only` for redistribution. Keep generated assets, captures, logs and studies local. See [NOTICE](../../NOTICE.md).

## Recovery and integration

Use only a dedicated local slot. The importer validates the collection in memory before saving newly created packages individually. It compares previously verified files with the slot's `packages.json` before launching Unreal. A failed save can leave a partial collection. Inspect the error log and start in a fresh slot if the contents are uncertain. To discard a trial, remove only its disposable slot after closing it. The source delivery lives separately.

After a separate content review, a level owner can migrate the shared folder and dependencies once through Unreal's Content Browser into an empty matching destination. Inspect source import paths and provenance first. Stop on any existing package conflict. Place references to those shared Static Mesh assets in each layout. Keep replacements, map edits, packaging and distribution decisions separate.

# Asset deliveries

Run from the repository root with Python 3.11 or newer. The portable checks use the standard library. The source teams own their art and must coordinate exclusive access to destination packages.

## Prepare and inspect a delivery

1. Copy [texture.json](texture.json) or [delivery.json](delivery.json) into your delivery folder. Replace **every example credit and license** with verified facts. The examples describe hypothetical original work. No source artwork is bundled.
2. Place the original files at the listed paths. For existing LFS deliveries, use `git lfs pull --include="ArtSource/**"` and verify the source checkout. A manifest records the artist's rights declaration. A human must verify those rights and complete the [project notice](../../NOTICE.md) before committing assets.
3. Generate a plan. The default operation reads the manifest and files, prints JSON to stdout and never launches Unreal. A missing file, LFS pointer or invalid manifest produces errors on stderr and a nonzero exit code.

```powershell
python -m tools.asset_pipeline docs/asset-pipeline/texture.json
python -m tools.asset_pipeline docs/asset-pipeline/delivery.json
```

These examples report missing sources until you supply them. For a self-contained success and failure check, run the following command. The tests generate actual PNG data in a temporary directory, exercise the CLI and simulate the editor API and commandlet receipts.

```powershell
python -m unittest discover -s tools -p test_pipeline.py -v
```

Review each target and dependency, provenance, source SHA-256 and action. The plan orders dependencies before their consumers. Its `plan_sha256` binds the reviewed entries, including source bytes via their hashes. Reordering the assets array does not change it. Dry runs inspect source paths and declarations. The editor checks the actual destination packages at apply time.

## Manifest version 1

Use UTF-8 JSON with exactly `version` (integer `1`) and `assets` (nonempty array). Each asset has these fields.

| Field | Contract |
| --- | --- |
| `source` | Repository-relative path under `ArtSource/Characters`, `ArtSource/Weapons`, `ArtSource/Materials`, `ArtSource/Environments` or `ArtSource/Props`. Use lowercase extensions. |
| `type` | `texture` for PNG, `static_mesh` or `skeletal_mesh` for FBX and GLB 2. |
| `target` | Long Unreal package name such as `/Game/ProMod/Props/Lockyard/SM_Latch`. Omit the file extension and object suffix. |
| `scale` | Positive centimeters per source unit, at most 10000. Use 1 for centimeters, 100 for meters and 1 for every texture. Mesh scale is a review instruction. Account for importer unit conversion exactly once. |
| `references` | Array of exact target names in this delivery. Use `[]` for a leaf. These declare ordering dependencies. No materials, rigs or bindings are generated. |
| `provenance` | Nonempty strings for `author`, `origin`, `license`, `redistribution`, `attribution` and `modifications`. Use `"permitted"` only after checking redistribution rights. Omit private paths and credentials. |

Use slash separators and 1–100 ASCII letters, digits or underscores per directory and filename stem. Keep casing consistent. Windows device names, traversal, links, duplicate JSON keys, duplicate paths or content, dangling references and dependency cycles fail validation. File headers are checked. Inspect geometry, actual units, rig compatibility, image quality and embedded dependencies separately.

## Apply one reviewed texture batch

Use a trusted Windows checkout with a built UE 5.9 editor target and the engine's Python Editor Script Plugin installed. Close all other editors and processes writing to the checkout. Use a short path without spaces. The CLI enables the plugin for its commandlet process. It leaves project settings alone.

Only a `create-or-verify` plan may run. Every item must be a single PNG whose stem exactly matches its target asset name. Potential UDIM names ending in `_1xxx` are review-only. Keep mesh deliveries separate. FBX and GLB imports can create additional packages or require a shared skeleton, so these always require artist review in the editor.

```powershell
# Substitute the 64-character hash from the plan you inspected.
python -m tools.asset_pipeline docs/asset-pipeline/texture.json --apply REVIEWED_SHA256
```

Use `--engine` with the UE 5.9 installation directory if needed. The same `UE_ROOT` convention as [the build runner](../../tools/unreal.py) is supported.

- The CLI and editor recompute the plan before import. Existing targets are checked across the batch. A matching Texture2D with the same `ProModImportV1` metadata digest is skipped as `verified`. This checks the recorded source and settings. It cannot detect subsequent edits to every imported pixel.
- A new import disables replacement and automatic saving. Only a single Texture2D at the requested object path may be saved. Any conflicting target, changed provenance, wrong output or failed save stops the batch. An updated asset needs a new package name or a separate coordinated reimport.
- Expect a zero exit and a fresh receipt containing the reviewed hash and `created` or `verified` for every target. A zero editor exit without a matching receipt fails the CLI. Keep logs private.
- Saves are per package. A late failure can leave completed packages. Inspect `git status --short`, resolve the cause and rerun the same reviewed plan to verify completed imports. For rollback, remove only newly created, unreferenced packages through Unreal Editor after checking ownership.

### UE acceptance check

Use an original disposable PNG and an unused package in an isolated checkout. Review the plan, apply it, reopen the editor and inspect the texture, color space and source import path. Close the editor and repeat the command. Expect `verified` and an unchanged package hash. Change the source and verify the old approval fails and a fresh approval still refuses to replace the first package. Check for unwanted side products before staging. The portable tests do not establish this editor behavior.

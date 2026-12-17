# Contributing

Start with the [Windows setup](README.md) and [rights and provenance](NOTICE.md). Discuss broad design changes in an issue before investing in assets. Keep discussion constructive, explain trade-offs and give reproducible examples. Use the [private reporting guidance](SECURITY.md) for security issues.

## Branches and ownership

1. Sync `main` and branch from it, for example `git switch -c fix/spawn-clearance`. External contributors can use a fork. Keep each pull request focused on one observable outcome.
2. Claim binary paths in the issue or draft PR before editing them. Coordinate a single writer for a level and its external packages. Use LFS locks only where supported and agreed. Keep moves and redirector fixes together in Unreal Editor. Inspect `git status` for `__ExternalActors__` and `__ExternalObjects__`.
3. Keep the LFS filter installed locally. Use lowercase extensions. Before adding a new binary type, extend `.gitattributes` and the asset list in `tools/check.py` together. Review reimport paths for personal data. Record provenance and distribution rights. Keep personal experiments in `Content/Developers`.
4. Stage explicit paths, inspect `git diff --cached --stat`, `git diff --cached --check` and `git lfs status`, then run the checks below. Write a short imperative commit subject that describes the behavior or fix.
5. Open a PR into `main`. Include evidence, risks and rollback steps. Request independent review where available, particularly for multiplayer, CI, permissions, asset rights and saved-data changes. A sole maintainer can merge after checking the diff, resolving conversations and passing the required hosted check.

## Architecture

- Keep runtime code in `CallOfProMod/Source/CallOfProMod`. Follow Unreal naming, reflection and ownership conventions. Prefer focused components and small public interfaces. Guard editor tests and editor-only dependencies so the game target builds independently.
- C++ owns simulation, validation and replicated state. Use Blueprints and data assets for tuning, presentation and content selection. Avoid per-frame work where an event suffices. Separate loadout compatibility from era and map theme.
- Treat client input as a request. Validate authoritative actions on the server. Account for latency, reconciliation and duplicate cosmetic events. Exercise host and remote clients with a server and two players for network changes.
- Keep movement responsive across frame rates. Validate camera, collision, slopes, spawn clearance and input focus when relevant. Compare frame time, memory and bandwidth before and after performance-sensitive changes on the same hardware, resolution, settings and route. Use Unreal Insights for deeper investigation.

## Definition of done

- Acceptance steps work. Fixes include a regression test when practical. Add UE tests under `Source/CallOfProMod/Tests` inside the project, prefix cases with `CallOfProMod.` and register required names in `tools/unreal.py`.
- `python tools/check.py` passes. For Unreal changes, both Win64 targets build and a fresh automation report passes via `python tools/unreal.py`. Record any missing evidence for a trusted maintainer to obtain before merge.
- Exercise affected visible or audible behavior in Play in Editor. Include relevant input, network and performance evidence. Remove private details from samples.
- The diff includes required assets, notices and docs. No unrelated edits, generated output, credentials or missing LFS files. Review findings are addressed and a reviewer can reproduce the result.

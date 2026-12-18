# Verification and GitHub setup

Run these commands at the root after the [initial setup](../README.md). Python uses only the standard library.

| Command | Scope |
| --- | --- |
| `python tools/check.py` | Index paths, LFS filters and pointers, project configuration, required assets and tests, agent definitions and Python tests |
| `python -m unittest discover -s tools -v` | Runner regression tests, including malformed, stale, skipped, missing and failed results, process errors and timeout |
| `python tools/unreal.py` | Build both Win64 Development targets and run headless editor automation |
| `python tools/unreal.py --clean` | Clean both installed-engine project targets via UBT and rebuild without makefile or artifact reads |
| `python tools/unreal.py --tests-only` | Rerun automation against matching, already built editor binaries |
| `git lfs fsck` | Check the local LFS payloads for the committed revision |

Stage new files and attributes before running the fast checks. They use the Git index for paths and pointers and read project settings from disk. CI uses a clean checkout. The hosted check does not download the full LFS payloads. Validate new assets from a fresh LFS checkout before release. If an asset opens as text, check `git lfs status` and run `git lfs pull` before using the editor.

## Unreal results

Close this project's editor and Live Coding. Pass `--engine "D:\Engines\UE_5.9"` to override discovery. The default timeout is 1,200 seconds per command, adjustable with `--timeout`. Each invocation creates a separate directory under `CallOfProMod/Saved/Automation/`. Inspect the target logs, `Editor.log` and `index.json`. Keep raw logs private. They can identify people, paths and machines.

- `CallOfProMod.FirstPerson.StartupMap` checks the startup level, player start, effective game mode, pawn and camera.
- `CallOfProMod.FirstPerson.DesktopInput` checks the character and controller defaults against Enhanced Input bindings for movement, mouse look and jump.
- `CallOfProMod.UI.FrontEnd` starts a single-player PIE session and exercises the menu, navigation, input isolation, player profile, equipment switches, settings and gameplay-only scoreboard. The [rendered run](ui/front-end.md#capture-the-interface) also records eleven images.
- `CallOfProMod.Movement.DesktopKeys` launches a standalone PIE session on the default map, sends simulated key events to the player controller and verifies sprint, focus flush, both leans, crouch, prone, stand and jump. When running it separately, open the default map and stop any existing Play session first.
- `CallOfProMod.Movement.GroundResponse` and `StrafeJump` exercise the speed and steering rules. `PawnIntegration` uses the real Blueprint pawn in a test world to check displacement at 30–240 Hz, saved movement inputs, collision, the camera, jumping and landing. See the [rendered and network playtest route](movement.md#one-minute-playtest).

The runner requires successful processes and a fresh, complete report. A failed, missing, skipped, duplicate or incomplete required case fails the run. Check warnings separately. NullRHI cannot verify graphics, audio or perceived responsiveness. Use PIE and multi-client checks where relevant. These commands do not package a game.

## Public repository

[Checks](../.github/workflows/checks.yml) runs on GitHub-hosted Linux on pushes and pull requests with read-only contents access. Keep the required job name **Repository checks** stable. Pin actions by full commit SHA. Review updates to workflows, checks, permissions, LFS rules and agent instructions especially carefully.

In GitHub settings keep Actions enabled with read-only token defaults, PR approval by Actions disabled and fork workflows unprivileged. Protect `main` for administrators too. Require a PR, zero mandatory approvals for a sole maintainer, resolved conversations, an up-to-date branch and the passing **Repository checks** check from GitHub Actions. Block deletion and force pushes. As maintainers join, require an additional human review and consider code ownership. Enable private vulnerability reporting and secret scanning when available. Run `actionlint` locally after workflow changes.

## Optional trusted Windows CI

Never attach a self-hosted runner to this public repository. The [manual Windows workflow](../.github/workflows/unreal.yml) skips public repositories, forks and unprotected refs. It is never required for a public PR.

To run it later, use a separate **private** mirror containing only vetted revisions. Restrict write and dispatch access to trusted maintainers. Disable forking, exclude unreviewed workflows and protect `main` before syncing. Restrict runner access externally to that private repository and the approved workflow on `refs/heads/main` using [runner group policies](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/manage-access). Workflow conditions alone cannot prevent someone who can change workflows from targeting a runner.

Use an isolated, disposable Windows x64 runner with the `ue-5.9` label, Git LFS, Python on PATH, the licensed engine and toolchain described in the README and `UE_ROOT` set locally. Use no personal credentials. Restrict the `trusted-unreal` environment to protected main with manual approval. Enable repository variable `ENABLE_UE_CI=true` only after isolation and access controls are verified. Dispatch **Trusted Windows build** on that mirror's main. Keep the job disabled if these controls are unavailable. The same full command is available locally.

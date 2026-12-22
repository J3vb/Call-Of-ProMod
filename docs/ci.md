# Verification and GitHub setup

Run these commands at the root after the [initial setup](../README.md). The scripts use Python 3.11+ and the standard library. Run code only from revisions you trust.

| Command | Scope |
| --- | --- |
| `python tools/check.py` | Index paths, LFS filters and pointers, project configuration, required assets and tests, agent definitions and Python tests |
| `python -m unittest discover -s tools -v` | Runner regression tests, including malformed, stale, skipped, missing and failed results, process errors and timeout |
| `python tools/unreal.py` | Build both Win64 Development targets and run headless editor automation |
| `python tools/unreal.py --clean` | Clean both installed-engine project targets via UBT and rebuild without makefile or artifact reads |
| `python tools/unreal.py --tests-only` | Rerun automation against matching, already built editor binaries |
| `python tools/check.py --hydrated` | Also compare every working LFS file's length and SHA-256 with its indexed pointer |
| `python tools/unreal.py --clean --revision <full-sha>` | Check the clean revision, LFS, both fresh builds and all automation, then recheck the revision |
| `git lfs fsck` | Check the local LFS payloads for the committed revision |

Stage new files and attributes before running the fast checks. They use the Git index for paths and pointers and read project settings from disk. CI uses a clean checkout. The hosted jobs inspect pointer bytes without downloading LFS payloads. Validate new assets from a fresh LFS checkout before release. If an asset opens as text, check `git lfs status` and run `git lfs pull` before using the editor.

## Unreal results

Close this project's editor and Live Coding. Pass `--engine "D:\Engines\UE_5.9"` to override discovery. The default timeout is 1,200 seconds per command, adjustable with `--timeout`. Each invocation creates a separate directory under `CallOfProMod/Saved/Automation/`. Inspect the target logs, `Editor.log` and `index.json`. Keep raw logs private. They can identify people, paths and machines.

- `CallOfProMod.FirstPerson.StartupMap` checks the startup level, player start, effective game mode, pawn and camera.
- `CallOfProMod.FirstPerson.DesktopInput` checks the character and controller defaults against Enhanced Input bindings for movement, mouse look and jump.
- `CallOfProMod.UI.FrontEnd` starts a single-player PIE session and exercises the menu, navigation, input isolation, player profile, equipment switches, settings and gameplay-only scoreboard. The [rendered run](ui/front-end.md#capture-the-interface) also records eleven images.
- `CallOfProMod.Movement.DesktopKeys` launches a standalone PIE session on the default map, sends simulated key events to the player controller and verifies sprint, focus flush, both leans, crouch, prone, stand and jump. When running it separately, open the default map and stop any existing Play session first.
- `CallOfProMod.Movement.GroundResponse` and `StrafeJump` exercise the speed and steering rules. `PawnIntegration` uses the real Blueprint pawn in a test world to check displacement at 30–240 Hz, saved movement inputs, collision, the camera, jumping and landing. `MatchMotion` and `MatchPawn` do the same for the [ProMod movement](movement.md#promod-matches): speeds, tap to sprint, stamina, jump height, landing and the measured drop. `Mantle` climbs onto, over and away from test blocks. `Crash.Mantle` swings over a wall with a listen server, the owning client and an observer. See the [rendered and network playtest route](movement.md#one-minute-playtest).
- `CallOfProMod.UI.LevelSelection`, `Settings` and `TrainingSettings` exercise solo map transitions and options. `Equipment.FieldPractice`, `Wawa.Court`, `Wawa.FieldPractice`, `Crash.FieldPractice`, `Crash.Arsenal` and `Crash.Traversal` exercise the playable maps and practice equipment.

The runner requires successful processes and a fresh, complete report. A failed, missing, skipped, duplicate or incomplete required case fails the run. Check warnings separately. NullRHI cannot verify graphics, audio or perceived responsiveness. Use PIE and multi-client checks where relevant. These commands do not package a game.

## Public checks

[Checks](../.github/workflows/checks.yml) runs on every pull request, merge group and push to `main` on GitHub-hosted Ubuntu and Windows. A branch without a pull request has no hosted run. A newer commit in a pull request cancels the run of the older one. Each test job has read-only contents access, pinned checkout, no persisted credentials and no secrets. Reproduce an Ubuntu job with `python3 tools/check.py --group GROUP` on Linux with Git and a C++17 compiler named `c++`.

| Group | Required evidence |
| --- | --- |
| `rules` | Safe indexed paths, config, Enhanced Input, maps, agents and project files. When GameVersion.txt or its build dependency is present, validate the full four-part ASCII version against the index. Reserve a unique increasing fourth field for each distributed build. |
| `assets` | Exact Git LFS filters and pointers, playable maps, weapons and preview art, asset pipeline tests and the Crash source collision route including ten starts and room for the case at both sites |
| `match` | Compile and run MatchRulesTests with warnings as errors, including 3,432 score paths |
| `ui` | Compile and run HUD, match integration and preview, parse the three SVG modes |
| `automation` | Compare tracked Unreal declarations against `REQUIRED_TESTS` in both directions |
| `tools` | Compile Python sources and run remaining discovered tests, including automation report failures, gate and status regressions |
| `launcher` | Build and run the offline .NET 8 launcher tests with WPF on Windows, including assertion counts and fresh captures |

Keep static project test names under `Source/CallOfProMod/Tests/*.cpp` in the project. Register new names in [tools/unreal.py](../tools/unreal.py) in the same change. The scanner rejects duplicates, missing names and unsupported declarations. Only Unreal can verify preprocessor conditions and actual execution. Extend the scanner and report checks together before introducing dynamic cases.

Each hosted test group rejects missing mandatory cases, skips, expected failures and incomplete results. The default local command keeps platform skips visible on Windows, where the Linux match harness and symlink test can skip. Run `actionlint` after workflow edits. The **Repository checks** job has no checkout and always examines the seven direct results. Only seven explicit successes pass. Keep the job name unique across workflows. Add new required jobs to both the dependency list and the verdict, update the gate regression tests and exercise a failing case.

### Windows launcher

Run the separate launcher job from the repository root with Git LFS, Python and the .NET 8 SDK on Windows x64.

```powershell
git lfs pull --include="CallOfProMod/Resources/FrontEnd/Lockyard.png,CallOfProMod/Resources/FrontEnd/Wordmark.png"
python tools/ci/launcher.py
```

Only these two images are hydrated on the hosted Windows runner using public LFS access. The app build checks their hashes. The [helper](../tools/ci/launcher.py) selects an installed 8.0 SDK with a temporary global.json, builds Launcher/Tests in Release and runs Tests.dll from the repository root. Both processes must succeed. The helper requires at least 76 matching assertion lines and checks the timestamps, PNG dimensions, chunk checksums and presence of image data and an end marker for ten offscreen captures in `Launcher/out/checks`. Review captures locally for visual quality. CI uploads no screenshots or binaries.

The [suite](../Launcher/Tests/Program.cs) exercises English and Dutch UI states, verified updates, interruption, offline play requests, backups, repair, rollback and package rejection with temporary data, a disposable signing key and simulated GitHub responses. It intercepts process starts. [Delivery cases](../Launcher/Tests/DeliveryTests.cs) cover dropped connections, cleanup of old builds, the runtime check and signing with a temporary key. Live downloads, production signing, an actual installation and launching a packaged game remain untested. No Unreal engine or private runner is involved.

## Verify protection on GitHub

From a trusted checkout with an authorized GitHub CLI, use these read-only commands. Keep administrative credentials off CI workers.

```powershell
python tools/ci/audit.py
gh api repos/J3vb/Call-Of-ProMod/rules/branches/main
gh api repos/J3vb/Call-Of-ProMod/rulesets
gh api repos/J3vb/Call-Of-ProMod/actions/permissions/fork-pr-contributor-approval
```

- Retain classic branch protection on `main` for administrators too. Require PRs, resolved conversations, up-to-date branches and **Repository checks** specifically from GitHub Actions (app 15368). Keep force pushes, deletion, bypass allowances, write defaults and Actions PR approval disabled. Preserve any additional required checks. Check inherited rulesets, exceptions and runner group access separately. Keep fork jobs unprivileged and enable private vulnerability reporting and secret scanning when available.
- Zero required approvals accommodates a sole maintainer. App binding alone cannot distinguish two workflows from GitHub Actions. Review the entire diff, particularly workflow triggers, duplicate job names, scripts, build rules, agents and LFS changes. Require code owner review, stale approval dismissal and last-push review when enough maintainers are available. Where supported, enforce the reviewed workflow from a separately protected source via an organization ruleset. A modified workflow can weaken its own verdict.
- On a disposable PR after deployment, confirm that a broken assertion, a skipped dependency and a cancelled run each block the merge. Verify a new push and a base update invalidate earlier evidence. Rebase or merge the current base and check the new SHA. Never substitute an old green push run, skip/neutral result, administrator override or a same-named check from another app. Review the PR's actual required checks before merging. See [GitHub's required check behavior](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks) and [branch protection](https://docs.github.com/en/rest/branches/branch-protection).

## Activate trusted Unreal verification separately

**Inactive by default.** The hosted Windows launcher job cannot satisfy Unreal verification. Leave **Repository checks** required throughout. Only add the separate **Unreal Win64** commit status after proving the whole route below. Keeping the status independent prevents a skipped Windows job or an edit to public workflow logic from satisfying it.

1. Never attach a self-hosted runner to the public repository. Use a separate private, non-fork mirror with protected `main` holding the reviewed [manual workflow](../.github/workflows/unreal.yml) and [status code](../tools/ci/ue_status.py). Restrict write, tag creation and dispatch access to trusted maintainers. Disable forking, automatic sync and unreviewed workflows. Protect `reviewed/*` tags against replacement or deletion. Respect [distribution limits](../NOTICE.md) before transferring any revision or LFS object.
2. Restrict a [runner group](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/manage-access) externally to that private repo and only `.github/workflows/unreal.yml@refs/heads/main`. Use a new disposable Windows x64 VM per job, isolated from personal files, production networks, shared writable caches and credentials. Provide the `ue-5.9` label, Git LFS, PowerShell 7, Python, the licensed installed engine, `UE_ROOT` and the [toolchain](../README.md). Restrict the `trusted-unreal` environment to protected main with mandatory manual review. Give it no secrets. Keep the workflow disabled if isolation, environment approvals or external access restrictions are unavailable.
3. For **future private setup only**, use a dedicated GitHub App installed solely on `J3vb/Call-Of-ProMod` with pull requests read and commit statuses write. Restrict the private mirror's separate `ue-status` environment to protected main. Scope `UE_APP_CLIENT_ID` and `UE_APP_PRIVATE_KEY` to that environment. Only hosted controller jobs mint [short-lived installation tokens](https://github.com/actions/create-github-app-token). They read protected controller code and never check out the candidate. Keep keys out of both source trees, public settings and the Windows worker. Set private repository variables `UE_MIRROR` to the exact private owner/repo and `ENABLE_UE_CI=true` last.
4. Use the PR checks box and the commands below to identify the exact SHA GitHub evaluates. Normally use the current PR head. If GitHub evaluates the test merge, review and build that exact merge SHA. Never copy a status between them. Review all candidate code including the verifier, workflows, Python imports, plugins and build hooks before mirroring. Only after approval, transfer the reviewed commit and its LFS objects under the immutable private tag `reviewed/<40-lowercase-hex-sha>`. Never import an unchecked fork ref. Dispatch **Trusted Windows build** on private `main` with the public PR number and that SHA. Verify both inputs and the protected tag before approving the Windows environment.
5. The hosted controller verifies the open PR and posts `pending`. The worker checks the tag before executing code. The verifier checks HEAD, clean index and working tree, LFS integrity, both clean Win64 Development builds and a new complete report. A separate hosted job rechecks the live PR and publishes [success](https://docs.github.com/en/rest/commits/statuses) only for a successful worker with the matching verified SHA. Failure or missing evidence produces failure or leaves a pending check. Cancellation or an API outage can leave a pending or absent status. Inspect the latest status and dispatch afresh after recovery. Old job reruns are disabled. Keep merges paused until the new run is verified, especially if a dispatch failed before posting pending.
6. Prove a good and a broken revision, changed head, stale tag, cancellation and unavailable worker on controlled PRs. Verify the app, SHA and merge behavior. Once ready, select **Unreal Win64** from that specific app as an additional required check within seven days of a successful run. Run `python tools/ci/audit.py --unreal-app-id <numeric-app-id>` and verify both requirements block independently. Never use an unrestricted source or a workflow dispatch job name as a substitute. When changing verification policy, refresh open PRs with new commits to avoid reusing earlier results. If the verifier goes offline after activation, pause merges and restore it.

```powershell
$repo = 'J3vb/Call-Of-ProMod'
$pr = Read-Host 'PR number'
gh api "repos/$repo/pulls/$pr" --jq '{state,head:.head.sha,base:.base.sha,merge_commit_sha,mergeable}'
$sha = Read-Host 'Exact SHA under review'
gh api "repos/$repo/commits/$sha/check-runs" --jq '.check_runs[] | {name,head_sha,conclusion,source:.app.id,html_url}'
gh api "repos/$repo/commits/$sha/status" --jq '{sha,statuses:[.statuses[]|{context,state,updated_at,source:.creator.login}]}'
gh pr checks $pr --repo $repo --required
```

## Remaining playability checks

Use [rendered PIE](ui/front-end.md#capture-the-interface) for visible changes. For multiplayer changes, verify spawn sight lines and play with a server and two clients under latency and packet loss. Record the final score and restart behavior. Before any distribution inspect the cooked maps, dependencies and staged preview images against [NOTICE.md](../NOTICE.md). CI does not authorize distribution or validate a packaged launch.

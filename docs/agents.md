# Working with Codex agents

Open the repository root in a local Codex client. Review [the role files](../.codex/agents/) and [project rules](../AGENTS.md) before trusting the checkout. Start a fresh session after changing agent definitions. Request specific roles by name and give each a scope and a way to verify the result. A normal delegated task consumes model usage. CI runs without Codex.

## Route a task

| Role | Assign when | Ask for |
| --- | --- | --- |
| `integration_lead` | Several systems or shared files change | Interfaces, owners, integration order and final checks |
| `movement` | Character, camera or input changes | Control response, jump and landing at different frame rates |
| `weapons` | Equipment or firing rules change | Ammo, reload and switching edge cases independent of era |
| `netcode` | State crosses a client/server boundary | Authority, prediction, corrections and a two-client test |
| `levels` | A map, spawn or route changes | Clearance, traversal and every affected external package |
| `technical_art` | Models, animation, materials or lighting change | Import provenance, first-person alignment and rendering cost |
| `audio` | An event or sound asset changes | Listener checks, attenuation and duplicate playback |
| `ui_ux` | HUD, menus or input focus change | Keyboard and controller flow, scaling and readability |
| `performance` | A bottleneck is suspected | Matched measurements, frame times and trace locations |
| `qa` | An invariant or regression needs coverage | A reproducible case, assertions and a fresh test report |
| `build_ci` | Builds, LFS, test tooling or CI change | Local reproduction and a failing-path check |
| `independent_review` | The integrated diff is ready | Read-only findings with severity, location and reproduction |

## Share a checkout safely

1. The parent records the initial Git status and defines the smallest useful assignments. Use parallel readers freely. Give writers disjoint files. Reserve a map, its external actor and object packages, and dependent binary edits together. Route overlapping changes through a single writer.
2. Each writer reports changed paths, dependencies and checks. Hand off unexpected overlap to the parent. Leave the staging area, commits and any user edits to the integrator.
3. Wait for writes to finish. One owner runs `python tools/check.py` and, with Unreal Editor closed on the Windows build machine, `python tools/unreal.py`. Avoid simultaneous editor, automation and build jobs in the same checkout. Record manual checks for graphics, sound or networking where needed.
4. Have a separate reviewer inspect the resulting diff and evidence. Resolve or record findings before the human merge decision.

Example requests for the parent session

> Spawn movement and qa as read-only researchers. Trace IA_Jump from IMC_Default to the character, and separately identify what DesktopInput actually proves. Wait for both, then propose one missing test with file references. Leave the checkout unchanged.

> Delegate a timeout regression test to build_ci, editing only tools/test_unreal.py. Ask qa to inspect the coverage of tools/unreal.py without editing it. Wait for both results, run the fast checks once, then ask independent_review to inspect the diff.

## Verify discovery locally

In PowerShell 7 from the repository root, this checks the role list that Codex CLI exposes to the model. It uses the local debug renderer, starts no model turn and prints only names. Keep the full prompt private. The output structure is version-specific and was checked with Codex CLI 0.169.0.

```powershell
$promptJson = codex debug prompt-input | ConvertFrom-Json -AsHashtable -Depth 100
$spawn = $promptJson.tools.tools | Where-Object name -eq 'spawn_agent'
$roles = $spawn.parameters.properties.agent_type.description
foreach ($file in Get-ChildItem .codex/agents/*.toml) {
    $name = $file.BaseName
    if ($roles -notmatch "(?m)^${name}: ") { throw "Role missing: $name" }
    $name
}
```

Expect twelve names. If a role is missing, verify the current directory, project trust and whether the client supports custom agents. Check that the filename matches the TOML `name`, then retry in a fresh CLI session. The project leaves global settings, models and thread limits alone. See the [OpenAI subagent guide](https://developers.openai.com/codex/subagents/) and [configuration reference](https://developers.openai.com/codex/config-reference/).

**Review permissions** are inherited from the parent session. The reviewer has explicit no-write instructions and disables apps, plugins and permission requests. For filesystem enforcement, start a separate parent with `codex --sandbox read-only --ask-for-approval never` and request `independent_review` there. Keep any external connectors restricted separately.

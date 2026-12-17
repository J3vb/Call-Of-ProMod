# Lockyard verification

## Offline evidence

The geometry checks require Python 3.11+ and use the standard library. Run `python -m unittest discover -s tools/maps/lockyard -t tools -v` or the repository's `python tools/check.py`. Regenerate the plan after an intentional layout change with `python -m tools.maps.lockyard`, then copy `CallOfProMod/Saved/Lockyard/blockout/plan.svg` to this directory. The plan regression compares it with a fresh export.

- All ten starts connect to A, B and Mid. All three presets give identical route reports and plans. The ground graph contains 63,598 reachable samples from Mid. Routes remain connected when the bridge and both outside dock stair flights are removed. A separate constrained search crosses Customs and Office through their actual doors.
- The eight-way 25 cm grid requires orthogonal clearance on diagonals. It expands solid boxes by 36 cm, requires 196 cm headroom and accepts rises up to 35 cm. Only one usable floor per XY column is supported. Never add a walkable upper storey without extending the solver. It samples a conservative square around a standing capsule and treats all axis-aligned solid boxes as opaque.
- Each team's five starts supply 45 eye positions at three stances and left, centred and right lean. All 2,025 opposing pairs are occluded. The opening rush calculation instead uses standing eyes on every reachable grid point. Multi-source Dijkstra finds earliest arrival from either team. The earliest visible pair minimises the later arrival and permits one side to wait. A box can reject a whole pair of sectors when it blocks every pair of bounding corners.
- Horizontal times assume one acceleration from rest, then constant speed. At route length `d` above the acceleration distance, seconds equal `d / v + v / (2a)`. The model omits turn costs, diagonal sprint restrictions, network effects, surface friction, lean during traversal, jump peeks and other players. Confirm the [published estimates](README.md#movement-and-timing) against real movement.
- Independent layout review identified a line between both sites and two narrow collision gaps. The Ward return now blocks the view. Removing it exposes 8 of 25 centre/corner standing sightlines. All 25 are blocked with it present. West Skip now meets the Bake Wall, and the hopper meets the canopy post. The first iteration's central-slot A lead fell from 3.74 to 1.90 seconds after shifting the crossing 7 m west. The earliest defender still has time to hold the bridge. Test a split through Ward before adding cover.

## Windows and multiplayer acceptance

These checks remain open. Linux authoring and Blender rendering cannot establish PIE feel, shader compilation, frame times or network performance.

1. With the editor closed, run `python tools/unreal.py`. Confirm both Win64 targets and the existing startup tests. [Generate the three levels](README.md#generate-a-level-on-windows) one by one. The generator should end with a verified save for each. Check the log for shader warnings and reopen the saved levels from the Content Browser. Confirm **World Settings** inherits the project default game mode.
2. Select **Player Collision**. Check continuous seams at the lock, quay, doors and all stair risers in both directions. Use **Play From Here** around each tagged start and verify the spawn alternatives, floor contact and absence of an opposing silhouette. Walk the seven routes on the plan without jumping. Record five runs per route including the turn to each endpoint. Keep a template baseline separate from results with movement integrated.
3. On a build with movement enabled, check 30, 60, 144 and 240 Hz. Try either lean at the customs sill, crouch behind the pier, go prone at the pump, and stand up below both door lintels. Try a sprint strafe at each skip and the two jumps onto the dock. Check the actual jump apex, including boosts near the 106 cm bridge rails and 112 cm quay walls. Water has no gameplay floor. Treat any escape, stuck capsule, one-way step or view through a solid as a defect.
4. Use **Play As Client**, dedicated server and two players. Alternate host-side and remote observations at the gates, Ward, bridge and kiln. Check that collision, stances and exposure agree, including under latency. Run a second session with ten players when team selection is available. Swap sides after ten rounds, log first contact, untraded bridge deaths, A/B entry and rotation times and any failed spawns. Compare fastest slot advantage with the offline model. Do not infer win rates from these timings.
5. Check daylight against crouched silhouettes and egress from both interiors at the lowest and highest supported settings. Confirm all signs and objective plates read from both approaches. Return to the original map and check that its startup and inputs are unchanged.

## Performance targets and measurement

Initial budgets for a 144 Hz competitive pass at native 1920 × 1080 on Win64 Development DX12, SM6, VSync off. These are provisional targets. Record the exact CPU, GPU, driver, RAM, build, FOV, resolution scale and quality groups before comparing results. Benchmark all presets on the same machine and route. No UE measurements were made in the authoring environment.

| Metric | Proposed budget | Evidence to collect |
| --- | --- | --- |
| Frame time | p95 ≤ 6.94 ms, p99 ≤ 8.33 ms | 30 s warmup, three 60 s runs from West Gate to A via Bridge, then Mid, B, East Gate |
| Game, draw and GPU | p95 ≤ 3, 4 and 6 ms respectively | `stat unit`, Unreal Insights and `ProfileGPU`. These stages overlap. |
| Draw calls | ≤ 1,000 per frame including environment shadows | `stat RHI`, `stat SceneRendering` from bridge, square and canopy |
| Map texture residency | ≤ 128 MiB of added streaming textures | `stat streaming` and `memreport -full` before and after the same route |
| Materials | ≤ 32 shared opaque surfaces, no stacked translucency | Shader Complexity and compiled stats on SM6. Compare Village and Flat. |

The full source emits 3,514 mesh actors in 40 shape/material combinations and 25 materials. The blockout emits 253 box actors and 17 materials. Both use 125 collision boxes. These source counts are independent of draw calls. There are no imported texture samples. The nine procedural shader graphs add arithmetic and the water uses the active reflection method. Check shader permutations and material cost in Unreal.

- Start competitive testing with the blockout and low shadow, reflection and post-process scalability. Try Flat next at the same settings. Compare Village with Flat using the same camera path before raising lighting quality. Use session-only scalability changes. The generator does not change global renderer configuration.
- Inspect visibility around gatehouses and lane returns with `stat InitViews` and visualise occluded primitives. If CPU submission dominates, instance repeated trim by material and street section. Keep blockers separate. Check far facades and poplars for projected size and overdraw before authoring LODs. A single compact non-partitioned level has no generated HLODs.
- Keep Nanite off the simple source shapes. Revisit on higher-poly architecture only if the GPU trace shows geometry pressure. The project already requests Lumen and virtual shadow maps. Compare GI/reflection quality groups and `r.Shadow.Virtual.Enable` independently on the same route after warmup. Watch dark rooms, water highlights, shadow cache invalidation and player contrast. Retain the costlier path only if measurements and visibility justify it.

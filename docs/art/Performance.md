# Field performance budgets

These are source limits for the first art pass. Actual Unreal frame time, draw calls, vertex splitting, cooked memory and automatic reduction still need a Windows capture. The art set has no measured FPS claim.

## Reproduce the counts

Hydrate the LFS files or rebuild the sources. From the repository root run

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/budget.py
```

The check opens four Blender files, counts triangulated meshes, bones, vertex influences and material slots, then prices all 64 choices of five independently selected outfit modules and one weapon. Use its peak totals when changing the models. The heaviest mix can exceed either complete outfit.

| LOD0 component | Triangle cap | Skeletal meshes | Material slots | Rig bones | Weights per vertex |
| --- | ---: | ---: | ---: | ---: | ---: |
| Owner arms and gloves | 18,000 | 1 | 1 | 64 | 4 |
| World operator including arms | 40,000 | 5 | 5 | 64 shared | 4 |
| Alder | 17,000 | 1 | 1 | 8 | 1 |
| Kestrel | 23,000 | 1 | 1 | 8 | 1 |
| First person with weapon | 41,000 | 2 | 2 | 64 + 8 | — |
| Third person with weapon | 63,000 | 6 | 6 | 64 + 8 | — |

The current peak measured in Blender is 36,524 triangles for the local arms with Kestrel. The heaviest world combination uses the Modern body, helmet, vest and arms, Heritage gear and Kestrel at 59,082 triangles. With 15 world operators at this peak plus the local view, the meshes total 922,754 triangles. Both clip sets use the same meshes. Budget a separate local pose evaluation and measure animation memory after Unreal compression.

The operator budget reserves nearly half the triangles for the closest surfaces in first person. Keep a single opaque section per module and share pose evaluation through Leader Pose where possible. Each visible module still submits geometry. Verify bone palettes and section splits on the target RHI.

## Scaling in Unreal

Keep owner arms and sights at LOD0. Generate world LODs in the Skeletal Mesh Editor using the reduction tool. These starting values use Unreal screen size for the whole character. Synchronize its modules and weapon to the same LOD, since independent bounds can switch small pieces too early.

| World LOD | Switch down below screen size | Target fraction of LOD0 | Equipped triangle cap |
| --- | ---: | ---: | ---: |
| 0 | — | 100% | 63,000 |
| 1 | 0.40 | 50% | 31,500 |
| 2 | 0.18 | 20% | 12,600 |
| 3 | 0.08 | 8% | 5,040 |

Use hysteresis and inspect transitions in motion. Preserve trim borders, the helmet outline, hand contact, muzzle and socket bones. Check prone and reload silhouettes from both sides. If the reducer breaks thin parts, simplify those details in a world-only copy before accepting the LOD. Retain the same collision and simulation timing across quality levels.

With one owner and 15 visible remote operators, LOD0 caps imply 986,000 triangles and 92 nominal opaque base-pass draws. Two near, five mid and eight far operators at LODs 0, 1 and 2 bring the estimate to 425,300 triangles at the same section count. Shadow, depth, velocity and extra owner-world passes add cost. Check actual draws before considering a merged world mesh.

Use one shared BC, normal and ORM texture set across all instances. At 16 bytes per 4×4 block per map, the full mip chains fit within 65 MiB at 4096² or 17 MiB at 2048² including block rounding. These are BC7/BC5 estimates before allocator overhead. Verify platform compression and residency with `ListTextures` and `stat streaming`. Cap the top mip at 2048 in the low device profile and inspect distant trim bleed.

## Measurement plan

Compare the template baseline and the integrated art on the same recorded CPU, GPU, RAM, driver and engine revision. Use Win64 Development, DX12, 1920×1080 at 100% resolution, fixed quality preset, VSync and frame cap off. Record FOV and shadow settings. Warm shaders and streaming for 60 seconds on `Lvl_FirstPerson`. Repeat the same 30-second camera path three times with 1, 8, 16 and 32 visible characters in a local test scene. Include ADS, movement, both reloads and synchronized LOD changes.

Capture Unreal Insights CPU, GPU and frame tracks plus `stat unit`, `stat RHI` and `stat anim`. Keep traces outside the repository. Record sample counts, median, p95 and p99 milliseconds by game thread, render thread and GPU. Count frames above 6.94 ms (144 Hz) and 4.17 ms (240 Hz), and compare hitch locations. Treat these as whole-frame targets. Investigate pose work, section submissions and GPU material cost separately before tuning.

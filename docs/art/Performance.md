# Field performance budgets

These are source limits for the first art pass. Actual Unreal frame time, draw calls, vertex splitting, cooked memory and automatic reduction still need a Windows capture. The art set has no measured FPS claim.

## Reproduce the counts

Hydrate the LFS files or rebuild the sources. From the repository root run

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/budget.py
```

The check opens every Blender master and imports the LOD1 meshes. It counts triangles, bones, vertex influences and material slots for each complete outfit with each weapon at both detail levels. The game loads all five modules from one outfit, so mixes of outfits are not counted.

| Component | Near cap | LOD1 cap | Meshes / slots | Rig bones | Weights per vertex |
| --- | ---: | ---: | ---: | ---: | ---: |
| Arms and gloves | 20,000 | 18,000 | 1 / 1 | 64 | 4 |
| Complete operator | 53,000 | 40,000 | 5 / 5 | 64 shared | 4 |
| Alder | 17,000 | 17,000 | 1 / 1 | 8 | 1 |
| Kestrel | 23,000 | 23,000 | 1 / 1 | 8 | 1 |
| Owner arms with weapon | 41,000 | — | 2 / 2 | 64 + 8 | — |
| World operator with weapon | 73,000 | 63,000 | 6 / 6 | 64 + 8 | — |

The new close meshes spend additional geometry on clothing folds, the head and sleeves. Peak owner geometry is 38,176 triangles, against 36,524 for the first set. The peak world loadout rises from 59,082 to 72,778, just under its limit. Each baked outfit adds 16 MiB of textures to the 64 MiB shared atlas and each extra class head 4 MiB, so a match with two teams and all heads needs about 116 MiB. Every class wears one headgear module, so the count uses the heaviest one. The supplied LOD1 keeps the previous 63,000 equipped limit. A full-size weapon is included in both world counts.

| Measured triangles | Near | LOD1 |
| --- | ---: | ---: |
| Modern, including arms and heaviest headgear | 52,274 | 37,632 |
| Heritage, including arms and heaviest headgear | 48,404 | 34,846 |
| Peak world loadout with Kestrel | 72,778 | 58,136 |
| Owner at full detail plus 15 remote operators at the indicated level | 1,129,846 | 910,216 |

Keep one opaque section per module and share pose evaluation through Leader Pose where possible. Each visible module still submits geometry. Budget a separate local pose evaluation. Verify bone palettes, section splits and compressed animation memory on the target RHI.

## Scaling in Unreal

Keep owner arms and sights at LOD0. [Import the supplied levels](Import.md#world-detail-levels) on each world module. All levels of a baked outfit are thinned from the near mesh and share its texture set. For a competitive preset, try LOD1 as the nearest world level and keep the full-detail owner view.

LOD2 and LOD3 are thinned from LOD1 to about 14,700 and 4,900 triangles per operator. Use the Skeletal Mesh Editor reduction tool for LOD4. The following screen sizes are starting points for the whole character. Synchronize body and attachments. Map both first world levels to the full weapon mesh, then reduce the weapon too. Independent bounds can switch small pieces too early.

| World LOD | Switch down below screen size | Source | Equipped triangle cap |
| --- | ---: | --- | ---: |
| 0 | — | Supplied, close | 73,000 |
| 1 | 0.65 | Supplied, gameplay | 63,000 |
| 2 | 0.40 | Supplied, weapon by editor | 31,500 |
| 3 | 0.18 | Supplied, weapon by editor | 12,600 |
| 4 | 0.08 | Editor target | 5,040 |

Use hysteresis and inspect transitions in motion. Preserve trim borders, the helmet outline, hand contact, muzzle and socket bones. Check prone and reload silhouettes from both sides. Retain the same collision and simulation timing across quality levels.

With one owner and 15 visible remote operators, the LOD0 caps imply 1,136,000 triangles and 92 nominal opaque base-pass draws. Two near, five mid and eight far operators at levels 1, 2 and 3 bring the cap to 425,300 triangles at the same section count. Shadow, depth, velocity and extra owner-world passes add cost. Check actual draws before considering a merged world mesh.

Use one shared BC, normal and ORM texture set across all instances. At 16 bytes per 4×4 block per map, the full mip chains fit within 65 MiB at 4096² or 17 MiB at 2048² including block rounding. These are BC7/BC5 estimates before allocator overhead. Verify platform compression and residency with `ListTextures` and `stat streaming`. Cap the top mip at 2048 in the low device profile and inspect distant trim bleed.

## Measurement plan

Compare the template baseline and the integrated art on the same recorded CPU, GPU, RAM, driver and engine revision. Use Win64 Development, DX12, 1920×1080 at 100% resolution, fixed quality preset, VSync and frame cap off. Record FOV and shadow settings. Warm shaders and streaming for 60 seconds on `Lvl_FirstPerson`. Repeat the same 30-second camera path three times with 1, 8, 16 and 32 visible characters in a local test scene. Include ADS, movement, both reloads and synchronized LOD changes.

Capture Unreal Insights CPU, GPU and frame tracks plus `stat unit`, `stat RHI` and `stat anim`. Keep traces outside the repository. Record sample counts, median, p95 and p99 milliseconds by game thread, render thread and GPU. Count frames above 6.94 ms (144 Hz) and 4.17 ms (240 Hz), and compare hitch locations. Treat these as whole-frame targets. Investigate pose work, section submissions and GPU material cost separately before tuning.

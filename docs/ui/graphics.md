# Picture effects

**Graphics** has four switches beside the quality groups. `UI/PictureOptions.cpp` holds them.

| Row | Without a saved choice | Preset | Engine variables |
| --- | --- | --- | --- |
| Ambient Occlusion | on from Medium | off on Low | `r.Lumen.ScreenProbeGather.ShortRangeAO`, `r.AmbientOcclusionLevels` |
| Fog and Light Rays | on from High shadows | off on Low and Medium | `r.VolumetricFog`, `r.LightShaftQuality` |
| Motion Blur | off | unchanged | `r.MotionBlurQuality`, amount on the player's camera |
| Depth of Field | off | unchanged | `r.DepthOfFieldQuality`, focus on the player's camera |

Blur is off by default because it hides movement, which matters in a competitive shooter. Depth of field blurs only the weapon while aiming and stays off behind a scope. Fog needs a map whose height fog component has volumetric fog on. Without it the map keeps its plain height fog.

The choices are saved in the `CallOfProMod.Picture` section of GameUserSettings.ini. The game sets the variables from code, above the quality groups. A value typed in the console wins, so `-ExecCmds` works for measurements.

## Cost

GPU time saved by switching one effect off, measured on 2026-12-23 on an RTX 4080 SUPER at 5120x1440 on High, from one place on Crash, three rounds. The frame takes about 10 ms there.

| Effect | Saved |
| --- | ---: |
| Ambient occlusion up close | 0.23 ms |
| Volumetric fog | 0.21 ms |
| Motion blur, while turning | 0.1 to 0.3 ms |
| Depth of field, while aiming | 0.33 ms |

## Ray tracing has no row

In a test on the same day hardware rays in Lumen left the room at bombsite A on Crash almost black, also with `r.Lumen.ScreenProbeGather.HardwareRayTracing 0`. Epic lists a [similar problem](https://issues.unrealengine.com/issue/UE-265798), marked Won't Fix. Ray traced shadows alone (`r.RayTracing.Shadows 1`) kept the light right, but cost 1.16 ms, changed hardly anything visible, and the engine marks them as deprecated.

# KITE 07 objective case

`AObjectiveCase` in [ObjectiveCase.h](../../CallOfProMod/Source/CallOfProMod/Objective/ObjectiveCase.h) is a local visual actor. There is no input, collision, replication, scoring, hold timer or countdown simulation. A server-owned mode can publish its state through the existing match snapshot path. On each rendering client, including the listen host, spawn one instance at the objective, sample the presentation from the current snapshot and destroy the instance when leaving the site. Skip dedicated servers.

## Placement

Use a unit-scale transform at the ground contact point under the centre of the shell. Local +X points from the operator toward the hinge, +Y goes right, +Z goes up. The handle extends to X = -17.1 cm. Allow about 42 cm across the case, 24 cm behind the pivot and 31 cm above it when open. Keep the operator side clear for the incoming sleeve. The actor never moves its root.

```cpp
#include "Objective/ObjectiveCase.h"

// Once per site on the rendering client. Keep a weak reference between updates.
auto* Case = World->SpawnActor<AObjectiveCase>(SiteGround, FRotator(0, OperatorYaw, 0));
if (Case)
{
    Case->SetPresentation(HoldFraction, bDefusing, bArmed);
    Case->SetRemainingSeconds(SecondsFromMatch);
}
```

| Presentation | Progress | bDefusing | bArmed |
| --- | ---: | --- | --- |
| Rest, cancelled plant or round reset | 0 | false | false |
| Plant hold | 0 < p < 1 | false | false |
| Active, including cancelled defuse | 0 | false | true |
| Defuse hold | 0 < p < 1 | true | true |
| Confirmed safe | 1 | true | false |

Sample progress each visual frame during the local hold. Repeated samples hold the same pose. The two joints flex during travel and the finger settles on a depressed pad at each beat. At 100% the hand withdraws. The caller must supply the confirmed flags. A completed plant sample alone cannot arm the case. A remaining time of zero cannot resolve the round. The optional time is rounded up to whole seconds and capped at 99:59. Pass a negative value to hide it. Reset clears it.

Only send the interactive samples to the operator. Other viewers can use the resting, active and safe rows. The caller owns camera transitions, hiding normal first-person equipment, preventing overlapping hands and restoring the controls on cancellation. For the demo framing, look from local (-54, -11, 53) at (1, 0, 12) with 60 degrees horizontal FOV at 3:2. Frame wider for other aspect ratios to keep the lid and handle visible.

## On the back of the carrier

Other players see the case on the back of the carrier. It hangs on the chest bone, so it follows walking, crouching and crawling. The backs of the outfits differ by up to 15 cm, so every row of [FieldFaction.cpp](../../CallOfProMod/Source/CallOfProMod/Equipment/FieldFaction.cpp) has its own place: height above the feet, depth behind the body and how far the top leans forward. After changing an outfit, run `python tools/art/case_fit.py` in Blender or with the bpy package. It moves the soldiers through their clips and fails when the case sinks in or floats by more than 1.6 cm.

## PIE verification

Run `python tools/check.py` and `python tools/unreal.py` from the repository root. Check for `PASS CallOfProMod.Objective.Case` in the output. The suite discovers the test by prefix. The following PowerShell command captures 13 checkpoints in an isolated standalone PIE session on Training. Set `UE_ROOT` to the UE 5.9 installation for this shell and close this checkout's editor first.

```powershell
$project = (Resolve-Path 'CallOfProMod/CallOfProMod.uproject').Path
$out = Join-Path (Split-Path $project) 'Saved/ObjectiveCase'
$run = Join-Path $out ("Report-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" $project -unattended -NoSound -NoSplash -RenderOffscreen -NoP4 -NoLiveCoding -CaseScreens "-AbsLog=$run/Editor.log" "-ReportExportPath=$run" '-ExecCmds=t.MaxFPS 60,Automation RunTests CallOfProMod.Objective.Case;Quit'
```

Check the finger over the first pad, clearance between presses, the interrupted plant returning to the closed case, the reversed gesture, interrupted defuse returning to ARMED, the green SAFE readout and final reset. Check both the screen and front lamps. The demo only spawns temporary actors in PIE.

For a reproducible movie replace `-CaseScreens` with `-CaseReel` and choose a new report directory. This steps the actor at 24 frames per second, independently of capture latency. The normal and still-image runs use the real PIE tick. To encode the rendered frames locally with FFmpeg, run the following command with a fresh output filename.

```powershell
ffmpeg -framerate 24 -i "$out/Frames/%04d.png" -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "$out/Case.mp4"
```

## Source and rights

The Call Of ProMod project authored the original fictional case, glove, glyphs, motions and materials with Codex. The original source and models are available under the [MIT license](../../LICENSE) with its copyright and permission notice. [Epic terms](../../NOTICE.md) continue to apply to the engine and engine content, including the default white texture used by the panel material. No reference game assets, external fonts or motion data were used.

The six static meshes and three materials in `/Game/ProMod/Objectives/Case` ship with the actor. Source generation is optional. To reproduce them in an empty destination, run Blender 5.3 in background from the repository root with `--factory-startup --python-exit-code 1 --python ArtSource/Objectives/Case/case.py`. The transient FBXs go to `CallOfProMod/Saved/ObjectiveCase/Export`. Run the following command using a built editor. The generator refuses to replace existing packages.

```powershell
$script = (Resolve-Path 'ArtSource/Objectives/Case/import_case.py').Path.Replace('\','/')
& "$env:UE_ROOT/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" $project -run=pythonscript "-script=$script" -EnablePlugins=PythonScriptPlugin -AllowCommandletRendering -RenderOffscreen -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding "-AbsLog=$out/CaseImport.log"
```

# Level reference intake

Copy this sheet to a private working folder. Complete one per study. Keep unapproved inputs, measurements and derivatives local. A missing view remains an open item. Record it before making a design assumption.

- **Study ID / owner / date / revision** ______
- **Question to answer and intended use** ______
- **Scope excluded from this pass** ______
- **Origin / axes / units / grid / floor datum** ______

## Evidence register

Assign one ID per image, scene, plan, script or material. Keep source files unchanged. Mark a fact **measured** only for the specific model, frame or document that supports it. Mark inferred geometry **estimated** and give a range or **unknown**. A local render cannot establish a missing external view.

| ID | Author / source / date / revision or hash | Approved use / attribution / restrictions | Fact / confidence / uncertainty |
| --- | --- | --- | --- |
| | | | |

## Required views

| Capture | Record | Evidence ID or missing angle and impact |
| --- | --- | --- |
| Vertical orthographic plan and minimap per floor | North, perimeter, footprint, starts, origin, scale bar, two nonparallel measured spans and a third control point | |
| Opposite approaches to every junction, objective area and start | Camera XYZ, yaw, pitch, horizontal FOV, aspect, stance, near and far anchors | |
| Crossfire in both directions | Observer, target, floor Z, eye offset, first visual hit, first collision hit and remaining blind zone | |
| Every level change | Side elevation, looking up and down, landing, tread and headroom measurements, roof edge | |
| Repeated object and material | Front, back, profile, top, base, joint, human scale, neutral light close-up, source slot and tiling | |
| Concealed surfaces and limits | Reverse shots behind cover, inside thresholds, exterior silhouette and playable boundary | |

Record the scale calculation, residual at the independent control point, accepted tolerance and reason. Describe any crop or perspective correction. Keep an unmodified original. If the scale cannot be verified, label the plan estimated.

## Object decisions

Use **existing** for a verified asset in its approved context, **adapt** for an authorised original needing a change, **new** for a missing independent design and **hold** for unresolved provenance. Assign an owner to each gap. Keep separate rows when the same visible object needs different collision or material settings.

| Object ID / quantity / decision | Evidence and missing view | Size XYZ / pivot / grid / snap face | Slots / source and rights per material | Collision / sightline / traversal | Author / source / use / credit / limits | Owner / next check |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |

## Handoff

- Archive the local input IDs, model revision, [atlas](README.md) run folder, measured heights and sightline results.
- List unresolved views in priority order with the decision each would change. Separate confirmed findings from estimates.
- Send only the approved object briefs to the art and level owners. Record independent review, missing runtime checks and rights decisions before any reuse.

# Alder | Optional Field optic

[Reference comparison](References.md) · [Blender master](../../../ArtSource/Weapons/AlderScope/AlderScope.blend) · [Static FBX](../../../ArtSource/Weapons/AlderScope/SM_AlderScope.fbx) · [Delivery manifest](../../../ArtSource/Weapons/AlderScope/delivery.json)

![Front three-quarter, rear, both profiles, Alder assembly, both Field kits and two first-person renders](AlderScope.png)

The raked hood, angled front support and paired brass inlays give the new accessory its own silhouette. The cool steel reflects the Modern kit. Amber glass and narrow brass bands pick up the Heritage goggles and the Alder's walnut finish. Both operators use the same prop. The existing Alder, its open sights and all active loadouts are unchanged.

## Review cameras

[Ready view, Heritage](AlderReady.png) · [Sight picture, Modern](AlderADS.png)

The two 1920 × 1080 renders use a procedural waterfront built for this study. The background layers are staged separately for wide and close framing. Only the ADS render projects a second camera pass and original reticle onto the rear face. The exported faces are opaque amber. The prop contains no optic simulation, scene, camera, reticle or animation.

The Field first-person camera looks along +X from (9, 0, 164). Frame 8 of the ADS clip aligns the open sights at local Z 12. The Blender preview translates the arms, Alder and scope together by −3.2 Z so the new visual axis at local Z 15.2 passes through (46, 0, 164). The ready study uses the idle pose lowered by 3.4 units. These are review poses. Runtime alignment, animation clearance and rendering remain open.

## Source and export checks

The mesh uses the Alder grip origin, +X forward, +Z up and one centimetre per game unit. Its bounding box spans **36.749 × 6.340 × 10.765** game units along X, Y and Z. The editable source has five named selection groups. UV0 stacks inset trim islands on the existing Field atlas. Base color uses sRGB. Normal and packed occlusion, roughness and metallic maps use linear data. The FBX carries a single untextured `MI_Field` slot.

| Blender 5.3 source measurements | Triangles | [Field cap](../Performance.md) |
| --- | ---: | ---: |
| Scope, 1,270 vertices | 2,372 | 2,396 available |
| Scoped Alder | 16,976 | 17,000 |
| Heritage arms / full operator with scoped Alder | 36,108 / 60,764 | 41,000 / 73,000 |
| Modern arms / full operator with scoped Alder | 36,380 / 66,324 | 41,000 / 73,000 |

The separate accessory adds one opaque section. Estimated owner and world sections rise from 2 and 6 to 3 and 7 respectively. It adds no bones or texture maps. These are source counts. Unreal draw calls, LODs, frame cost and cooked memory remain unmeasured.

Reopened the master and imported the FBX into an empty Blender scene. Both passed the manifold, winding, triangle, trim, normal, origin and lens-centre checks. Positions, indices, UVs and corner normals matched within 0.0001. The rest-pose overlap test found both feet touching only fixed Alder geometry. The master resolved all three 4096² textures. The delivery dry run returned `review-only`.

## Reproduce

Use a hydrated LFS checkout, including the three Field maps, Alder and both Field character masters. Run at repository root with Blender 5.3, the FBX add-on and Cycles. The sheet uses Python 3.12 with Pillow 12.3 and the Windows fonts Consolas Bold and Segoe UI Bold. No font files ship here.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/alderscope/verify_scope.py
python -m tools.asset_pipeline ArtSource/Weapons/AlderScope/delivery.json
blender -b --factory-startup --python-exit-code 1 -P tools/art/alderscope/render.py
python tools/art/alderscope/sheet.py
```

Append `-- gpu` to the render command for OptiX. The render passes stay under the script's ignored cache directory. The sheet command writes the three review PNGs. To regenerate the master and FBX from scratch, run the following command first. It replaces both files. Save any manual edits separately.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/alderscope/model.py
```

## Future Unreal review

1. Follow [Field conversion settings](../Import.md) for a separate static mesh in `/Game/ProMod/Weapons/Field` at uniform scale 1. Disable collision, texture and material creation. Assign the existing `MI_Field_Hardware` instance.
2. In an isolated variant, align the accessory with the Alder component's grip space. Check the static and skeletal imports agree on forward and up. The authored vertices already include the height offset.
3. Review both outfits in PIE before enabling a variant. Check the owner's camera, moving hand and world silhouette throughout blends, reload and stance changes. A scoped view needs its own presentation work. Keep the baseline open-sight variant available.

## Provenance

The Call Of ProMod Character & Weapon Art Team authored the accessory, scripts, preview scenery and renders with Codex for the Field collection. These use the existing [Field notice](../../../NOTICE.md#field-collection) and [repository license](../../../LICENSE). Retain the copyright and permission notice on redistribution. The study reuses the project's own Field meshes, atlas, poses and procedural dusk backdrop. External materials appear only as links in the reference notes. No external media or local map studies are included.

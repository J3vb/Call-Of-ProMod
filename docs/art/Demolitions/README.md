# Osprey · Demolitions

![Osprey three-quarter, left, rear, right and two first-person views](Osprey.png)

A fictional pump shotgun in the Field collection. The lower silhouette stays broad beyond the support glove. A split sight, pairs of brass accents and three short upper panels give the player a visual reference when the stock falls out of view. See the [angle comparison and source links](References.md).

[Editable Blender master](../../../ArtSource/Weapons/Demolitions/Osprey.blend) · [Skeletal FBX](../../../ArtSource/Weapons/Demolitions/SKM_Osprey.fbx) · [Idle camera](FirstPerson.png) · [Aimed camera](Sight.png)

## Asset and measurements

| Check | Blender 5.3.0 result |
| --- | --- |
| Local bounding box X × Y × Z | 87.634 × 5.540 × 20.900 game units at 1 cm per unit |
| Skeletal mesh | 8,204 vertices, 15,276 triangles, 1 opaque section, 1 FieldTrim UV channel |
| Rig | 8 bones, 1 influence per vertex, no clips |
| [Field budgets](../Performance.md) | 35,276 triangles including the full 20,000 arm allowance, below 41,000. World upper bounds of 65,276 near and 55,276 at LOD1 use the full weapon. |
| FBX 7400 round trip | Maximum position change 0.0000052 cm, maximum UV change 0.00000000, minimum normal dot 0.9999997. Matching rest transforms, connectivity and weights. |
| Material | Existing Field BC, tangent normal and packed ORM maps. No additional texture allocation requested. |

The verifier passed with relative LFS references and again with the decoded textures in the local preview tree. The full-resolution Cycles views use the same mesh and atlas as the master. The two perspective studies use the original Field Modern arms, the corrected `weapon_r` attachment, a 70° horizontal field of view and 5 cm near clip. Idle uses frame 1 and ADS uses frame 8. The yard, lighting and depth of field are Blender presentation elements. No map, loadout, animation or game file changes are included.

## Reproduce from the repository root

Use Blender 5.3.0 with Cycles and the FBX extension. Hydrate the Osprey files, `ArtSource/Materials/T_Field_*.png` and `ArtSource/Characters/FieldModern.blend` with Git LFS. Build and render can also read these dependencies from the local LFS cache. They mirror the inputs to the ignored `tools/art/demolitions/.work/` folder to preserve relative paths. For direct editing in Blender, use hydrated textures. Edit the linked islands of the bound mesh or change the [procedural source](../../../tools/art/demolitions/osprey.py). Rebuilding overwrites the local master and export.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/demolitions/build_osprey.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/demolitions/verify_osprey.py
python -m tools.asset_pipeline docs/art/Demolitions/delivery.json
blender -b --factory-startup --python-exit-code 1 -P tools/art/demolitions/render.py
python tools/art/demolitions/sheet.py
```

The last step uses Python 3.12 with Pillow 12.3 and the installed Windows Bahnschrift font. No font files ship with the art. The verifier reopens the master, then imports the FBX into an empty scene. It checks mesh integrity, trim gutters, weights, pivots, normals and the 21,000 triangle allowance. For unhydrated texture pointers it reports reference-only checks. The build and render steps require decoded atlas maps.

## Integration handoff

The [delivery plan](delivery.json) is review-only. For a future manual import follow the [Field import settings](../Import.md#manual-import) in a separate preview actor.

1. Import the skeletal FBX at scale 1 in `/Game/ProMod/Weapons/Demolitions` with its own skeleton, retained normals and UV0. Keep all bones. Disable animation, texture, material and physics asset creation.
2. Assign `MI_Field_Hardware` to the single `MI_Field` slot with white vertex color. Keep the existing normal map settings. Check the grip origin, +X forward, +Z up and the bounds above.
3. Snap to the [corrected Field socket](../Import.md#assembly-and-acceptance). The `pump` control carries the foregrip. The static `support_l` marks its rest contact. Future motion needs a paired hand track. Do not assign a rifle reload.
4. Validate near clipping, sight alignment, shoulder and glove contact in owner and world views, then test animated transitions in PIE before connecting gameplay. No Unreal import, performance measurement or live playtest is claimed.

## Provenance

Call Of ProMod contributors authored the original prop, generator and review scenery with Codex. The rig follows the project conventions and uses the existing Field atlas, sky shader and posed Field arms. The review sheet and camera views are rendered from these sources. The [existing Field notice](../../../NOTICE.md#field-collection) and [repository license](../../../LICENSE) apply. Retain the copyright and permission notice when redistributing. No external reference pixels, geometry, branding or map studies are included.

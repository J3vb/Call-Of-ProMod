# Shrike | Spec Ops

[Design study and sources](References.md) · [Blender master](../../../ArtSource/Weapons/SpecOps/Shrike.blend) · [Skeletal FBX](../../../ArtSource/Weapons/SpecOps/SKM_Shrike.fbx) · [Review manifest](../../../ArtSource/Weapons/SpecOps/delivery.json)

![Shrike from three quarters, both sides, the rear and the player's view](Shrike.png)

Shrike is a compact automatic exterior prop for the Field collection. Its
undercut stock, enclosed nose and curved magazine give it a shorter, deeper
profile than Kestrel. Two pale tabs frame an open center in first person.
The orange marks on the rear slope echo the forward band. The single
opaque PBR material uses the existing Field base color, normal and packed
ORM atlas with linear `FieldWear` tints. No additional texture maps are needed.

[First person](FirstPerson.png) and [aim](Aim.png) are 1920 × 1080 Cycles
renders with the FieldModern arms and a 70° horizontal camera. The loading
court is original render scenery only. Both views use the project's authored
poses, at Idle frame 1 and ADS frame 8 respectively.

![Same orthographic scale and grip position for Shrike and Kestrel](Profiles.png)

## Measured in Blender 5.3

| Check | Result | [Field budget](../Performance.md) |
| --- | ---: | ---: |
| Bounds X × Y × Z in game units | 62.14 × 7.33 × 27.97 | 1 unit = 1 cm |
| Mesh vertices / triangles | 9,444 / 17,356 | 21,000 triangles allocated here |
| Skeletal meshes / material slots | 1 / 1 | 1 / 1 |
| Bones / influences per vertex | 7 / 1 | 8 / 1 |
| Owner with FieldModern arms | 36,760 triangles | 41,000 |
| World with FieldModern at LOD0 | 66,704 triangles | 73,000 |

Kestrel spans 81 units along X. Shrike is about 23% shorter. Counts are
source geometry before any engine splits or reductions. The local 21,000
allocation reserves the full 20,000 arm allowance.

## Reproduce from the repository root

Use Blender 5.3 and hydrate the LFS files for this delivery, the three
`ArtSource/Materials/T_Field_*.png` maps, `ArtSource/Characters/FieldModern.blend`
and `ArtSource/Weapons/Kestrel.blend`. The first two commands only inspect
the delivered source and export.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/specops/deliver.py -- verify-only
python -m tools.asset_pipeline ArtSource/Weapons/SpecOps/delivery.json
```

The Blender check reopens the master, then imports the FBX into an empty
centimeter scene. It checks manifold winding, split normals, positions,
triangle indices, UV0 and its atlas gutters, vertex colors, rigid weights,
hierarchy, pivots, bind transforms, map paths and color spaces. The shipped
FBX round trip passed with a minimum corner normal dot product of 0.9999997.
The manifest produced one review-only item.

The following commands **overwrite the generated model, export and renders**.
Preserve any hand edits separately. Run the scripts in order. The middle
command accepts `-- gpu` for an OptiX session. Studio intermediates stay
under the ignored `tools/art/specops/proof/` directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/specops/deliver.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/specops/render.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/specops/sheet.py
```

## Handoff for a future game change

1. Review the [Field import settings](../Import.md). Import this FBX manually
   in `/Game/ProMod/Weapons/SpecOps` with its own skeleton, scale 1, scene
   and unit conversion on, Force Front XAxis off, imported normals and
   computed MikkTSpace tangents. Disable automatic material, texture,
   animation and physics asset creation.
2. Set **Vertex Color Import Option** to **Replace** for Shrike. Assign
   `MI_Field_Hardware` to the single `MI_Field` slot. Check the blue-green
   coating, orange band and neutral steel in the skeletal mesh preview.
3. Attach the grip origin to `weapon_r` with +X forward. Preserve the
   `support_l`, `sight` and `muzzle` bones. The Blender aim test puts the
   sight on the camera axis at (46, 0, 164). Check both hands, shoulder,
   camera clearance and world alignment in PIE before enabling the asset.
   Author and validate dedicated handling and reload tracks separately.

This delivery contains no Unreal packages, game logic, loadout changes or
runtime measurements. Undoing the delivery only removes the three Spec Ops
source, tool and documentation directories.

## Provenance

The Call Of ProMod Character & Weapon Art Team authored the Shrike mesh,
material treatment, scripts, demonstration scenery and renders with Codex.
The project Field rig, atlas, Kestrel and FieldModern are used under the
[existing Field collection terms](../../../NOTICE.md#field-collection).
The same project [MIT notice](../../../LICENSE) applies to these original
contributions. Retain the copyright and permission notice on redistribution.
The reference links are for visual research. No external images, branding,
game assets or extracted data are included.

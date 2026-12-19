# Harrier · Field heavy sidearm

![Harrier profiles, rear view, two quarter views and Field first-person views](Harrier.png)

[Research and sources](References.md) · [Studio render](Hero.png) ·
[Ready](FirstPerson.png) · [Sight picture](Sight.png) ·
[Blender source](../../../ArtSource/Weapons/Sidearm/Harrier.blend) ·
[FBX](../../../ArtSource/Weapons/Sidearm/SKM_Harrier.fbx)

Harrier is a fictional secondary-slot prop. A broad, curved grip supports
a low, tapered upper silhouette. Two small sand accents repeat on the
grip and flank. The dark heel keeps the bright rear dots legible above
the glove. The front is closed. All shells are exterior artwork.
The Blender studies show the existing Field right glove at its original
scale in a procedural yard at 70° horizontal field of view.
The yard and glove exist only in the render scene.

## Source and export checks

| Blender 5.3 measurement | Result |
| --- | --- |
| Bounds in game units (length × width × height) | 26.203 × 4.531 × 17.290 |
| LOD0 | 13,636 triangles, 8,078 source vertices |
| Mesh and material | 1 skinned mesh, 1 opaque slot, shared Field BC, N and ORM atlas |
| Rig | 7 bones, 1 weight per vertex, 1 root at the grip |
| Reopened master to clean FBX import | Maximum position error below 0.000002 game units, minimum corner normal dot above 0.99999 |

One game unit represents one centimetre. The comparison uses the
[Alder budget](../Performance.md) of 17,000 triangles, eight bones and
one section as a conservative target. No extra texture payload is needed.
The three existing 4096² maps are linked by relative paths. Repeated
UV0 trim cells and intersecting closed decorative shells are intentional.
The source is one triangulated mesh. Select linked islands in Edit Mode
or edit the profiles in the [generator](../../../tools/art/sidearm/harrier.py).

Run at the repository root with Git LFS content available for the source,
export and `ArtSource/Materials/T_Field_*.png`. The first two commands
validate the supplied files without rebuilding them.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/sidearm/check_export.py
python -m tools.asset_pipeline docs/art/Sidearm/delivery.json
```

The check reopens the master, decodes the atlas, checks shell contact,
manifold edges, triangle areas and UV gutters, then compares bind matrices, vertex positions,
indices, UVs, weights and corner normals after FBX import. The
[delivery manifest](delivery.json) plans a review-only skeletal mesh.

To rebuild, run these commands in order. The generator replaces both source
and export. Save any manual edits separately first. The sheet uses Pillow
and Windows system fonts Segoe UI Black, Bahnschrift and Consolas.
The render script accepts `-- optix` on a compatible GPU and defaults to CPU.
Intermediate views stay in the ignored `tools/art/sidearm/proof/` directory.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/sidearm/harrier.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/sidearm/check_export.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/sidearm/render.py
python tools/art/sidearm/sheet.py
```

## Future Unreal integration

1. Follow [Field manual import](../Import.md#manual-import) for the single
   FBX in this subfolder. Use a new skeleton, unit scale, imported normals
   and computed tangents. Disable automatic material, texture, animation
   and physics asset creation. Check one root, +X forward and Z up.
2. Assign the existing `/Game/ProMod/Materials/Weapons/Field/MI_Field_Hardware`
   to the `MI_Field` slot. The grip origin aligns to `weapon_r`.
   Use the sidearm's own `sight` marker 9 units above the origin.
   The rifle pose assumes 12 units. Author an offset for the lower
   sight line and check the dedicated `support_l`, `magazine` and
   `muzzle` locations. The preview places the glove independently.
3. Author and test pistol-specific hand poses, transitions and animations
   before enabling a slot. Check both player and world views, clipping,
   material response and reduction in Unreal. No clips, Unreal packages,
   loadout bindings, game performance measurements or runtime tests are
   included here.

## Provenance

The Call Of ProMod Character & Weapon Art Team authored the Harrier model,
rig, generator and renders procedurally with Codex for publication as part
of Call Of ProMod. The [existing Field notice](../../../NOTICE.md#field-collection)
and [MIT license](../../../LICENSE) cover the existing Field atlas, operator
art and independent project scripts. Retain the copyright and permission
notice when redistributing that material.

The new Harrier mesh, rig, FBX and renders are supplied for publication
with this project. This delivery grants no additional reuse license for
the new artwork. Further permissions are for the owner to decide. The
linked reference images, font files, Blender and Pillow are excluded.
The sheet contains rasterized labels. No external image files or
template assets are part of the delivery.

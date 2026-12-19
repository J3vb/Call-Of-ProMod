# Foundry modular street kit

Open [Foundry.blend](../../ArtSource/Environments/Shared/Library/Foundry.blend) in Blender 5.3 with Git LFS files hydrated. In the Asset Browser choose **Current File**. For other scenes, use the [Library directory](../../ArtSource/Environments/Shared/Library) as the asset library root, keeping `blender_assets.cats.txt` next to the file. Browse **Foundry** by Bays, Street, Fixtures or Finishes. Drag the marked assets, since the catalogue scene uses scaled display copies.

Choose **Link** to keep source changes, or **Append (Reuse Data)** to work locally. To start with editable transforms and shared mesh data, open [Examples.blend](../../ArtSource/Environments/Shared/Examples.blend) and duplicate an instance with **Alt+D**. Keep its relative path to the library intact. Switch scenes between Kiosk and Loading. The display bases, studio floors, sun and cameras stay out of the game exports.

![The nine Foundry modules and their nominal dimensions in centimetres](../../ArtSource/Environments/Shared/Previews/Catalogue.png)

## Placement and object register

Blender uses metres, +Z up and front towards −Y. Every asset pivot sits at the bottom centre of its visual bounds. Use the **10 cm grid** for structural anchors, quarter turns for corners and the nominal column below for snapping. Trim can project beyond the joint. Dimensions below are X × Y × Z in centimetres. Every row uses the **team original** terms below and the matching key in [modules.py](../../tools/environment_kit/modules.py).

| Asset | Nominal | Visual bounds | Tris | Simple collision and intended use |
| --- | --- | --- | ---: | --- |
| SM_EK_Wall | 240 × 30 × 320 | 240 × 38.326 × 320 | 1,364 | One solid box. The upper grille is decorative. |
| SM_EK_Door | 240 × 30 × 320 | 240 × 38 × 320 | 1,896 | Two sides and header leave a 140 × 230 passage. |
| SM_EK_Window | 240 × 30 × 320 | 240 × 46 × 320 | 4,756 | Four boxes. The opening runs from 90 to 206 above the floor, 140 wide. |
| SM_EK_Corner | 40 × 40 × 320 | 41 × 43 × 320 | 864 | One solid four-way junction or end post. |
| SM_EK_Roof | 240 × 240 × 20 | Same | 616 | One box below the standing seams. |
| SM_EK_Walk | 240 × 120 × 20 | Same | 1,364 | One slab including the kerb and drain. |
| SM_EK_Fence | 240 × 30 × 200 | 240 × 28 × 200 | 1,832 | A single movement box spans the visually open pickets. |
| SM_EK_Canopy | 240 × 100 × 60 | Same | 1,564 | One hood box. Decorative supports project below it. |
| SM_EK_Service | 80 × 30 × 150 | 78 × 30 × 150 | 1,660 | One cabinet box. Dial and lower conduits are decorative. |

Start with a wall at the origin. Put a doorway at X = 2.40 m. A corner post fits at X = 3.80 m. Add a return wall at (3.80, 1.40, 0) rotated 90° about Z. Put a walk strip at Z = −0.20 m to meet the threshold. A second wall course starts at Z = 3.20 m. For fixtures measure from the plaster face. The cabinet centre sits 30 cm from the wall centreline. The hood needs a 65 cm offset, a half-grid adjustment. Allow room for the lintel and trim.

| Kiosk, one storey | Loading, stacked booth and yard |
| --- | --- |
| ![Low kiosk with serving hatch](../../ArtSource/Environments/Shared/Previews/Kiosk.png) | ![Two-storey lookout and recessed loading apron](../../ArtSource/Environments/Shared/Previews/Loading.png) |
| 22 linked placements | 37 linked placements |

## Finishes and source terms

The Call Of ProMod Environment Team authored all nine meshes, six finishes, examples and previews procedurally with Codex for this project. The shapes, painted markings and surface noise are original. No map files, reference pixels, templates or third-party models enter the build. **Team original** means reuse and modification for this project. Retain the team credit and source records. This register makes no grant for external redistribution. Keep generated interchange files local. See [NOTICE](../../NOTICE.md) for the scope of the repository licence on scripts.

Each finish uses the same team original terms. [surfaces.py](../../tools/environment_kit/surfaces.py) defines the swatches and synthesises seamless maps at 512 texels per metre. The two plaster finishes repeat over 2 m. The other four repeat over 1 m.

| Asset | Generator key | Use |
| --- | --- | --- |
| M_EK_Lime | Lime | Warm limewash with rain streaks and pores |
| M_EK_Dado | Dado | Blue-green paint over worn plaster |
| M_EK_Stone | Stone | Cast concrete and paving |
| M_EK_Iron | Iron | Dark painted rails and trim |
| M_EK_Ocher | Ocher | Chipped high-visibility enamel |
| M_EK_Zinc | Zinc | Galvanised roof and fittings |

## Build and verify

Run from the repository root with Blender 5.3 on PATH. The first command rewrites the local `ArtSource/Environments/Shared/Export` files from the generation scripts. The second imports each FBX in isolation, checks transforms, positions, box dimensions, slots and triangle UVs, then compares the results with the packed library and opens both example scenes.

```powershell
blender -b --factory-startup --python-exit-code 1 -P tools/environment_kit/build.py
blender -b --factory-startup --python-exit-code 1 -P tools/environment_kit/verify.py
```

For intentional source changes, run the following in a disposable checkout. It **replaces** the library, catalogue, examples, renders and exports. Keep manual edits separately. Run the verifier again. No user preferences are saved.

```powershell
blender -b --factory-startup --python-exit-code 1 -P tools/environment_kit/studio.py
```

`Export/manifest.json` version 1 records the author, source, terms, changes, attribution, material file names, nominal and measured dimensions, triangles, use and exact box centres and sizes. The manifest uses centimetres in Blender axes. The FBX files carry the metre-to-centimetre conversion. Use import scale 1, authored `UBX_SM_EK_*_NN` boxes and stable slot names. Keep automatic collision generation off. The separate PNGs carry full sRGB base colour, DirectX tangent normals and linear red occlusion, green roughness, blue metallic. Blender flips normal green in the shader. Avoid a second flip in Unreal.

These are static meshes with a tiling UV channel for dynamic lighting. Bake users need a separate non-overlapping lightmap channel. Set trace responses separately for rails, projectile visibility and movement. A simple box will also block traces using that channel. No gameplay, navigation or collision profile changes ship with this library.

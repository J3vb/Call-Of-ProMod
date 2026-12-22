# Import the Field collection into Unreal Engine 5.9

Use a clean local copy of the Windows project with hydrated Git LFS files.
Run `git lfs pull` and `git lfs fsck` at the repository root. Read the
[asset notice](../../NOTICE.md). [Field solo practice](FieldPractice.md) uses
the included Unreal packages. No import is needed to play. The following
procedure is for rebuilding the collection in a clean project.

## Optional first import

[import_field.py](../../tools/art/import_field.py) expects the editor's
Python Editor Script Plugin, Editor Scripting Utilities and legacy FBX
factory APIs. Use **Tools → Execute Python Script** and select that file
from the checkout. If your editor only exposes Interchange import, use the
manual procedure. Interchange may ignore legacy task options or assign
different asset names. The helper temporarily disables Interchange and restores
the previous flag on exit. Source references are relative to each package.

The script checks file signatures and requires all five destination
folders below to be absent. Under `/Game/ProMod` it imports 12 meshes,
three skeletons, 30 sequences and three textures, then saves the new folders
including a parent material and two instances. Add [world detail levels](#world-detail-levels)
separately after either import path. Inspect the Output Log and
confirm counts before wiring anything into a pawn. An interrupted run can
leave partial packages. Inspect those in Content Browser before continuing
manually or retry in a fresh copy. The script does not delete or overwrite
assets.

## Update the included packages

[update_field.py](../../tools/art/update_field.py) replaces the three shared textures
and ten operator meshes at their existing paths. Each baked outfit also gets its own
three textures and a material instance, `MI_<Outfit>`, on `M_Field`. So does each extra
headgear module, `SKM_<Outfit>_Helmet<Name>` with `MI_<Outfit>_<Name>`. It attaches LOD1 to LOD3 and
keeps the skeleton, clips, weapons and material instances. Close the editor,
set `$editor` and `$project` as in the
[Crash guide](../../ArtSource/Environments/Crash/README.md), then run

```powershell
$copy = Join-Path $env:TEMP ("Field_" + [guid]::NewGuid().ToString("N") + ".py")
Copy-Item tools/art/update_field.py -Destination $copy
& $editor $project -run=pythonscript "-script=$copy" -EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities -unattended -AllowCommandletRendering -RenderOffscreen -NoSound -NoSplash -NoP4 -NoLiveCoding -stdout
```

Check for `FIELD UPDATED 46 packages`, plus nine for each extra baked faction or five for one on the shared atlas. Nothing is saved if a check fails.
The meshes keep Unreal's default LOD screen sizes. To tune them, use the LOD settings of the Skeletal Mesh Editor. The LOD import stores the local path of each FBX in the mesh packages. With the editor closed, run `python tools/local_paths.py --fix` before you commit. Commit only those packages.

The finger bones have a new rest position. All operator meshes and all 28 `AS_Field_*` and `AS_FieldFP_*` clips must be imported together, because old clips stretch the new fingers. `update_field.py` does not import clips. Run `import_clips.py` after it, see [Hands and weapon clips](WeaponClips.md#import).

## Manual import

Use the same scene conversion for meshes and animation. Sources use centimetres
and Z up. Blender exports with FBX axis settings −Y forward and Z up, with
model geometry facing +X. Use Convert Scene and Convert Scene Unit, leave Force
Front XAxis off, import rotation zero and uniform scale 1. Check the result
on the first body before importing the rest. In Unreal the operator should
face +X, with the right hand on +Y and feet at Z 0 in the reference pose.
Stop on a 100× error or unexpected extra root. Reconcile importer settings
across the whole set before proceeding.

1. In `Characters/Field` import
   `ArtSource/Characters/SKM_FieldModern_Body.fbx` as a skeletal mesh
   with a new skeleton. Import normals and compute MikkTSpace tangents.
   Keep the bind pose, all bones and UV0. Set **Vertex Color Import Option**
   to **Replace** on the ten operator meshes to retain the linear FieldWear
   colors. Disable import of animations,
   textures, materials and automatic physics asset generation. Use the same
   skeleton for all nine remaining character modules, including Heritage.
   Check for one `root` and the complete arm and finger chains.
   This rig uses familiar bone names for IK Retargeter mapping. It has a
   different bind pose and hierarchy from the template mannequin.
2. In `Weapons/Field` import both `ArtSource/Weapons/SKM_*.fbx` the same
   way, with a separate new skeleton per weapon. Each has its own muzzle
   offset. Check the grip at the mesh origin and the `sight` bone 12 cm up.
3. In `Animations/Field` import every FBX in both source `Animations`
   directories as animation only. Choose the character skeleton for
   `AS_Field_*` and `AS_FieldFP_*`. Use Alder for `AS_Alder_*` and Kestrel
   for `AS_Kestrel_*`.
   Use the exported time range and 30 fps. Keep root motion disabled.
   Match each weapon's reload to the corresponding operator clip from
   the same start time, at the same rate. Check that the bolt or magazine
   returns to rest and the hand meets the grip.
4. In `Materials/Characters/Field` import the three PNG files from
   `ArtSource/Materials` and build an opaque lit material `M_Field`.
   Enable **Used with Skeletal Mesh** before compiling.
   Use three Texture Sample Parameter 2D nodes with UV0 and these defaults.

| Texture | Compression | sRGB | Material inputs |
| --- | --- | --- | --- |
| T_Field_BC | Default | On | RGB × Vertex Color RGB → Base Color |
| T_Field_N | Normalmap | Off | RGB → Normal, enable Flip Green Channel once on this texture |
| T_Field_ORM | Masks | Off | R → Ambient Occlusion, G → Roughness, B → Metallic |

Use the equivalent lit inputs if Substrate is active. Verify that the
kit shows subtle color variation near folds, seams and boots. The weapon
FBXs have no vertex colors. Check for the default white multiplier on both
weapons. If the importer supplies black, set the vertex override to white
for those two meshes and reimport them. The packed AO
represents small surface cavities. UV0 deliberately reuses atlas cells
across pieces. Keep mipmaps and inspect tile bleed at distance. Create
`MI_Field_Kit` next to the parent for all operator meshes and
`MI_Field_Hardware` in `Materials/Weapons/Field` for both weapons. Assign
the corresponding instance to the only material slot on each mesh.
Reopen the project and check for shader warnings or fallback materials.

## World detail levels

Open each of the ten operator meshes in the Skeletal Mesh Editor. Select
**Import LOD 1** and choose the matching file from
[ArtSource/Characters/LOD1](../../ArtSource/Characters/LOD1/). For example,
use `SKM_FieldModern_Arms_LOD1.fbx` on `SKM_FieldModern_Arms`. Keep the
same import scale, normals, vertex colors, skeleton and single material slot.
These files belong to the existing meshes. Importing them as new Content
Browser assets would leave the original meshes without distance levels.

Preview the transition on the assembled character. Repeat for LOD 2 and LOD 3.
Inspect the scarf, sleeves and glove seams in motion. Confirm that vertex shading
remains visible and attachments stay aligned when all modules switch.
Keep the local first-person component at LOD0. See the [performance
plan](Performance.md#scaling-in-unreal) for thresholds and later reductions.

## Assembly and acceptance

- Test on a separate preview actor. Use Body as Leader Pose Component for
  the world Arms, Helmet, Vest and Gear. Play `AS_Field_*` on Body and
  keep the followers at identity. Equip either
  weapon with either uniform. The weapon has its own animation player.
- Add a socket to `weapon_r` at zero offset. Correct its relative rotation
  for the imported bone axes so the weapon's component axes match the
  body component axes **in the bind pose**. Verify that the muzzle points
  along +X and the sight is above the grip. In Blender the reference grip
  is (33, −12, 134) cm. In Unreal expect (33, 12, 134) cm. Snap the weapon
  to the socket without inheriting non-unit scale. Reserve `kit_back` for
  equipment and `support_l` for the support-hand target.
- For the owner, render a second Arms component and weapon with Only Owner
  See and First Person primitive type. Give these arms their own animation
  player and attach the local weapon to their own corrected `weapon_r` socket.
  Play `AS_FieldFP_*` with the same suffix and normalized time as the world
  clip. Following Body with Leader Pose here would replace the camera pose.
  Hide every world module and world weapon from the owner. Check that other
  players see a complete operator, that pose updates continue when the world
  body is hidden and that the local arms do not cast duplicate shadows.
- Check world Idle and the last ADS frame in side view against
  [low ready](Mixed.png) and [aim](Shoulder.png). The stock should stay
  seated as the barrel levels. Check the right eyepiece, wrist bends and
  support hand with both weapons. Inspect the reload release and recovery
  and test the transition through crouch, lean and prone.
- Compare first-person Idle, ADS and reload against the Blender reference at horizontal
  FOV 70°, standing eye (9, 0, 164) cm and near plane 5 cm. The template's
  camera offset, first-person scale and first-person animation Blueprint
  require separate alignment. Check sight clearance through the entire motion
  and at crouch, prone and both lean limits. Keep camera and collision
  authority with movement. The prototype `UClassicPoseMesh` on
  `feature/sprint-1-movement` applies stance transforms after animation.
  Avoid applying that correction and the corresponding authored stance twice.

When updating from the first shoulder-fit revision, reimport both outfits,
all operator clips and the three textures together. Update the parent
material with the vertex multiplier, check the vertex color option on
reimport and add the world LODs. Atlas cell 10 now belongs to the scarf.

When upgrading the initial Field set, update both wardrobes and animations
together. The fitted gloves change finger rest transforms. Test with a fresh
Field skeleton in a separate project copy before replacing any existing
skeleton references. Switch the owner to the new `AS_FieldFP_*` set.

For subsequent iterations use **Reimport** on the existing assets with
matching skeletons and stable source names. Review material bindings, import
paths, animation lengths and asset references before sharing any saved
packages. For rollback, revert the isolated package change or remove the
new, unreferenced assets in the editor after checking Reference Viewer.

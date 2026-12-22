# Field • Character and weapon art bible

![Modern Field operator in rain, rendered from the equipped Blender model](Watch.png)

The [Lockyard front end](../ui/artwork.md) sets the lighting reference. Look for a cool sky reflection along the helmet, a narrow warm edge on the sleeve and a darker core in the overlapping cloth. The portrait uses the same game meshes and atlas as the neutral view below. The skyline, lights, depth of field and rain are a procedural Blender review set. They live only in [rainshot.py](../../tools/art/rainshot.py).

![Marine in light desert camouflage beside a militia fighter in dark cloth with a red and white head wrap](Field.png)

Field is one rig with two wardrobes and paired world and first-person motions. Each wardrobe is a faction. `FieldModern` is a Marine in pale digital camouflage with a bare face, a covered round helmet with stowed goggles and a high-collared vest. `FieldHeritage` is a militia fighter in a charcoal shirt with rolled sleeves and bare forearms, dark brown trousers and a red and white head wrap that leaves only the eyes free. The asset names predate the factions and stay, so levels and code keep their references. Light against dark, and helmet against red wrap, must separate the teams in shade and at the size of a distant player. The designs are original and avoid real emblems.

Both outfits are modelled in [soldiers.py](../../tools/art/soldiers.py), with the head in [anatomy.py](../../tools/art/anatomy.py). Each carries its own 2048 texture set, `T_<Outfit>_BC/N/ORM`, baked from the finishes in [outfit_skin.py](../../tools/art/outfit_skin.py). A faction file opts in with `SKIN = True` and `finishes.baked(g)`. Without that line it shares the atlas and dyes it through the FieldWear vertex colours, see [wardrobe.py](../../tools/art/wardrobe.py). The four Second World War outfits share [period.py](../../tools/art/factions/period.py). Their heads and painted faces come from [visage.py](../../tools/art/visage.py), their hands from the shared [hand_skin.py](../../tools/art/hand_skin.py). Add a faction as `tools/art/factions/Field<Name>.py` with a `build(g)` function. The build, checks and Unreal update find it by file name. The earlier wool coat and brimmed helmet remain there as the `HERITAGE` kit. The portrait, movies and pose stills on this page still show that earlier wardrobe.

[Walk and sprint](Stride.mp4) · [Aim transitions with exchanged weapons](Turntable.mp4) · [First-person motion](Handling.mp4) · [World-body movement](Body.md) · [Hands and weapon clips](WeaponClips.md) · [UE import](Import.md) · [Budgets](Performance.md) · [Rights](../../NOTICE.md#field-collection)

## Inspect both operators in Blender

With Blender 4.3.2 and hydrated sources, run this from the repository root. Choose a new output file outside the checkout.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/showcase.py -- ../Field-Operators.blend
```

Open the packed scene and press Space. Both operators alternate between low ready, aiming and a reload over four seconds. Use the timeline markers to pause at a transition. Orbit for a side view and press Numpad 0 to return to the camera. The NLA strips play the original world clips. Each weapon follows its own operator's `weapon_r` bone. Keep this review scene separate from the FBX export sources.

To inspect the rain portrait with the original materials and camera, build a second packed scene.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/showcase.py -- ../Field-Watch.blend watch
```

Open the file at frame 29 and press F12 to render the lit portrait. The solid viewport is meant for posing. For a live lighting check use Rendered shading in the camera view. The 90-frame loop plays the world idle action with both weapons attached. Two layers of rain move independently and repeat at the loop boundary. The scenery is meant for this camera angle.

## Art review

- Start with a grey silhouette at 180, 90 and 45 pixels tall. Look for an uninterrupted head contour, daylight between the forearms and torso, and a clear difference between the two helmets. Keep radio and pouch details close to the body.
- Check the weight shift in a side view. The supporting knee flexes under the hips, shoulders follow the loaded arm and the head can turn independently. Leave room for the collar between the jaw and carrier. Keep the elbow reinforcement, angled sleeve pocket and boot creases aligned with the underlying joint.
- Place warm values in leather, webbing and walnut. Let the metal carry cool highlights. Reserve brighter edges for moving hardware, fasteners and the sight picture. Keep woven surfaces broad and matte. Avoid faction emblems and borrowed markings.
- In a side view, check that the stock sits against the right shoulder and that the rear edge clears the goggles. The support hand cups the fore-end, the extended index finger runs along the receiver and the elbows stay close to the ribs. During ADS, the head settles toward the stock as the shoulder lifts.
- Inspect the support hand, knuckles and cuff at a 70° horizontal field of view. The center must stay clear in ready stance. In ADS the front post must meet the center of the rear aperture or notch. Check the transition at quarter speed for slips and sleeve separation.
- Use the [concept study](Concept.png) for future wear, cuff and fold work. This illustration was generated from our renders. The other images on this page show the actual geometry rendered in Blender. Inspect material response again under the map's exposure in Unreal.

![Alder and Kestrel side profiles](Weapons.png)

**Alder** combines a continuous walnut fore-end, a carved grip and a small brass accent on the rear cap. **Kestrel** repeats a diagonal cut in the butt, receiver and ventilated shroud. Both have an independent root at the grip and separate skin groups for the bolt, trigger and magazine. The same geometry serves both views. The models are exterior game props.

| Low ready · Alder | Aimed · Kestrel |
| --- | --- |
| ![Support hand under the wooden fore-end](Mixed.png) | ![Shoulder and glove contact from the firing side](Shoulder.png) |

## Asset structure

| Source | Purpose |
| --- | --- |
| [FieldModern](../../ArtSource/Characters/FieldModern.blend) and [FieldHeritage](../../ArtSource/Characters/FieldHeritage.blend) | Five meshes per outfit, one common 55-bone hierarchy, 14 world actions and 14 corresponding owner actions |
| [Alder](../../ArtSource/Weapons/Alder.blend) and [Kestrel](../../ArtSource/Weapons/Kestrel.blend) | Seven bones each, grip origin and staggered mechanical motion |
| [Characters](../../ArtSource/Characters/) and [Weapons](../../ArtSource/Weapons/) | One skeletal FBX per module or weapon and one FBX per clip in each Animations folder |
| World [LOD1](../../ArtSource/Characters/LOD1/), [LOD2](../../ArtSource/Characters/LOD2/) and [LOD3](../../ArtSource/Characters/LOD3/) | Fifteen lighter FBXs per level matching the operator meshes and shared bind pose |
| [Materials](../../ArtSource/Materials/) | Three shared 4096² RGB sources with no dependencies on external libraries of artwork |
| [Tools](../../tools/art/) | Procedural sources, Blender export and review, editor helper and validation |

Use `SKM_Field{Modern,Heritage}_{Body,Arms,Helmet,Vest,Gear}`. Body includes the head, trousers and boots. Arms includes both sleeves and articulated hands, so the owner can render only this module. The game always loads the five modules of one outfit, and the triangle budget only covers complete outfits. The helmet is the exception, see [class headgear](#class-headgear). If you mix modules, test the combinations at the neck, shoulder, belt and pouch interfaces. Matching skeletons permit the swap. They do not guarantee clearance for every combination in motion.

The authoring frame is centimetres with +X forward, +Y to the operator's left and +Z up. Soles rest on Z 0. Both rigs use the same parent order, joint names and bind transforms. The bent-arm reference pose and reduced hierarchy require retargeting for mannequin animations. Keep the fixed horizontal `root` separate from `pelvis` so importers preserve its vertical travel. Never bake a camera or movement displacement into the root.

The attachment on `weapon_r` follows a corrected hand transform. The socket can move independently while the firing hand works the Alder bolt. Blender review uses the posed bone matrix times its inverse rest matrix, applied to the grip translation. Keep `support_l`, `sight`, `muzzle` and `kit_back` even if they have no vertex weights. See [assembly and acceptance](Import.md#assembly-and-acceptance) for the corresponding Unreal sockets and visibility.

## Class headgear

The body, vest and arms stay the same per team. The head tells the classes apart. `HEADS` in [factions](../../tools/art/factions/__init__.py) lists the extra modules, `soldiers.py` models them and `UFieldView::Headgear` picks one.

| Class | Marine | Militia |
| --- | --- | --- |
| Assault | `Helmet`, goggles pushed up | `HelmetAssault`, olive helmet, moustache and red neck scarf |
| Spec Ops | `HelmetSpecOps`, dark face cover and worn goggles | `Helmet`, red and white head wrap |
| Demolitions | `HelmetDemolitions`, balaclava and ear defenders | `HelmetBeret`, dark red beret |
| Sniper | `HelmetSniper`, eight-pointed cap | `HelmetBeret` |

Every extra module has its own scene, `FieldModern_SpecOps.blend` for example, a 1024 texture set `T_<Outfit>_<Name>` and all four detail levels. It uses the same skeleton. Outside the class modes everybody wears the plain `Helmet`.

## Motion contract

All actions are in place, sampled at 30 Hz with an inclusive last key. The table counts intervals. For example, ADS spans frames 1–8 and takes 7/30 seconds. The owner and world models share timing and a bind pose. Clips only present movement and equipment state.

| View | Blender action | FBX sequence | Pose reference |
| --- | --- | --- | --- |
| Complete operator | `AN_Field_*` | `AS_Field_*` | Right shoulder, stock pad and right eyepiece |
| Local arms only | `AN_FieldFP_*` | `AS_FieldFP_*` | First-person camera and sight axis |

The [stride study](Stride.mp4) plays three Walk cycles and four Sprint cycles at full speed, then repeats the sequence from behind. Both are in-place running gaits at the movement system’s target speeds. The pelvis shifts laterally over the loaded leg. The rib cage turns against the hips while the clavicles follow the weapon. In Idle, a longer exhale and a short glance break up the breathing cycle. On landing, the hips absorb the first impact before the chest settles.

Drive both sets from the same clock. A camera-framed pose raises the stock toward the face when played on a full actor. The world pose starts at low ready with the muzzle angled down, weight over the leading foot and a slight turn through the chest. The first-person pose keeps the action visible at the bottom of the screen. Both sets use the same weapon animation for a given reload.

| Clip suffix | Intervals | Playback |
| --- | ---: | --- |
| Idle | 90 | Standing loop with quiet breathing |
| Walk / Sprint | 20 / 16 | Forward loops, authored for 490 / 695 cm/s |
| Jump / Land | 25 / 9 | Join the last airborne key to the first landing key |
| Crouch / Prone | 8 / 15 | Enter and hold the final pose, reverse to stand |
| LeanL / LeanR | 6 each | Blend from centered stance to the allowed lean |
| Equip / Switch | 9 / 14 | Raise or lower and return. Change the displayed attachment at the low point of Switch |
| ReloadAlder / ReloadKestrel | 31 / 36 | Play the matching weapon track in sync for a bolt cycle or a magazine pull and reseat |
| ADS | 7 | Present sights, hold the endpoint, reverse on exit |

[Standing ready](Idle.png) · [Alder ADS](AlderADS.png) · [Kestrel ADS](ADS.png) · [Alder bolt](ReloadAlder.png) · [Kestrel magazine](ReloadKestrel.png)

The movement reference, now included in main, is [aad5672](https://github.com/J3vb/Call-Of-ProMod/tree/aad56720ce2b5c19fbe9d37c02a6c76807211f71). Its standing, crouched and prone view heights are 164, 104 and 48 cm. The lean target is 32 cm at 7° roll before obstruction tests. Let movement resolve the actual camera. The prototype already adjusts bones in `UClassicPoseMesh`. Choose a single owner of the low and lean pose when integrating. The supplied clips cover individual states. Blending simultaneous states, directional locomotion, camera compensation, interrupts, reload inventory events and final checks of shoulder contact under blending belong to the in-engine animation pass.

## Materials

This section covers outfits on the shared atlas. A baked outfit has a unique UV0 without stacking and white FieldWear, because its maps already hold colour, folds and dirt.

UV0 uses a shared trim atlas. Rows start at the top of the PNG. Curved textile panels follow the measured arc lengths around and along each garment. Caps, small parts and rigid fittings use planar projections. Keep each triangle inside one tile with a 2% inset on each side. Stacking is deliberate.

Use the linear RGB vertex attribute `FieldWear` as a multiplier on the operator base color. It carries the faction dye, local shading under folds, lighter edges and warm dirt on boots, without adding a unique texture per player. Cavity rays only see geometry in the same module, so swapping a helmet leaves no permanent shadow on the mask. Keep weapon base color unmodified. Inspect the direction of the weave, rubbed corners and beads of water in grazing light.

| Column 1 | Column 2 | Column 3 | Column 4 |
| --- | --- | --- | --- |
| Digital camouflage | Pale twill | Pale webbing | Pale canvas |
| Brown leather | Glove knit | Rubber | Amber lens |
| Walnut | Red and white scarf | Blued steel | Brushed edge |
| Graphite polymer | Earth polymer | Brass | Blackened steel |

Base color uses sRGB. Normals use tangent-space +Y in Blender. Flip green once in Unreal. Linear ORM packs surface cavity, roughness and metallic in red, green and blue. Preserve mipmaps. Use the same three textures for kit and hardware instances. The 2K option filters individual tiles before packing and renormalizes the normals. Inspect narrow trim, grazing angles and distant mips for bleeding.

## Contributor workflow

Start with a clean branch, Git LFS and the [repository rules](../../CONTRIBUTING.md). Use Blender **4.3.2** with its FBX add-on and Cycles. Other versions may need changes to the Actions API. The texture generator was run with Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and Pillow 13.0.0. Movie export also uses FFmpeg with libx264. No extra Python dependencies are required by the repository check.

1. Run `git lfs pull` and `git lfs fsck`. Keep the Materials directory next to Characters and Weapons. Open a blend, enable overlays to inspect bones and select an action in the Action Editor. Set the scene end to the last key when previewing a loop.
2. Edit the generators first. Rebuilding replaces the corresponding files in place. Save hand edits separately before regenerating. Use lowercase extensions, `SKM_` for skeletal meshes, `AS_` for sequences, `T_` for maps and `MI_` for instances. Record new authors, sources, licenses and modifications in the notice.
3. Run only the required generation steps, then both checks. Run these commands from the repository root.

```sh
python tools/art/textures.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/build.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/verify.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/budget.py
```

For a character-only rebuild, append `-- characters` to the build command, or outfit names such as `-- FieldModern`. Use `-- distance` to refresh only the three LOD folders. Generate an optional lower-resolution copy with `python tools/art/textures.py --size 2048 --out <separate-directory>`. The rig and mesh checks read each source, reimport all FBXs and compare triangle connectivity, weights, trim coordinates, skeletons and sampled bone matrices. LOD1 checks include bounds, topology, color range, influences and rest matrices. The motion checks cover loop seams, return poses, foot plants, hand contact, stock proximity and both sight lines. They also sample the lowest deformed vertex of each module during Walk, Sprint and Prone. During a reload, compare the operating hand with the moving part over the grasp interval. Inspect soft surfaces, finger clearance and intermediate blends visually. Run [Unreal acceptance](Import.md) separately.

4. Rebuild stills and movies with the commands below. Add `-- quick pair hands` to the still command for a low-sample proof that replaces those views. Re-render final views before staging. Compare against the previous lighting, poses and FOV. Expect timestamps and binary serialization to vary between builds.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/art/preview.py
blender -b --factory-startup --python-exit-code 1 -P tools/art/preview.py -- turntable handling stride
```

5. Stage explicit paths, inspect `git lfs status`, run `git diff --cached --check` and `python tools/check.py`, then review from a hydrated checkout. Unreal import, PIE, further LOD reduction and frame-time measurements remain separate Windows checks. Keep source-only changes out of maps and runtime code.

## Raven and Taiga

`FieldRaven` and `FieldTaiga` are two further modern teams with original designs, built in [modern_teams.py](../../tools/art/modern_teams.py). Raven wears dark petrol blue, a helmet with headset and pale bands on the arms and back. Taiga wears a pale hooded smock, an ochre face cloth and a field pack with an ochre bedroll. They use the shared atlas and are not selectable in the game yet.

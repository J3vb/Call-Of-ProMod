"""Reopen the authored scenes and round-trip every Field FBX in Blender 4.3.

Run from the root with blender -b --factory-startup --python-exit-code 1 -P tools/art/verify.py
"""

from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from factions import HEADS, OUTFITS, skinned
import grips
from motion import DURATIONS

SOURCE = HERE.parents[1] / "ArtSource"
MODULES = ("Body", "Arms", "Helmet", "Vest", "Gear")
PIVOTS = {
    "root": (0, 0, 0), "bolt": (0, 0, 7), "trigger": (5, 0, 3),
    "magazine": (10, 0, 3), "sight": (0, 0, 12), "support_l": (21, 0, 3),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def close(actual, expected, message, tolerance=.001):
    np.testing.assert_allclose(actual, expected, atol=tolerance, rtol=0, err_msg=message)


def objects(kind):
    return [obj for obj in bpy.context.scene.objects if obj.type == kind]


def skeleton():
    rig, = objects('ARMATURE')
    hierarchy = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
    require([key for key, parent in hierarchy.items() if not parent] == ["root"], "Invalid root")
    bind = {b.name: np.array(rig.matrix_world @ b.matrix_local) for b in rig.data.bones}
    return rig, hierarchy, bind


def import_fbx(path, parents):
    print("Round trip", path.relative_to(SOURCE), flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    require(bpy.ops.import_scene.fbx(filepath=str(path), colors_type='LINEAR') == {'FINISHED'}, f"Invalid FBX {path.name}")
    rig, hierarchy, bind = skeleton()
    require(hierarchy == parents, f"Bone hierarchy changed in {path.name}")
    return rig, bind


def check_textures(material, stem, sizes):
    images = [node.image for node in material.node_tree.nodes if node.type == 'TEX_IMAGE']
    paths = {Path(bpy.path.abspath(img.filepath)).resolve() for img in images if img}
    expected = {SOURCE / "Materials" / f"{stem}_{k}.png" for k in ("BC", "N", "ORM")}
    require(paths == expected, f"Missing or unexpected material references in {material.name}")
    for img in images:
        require(img.filepath.startswith("//"), f"Non-portable path for {img.name}")
        require(img.size[0] == img.size[1] and img.size[0] in sizes, f"Cannot decode {img.name}")
        expected_space = 'sRGB' if img.filepath.endswith('_BC.png') else 'Non-Color'
        require(img.colorspace_settings.name == expected_space, f"Wrong color space for {img.name}")


def check_unwrap(mesh):
    """Baked outfits use the whole square once, without a trim grid."""
    uv = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    triangles = uv.reshape((-1, 3, 2)).astype(np.float64)
    require(np.isfinite(triangles).all() and triangles.min() >= 0 and triangles.max() <= 1, f"{mesh.name} UV outside its maps")
    a, b = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    flat = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) < 1e-12
    require(flat.mean() < .01, f"{mesh.name} has {flat.sum()} collapsed UV triangles")
    return triangles


def check_uv(mesh):
    # Reuse of the same swatch on separate trims is intentional. Overlap with
    # a different swatch or a collapsed triangle within a trim is an error.
    uv = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    triangles = uv.reshape((-1, 3, 2)).astype(np.float64)
    cell = np.floor(4 * triangles[:, :1])
    require(np.all((cell >= 0) & (cell < 4)), f"{mesh.name} UV outside atlas")
    local = 4 * triangles - cell
    require(np.all((local >= .0199) & (local <= .9801)), f"{mesh.name} crosses a trim gutter")
    a, b = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    areas = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])
    require(np.all(areas > 1e-14), f"{mesh.name} collapsed UV at triangle {areas.argmin()}")
    return triangles


def mesh_state(obj, rig, source):
    mesh = obj.data
    require(len(mesh.polygons) and not mesh.validate(), f"Invalid mesh {obj.name}")
    require(obj.find_armature() == rig, f"Unbound mesh {obj.name}")
    material, = mesh.materials
    require(material.name == "MI_Field", f"Unexpected slot on {obj.name}")
    _, outfit, module = (obj.name + "_").split("_")[:3]
    baked = skinned(outfit)
    if source:
        head = module.removeprefix("Helmet") if module not in MODULES else ""
        stem = f"T_{outfit}_{head}" if head else f"T_{outfit}" if baked else "T_Field"
        check_textures(material, stem, (1024,) if head else (2048, 4096))
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    require(all(e.is_manifold and e.is_contiguous for e in bm.edges),
            f"Boundary or flipped winding in {obj.name}")
    require(all(len(f.verts) == 3 and f.calc_area() > 0 and f.normal.length > .99 for f in bm.faces),
            f"Invalid triangle or normal in {obj.name}")
    bm.free()

    names = [g.name for g in obj.vertex_groups]
    require(set(names) <= set(rig.data.bones.keys()), f"Unresolved weights on {obj.name}")
    weights = []
    for v in mesh.vertices:
        row = sorted((names[g.group], g.weight) for g in v.groups if g.weight > 0)
        require(1 <= len(row) <= 4 and abs(sum(w for _, w in row) - 1) < 1e-4,
                f"Bad weights on {obj.name} vertex {v.index}")
        weights.append([(name, round(weight, 5)) for name, weight in row])
    vertices = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices])
    indices = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", indices)
    require(np.isfinite(vertices).all(), f"Non-finite geometry on {obj.name}")
    # Check the authored shading at each corner as well as the face winding.
    normals = np.empty(3 * len(mesh.loops), dtype=np.float32)
    mesh.corner_normals.foreach_get("vector", normals)
    normals = normals.reshape((-1, 3)) @ np.linalg.inv(np.asarray(obj.matrix_world)[:3, :3])
    require(np.allclose(np.linalg.norm(normals, axis=1), 1, atol=.001), f"Invalid normals on {obj.name}")
    colors = None
    if obj.name.startswith("SKM_Field"):
        layer, = mesh.color_attributes
        require(layer.domain == 'CORNER' and layer.name == "FieldWear", "Missing wear data")
        colors = np.empty(4 * len(mesh.loops), dtype=np.float32)
        layer.data.foreach_get("color", colors)
        if baked:
            require(np.allclose(colors, 1), f"Vertex shading must stay white on {obj.name}")
        else:
            require(np.ptp(colors.reshape((-1, 4))[:, :3]) > .12 and colors.min() > 0
                    and colors.max() <= 1, f"Bad vertex shading on {obj.name}")
    return vertices, indices, (check_unwrap if baked else check_uv)(mesh), weights, normals, colors


def sample(rig, action, clip):
    """Compare world joints to avoid relying on FBX Euler decomposition."""
    scene = bpy.context.scene
    close(scene.render.fps / scene.render.fps_base, 30, "Frame rate")
    rig.animation_data_create().action = action
    first, last = action.frame_range
    close(last - first, DURATIONS[clip], f"Duration {clip}")
    joints = sorted(rig.pose.bones.keys())
    poses = []
    for t in range(DURATIONS[clip] + 1):
        scene.frame_set(round(first) + t)
        poses.append([np.array(rig.matrix_world @ rig.pose.bones[j].matrix) for j in joints])
    poses = np.asarray(poses)
    require(np.isfinite(poses).all() and np.ptp(poses, axis=0).max() > .01, f"Invalid motion {clip}")
    root = poses[:, joints.index("root")]
    close(root[:, :3, 3], np.zeros((len(poses), 3)), f"Root motion in {clip}")
    close(root, np.broadcast_to(root[0], root.shape), f"Root rotation in {clip}")
    if clip in ("Idle", "Walk", "Sprint"):
        close(poses[0], poses[-1], f"Loop seam in {clip}")
    return poses


def check_mount(clip, poses, weapon, bind, names):
    """Measure the common stock in the posed skeleton, independent of the motion solver."""
    if clip not in ("Equip", "Switch", "ReloadAlder", "ReloadKestrel"):
        # Both stock pads are centred about 27 cm behind and 3 cm above weapon_r.
        pad = weapon @ (6, -12, 137, 1)
        shoulder = poses[:, names.index("upperarm_r"), :3, 3]
        gap = np.linalg.norm(pad[:, :3] - shoulder, axis=1)
        require(gap.max() <= 12, f"{clip} frame {gap.argmax() + 1} stock is "
                f"{gap.max():.2f} cm from the shoulder joint")
    if clip == "Idle":
        require(np.all(weapon[:, 2, 0] < 0), "Idle must carry the muzzle below horizontal")
        # Vertical clearance proxy for the top of the stock and the goggle line.
        head = poses[:, names.index("head")] @ np.linalg.inv(bind["head"])
        eye = head @ (9, 0, 164, 1)
        top = weapon @ (6, -12, 143, 1)
        require(np.all(top[:, 2] < eye[:, 2]), "Idle stock reaches eye level")
    elif clip == "ADS":
        close(weapon[-1, :3, 0], (1, 0, 0), "World ADS must point forward")
        head = poses[-1, names.index("head")] @ np.linalg.inv(bind["head"])
        lens = head @ (10, -4, 164, 1)
        sight = weapon[-1] @ (33, -12, 146, 1)
        require(sight[0] > lens[0] and np.linalg.norm(sight[1:3] - lens[1:3]) < 3,
                "World ADS sight line misses the right eyepiece")


def check_stride(samples, bind):
    """Cancel forward travel and test the planted heel or toe in world space."""
    for clip, speed, reach, frames in (("Walk", 490, 38, 6), ("Sprint", 695, 33, 4)):
        for bone, side, offset in (("foot_l", 1, 0), ("foot_r", -1, DURATIONS[clip] // 2)):
            keys = samples[clip][offset:offset + frames, sorted(bind).index(bone)]
            for frame, delta in enumerate(keys @ np.linalg.inv(bind[bone])):
                pivot = -7 if delta[2, 0] > 0 else 19
                x, _, z, _ = delta @ (pivot, 12 * side, 0, 1)
                close((x + frame * speed / 30 - pivot, z), (reach, 0),
                      f"{clip} slide at {bone}, frame {frame + offset + 1}", .1)


def check_floor(rig):
    """Sample deformed surfaces, including the actual tread and belt pouches."""
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    modules = objects('MESH')
    body, = [obj for obj in modules if obj.name.endswith("_Body")]
    for clip, plants in (("Walk", 6), ("Sprint", 4), ("Prone", 0)):
        rig.animation_data.action = bpy.data.actions["AN_Field_" + clip]
        for offset in range(DURATIONS[clip] + 1):
            scene.frame_set(offset + 1)
            for obj in modules:
                vertices = obj.evaluated_get(depsgraph).data.vertices
                coords = np.empty(3 * len(vertices), dtype=np.float32)
                vertices.foreach_get("co", coords)
                height = coords[2::3].min()
                where = f"{clip} frame {offset + 1} {obj.name} at Z {height:.2f} cm"
                require(height >= -.3, f"Floor penetration in {where}")
                if obj == body and offset % (DURATIONS[clip] // 2) < plants:
                    require(height <= .9, f"Unplanted boot in {where}")


def check_reload(actor, gun, name):
    """Compare hand and moving-part contact points from separate baked tracks."""
    _, bind, tracks = actor
    _, rest, parts = gun
    clip = "Reload" + name
    # Inclusive grasp intervals, converted to zero-based Python slices.
    if name == "Alder":
        frames, hand, bone = slice(5, 25), "hand_r", "bolt"
        palm, contact = (33, -12, 134, 1), (1.81, -5.64, 3.89, 1)
    else:
        frames, hand, bone = slice(9, 27), "hand_l", "magazine"
        palm, contact = (54, -12, 136.3, 1), (13, 0, -14.5, 1)
    held = np.array(grips.hand(grips.SHARED, hand[-1]))
    hardware = parts[name, clip][frames, sorted(rest).index(bone)] @ np.linalg.inv(rest[bone])
    target = hardware @ contact
    target[:, :3] += bind["weapon_r"][:3, 3]
    for view in ("Field", "FieldFP"):
        poses = tracks[view, clip][frames]
        wrist = poses[:, sorted(bind).index(hand)] @ np.linalg.inv(held @ bind[hand])
        mount = poses[:, sorted(bind).index("weapon_r")] @ np.linalg.inv(bind["weapon_r"])
        expected = np.einsum("ijk,ik->ij", mount, target)
        close(wrist @ palm, expected, f"{view} lost contact with {bone}", .01)


def check_contacts(samples, bind, first_person):
    """Check independent bone tracks against the fitted hold of the shared clips."""
    names = sorted(bind)
    grip = "weapon_r"
    fingers = ("thumb", "index", "middle", "ring", "pinky")
    held = {}
    for side in ("l", "r"):
        hand = np.array(grips.hand(grips.SHARED, side))
        held[f"hand_{side}"] = hand @ bind[f"hand_{side}"]
        curls = grips.fingers(side, grips.read(grips.SHARED, side)[1])
        for digit in fingers:
            joint = f"{digit}_03_{side}"
            held[joint] = hand @ np.array(curls[joint]) @ bind[joint]
    for clip, poses in samples.items():
        weapon = poses[:, names.index(grip)] @ np.linalg.inv(bind[grip])
        for side, release in (("l", "ReloadKestrel"), ("r", "ReloadAlder")):
            # One hand may leave the grip, but it must start and finish closed.
            frames = [0, -1] if clip == release else slice(None)
            for joint in [f"hand_{side}"] + [f"{digit}_03_{side}" for digit in fingers]:
                close(poses[frames, names.index(joint)], weapon[frames] @ held[joint],
                      f"{joint} lost the grip in {clip}", .05)
        if not first_person:
            check_mount(clip, poses, weapon, bind, names)
        elif clip == "ADS":
            for x in (0, 39, 76):
                sight = weapon[-1] @ (33 + x, -12, 146, 1)
                close(sight[1:3], (0, 164), "Sight is off the camera axis", .01)
    for clip in ("ADS", "Crouch", "Prone", "LeanL", "LeanR", "ReloadAlder",
                 "ReloadKestrel", "Switch", "Jump"):
        close(samples[clip][0], samples["Idle"][0], f"Discontinuous start of {clip}", .01)
    close(samples["Jump"][-1], samples["Land"][0], "Jump to Land discontinuity", .01)
    for clip in ("Land", "Switch", "Equip", "ReloadAlder", "ReloadKestrel"):
        close(samples[clip][-1], samples["Idle"][0], f"Discontinuous return from {clip}", .01)


def check_far(folder, name, parents, bind, near, ceiling):
    """Decimated levels may open small trims, but must keep the skin and outline."""
    rig, imported = import_fbx(folder / name[-4:] / f"{name}.fbx", parents)
    for bone in bind:
        close(imported[bone], bind[bone], f"{name} rest matrix {bone}")
    obj, = objects('MESH')
    mesh = obj.data
    require(obj.name == name and len(mesh.materials) == 1, f"Unexpected LOD object {obj.name}")
    require([c.name for c in mesh.color_attributes] == ["FieldWear"], f"{name} lost its dyes")
    require(0 < len(mesh.polygons) < ceiling, f"{name} is not lighter than the level before")
    for v in mesh.vertices:
        total = sum(g.weight for g in v.groups)
        require(1 <= len(v.groups) <= 4 and abs(total - 1) < 1e-3, f"Bad weights on {name}")
    points = np.array([tuple(obj.matrix_world @ v.co) for v in mesh.vertices])
    for edge in (np.min, np.max):
        close(edge(near, axis=0), edge(points, axis=0), f"{name} bounds", 4)
    return len(mesh.polygons)


def round_trip(folder, meshes, parents, bind, own):
    """Compare every module with its FBX and check the lighter levels. Own maps thin all three."""
    for model, (vertices, indices, uvs, weights, normals, colors) in meshes.items():
        rig, imported = import_fbx(folder / f"{model}.fbx", parents)
        for bone in bind:
            close(imported[bone], bind[bone], f"{model} rest matrix {bone}")
        obj, = objects('MESH')
        got, imported_indices, uv, skin, imported_normals, wear = mesh_state(obj, rig, False)
        if colors is not None:
            close(wear, colors, f"{model} wear colors", 1e-5)
        close(got, vertices, f"{model} vertex positions")
        require(np.array_equal(indices, imported_indices), f"{model} connectivity changed")
        dot = np.einsum("ij,ij->i", normals, imported_normals)
        require(dot.min() > .999, f"{model} split normal changed at corner {dot.argmin()} ({dot.min()})")
        close(uv, uvs, f"{model} trim coordinates", 1e-6)
        require(weights == skin, f"{model} skin changed")
        print(f"  {len(got)} vertices, {len(uv)} triangles, {len(bind)} bones")
        if own:
            ceiling = len(uvs)
            for level in (1, 2, 3):
                ceiling = check_far(folder, f"{model}_LOD{level}", parents, bind, vertices, ceiling)
        elif folder.name == "Characters":
            lod = model + "_LOD1"
            rig, imported = import_fbx(folder / "LOD1" / f"{lod}.fbx", parents)
            for bone in bind:
                close(imported[bone], bind[bone], f"{lod} rest matrix {bone}")
            obj, = objects('MESH')
            require(obj.name == lod, f"Unexpected LOD object {obj.name}")
            points, _, coords, *_ = mesh_state(obj, rig, False)
            require(len(coords) <= len(uvs), f"Higher poly count in {lod}")
            for edge in (np.min, np.max):
                close(edge(vertices, axis=0), edge(points, axis=0), f"{lod} bounds", 2)
            ceiling = len(coords)
            for level in (2, 3):
                ceiling = check_far(folder, f"{model}_LOD{level}", parents, bind, vertices, ceiling)


def verify_head(outfit, head, parents, bind):
    """One extra headgear module per class, on the same skeleton with a small map set."""
    folder = SOURCE / "Characters"
    bpy.ops.wm.open_mainfile(filepath=str(folder / f"{outfit}_{head}.blend"), load_ui=False, use_scripts=False)
    rig, hierarchy, rest = skeleton()
    require(hierarchy == parents, f"Bone hierarchy changed in {outfit}_{head}")
    for bone in bind:
        close(rest[bone], bind[bone], f"{head} rest matrix {bone}")
    obj, = objects('MESH')
    require(obj.name == f"SKM_{outfit}_Helmet{head}", f"Unexpected module {obj.name}")
    round_trip(folder, {obj.name: mesh_state(obj, rig, True)}, parents, bind, True)


def append_heads(outfit, rig):
    """Add the other headgear to the open outfit, so the floor check covers it too."""
    for head in HEADS.get(outfit, ()):
        name = f"SKM_{outfit}_Helmet{head}"
        with bpy.data.libraries.load(str(SOURCE / "Characters" / f"{outfit}_{head}.blend")) as (_, target):
            target.objects = [name]
        obj, = target.objects
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = rig
        for modifier in obj.modifiers:
            if modifier.type == 'ARMATURE':
                modifier.object = rig


def verify(name):
    field = name.startswith("Field")
    folder = SOURCE / ("Characters" if field else "Weapons")
    bpy.ops.wm.open_mainfile(filepath=str(folder / f"{name}.blend"), load_ui=False, use_scripts=False)
    close(bpy.context.scene.unit_settings.scale_length, .01, "Expected centimetres", 1e-6)
    rig, parents, bind = skeleton()
    if field:
        require({"kit_back", "head", "hand_l", "hand_r", "pelvis", "spine_01"} <= parents.keys(),
                "Missing operator joints")
        pivots = {"root": (0, 0, 0), "weapon_r": (33, -12, 134)}
    else:
        pivots = dict(PIVOTS, muzzle=(81 if name == "Alder" else 54, 0, 7))
    for bone, location in pivots.items():
        close(bind[bone][:3, 3], location, f"{name} pivot {bone}")
    expected = {f"SKM_{name}_{m}" for m in MODULES} if field else {f"SKM_{name}"}
    meshes = {obj.name: mesh_state(obj, rig, True) for obj in objects('MESH')}
    require(meshes.keys() == expected, f"Unexpected modules in {name}")
    sequences = {}
    for kind in (("Field", "FieldFP") if field else (name,)):
        clips = DURATIONS if field else ["Reload" + name]
        samples = {clip: sample(rig, bpy.data.actions[f"AN_{kind}_{clip}"], clip) for clip in clips}
        if field:
            check_contacts(samples, bind, first_person=kind == "FieldFP")
            if kind == "Field":
                check_stride(samples, bind)
                append_heads(name, rig)
                check_floor(rig)
        sequences.update({(kind, clip): poses for clip, poses in samples.items()})
    round_trip(folder, meshes, parents, bind, field and skinned(name))
    for (kind, clip), source in sequences.items():
        rig, _ = import_fbx(folder / "Animations" / f"AS_{kind}_{clip}.fbx", parents)
        require(not objects('MESH'), f"Unexpected geometry in {clip}")
        action, = bpy.data.actions
        imported = sample(rig, action, clip)
        close(imported, source, f"{kind} {clip} animated joints", .01)
        sequences[kind, clip] = imported
        print(f"  {len(source)} samples at 30 Hz")
    return parents, bind, sequences


if __name__ == "__main__":
    outfits = [verify(name) for name in OUTFITS]
    for name, (parents, bind, _) in zip(OUTFITS, outfits):
        for head in HEADS.get(name, ()):
            verify_head(name, head, parents, bind)
    modern = outfits[0]
    for other in outfits[1:]:
        require(modern[0] == other[0], "Inconsistent Field hierarchy")
        for joint in modern[1]:
            close(modern[1][joint], other[1][joint], f"Outfit mismatch at {joint}")
    for name in ("Alder", "Kestrel"):
        gun = verify(name)
        for actor in outfits:
            check_reload(actor, gun, name)
    print("Field source and FBX checks passed.")

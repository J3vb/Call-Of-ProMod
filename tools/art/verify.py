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
    require(bpy.ops.import_scene.fbx(filepath=str(path)) == {'FINISHED'}, f"Invalid FBX {path.name}")
    rig, hierarchy, bind = skeleton()
    require(hierarchy == parents, f"Bone hierarchy changed in {path.name}")
    return rig, bind


def check_textures(material):
    images = [node.image for node in material.node_tree.nodes if node.type == 'TEX_IMAGE']
    paths = {Path(bpy.path.abspath(img.filepath)).resolve() for img in images if img}
    expected = {SOURCE / "Materials" / f"T_Field_{k}.png" for k in ("BC", "N", "ORM")}
    require(paths == expected, f"Missing or unexpected material references in {material.name}")
    for img in images:
        require(img.filepath.startswith("//"), f"Non-portable path for {img.name}")
        require(tuple(img.size) in {(2048, 2048), (4096, 4096)}, f"Cannot decode {img.name}")
        expected_space = 'sRGB' if img.filepath.endswith('_BC.png') else 'Non-Color'
        require(img.colorspace_settings.name == expected_space, f"Wrong color space for {img.name}")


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
    if source:
        check_textures(material)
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
    return vertices, indices, check_uv(mesh), weights, normals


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


def check_contacts(samples, bind):
    """Check independent bone tracks against the shared two-handed bind pose."""
    names = sorted(bind)
    grip = "weapon_r"
    for clip, poses in samples.items():
        weapon = poses[:, names.index(grip)] @ np.linalg.inv(bind[grip])
        for hand, release in (("hand_l", "ReloadKestrel"), ("hand_r", "ReloadAlder")):
            if clip != release:
                close(poses[:, names.index(hand)], weapon @ bind[hand],
                      f"{hand} lost the grip in {clip}", .01)
        if clip == "ADS":
            for x in (0, 39, 76):
                sight = weapon[-1] @ (33 + x, -12, 146, 1)
                close(sight[1:3], (0, 164), "Sight is off the camera axis", .01)
    close(samples["Jump"][-1], samples["Land"][0], "Jump to Land discontinuity", .01)
    for clip in ("Land", "Switch", "Equip", "ReloadAlder", "ReloadKestrel"):
        close(samples[clip][-1], samples["Idle"][0], f"Discontinuous return from {clip}", .01)


def verify(name):
    field = name.startswith("Field")
    kind = "Field" if field else name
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
    clips = DURATIONS if field else ["Reload" + kind]
    samples = {clip: sample(rig, bpy.data.actions[f"AN_{kind}_{clip}"], clip) for clip in clips}
    if field:
        check_contacts(samples, bind)
    for model, (vertices, indices, uvs, weights, normals) in meshes.items():
        rig, imported = import_fbx(folder / f"{model}.fbx", parents)
        for bone in bind:
            close(imported[bone], bind[bone], f"{model} rest matrix {bone}")
        obj, = objects('MESH')
        got, imported_indices, uv, skin, imported_normals = mesh_state(obj, rig, False)
        close(got, vertices, f"{model} vertex positions")
        require(np.array_equal(indices, imported_indices), f"{model} connectivity changed")
        dot = np.einsum("ij,ij->i", normals, imported_normals)
        require(dot.min() > .999, f"{model} split normal changed at corner {dot.argmin()} ({dot.min()})")
        close(uv, uvs, f"{model} trim coordinates", 1e-6)
        require(weights == skin, f"{model} skin changed")
        print(f"  {len(got)} vertices, {len(uv)} triangles, {len(bind)} bones")
    for clip, source in samples.items():
        rig, _ = import_fbx(folder / "Animations" / f"AS_{kind}_{clip}.fbx", parents)
        require(not objects('MESH'), f"Unexpected geometry in {clip}")
        action, = bpy.data.actions
        close(sample(rig, action, clip), source, f"{kind} {clip} animated joints", .01)
        print(f"  {len(source)} samples at 30 Hz")
    return parents, bind


if __name__ == "__main__":
    modern, modern_bind = verify("FieldModern")
    heritage, heritage_bind = verify("FieldHeritage")
    require(modern == heritage, "Inconsistent Field hierarchy")
    for joint in modern:
        close(modern_bind[joint], heritage_bind[joint], f"Outfit mismatch at {joint}")
    verify("Alder")
    verify("Kestrel")
    print("Field source and FBX checks passed.")

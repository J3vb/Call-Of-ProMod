"""Check the world-body loops and falls on every outfit: ground contact, sliding, seams and the FBX files."""

from math import cos, radians, sin
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import body_motion as body

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource" / "Characters"
OUTFITS = sorted((p.stem for p in SOURCE.glob("Field*.blend")), key=lambda name: (name != "FieldModern", name))
# Head, chest and pelvis of FieldHitbox.cpp, with Y flipped to this left-positive frame.
SHAPES = {"Walk": ((15, -3, 154), (6, -1, 121), (0, 0, 84)), "Dash": ((24, -5, 150), (12, -3, 118), (0, 0, 82)),
          "Crouch": ((22, -8, 98), (5, -1, 69), (-11, 2, 36)), "Crawl": ((17, -5, 55), (-2, 0, 32), (-37, 0, 17)),
          "Climb": ((17, -4, 159), (8, -1, 126), (2, 2, 89))}
errors = []


def expect(condition, message):
    if not condition:
        errors.append(message)
        print("FAIL", message, flush=True)


def apply(rig, rest, deltas):
    deltas = dict(deltas, root=Matrix.Identity(4))
    for bone in rig.pose.bones:
        if bone.name not in deltas:
            bone.matrix_basis = Matrix.Identity(4)
            continue
        parent = bone.parent
        while parent and parent.name not in deltas:
            parent = parent.parent
        relative = deltas[parent.name].inverted() @ deltas[bone.name] if parent else deltas[bone.name]
        bone.matrix_basis = rest[bone.name].inverted() @ relative @ rest[bone.name]


def tracks(rest):
    for name in body.CLIPS:
        frames = body.DURATIONS[name]
        poses = [body.pose(name, i / frames, rest) for i in range(frames + 1)]
        yield name, frames, poses


def check_motion(rest):
    for name, frames, poses in tracks(rest):
        key = next((k for k in SHAPES if name.startswith(k)), None)
        if name in body.LOOPS:
            for bone in poses[0]:
                gap = max(abs(a - b) for x, y in zip(poses[0][bone], poses[-1][bone]) for a, b in zip(x, y))
                expect(gap < .01, f"{name} loop seam at {bone}: {gap:.3f}")
        for i in range(frames):
            for bone in ("hand_l", "hand_r", "foot_l", "foot_r", "head"):
                hop = ((poses[i + 1][bone] @ rest[bone].translation) - (poses[i][bone] @ rest[bone].translation)).length
                expect(hop < 36, f"{name} {bone} jumps {hop:.1f} cm at frame {i + 1}")
        if key:
            means = []
            for bone, point, shape in (("head", (0, 0, 164), 0), ("spine_03", (0, 0, 130), 1), ("pelvis", (0, 0, 94), 2)):
                mean = sum(((p[bone] @ Vector(point)) for p in poses[:-1]), Vector()) / frames
                worst = max(((p[bone] @ Vector(point)) - Vector(SHAPES[key][shape])).length for p in poses)
                means.append(f"{tuple(round(v) for v in mean)} off {worst:.0f}")
            print(f"{name:9s} head {means[0]}  chest {means[1]}  pelvis {means[2]}")
        if name.startswith(("Walk", "Crouch", "Dash")):
            angle = radians(body.COMPASS[name[4 if name[0] in "WD" else 6:] or "F"])
            go = Vector((cos(angle), sin(angle), 0))
            pace = body.stride_length(name) / frames
            hold = {"W": .25, "C": .42, "D": .19}[name[0]]
            for bone, side, offset in (("foot_l", 1, 0), ("foot_r", -1, frames // 2)):
                previous = None
                for i in range(int(hold * frames)):
                    delta = poses[(offset + i) % frames][bone]
                    # Pick the heel or the toe, whichever touches the ground.
                    x = -7 if (delta @ Vector((-7, 0, 0))).z < (delta @ Vector((19, 0, 0))).z else 19
                    spot = {p: delta @ Vector((p, 12 * side, 0)) + go * pace * i for p in (-7, 19)}
                    expect(abs(spot[x].z) < .2, f"{name} {bone} is {spot[x].z:.2f} cm off the ground")
                    if previous:
                        slide = min((spot[p] - previous[p]).length for p in spot)
                        expect(slide < .3, f"{name} {bone} slides {slide:.2f} cm at frame {i}")
                    previous = spot


# Centimetres below the floor. Packs, pouches and coats on the trunk give way under a lying body.
LIMITS = {"firm": {"Fall": -2.5, "Crawl": -.3, "": -.3}, "soft": {"Fall": -8, "Crawl": -2.5, "": -.3}}
TRUNK = ("pelvis", "spine", "thigh", "clavicle")
SOFT = {}


def soft_points(obj):
    """Vertices that hang on the trunk only."""
    key = obj.data.name
    if key not in SOFT:
        trunk = {g.index for g in obj.vertex_groups if g.name.startswith(TRUNK)}
        SOFT[key] = np.array([all(g.group in trunk for g in v.groups) for v in obj.data.vertices])
    return SOFT[key]


def check_obstacle(name, clip, frames, poses, rig, rest, modules):
    """Boots, knees and gear stay out of the wall, and the left hand stays in place on its edge."""
    worst, held = (0, 0, ""), []
    for i in range(frames + 1):
        left, across = body.obstacle_at(clip, i / frames)
        apply(rig, rest, poses[i])
        graph = bpy.context.evaluated_depsgraph_get()
        for obj in modules:
            data = obj.evaluated_get(graph).data
            points = np.empty(3 * len(data.vertices), dtype=np.float32)
            data.vertices.foreach_get("co", points)
            inside = np.minimum(points[0::3] - (body.WALL - across), left - points[2::3])
            if inside.max() > worst[0]:
                at = int(inside.argmax())
                near = obj.data.vertices[at].groups if len(obj.data.vertices) == len(data.vertices) else ()
                worst = float(inside.max()), i, "+".join(obj.vertex_groups[g.group].name for g in near)
        hand = poses[i]["hand_l"] @ rest["hand_l"].translation
        if body.EDGE - left + across <= body.OBSTACLES[clip]["hand"][0]:
            held.append(hand + Vector((across, 0, -left)))
    slide = max((a - held[0]).length for a in held)
    print(f"{name} {clip:9s} {worst[0]:.2f} cm into the wall ({worst[2]}, frame {worst[1]}), hand moves {slide:.2f} cm", flush=True)
    expect(worst[0] < 1.5, f"{name} {clip} {worst[2]} {worst[0]:.2f} cm into the wall at {worst[1]}")
    expect(slide < .5, f"{name} {clip} hand moves {slide:.2f} cm on the edge")


def check_surface(name):
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE / f"{name}.blend"), load_ui=False, use_scripts=False)
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    rig.animation_data_clear()
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    if not MASTER:
        MASTER["rest"] = rest
        check_motion(rest)
    modules = [o for o in bpy.data.objects if o.type == 'MESH']
    for clip, frames, poses in tracks(rest):
        if clip == "Climb":
            continue
        if clip in body.LEDGES:
            check_obstacle(name, clip, frames, poses, rig, rest, modules)
            continue
        low = {}
        for i in range(0, frames + 1, 1 if clip.startswith("Crawl") else 2):
            apply(rig, rest, poses[i])
            graph = bpy.context.evaluated_depsgraph_get()
            for obj in modules:
                data = obj.evaluated_get(graph).data
                points = np.empty(3 * len(data.vertices), dtype=np.float32)
                data.vertices.foreach_get("co", points)
                part, height = obj.name.split("_")[-1], points[2::3]
                same = len(obj.data.vertices) == len(data.vertices)
                soft = soft_points(obj) if same else np.zeros(len(height), bool)
                for kind, chosen in (("firm", ~soft), ("soft", soft)):
                    if chosen.any():
                        index = int(np.where(chosen, height, 99).argmin())
                        near = obj.data.vertices[index].groups if same else ()
                        bone = "+".join(obj.vertex_groups[g.group].name for g in near)
                        low[kind] = min(low.get(kind, (99, 0, "", "")), (float(height[index]), i, part, bone))
        for kind, (depth, frame, part, bone) in low.items():
            limit = LIMITS[kind]["Fall" if clip.startswith("Fall") else "Crawl" if clip.startswith("Crawl") else ""]
            expect(depth > limit, f"{name} {clip} {part} {bone} {depth:.2f} cm under the floor at {frame}")
        depth, frame, part, bone = min(low.values())
        print(f"{name} {clip:9s} lowest {depth:6.2f} cm ({part}, {bone}, frame {frame})", flush=True)
        # A head module such as FieldModern_Sniper has no body to touch the floor with.
        expect(depth < 1.5 or "_" in name, f"{name} {clip} floats")


def check_files():
    """The exported tracks must return the authored joints, and the game must know every clip."""
    code = (ROOT / "CallOfProMod/Source/CallOfProMod/Equipment/FieldStride.cpp").read_text()
    known = set(re.findall(r'TEXT\("(\w+)"\)', code))
    expect(known - {"Walk"} == set(body.CLIPS), f"FieldStride.cpp and body_motion.py differ: {known ^ set(body.CLIPS)}")
    for key, length in body.WALK.items():
        row = re.search(rf'"Walk{key}"\), TEXT\("Crouch{key}"\), (\d+)', code)
        expect(key == "F" or row and int(row[1]) == length, f"Stride length of Walk{key} differs in the game")
    for name, frames in body.DURATIONS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.scale_length = .01
        bpy.ops.import_scene.fbx(filepath=str(SOURCE / "Animations" / f"AS_Field_{name}.fbx"),
                                 use_anim=True, ignore_leaf_bones=False)
        rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
        first, last = rig.animation_data.action.frame_range
        expect(round(last - first) == frames, f"{name}.fbx has {last - first} frames")
        rest = MASTER["rest"]
        for i in (0, frames // 3, frames):
            bpy.context.scene.frame_set(round(first) + i)
            for bone, delta in body.pose(name, i / frames, rest).items():
                got = (rig.matrix_world @ rig.pose.bones[bone].matrix).translation
                gap = (got - (delta @ rest[bone]).translation).length
                expect(gap < .05, f"{name}.fbx {bone} is off by {gap:.2f} cm at frame {i}")


MASTER = {}


if __name__ == "__main__":
    for outfit in [o for o in OUTFITS if o in sys.argv] or OUTFITS:
        check_surface(outfit)
    check_files()
    print(f"{len(errors)} problems")
    sys.exit(bool(errors))

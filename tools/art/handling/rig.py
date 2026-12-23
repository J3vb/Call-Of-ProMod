"""The arms and one weapon in a scene, posed from a clip."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import hands
import motion
import style

try:
    import grips
except ImportError:  # The fitted holds come with the shared hands.
    grips = None

GRIP = motion.GRIP
EYE = Vector((9, 0, 164))
SIDES = ("l", "r")


class Hold:
    """The bind grip, moved to the places of this gun. The hands package replaces it with a fitted grip."""

    def __init__(self, rest, right=(0, 0, 0), left=(0, 0, 0)):
        self.places = {}
        for side, offset in (("r", right), ("l", left)):
            m = hands.rest_frame(rest, side)
            m.translation = m.translation - GRIP + Vector(offset)
            self.places[side] = m

    def palm(self, side):
        return self.places[side]

    def shape(self, side):
        return {f"{digit}_{i:02}_{side}": Quaternion() for digit in hands.DIGITS for i in (1, 2, 3)}


def load(path):
    with bpy.data.libraries.load(str(path)) as (src, dst):
        dst.objects = src.objects
    for obj in dst.objects:
        bpy.context.collection.objects.link(obj)
    return list(dst.objects)


class Rig:
    def __init__(self, arms, gun, spec, hold=None):
        self.arms, self.gun, self.spec = arms, gun, spec
        for obj in (arms, gun):
            obj.animation_data_create()
            obj.animation_data.action = None
        self.rest = {b.name: b.matrix_local.copy() for b in arms.data.bones}
        self.bones = {b.name: b.head_local.copy() for b in gun.data.bones}
        self.bones["gun"] = self.bones["world"] = Vector()
        self.hold = hold or (grips.Fitted(spec.NAME, self.rest) if grips else Hold(self.rest, **getattr(spec, "HOLD", {})))
        self.cache = {}
        self.base = motion.field_pose("Idle", 0, self.rest, True)
        pistol = getattr(spec, "PISTOL", False)
        self.stance = Vector((40 + 7 * pistol, -11, 148 + 12 - spec.SIGHT)) + Vector(style.PLACE)

    def shape(self, side, name):
        key = side, name
        if key not in self.cache:
            custom = getattr(self.hold, "pose", None)
            self.cache[key] = (self.hold.shape(side) if name == "hold" else
                               custom(side, name) if custom else hands.shape_pose(self.rest, side, name))
        return self.cache[key]

    def solve(self, clip, t):
        """Delta of every arm bone from its rest place, and what the arms had trouble with."""
        deltas = dict(self.base)
        resting = motion.at(self.stance, (0, 2.5, 0), GRIP)
        to_grip = Matrix.Translation(GRIP)
        gun = resting @ to_grip @ clip.gun_at(t) @ to_grip.inverted()
        deltas["weapon_r"] = gun
        trouble = {}
        for side in SIDES:
            arm, elbow, hand = [f"{key}_{side}" for key in ("upperarm", "lowerarm", "hand")]
            palm = gun @ to_grip @ clip.palm_at(side, t, self)
            delta = palm @ hands.rest_frame(self.rest, side).inverted()
            goal = delta @ self.rest[hand].translation
            if grips:
                # The player never sees the shoulders. They sit where the arm keeps an easy bend.
                start = deltas[arm] @ self.rest[arm].translation
                deltas[arm] = Matrix.Translation(grips.shoulder(self.rest, side, start, goal) - start) @ deltas[arm]
            reach = motion.solve(deltas, self.rest, (arm, elbow, hand), goal, clip.pole_at(side, t))
            deltas[hand] = Matrix.Translation(reach - goal) @ delta
            fore = self.rest[hand].translation - self.rest[elbow].translation
            bend, twist = hands.wrist_report(side, fore, deltas[elbow], deltas[hand])
            trouble[side] = (reach - goal).length, bend, twist
            # A forearm turns over its whole length. Half of the twist keeps the sleeve and the wrist round.
            hinge = deltas[elbow] @ self.rest[elbow].translation
            axis = (deltas[elbow].to_3x3() @ fore).normalized()
            roll = Matrix.Rotation(radians(twist * .55), 4, axis)
            deltas[elbow] = Matrix.Translation(hinge) @ roll @ Matrix.Translation(-hinge) @ deltas[elbow]
            turns = clip.fingers_at(side, t, self)
            frame = hands.rest_frame(self.rest, side).to_3x3()
            parent = "hand_" + side
            for digit in hands.DIGITS:
                above = deltas[parent]
                for i in (1, 2, 3):
                    key = f"{digit}_{i:02}_{side}"
                    joint = self.rest[key].translation
                    spin = frame @ turns[key].to_matrix() @ frame.transposed()
                    world = deltas[parent].to_3x3() @ spin
                    deltas[key] = Matrix.Translation(above @ joint) @ world.to_4x4() @ Matrix.Translation(-joint)
                    above = deltas[key]
        return deltas, trouble

    def parts(self, clip, t):
        moved = {}
        for bone in self.gun.data.bones:
            if bone.name in clip.parts or bone.name in clip.scales:
                moved[bone.name] = clip.part_at(bone.name, t, self), clip.shown(bone.name, t)
        return moved


def curves(action, rig):
    """F-curves of an action in Blender 4.3 and in the layered actions of Blender 5."""
    if hasattr(action, "fcurves"):
        return action.fcurves
    slot = action.slots.new(id_type='OBJECT', name=rig.name)
    strip = action.layers.new("Base").strips.new(type='KEYFRAME')
    return strip.channelbag(slot, ensure=True).fcurves


def write(rig, name, poses, moving):
    """An action with one linear key per frame. `poses` holds matrix_basis values per bone."""
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    bag = curves(action, rig)
    for key in poses[0]:
        bone = rig.pose.bones[key]
        bone.rotation_mode = 'QUATERNION'
        rows, last = [], None
        for pose in poses:
            place, spin, scale = pose[key].decompose()
            if last and spin.dot(last) < 0:
                spin.negate()
            last = spin
            rows.append((spin, place, scale))
        tracks = [("rotation_quaternion", 0, 4)]
        if key in moving:
            tracks += [("location", 1, 3), ("scale", 2, 3)]
        for prop, slot, size in tracks:
            for i in range(size):
                curve = bag.new(bone.path_from_id(prop), index=i)
                curve.keyframe_points.add(len(rows))
                for step, row in enumerate(rows):
                    point = curve.keyframe_points[step]
                    point.co = step + 1, row[slot][i]
                    point.interpolation = 'LINEAR'
                curve.update()
    return action


def bake(rig, clip):
    """Write both actions of a clip and return them with the trouble report per frame."""
    arm_poses, gun_poses, report = [], [], []
    for step in range(clip.frames + 1):
        t = min(clip.seconds, step / clip.fps)
        deltas, trouble = rig.solve(clip, t)
        report.append((t, trouble))
        deltas["root"] = Matrix.Identity(4)
        pose = {}
        for bone in rig.arms.data.bones:
            if bone.name not in deltas:
                continue
            parent = bone.parent
            while parent and parent.name not in deltas:
                parent = parent.parent
            relative = deltas[parent.name].inverted() @ deltas[bone.name] if parent else deltas[bone.name]
            rest = rig.rest[bone.name]
            pose[bone.name] = rest.inverted() @ relative @ rest
        arm_poses.append(pose)
        # Every bone gets keys, or it would keep the pose of the clip before.
        moved = {bone.name: Matrix.Identity(4) for bone in rig.gun.data.bones}
        for key, (delta, shown) in rig.parts(clip, t).items():
            rest = rig.gun.data.bones[key].matrix_local
            local = rest.inverted() @ delta @ rest
            moved[key] = local if shown else local @ Matrix.Scale(.0001, 4)
        gun_poses.append(moved)
    gun = rig.spec.NAME
    arms = write(rig.arms, f"AN_FieldFP_{gun}_{clip.name}", arm_poses, ("root", "pelvis", "upperarm_l", "upperarm_r", "weapon_r"))
    parts = write(rig.gun, f"AN_{gun}_{clip.name}", gun_poses, set(gun_poses[0]))
    return arms, parts, report


def assign(rig, action):
    rig.animation_data.action = action
    if hasattr(action, "slots"):
        rig.animation_data.action_slot = action.slots[0]


def mount(rig):
    """Keep the gun in the hand while the timeline runs."""
    bone = rig.rest["weapon_r"]
    holder = bpy.data.objects.new("Hand", None)
    bpy.context.collection.objects.link(holder)
    link = holder.constraints.new('COPY_TRANSFORMS')
    link.target, link.subtarget = rig.arms, "weapon_r"
    rig.gun.parent = holder
    rig.gun.matrix_parent_inverse = Matrix.Identity(4)
    rig.gun.matrix_basis = bone.inverted() @ Matrix.Translation(GRIP)

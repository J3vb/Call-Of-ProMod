"""Bake local bone curves from original, centimetre-scale blocking at 30 Hz.

All scene transforms below are deltas from the rest mesh. Keep the root fixed
so movement, camera response and gameplay timing stay outside the clips.
"""

from math import cos, radians, sin, sqrt, tau

import bpy
from mathutils import Euler, Matrix, Vector


# Frame intervals. Include both endpoints so adjacent clips and loops can match.
DURATIONS = {
    "Idle": 90, "Walk": 20, "Sprint": 16, "Jump": 25, "Land": 9,
    "Crouch": 8, "Prone": 15, "LeanL": 6, "LeanR": 6, "Equip": 9,
    "Switch": 14, "ReloadAlder": 31, "ReloadKestrel": 36, "ADS": 7,
}
GRIP = Vector((33, -12, 134))
translate = Matrix.Translation


def ease(t, start=0, end=1):
    u = min(1, max(0, (t - start) / (end - start)))
    return u * u * (3 - 2 * u)


def pulse(t, start, peak, release, end):
    return ease(t, start, peak) - ease(t, release, end)


def at(point, angles=(0, 0, 0), pivot=(0, 0, 0)):
    rotation = Euler(tuple(radians(a) for a in angles)).to_matrix().to_4x4()
    return translate(point) @ rotation @ translate(-Vector(pivot))


def solve(deltas, rest, chain, target, pole):
    """Two rigid segments using the rig's measured lengths and a pole vector."""
    upper, lower, tip = chain
    start, joint, end = [rest[name].translation for name in chain]
    base = deltas[upper] @ start
    direction = target - base
    a, b = (joint - start).length, (end - joint).length
    reach = min(max(direction.length, abs(a - b) + 0.01), a + b - 0.01)
    axis = direction.normalized()
    pole = Vector(pole)
    outward = (pole - axis * pole.dot(axis)).normalized()
    along = (a * a + reach * reach - b * b) / (2 * reach)
    hinge = base + axis * along + outward * sqrt(max(0, a * a - along * along))
    for name, old, new, origin in (
        (upper, joint - start, hinge - base, start),
        (lower, end - joint, base + axis * reach - hinge, joint),
    ):
        pos = base if name == upper else hinge
        rot = old.rotation_difference(new).to_matrix().to_4x4()
        deltas[name] = translate(pos) @ rot @ translate(-origin)
    return base + axis * reach


def reload_parts(name, t):
    """Shared timing for the weapon and hand targets in weapon space."""
    if name == "ReloadAlder":
        lift = pulse(t, 0.16, 0.24, 0.70, 0.79)
        travel = pulse(t, 0.24, 0.38, 0.56, 0.70)
        return {"bolt": at((-7 * travel, 0, 7), (-55 * lift, 0, 0), (0, 0, 7))}
    if name == "ReloadKestrel":
        drop = pulse(t, 0.25, 0.44, 0.52, 0.72)
        drift = pulse(t, 0.35, 0.48, 0.51, 0.63)
        return {"magazine": at((10 + 3 * drop, 2 * drift, 3 - 16 * drop),
                               (6 * drift, -9 * drift, 0), (10, 0, 3))}
    return {}


def weapon_pose(name, t):
    """Independent damped sight motion, authored around the grip."""
    phase = tau * t
    pos = Vector((40, -11, 148))
    angle = Vector((0, 2.5, 0))
    if name == "Idle":
        pos += Vector((0, 0.23 * sin(phase), 0.42 * sin(phase)))
        angle.y -= 0.28 * sin(phase)
    elif name in ("Walk", "Sprint"):
        sprint = name == "Sprint"
        if sprint:
            pos += Vector((1, 1, -17))
            angle += Vector((-17, 15, 22))
        else:
            pos.z -= 8
        sway = 1.65 if sprint else 0.85
        pos += sway * Vector((0.55 * sin(2 * phase), sin(phase), -cos(2 * phase)))
        angle += sway * Vector((1.1 * sin(phase), cos(2 * phase - 0.65), sin(phase)))
    elif name in ("Jump", "Land"):
        air = pulse(t, 0, 0.27, 0.49, 1) if name == "Jump" else 0
        fall = ease(t, 0.5, 1) if name == "Jump" else 1 - ease(t, 0, 0.45)
        impact = pulse(t, 0, 0.3, 0.32, 1) if name == "Land" else 0
        pos += Vector((-air, -air, -4 * air + 2 * fall - 6 * impact))
        angle += Vector((-5 * air, 5 * air - 2 * fall + 3 * impact, 2 * air))
    elif name in ("Prone", "Crouch"):
        prone = name == "Prone"
        pos += ease(t) * Vector((6, 0, -113) if prone else (-1, 0, -60))
        angle.y += 6 * sin(t * tau / 2) - 3 * ease(t)
    elif name in ("LeanL", "LeanR"):
        side = 1 if name == "LeanL" else -1
        pos.y += side * 32 * ease(t)
        angle.x -= side * 7 * ease(t)
    elif name in ("Equip", "Switch"):
        lower = 1 - ease(t) if name == "Equip" else pulse(t, 0, 0.46, 0.54, 1)
        pos += lower * Vector((-5, -3, -18))
        angle += lower * Vector((-22, 32, 15))
        angle.y -= 1.8 * pulse(t, 0.7, 0.86, 0.87, 1)
    elif name.startswith("Reload"):
        ready = pulse(t, 0, 0.22, 0.73, 1)
        if name == "ReloadKestrel":
            pos += ready * Vector((0, -2, 9))
            angle += ready * Vector((63, -10, 10))
        else:
            pos += ready * Vector((1, 6, 8))
            angle += ready * Vector((-28, -6, 10))
        angle.y += 2 * pulse(t, 0.62, 0.73, 0.75, 0.84)
    elif name == "ADS":
        # At full presentation both iron sights sit exactly on y=0, z=164.
        pos = pos.lerp(Vector((46, 0, 152)), ease(t))
        angle *= 1 - ease(t)
    return at(pos, angle, GRIP)


def foot_pose(name, t, side):
    """Plant through contact, lift the heel through swing and land in place."""
    p = Vector((8 * side, 12 * side, 9))
    pitch = 0
    if name in ("Walk", "Sprint"):
        sprint = name == "Sprint"
        phase = (t + (0.5 if side < 0 else 0)) % 1
        # Bound planted travel to the measured leg reach at default speed.
        contact = 0.21 if sprint else 0.24
        stride = (695 if sprint else 490) * DURATIONS[name] / 30 * contact
        swing = max(0, (phase - contact) / (1 - contact))
        lift = sin(swing * tau / 2) ** 2
        p.x = stride * (0.5 - min(1, phase / contact) + ease(swing))
        p.z += (40 if sprint else 24) * lift
        pitch = (57 if sprint else 34) * lift * (1 - ease(swing, 0.35, 0.8))
    elif name == "Prone":
        p = p.lerp(Vector((-116, 23 * side, 15)), ease(t, 0.13, 1))
        pitch = 146 * ease(t, 0.18, 0.93)
        # Roll off the toe, then settle on the padded boot cuff.
        angle = radians(pitch)
        p.z = max(p.z, 22.5 * sin(angle) + 9 * max(0, cos(angle)))
    elif name == "Crouch":
        p.y += side * 4 * ease(t)
    elif name in ("Jump", "Land"):
        air = pulse(t, 0, 0.34, 0.5, 1) if name == "Jump" else 0
        p.x += (14 if side > 0 else -22) * air
        p.z += (18 if side > 0 else 28) * air
        pitch = (18 if side > 0 else 42) * air
    return p, (0, pitch, 0)


def torso(name, t, rest):
    phase = tau * t
    crouch = ease(t) if name == "Crouch" else 0
    prone = ease(t) if name == "Prone" else 0
    lean = {"LeanL": 1, "LeanR": -1}.get(name, 0) * ease(t)
    pelvis = Vector((0, 0, 92))
    pelvis += Vector((-13 * crouch - 37 * prone, 4 * lean, -53 * crouch - 75 * prone))
    tilt = 6 + 19 * crouch + 60 * prone
    aim = ease(t) if name == "ADS" else 0
    tilt -= 1 * aim
    twist = 0
    if name in ("Walk", "Sprint"):
        sprint = name == "Sprint"
        pelvis.z -= (10 if sprint else 9) + 2 * sin(2 * phase)
        pelvis.y += 2 * cos(phase - 0.7)
        twist = (9 if sprint else 6) * sin(phase - 0.35)
        tilt += 13 if sprint else 4
    elif name == "Idle":
        tilt += 0.4 * sin(phase)
    elif name == "Land":
        compress = pulse(t, 0, 0.27, 0.30, 1)
        pelvis.z -= 11 * compress
        tilt += 9 * compress
    elif name == "Jump":
        tilt += 5 * sin(phase / 2)

    hip = at(pelvis, (0, 90 * prone, -twist), rest["pelvis"].translation)
    lumbar = rest["spine_01"].translation
    spine = at(hip @ lumbar, (-25 * lean, tilt, twist), lumbar)
    neck = rest["neck_01"].translation
    head = at(spine @ neck, (-7 * lean - 8 * aim, 8 * prone + 6 * aim, 0), neck)
    return {"pelvis": hip, "spine_01": spine, "neck_01": head}


def field_pose(name, t, rest):
    deltas = torso(name, t, rest)
    gun = weapon_pose(name, t)
    parts = reload_parts(name, t)
    prone = ease(t) if name == "Prone" else 0
    for side, suffix in ((1, "_l"), (-1, "_r")):
        thigh, calf, foot = [key + suffix for key in ("thigh", "calf", "foot")]
        target, angles = foot_pose(name, t, side)
        deltas[thigh] = deltas["pelvis"]
        knee_pole = (1 - prone, side * (0.22 + prone), -0.5 * prone)
        ankle = solve(deltas, rest, (thigh, calf, foot), target, knee_pole)
        deltas[foot] = at(ankle, angles, rest[foot].translation)

        arm, elbow, hand = [key + suffix for key in ("upperarm", "lowerarm", "hand")]
        palm = gun.copy()
        if side > 0 and "magazine" in parts:
            grasp = pulse(t, 0.06, 0.24, 0.73, 0.95)
            around = pulse(t, 0.04, 0.14, 0.15, 0.24) + pulse(t, 0.73, 0.82, 0.83, 0.96)
            mag = parts["magazine"] @ Vector((13, 0, -14.5))
            palm = palm @ translate((mag - Vector((21, 0, 2.3))) * grasp + Vector((0, 5, -3)) * around)
        if side < 0 and "bolt" in parts:
            grasp = pulse(t, 0, 0.16, 0.79, 0.99)
            knob = parts["bolt"] @ Vector((1.81, -5.64, 3.89))
            palm = palm @ translate(knob * grasp)

        deltas[arm] = deltas["spine_01"]
        wrist = rest[hand].translation
        goal = palm @ wrist
        reach = solve(deltas, rest, (arm, elbow, hand), goal, (-0.3, 0.8 * side, -1))
        deltas[hand] = translate(reach - goal) @ palm
    # Break contact before travelling and close the fingers again on arrival.
    for side in ("_l", "_r"):
        for digit in ("thumb", "index", "middle", "ring", "pinky"):
            deltas[digit + "_01" + side] = deltas["hand" + side]
    if parts:
        left = "magazine" in parts
        release = (pulse(t, .04, .13, .15, .24) + pulse(t, .73, .81, .84, .96)
                   if left else pulse(t, 0, .07, .09, .16) + pulse(t, .79, .86, .9, 1))
        side = "_l" if left else "_r"
        for index, digit in enumerate(("thumb", "index", "middle", "ring", "pinky")):
            key = digit + "_01" + side
            joint = rest[key].translation
            if left:
                angle = (-19 if not index else 17 + 2 * index, 0, 0)
            else:
                angle = (0, 0, 13 if not index else -18)
            flex = at(joint, tuple(a * release for a in angle), joint)
            deltas[key] = deltas["hand" + side] @ flex
    # The rifle stays supported while the right hand leaves to work the bolt.
    deltas["weapon_r"] = gun
    return deltas


def create_actions(rig, kind):
    """Return one independent Action per clip, without mutating the current pose."""
    rest = {b.name: b.matrix_local for b in rig.data.bones}
    clips = DURATIONS if kind == "Field" else ["Reload" + kind]
    actions = {}
    for name in clips:
        action = bpy.data.actions.new(f"AN_{kind}_{name}")
        action.use_fake_user = True
        actions[name] = action
        curves = {}
        previous = {}
        for step in range(DURATIONS[name] + 1):
            t = step / DURATIONS[name]
            deltas = field_pose(name, t, rest) if kind == "Field" else reload_parts(name, t)
            deltas["root"] = Matrix.Identity(4)
            for key, delta in deltas.items():
                bone = rig.pose.bones[key]
                parent = bone.parent
                while parent and parent.name not in deltas:
                    parent = parent.parent
                relative = deltas[parent.name].inverted() @ delta if parent else delta
                local = rest[key].inverted() @ relative @ rest[key]
                q = local.to_quaternion()
                if key in previous and q.dot(previous[key]) < 0:
                    q.negate()
                previous[key] = q
                values = {"rotation_quaternion": q}
                if key in ("root", "pelvis", "weapon_r", "bolt", "magazine"):
                    values["location"] = local.translation
                for prop, components in values.items():
                    path = bone.path_from_id(prop)
                    for i, value in enumerate(components):
                        if (path, i) not in curves:
                            curve = action.fcurves.new(path, index=i, action_group=key)
                            curve.keyframe_points.add(DURATIONS[name] + 1)
                            curves[path, i] = curve
                        point = curves[path, i].keyframe_points[step]
                        point.co = (step + 1, value)
                        point.interpolation = 'LINEAR'
        for curve in curves.values():
            curve.update()
    return actions

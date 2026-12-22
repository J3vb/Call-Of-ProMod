"""Bake local bone curves from centimetre-scale pose targets at 30 Hz.

All scene transforms below are deltas from the rest mesh. Keep the root fixed
so movement, camera response and gameplay timing stay outside the clips.
"""

from math import cos, radians, sin, sqrt, tau

import bpy
from mathutils import Euler, Matrix, Vector

import digits
import grips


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


def stretch(deltas, rest, chain, goal):
    """Swing the unseen shoulder forward when the arm alone falls short of the weapon."""
    clavicle, upper, lower, hand = chain
    base = deltas[clavicle]
    pivot, joint = base @ rest[clavicle].translation, base @ rest[upper].translation
    points = [rest[name].translation for name in chain[1:]]
    length = .985 * ((points[1] - points[0]).length + (points[2] - points[1]).length)
    axis = (joint - pivot).cross(goal - joint).normalized()

    def swing(angle):
        return translate(pivot) @ Matrix.Rotation(angle, 4, axis) @ translate(-pivot)

    low, high = 0, radians(40)
    if (goal - joint).length <= length:
        return base
    for _ in range(24):
        middle = (low + high) / 2
        if (goal - swing(middle) @ joint).length > length:
            low = middle
        else:
            high = middle
    return swing(high) @ base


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


def breath(phase):
    # Short inhale, a pause and a slower release. Return to the neutral key.
    return sin(phase) + .17 * sin(2 * phase)


def handling(name, t):
    """Residual movement at the grip as the operating hand takes the load."""
    if name == "ReloadKestrel":
        tug = pulse(t, .26, .41, .43, .58)
        seat = pulse(t, .62, .72, .73, .84)
        return Vector((2.3 * tug - 3 * seat, 1.65 * tug - 2 * seat, -.8 * tug + seat))
    back = pulse(t, .24, .38, .4, .55)
    forward = pulse(t, .58, .7, .72, .85)
    return Vector((-1.7 * back + 2.5 * forward, -back + 1.8 * forward, -1.6 * back + .9 * forward))


def view_weapon_pose(name, t):
    """Independent damped sight motion, authored around the grip."""
    phase = tau * t
    pos = Vector((40, -11, 148))
    angle = Vector((0, 2.5, 0))
    if name == "Idle":
        pos += Vector((.1 * sin(phase), .24 * sin(phase), .42 * breath(phase)))
        angle += Vector((.24 * sin(phase), -.26 * breath(phase), .09 * sin(2 * phase)))
    elif name in ("Walk", "Sprint"):
        sprint = name == "Sprint"
        if sprint:
            pos += Vector((1, 1, -17))
            angle += Vector((-17, 15, 22))
        else:
            pos.z -= 8
        sway = 1.65 if sprint else .8
        pos += sway * Vector((.45 * sin(2 * phase), .9 * cos(phase - .8), -sin(2 * phase - .4)))
        angle += sway * Vector((1.05 * cos(phase), .7 * sin(2 * phase - 1), .8 * cos(phase - .4)))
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
        angle += handling(name, t) * .68
    elif name == "ADS":
        # At full presentation both iron sights sit exactly on y=0, z=164.
        pos = pos.lerp(Vector((46, 0, 152)), ease(t))
        angle *= 1 - ease(t)
        # Clear the sight line on the way up, then settle the last degree.
        angle.x += 2.6 * pulse(t, 0, .35, .39, .87)
        angle.y -= .35 * pulse(t, .45, .78, .82, 1)
    return at(pos, angle, GRIP)


# Rear face of the recoil pad in the operator bind space. Both props use
# this point, even when the grip and support hands travel during a reload.
PAD = GRIP + Vector((-27, 0, 3))


def world_weapon_pose(name, t, deltas):
    """Swing around the front of the right shoulder, independently of camera FOV."""
    phase = tau * t
    spine = deltas["spine_03"]
    seat = Vector((11.5, -14.6, 140.4))
    angles = Vector((-8, 15, 14))
    if name == "Idle":
        angles += Vector((.75 * sin(phase), -.9 * breath(phase),
                          .75 * sin(phase) + .21 * sin(2 * phase)))
    elif name in ("Walk", "Sprint"):
        sprint = name == "Sprint"
        if sprint:
            angles += Vector((-12, 8, 12))
            seat.x += .6
        sway = 1.8 if sprint else 1
        angles += sway * Vector((2.3 * cos(phase - .3), 1.75 * sin(2 * phase - .65),
                                 3.1 * cos(phase - .6)))
    elif name in ("Jump", "Land"):
        air = pulse(t, 0, .27, .49, 1) if name == "Jump" else 0
        fall = ease(t, .5, 1) if name == "Jump" else 1 - ease(t, 0, .45)
        impact = pulse(t, 0, .3, .32, 1) if name == "Land" else 0
        angles += Vector((-4 * air, 3 * air - 2 * fall + 6 * impact, 4 * air))
    elif name in ("Crouch", "Prone", "LeanL", "LeanR", "ADS"):
        # Draw up into the pocket before leveling the barrel.
        aim = ease(t)
        roll = {"LeanL": -7, "LeanR": 7}.get(name, 0)
        angles = angles.lerp(Vector((roll, 0, 0)), aim)
        # Guide the pad into the lifted shoulder. Align with the right
        # eyepiece as the head tips into the comb. Keep the muzzle level.
        if name == "ADS":
            angles.x += 3.2 * pulse(t, 0, .4, .43, .88)
            angles.y -= 1.2 * pulse(t, .45, .77, .81, 1)
        eye = deltas["head"] @ Vector((10, -4, 164))
        offset = Vector((8.5, 2.4, 9.6))
        if name == "Prone":
            offset.z += 2
        if name == "LeanL":
            offset.y += 1.5
        offset = at((0, 0, 0), (roll, 0, 0)) @ offset
        return at((spine @ seat).lerp(eye - offset, aim), angles, PAD)
    elif name in ("Equip", "Switch"):
        lower = 1 - ease(t) if name == "Equip" else pulse(t, 0, .46, .54, 1)
        seat += Vector((4, -3, -5)) * lower
        angles += Vector((-18, 19, 8)) * lower
        angles.y -= 2 * pulse(t, .7, .86, .87, 1)
    elif name.startswith("Reload"):
        ready = pulse(t, 0, .22, .73, 1)
        if name == "ReloadKestrel":
            angles += Vector((48, -22, 4)) * ready
        else:
            angles += Vector((-19, -15, 2)) * ready
        seat += Vector((3, -1, -3)) * ready
        angles += handling(name, t)
    return at(spine @ seat, angles, PAD)


def stride_target(name, t, side):
    """Roll from heel to toe, then tuck the trailing foot and drive it forward."""
    sprint = name == "Sprint"
    phase = (t + (.5 if side < 0 else 0)) % 1
    distance = (695 if sprint else 490) * DURATIONS[name] / 30
    contact = .19 if sprint else .25
    reach = 33 if sprint else 38
    push = 34 if sprint else 24
    heel = -5 if sprint else -10
    if phase <= contact:
        # Keep the contact point travelling backward at exactly ground speed.
        u = phase / contact
        pitch = heel * (1 - ease(u, 0, .28)) + push * ease(u, .55, 1)
        angle = radians(pitch)
        pivot = 19 if pitch >= 0 else -7
        x = reach - distance * phase + pivot * (1 - cos(angle)) + 9 * sin(angle)
        z = 9 * cos(angle) + pivot * sin(angle)
        width = 10.5
    else:
        u = (phase - contact) / (1 - contact)
        # Match the planted speeds at both ends and shorten the arc near
        # its apex so the knee can lead the recovering foot.
        rear = reach - distance * contact + 19 * (1 - cos(radians(push))) + 9 * sin(radians(push))
        front = reach - 7 * (1 - cos(radians(heel))) + 9 * sin(radians(heel))
        arc = sin(tau * u / 2)
        speed = distance * (1 - contact) * (1 - .65 * sqrt(arc))
        x = rear + (front - rear) * ease(u) - speed * u * (1 - u) * (1 - 2 * u)
        curl = 72 if sprint else 54
        pitch = push + (curl - push) * ease(u, 0, .25)
        pitch += (heel - curl) * ease(u, .25, .85)
        angle = radians(pitch)
        z = 9 * cos(angle) + (19 if pitch >= 0 else -7) * sin(angle)
        z += (28 if sprint else 17) * arc ** 2 * (1.3 - .8 * u)
        z += 5 * pulse(u, .57, .81, .87, 1)
        width = 10.5 + 2 * arc ** 2

    return Vector((x, side * width, z)), (0, pitch, 3 * side)


def foot_pose(name, t, side):
    if name in ("Walk", "Sprint"):
        return stride_target(name, t, side)
    p = Vector((18, 14, 9) if side > 0 else (-15, -16, 9))
    turn = 4 if side > 0 else -29
    pitch = 0
    if name == "Prone":
        p = p.lerp(Vector((-116, 23 * side, 15)), ease(t, 0.13, 1))
        # Keep the toe planted as the lowered knee takes the load.
        pitch = 126 * ease(t, 0.18, 0.93)
        # Roll across the last tread, the rounded toe and its upper edge.
        # Support points are in the boot profile relative to the ankle.
        angle = radians(pitch)
        toe = ((17.44, 9), (20.66, 7.16), (21.10, 6.30),
               (21.24, 4.30), (20.93, 1.70), (14.52, .66))
        p.z = max(x * sin(angle) + depth * cos(angle) for x, depth in toe)
        p.z += .14 * sin(angle)
    elif name == "Crouch":
        p.y += side * 4 * ease(t)
    elif name in ("Jump", "Land"):
        air = pulse(t, 0, 0.34, 0.5, 1) if name == "Jump" else 0
        p.x += (14 if side > 0 else -22) * air
        p.z += (18 if side > 0 else 28) * air
        pitch = (18 if side > 0 else 42) * air
    return p, (0, pitch, turn)


def torso(name, t, rest, first_person):
    """Solve the load at the pelvis first, then propagate it up the spine."""
    phase = tau * t
    crouch = ease(t) if name == "Crouch" else 0
    prone = ease(t) if name == "Prone" else 0
    lean = {"LeanL": 1, "LeanR": -1}.get(name, 0) * ease(t)
    aim = ease(t) if name == "ADS" else 0
    held = max(aim, abs(lean), crouch, prone)
    running = name in ("Walk", "Sprint")
    stance = 0 if first_person or running else 1 - prone
    pelvis = Vector((0, 0, 92))
    pelvis += Vector((-13 * crouch - 37 * prone, 4 * lean, -53 * crouch - 75 * prone))
    pelvis += Vector((2 + aim, 2.3 + .8 * aim, -3.2 - aim)) * stance
    hip_yaw = -11 * stance
    hip_roll = -2 * stance * (1 - held)
    tilt = 6 + 19 * crouch + 60 * prone + (7 + 3 * aim) * stance
    twist = 0 if first_person else -(19 - 9 * held) * (1 - prone)
    bank = -25 * lean + 2.5 * (1 - held) * stance
    roll = -18 * lean + 5 + 14 * held
    nod = 7 + 11 * held - 10 * prone
    gaze = 3 - 6 * held
    shrug = 0

    if running:
        sprint = name == "Sprint"
        stride = cos(phase)
        recoil = sin(2 * phase - .12)
        pelvis.z = (82 if sprint else 84) - (3.4 if sprint else 2.7) * recoil
        pelvis.y = 2.3 * cos(phase - .6)
        hip_roll = -3.8 * cos(phase - .7)
        hip_yaw = -(11 if sprint else 8) * stride
        # The chest counter-rotates against hip motion. The gaze stays level.
        twist += (9 if sprint else 6) * cos(phase - .38)
        tilt += (17 if sprint else 6) + 2 * sin(2 * phase - .6)
        bank = 3.5 * cos(phase - .75)
        roll = 2 + 1.4 * cos(phase - .85)
        nod += 1.6 * sin(2 * phase - 1)
        gaze = 2 * cos(phase - .6)
        shrug = 2.2 * sin(2 * phase - .88)
    elif name == "Idle":
        inhale = breath(phase)
        scan = pulse(t, .12, .31, .48, .81)
        pelvis.y += .9 * sin(phase)
        pelvis.z += .27 * inhale
        hip_roll -= .7 * sin(phase)
        hip_yaw -= 1.1 * sin(phase)
        tilt -= .85 * inhale
        bank += .6 * sin(phase)
        twist += 1.35 * sin(phase) - 1.4 * scan
        shrug = 1.6 * inhale
        gaze += 3.6 * sin(phase) - 9 * scan
        roll += 1.1 * inhale
        nod += .7 * sin(2 * phase) - 2 * scan
    elif name == "Land":
        compress = pulse(t, 0, .27, .3, 1)
        settle = pulse(t, .12, .44, .48, 1)
        pelvis.z -= 11 * compress
        pelvis.x -= 2 * compress
        tilt += 9 * settle
        nod += 6 * pulse(t, .22, .52, .55, 1)
        shrug -= 3 * settle
    elif name == "Jump":
        tuck = pulse(t, 0, .35, .5, 1)
        tilt += 6 * tuck
        hip_yaw -= 5 * tuck
        bank += 2.2 * tuck
        nod -= 3 * tuck
    elif name.startswith("Reload"):
        ready = pulse(t, 0, .22, .73, 1)
        glance = pulse(t, 0, .16, .6, .9)
        direction = 1 if name == "ReloadKestrel" else -1
        hip_yaw -= 2 * direction * ready
        pelvis.y += 1.6 * direction * ready
        twist += 4 * direction * ready
        tilt -= 3 * ready
        gaze -= 11 * glance
        nod += 16 * glance
        roll += 6 * direction * glance
        shrug = 3 * ready
    elif name in ("Equip", "Switch"):
        lower = 1 - ease(t) if name == "Equip" else pulse(t, 0, .46, .54, 1)
        twist -= 6 * lower
        nod += 5 * lower
        bank += 3 * lower
    elif name == "ADS":
        # The head starts into the stock before the support arm finishes lifting.
        lead = pulse(t, 0, .4, .45, 1)
        nod += 3 * lead
        roll += 2 * lead
        twist += 2 * lead

    # Retain hip extension in prone so the belt and front pouches clear the ground.
    deltas = {"pelvis": at(pelvis, (hip_roll, 76 * prone, hip_yaw), rest["pelvis"].translation)}

    def rotate(bone, parent, angles):
        pivot = rest[bone].translation
        deltas[bone] = at(deltas[parent] @ pivot, angles, pivot)

    # Spread the bend over three vertebrae, keeping the rifle seat on the rib cage.
    unwind = (1 - prone) * (0 if first_person else 1)
    rotate("spine_01", "pelvis", (bank * .72, tilt - 4 * unwind, twist + .55 * (hip_yaw - twist)))
    rotate("spine_02", "spine_01", (bank, tilt, twist + .21 * (hip_yaw - twist)))
    rotate("spine_03", "spine_02", (bank, tilt + 2 * unwind, twist))
    rotate("neck_01", "spine_03", (.55 * roll + .45 * bank, nod + 5 * unwind, gaze * .5))
    rotate("head", "neck_01", (roll, nod, gaze))

    for side, sign in (("l", 1), ("r", -1)):
        key = "clavicle_" + side
        anchor = rest[key].translation
        if first_person:
            deltas[key] = deltas["spine_03"]
            continue
        if side == "l":
            lift, forward = -4 + 8 * held, -8 + 4 * held
        else:
            lift, forward = -18 * held - 3 * prone, 5 * held + 6 * crouch + 12 * prone
        deltas[key] = deltas["spine_03"] @ at(anchor, (lift + sign * shrug, 0, forward), anchor)
    return deltas


def field_pose(name, t, rest, first_person=False):
    deltas = torso(name, t, rest, first_person)
    gun = view_weapon_pose(name, t) if first_person else world_weapon_pose(name, t, deltas)
    parts = reload_parts(name, t)
    prone = ease(t) if name == "Prone" else 0
    for side, suffix in ((1, "_l"), (-1, "_r")):
        thigh, calf, foot = [key + suffix for key in ("thigh", "calf", "foot")]
        target, angles = foot_pose(name, t, side)
        deltas[thigh] = deltas["pelvis"]
        knee_pole = (1 - prone, side * (.28 + prone) - .16 * (1 - prone), -.5 * prone)
        if name in ("Walk", "Sprint"):
            knee_pole = (1, .075 * side, 0)
        ankle = solve(deltas, rest, (thigh, calf, foot), target, knee_pole)
        deltas[foot] = at(ankle, angles, rest[foot].translation)

        arm, elbow, hand = [key + suffix for key in ("upperarm", "lowerarm", "hand")]
        palm = gun.copy()
        if side > 0 and "magazine" in parts:
            grasp = pulse(t, 0.06, 0.24, 0.73, 0.95)
            around = pulse(t, 0.04, 0.14, 0.15, 0.24) + pulse(t, 0.73, 0.82, 0.83, 0.96)
            # Open out from the fore-end, then follow the moving magazine
            # around the palm contact point, including its off-axis rotation.
            support = Vector((21, 0, 2.3))
            mag = parts["magazine"] @ Vector((13, 0, -14.5))
            offset = (mag - support) * grasp + Vector((1, 5.5, -3)) * around
            swing = at((0, 0, 0), (12 * around, 0, -7 * around))
            follow = parts["magazine"].to_3x3().to_4x4()
            pivot = GRIP + support
            palm = palm @ translate(pivot + offset) @ follow @ swing @ translate(-pivot)
        if side < 0 and "bolt" in parts:
            grasp = pulse(t, 0, 0.16, 0.79, 0.99)
            knob = parts["bolt"] @ Vector((1.81, -5.64, 3.89))
            around = pulse(t, 0, .07, .09, .16) + pulse(t, .79, .86, .9, .99)
            offset = knob * grasp + Vector((0, -2.6, .9)) * around
            wrist_roll = -16 * pulse(t, .16, .24, .70, .79) - 8 * around
            palm = palm @ at(GRIP + offset, (wrist_roll, 0, -6 * around), GRIP)

        deltas[arm] = deltas["clavicle" + suffix]
        wrist = rest[hand].translation
        palm = palm @ grips.hand(grips.SHARED, suffix[1])
        goal = palm @ wrist
        pole = (-.3, .8 * side, -1)
        if not first_person:
            # Tuck both elbows. Open the support elbow as the operator
            # settles onto the ground, keeping the forearm off the floor.
            tuck = .37 if side > 0 else .44
            if name in ("Walk", "Sprint"):
                tuck += .14 * sin(tau * t + side * .6)
            elif name == "Idle":
                tuck += .04 * breath(tau * t)
            elif name.startswith("Reload"):
                tuck += .33 * pulse(t, 0, .22, .73, 1)
            pole = (-.22, side * (tuck + .31 * prone), -1 + .23 * prone)
        if first_person:
            clavicle = "clavicle" + suffix
            deltas[clavicle] = stretch(deltas, rest, (clavicle, arm, elbow, hand), goal)
            deltas[arm] = deltas[clavicle]
        reach = solve(deltas, rest, (arm, elbow, hand), goal, pole)
        deltas[hand] = translate(reach - goal) @ palm
    # Break contact before travelling and close the fingers again on arrival.
    left = "magazine" in parts
    for side in digits.SIDES:
        pose = grips.read(grips.SHARED, side)[1]
        if parts and (side == "l") == left:
            release = (pulse(t, .04, .13, .15, .24) + pulse(t, .73, .81, .84, .96)
                       if left else pulse(t, 0, .07, .09, .16) + pulse(t, .79, .86, .9, 1))
            busy = pulse(t, .13, .24, .73, .81) if left else pulse(t, .07, .16, .79, .86)
            pose = digits.mix(pose, digits.POSES["magazine" if left else "bolt"], busy)
            pose = digits.mix(pose, digits.POSES["open"], release)
        for key, delta in grips.fingers(side, pose).items():
            deltas[key] = deltas["hand_" + side] @ delta
    # The rifle stays supported while the right hand leaves to work the bolt.
    deltas["weapon_r"] = gun
    return deltas


def create_actions(rig, kind, source=None):
    """Return one independent Action per clip, without mutating the current pose.

    A source module such as body_motion supplies its own DURATIONS and pose().
    """
    rest = {b.name: b.matrix_local for b in rig.data.bones}
    field = kind in ("Field", "FieldFP")
    durations = source.DURATIONS if source else DURATIONS
    clips = durations if field else ["Reload" + kind]
    actions = {}
    for name in clips:
        action = bpy.data.actions.new(f"AN_{kind}_{name}")
        action.use_fake_user = True
        actions[name] = action
        curves = {}
        previous = {}
        for step in range(durations[name] + 1):
            t = step / durations[name]
            deltas = source.pose(name, t, rest) if source else field_pose(name, t, rest, kind == "FieldFP") if field else reload_parts(name, t)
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
                            curve.keyframe_points.add(durations[name] + 1)
                            curves[path, i] = curve
                        point = curves[path, i].keyframe_points[step]
                        point.co = (step + 1, value)
                        point.interpolation = 'LINEAR'
        for curve in curves.values():
            curve.update()
    return actions

"""World-body clips: directional strides, crawling, climbing and falls.

The hands, reloads and every first-person clip live in motion.py. Speeds, stride
lengths and clip names below are repeated in Equipment/FieldStride.cpp, which
advances each loop by the distance covered instead of by time.
"""

from math import cos, degrees, pi, radians, sin, sqrt, tau

from mathutils import Matrix, Vector

import digits
import grips
from motion import GRIP, PAD, at, ease, field_pose, foot_pose, pulse, solve, translate

COMPASS = {"F": 0, "FL": 45, "L": 90, "BL": 135, "B": 180, "BR": -135, "R": -90, "FR": -45}
# Centimetres covered by one full cycle of two steps.
WALK = {"F": 326, "FL": 310, "L": 262, "BL": 240, "B": 232, "BR": 240, "R": 262, "FR": 310}
CROUCH = 188
CRAWL = 84
DASH = 695 * 16 / 30
# Tread, toe cap and upper edge of the boot, ahead of and below the ankle.
BOOT = ((17.44, 9), (20.66, 7.16), (21.10, 6.30), (21.24, 4.30), (20.93, 1.70), (14.52, .66))
# The ladder has a rung every 29.09 cm, the lowest 17.85 cm above the first foothold.
RUNG = 320 / 11
RUNG_BASE = 17.85
RUNG_X = 53.2

LOOPS = {"Walk" + key: 20 for key in COMPASS if key != "F"}
LOOPS.update({"Crouch" + key: 20 for key in COMPASS})
LOOPS.update({"Crawl" + key: 24 for key in ("F", "L", "B", "R")})
LOOPS["Dash"] = 16
LOOPS["Climb"] = 24
LOOPS["Kneel"] = 60
FALLS = {"FallBack": 30, "FallFront": 30, "FallLeft": 30, "FallRight": 30, "FallProne": 18}
# Pulling up onto a ledge and swinging over a thin wall. The first part follows the height that is left to the
# edge, the second the distance across it.
LEDGES = {"Mantle": 40, "Vault": 40}
EDGE = 145
ACROSS = {"Mantle": 75, "Vault": 95}
RISE = .6
WALL = 35
DURATIONS = {**LOOPS, **FALLS, **LEDGES}
CLIPS = tuple(DURATIONS)


def stride_length(name):
    if name.startswith("Walk"):
        return WALK[name[4:] or "F"]
    if name.startswith("Crouch"):
        return CROUCH
    return {"Dash": DASH, "Climb": 2 * RUNG}.get(name, CRAWL)


def mix(a, b, u):
    return a + (b - a) * u


def blend(a, b, u, pivot):
    """Interpolate two rigid transforms, moving the pivot in a straight line."""
    pivot = Vector(pivot)
    p, q = a.to_quaternion(), b.to_quaternion()
    if p.dot(q) < 0:
        q.negate()
    return translate((a @ pivot).lerp(b @ pivot, u)) @ p.slerp(q, u).to_matrix().to_4x4() @ translate(-pivot)


# ---------------------------------------------------------------- skeleton

def trunk(rest, pelvis, hip, chest, head, *, shrug=0, reach=(0, 0), lift=(-4, 0)):
    """Hip, chest and head angles are (roll, pitch, yaw) in the frame of the feet."""
    hip, chest, head = map(Vector, (hip, chest, head))
    deltas = {"pelvis": at(pelvis, hip, rest["pelvis"].translation)}

    def rotate(bone, parent, angles):
        pivot = rest[bone].translation
        deltas[bone] = at(deltas[parent] @ pivot, angles, pivot)

    rotate("spine_01", "pelvis", hip.lerp(chest, .42))
    rotate("spine_02", "spine_01", hip.lerp(chest, .78))
    rotate("spine_03", "spine_02", chest)
    rotate("neck_01", "spine_03", chest.lerp(head, .5))
    rotate("head", "neck_01", head)
    for index, (side, sign) in enumerate((("l", 1), ("r", -1))):
        key = "clavicle_" + side
        anchor = rest[key].translation
        deltas[key] = deltas["spine_03"] @ at(anchor, (lift[index] + sign * shrug, 0, reach[index]), anchor)
    return deltas


def above(delta, points, floor):
    """Raise a transform until none of its points is below the floor."""
    low = min((delta @ Vector(p)).z for p in points)
    return translate((0, 0, max(0, floor - low))) @ delta


def bend(deltas, rest, chain, goal, pole, floor):
    """Solve a limb and turn a buried joint up around the line between its ends."""
    pole = Vector(pole)
    reach = solve(deltas, rest, chain, goal, pole)
    while floor and pole.z < 3 and (deltas[chain[1]] @ rest[chain[1]].translation).z < floor:
        pole.z += .1
        reach = solve(deltas, rest, chain, goal, pole)
    return reach


def legs(deltas, rest, feet, poles, floor=None):
    for side, suffix in ((1, "_l"), (-1, "_r")):
        thigh, calf, foot = [key + suffix for key in ("thigh", "calf", "foot")]
        target, angles = feet[side]
        deltas[thigh] = deltas["pelvis"]
        if floor:
            boot = at(target, angles, rest[foot].translation)
            corners = [(x, y * side, z) for x in (-8, 20) for y in (7, 17) for z in (0, 10)]
            target = above(boot, corners, .3) @ rest[foot].translation
        ankle = bend(deltas, rest, (thigh, calf, foot), target, poles[side], floor)
        deltas[foot] = at(ankle, angles, rest[foot].translation)


HOLD = {side: (grips.hand(grips.SHARED, key), grips.read(grips.SHARED, key)[1]) for side, key in ((1, "l"), (-1, "r"))}
# Closed round a ladder rung of 6.2 cm, whose middle is 8.1 cm ahead of the wrist and 4.7 cm below the palm.
RUNG_GRIP = {"index": (41, 46, 27, 0), "middle": (46, 50, 30, 0), "ring": (39, 47, 28, 0), "pinky": (23, 36, 25, 0),
             "thumb": (49, 54, 50, 0, 26)}


def arms(deltas, rest, gun, poles, free=None, floor=None, fingers=None):
    """Both hands close on the weapon unless a free wrist transform and finger pose are given."""
    free, fingers = free or {}, fingers or {}
    for side, suffix in ((1, "_l"), (-1, "_r")):
        arm, elbow, hand = [key + suffix for key in ("upperarm", "lowerarm", "hand")]
        palm = free[side] if side in free else gun @ HOLD[side][0]
        shape = grips.fingers(suffix[1], fingers.get(side, HOLD[side][1]))
        if floor:
            tips = [shape[key] @ rest[key].translation for key in shape if "_03" in key]
            palm = above(palm, tips, 3)
        deltas[arm] = deltas["clavicle" + suffix]
        goal = palm @ rest[hand].translation
        reach = bend(deltas, rest, (arm, elbow, hand), goal, poles[side], floor)
        deltas[hand] = translate(reach - goal) @ palm
        for key, delta in shape.items():
            deltas[key] = deltas[hand] @ delta
    deltas["weapon_r"] = gun
    return deltas


def palm(rest, side, wrist, along, across):
    """Place an open or closed hand by the direction of its knuckles and of the row of fingers."""
    suffix = "_l" if side > 0 else "_r"

    def frame(a, b):
        x = Vector(a).normalized()
        y = (Vector(b) - x * x.dot(Vector(b))).normalized()
        return Matrix((x, y, x.cross(y))).transposed()

    point = {key: rest[key + suffix].translation for key in ("hand", "index_01", "middle_01", "pinky_01")}
    turn = frame(along, across) @ frame(point["middle_01"] - point["hand"],
                                        point["pinky_01"] - point["index_01"]).transposed()
    return translate(Vector(wrist)) @ turn.to_4x4() @ translate(-point["hand"])


# ---------------------------------------------------------------- strides

def heading(angle):
    """Turn the hips into the stride without twisting the spine past its range."""
    back = abs(angle) > 91
    along = angle - 180 if angle > 91 else angle + 180 if angle < -91 else angle
    hips = max(-50, min(34, .62 * along))
    return back, hips


def step(phase, length, angle, *, contact, bias, width, lift, yaw, roll):
    """One foot of a loop. During contact the sole follows the ground exactly."""
    phase %= 1
    go = Vector((cos(radians(angle)), sin(radians(angle)), 0))
    toe = Vector((cos(radians(yaw)), sin(radians(yaw)), 0))
    span = length * contact
    heel, push, curl = roll

    def ground(pitch, along):
        a = radians(pitch)
        pivot = 19 if pitch >= 0 else -7
        return go * along + toe * (pivot * (1 - cos(a)) + 9 * sin(a)), 9 * cos(a) + pivot * sin(a)

    start, end = span / 2 + bias, bias - span / 2
    if phase <= contact:
        u = phase / contact
        pitch = heel * (1 - ease(u, 0, .28)) + push * ease(u, .58, 1)
        spot, z = ground(pitch, start - length * phase)
    else:
        u = (phase - contact) / (1 - contact)
        arc = sin(pi * u)
        rear, front = ground(push, end)[0], ground(heel, start)[0]
        speed = length * (1 - contact) * (1 - .65 * sqrt(arc))
        spot = rear.lerp(front, ease(u)) - go * speed * u * (1 - u) * (1 - 2 * u)
        pitch = push + (curl - push) * ease(u, 0, .28) + (heel - curl) * ease(u, .28, .88)
        a = radians(pitch)
        z = 9 * cos(a) + (19 if pitch >= 0 else -7) * sin(a) + lift * arc ** 2 * (1.25 - .5 * u)
    return spot + Vector((*width, z)), (0, pitch, yaw)


def lanes(hips, half):
    """Keep the feet under the turned hips."""
    a = radians(hips)
    return {side: (-sin(a) * half * side, cos(a) * half * side) for side in (1, -1)}


def carry(name, deltas, phase, sway, angles, seat):
    phase *= tau
    angles = Vector(angles) + sway * Vector((2.3 * cos(phase - .3), 1.75 * sin(2 * phase - .65),
                                             3.1 * cos(phase - .6)))
    return at(deltas["spine_03"] @ Vector(seat), angles, PAD)


def walk(name, t, rest):
    angle = COMPASS[name[4:] or "F"]
    back, hips = heading(angle)
    phase = tau * t
    stride = cos(phase)
    drop = sin(2 * phase - .12)
    go = Vector((cos(radians(angle)), sin(radians(angle)), 0))
    length = WALK[name[4:] or "F"]
    pelvis = Vector((0, 0, 84 - 2.6 * drop)) + go * 1.5
    pelvis.y += 2.2 * cos(phase - .6)
    # Weight goes into the direction of travel, never away from it.
    lean = 9 * go.x if go.x > 0 else 5 * go.x
    deltas = trunk(
        rest, pelvis, (-3.6 * cos(phase - .7), 6 + lean * .6, hips - 6 * stride * (-1 if back else 1)),
        (2.5 * cos(phase - .75) - 4 * go.y, 8 + lean + 1.8 * sin(2 * phase - .6), -19 + 5 * cos(phase - .38)),
        (1.2 * cos(phase - .85), 8 + 1.4 * sin(2 * phase - 1), 2 * cos(phase - .6)),
        shrug=2 * sin(2 * phase - .88), reach=(-8, 0))
    gun = carry(name, deltas, t, 1, (-8, 13, 14), (11.5, -14.6, 140.4))
    lane = lanes(hips, 10.5)
    yaw = hips * 1.12
    facing = cos(radians(angle - yaw))
    roll = (-9 * facing, 24, 52) if facing > .4 else (16, 13, 30) if facing < -.4 else (0, 17, 34)
    feet = {side: step(t + (0 if side > 0 else .5), length, angle, contact=.27, bias=3 * go.x,
                       width=lane[side], lift=15 if facing > .4 else 10, yaw=yaw + 3 * side, roll=roll)
            for side in (1, -1)}
    knee = Vector((cos(radians(yaw)), sin(radians(yaw)), 0))
    out = Vector((-knee.y, knee.x, 0))
    legs(deltas, rest, feet, {side: knee + out * .09 * side for side in (1, -1)})
    tuck = {side: (.37 if side > 0 else .44) + .14 * sin(phase + side * .6) for side in (1, -1)}
    return arms(deltas, rest, gun, {side: (-.22, side * tuck[side], -1) for side in (1, -1)})


def dash(name, t, rest):
    """Rifle across the chest, long stride, shoulders driving."""
    phase = tau * t
    pelvis = Vector((0, 2 * cos(phase - .6), 83 - 3.6 * sin(2 * phase - .12)))
    swing = cos(phase - .38)
    deltas = trunk(
        rest, pelvis, (-4 * cos(phase - .7), 14, -12 * cos(phase)),
        (3.5 * cos(phase - .75), 24 + 2.2 * sin(2 * phase - .6), -8 + 11 * swing),
        (1.4 * cos(phase - .85), 11 + 1.6 * sin(2 * phase - 1), 2 * cos(phase - .6)),
        shrug=2.4 * sin(2 * phase - .88), reach=(-2, 4))
    # Port arms: muzzle up to the left, swinging with the shoulders.
    spot = deltas["spine_03"] @ Vector((21, -9.5, 121)) + Vector((1.5 * swing, 1.6 * swing, 1.6 * sin(2 * phase - .5)))
    gun = at(spot, (18 + 3 * swing, -27 + 3 * sin(2 * phase - .6), 47 + 7 * swing), GRIP)
    feet = {side: foot_pose("Sprint", t, side) for side in (1, -1)}
    legs(deltas, rest, feet, {side: (1, .075 * side, 0) for side in (1, -1)})
    return arms(deltas, rest, gun, {1: (-.25, .75, -1), -1: (-.8, -.75, -.8)})


def crouch_walk(name, t, rest):
    angle = COMPASS[name[6:]]
    back, hips = heading(angle)
    hips *= .8
    phase = tau * t
    go = Vector((cos(radians(angle)), sin(radians(angle)), 0))
    pelvis = Vector((-15, 1.6 * cos(phase - .6) - 1, 43.5 - 1.5 * sin(2 * phase - .12)))
    deltas = trunk(
        rest, pelvis, (-3 * cos(phase - .7), 26, hips - 4 * cos(phase) * (-1 if back else 1)),
        (2 * cos(phase - .75), 47 + 1.2 * sin(2 * phase - .6), -11 + 3 * cos(phase - .38)),
        (14 + cos(phase - .85), 16 + sin(2 * phase - 1), 0), reach=(-4, 5), lift=(2, -12))
    eye = deltas["head"] @ Vector((10, -4, 164))
    sway = Vector((.6 * cos(phase - .3), .8 * cos(phase - .5), .7 * sin(2 * phase - .6)))
    gun = at(eye - Vector((8.5, 2.4, 11)) + sway,
             (1.2 * cos(phase - .3), 2 + .8 * sin(2 * phase - .65), 1.4 * cos(phase - .6)), PAD)
    lane = lanes(hips, 12.5)
    yaw = hips * 1.1
    facing = cos(radians(angle - yaw))
    roll = (-4 * facing, 26, 36) if facing > .4 else (18, 20, 28) if facing < -.4 else (8, 24, 30)
    feet = {side: step(t + (0 if side > 0 else .5), CROUCH, angle, contact=.42, bias=-4 + 2 * go.x,
                       width=lane[side], lift=8, yaw=yaw + 7 * side, roll=roll) for side in (1, -1)}
    knee = Vector((cos(radians(yaw)), sin(radians(yaw)), 0))
    out = Vector((-knee.y, knee.x, 0))
    legs(deltas, rest, feet, {side: knee + out * .24 * side for side in (1, -1)})
    return arms(deltas, rest, gun, {1: (-.22, .5, -1), -1: (-.22, -.55, -1)})


def crawl(name, t, rest):
    """Low crawl: one knee drives while the opposite elbow reaches."""
    angle = COMPASS[name[5:]]
    phase = tau * t
    ahead = cos(radians(angle))
    aside = sin(radians(angle))
    wave = cos(phase)
    pelvis = Vector((-37 + 1.2 * sin(2 * phase), 2.4 * wave, 17.4 + .5 * sin(2 * phase)))
    deltas = trunk(rest, pelvis, (5 * wave, 76, 9 * wave), (3.5 * wave, 66, -4.5 * wave),
                   (13, 8, 2 * wave), reach=(-4 + 4 * wave, 17 + 4 * wave), lift=(4, -21))
    eye = deltas["head"] @ Vector((10, -4, 164))
    gun = at(eye - Vector((8.5, 2.4, 9.8)) + Vector((1.6 * sin(2 * phase), 1.2 * wave, .5 * sin(2 * phase - .8))),
             (3 * wave, 1.2 * sin(2 * phase), 2.5 * wave), PAD)
    feet, poles = {}, {}
    for side in (1, -1):
        p = (t + (0 if side > 0 else .5)) % 1
        push = .5
        travel = CRAWL * push
        along = travel * (.5 - p / push) if p <= push else travel * (ease((p - push) / (1 - push)) - .5)
        tuck = .5 + along / travel * (ahead if abs(ahead) > .1 else side * aside)
        pitch = 122 - 8 * tuck
        a = radians(pitch)
        sole = max(x * sin(a) + depth * cos(a) for x, depth in BOOT)
        raise_ = 3.5 * sin(pi * (p - push) / (1 - push)) if p > push else 0
        # The boot lies on its inner edge while the knee comes up beside the hip.
        base = Vector((-103 + along * ahead, side * (24 + 5 * tuck) + along * aside, sole + .8 + raise_))
        feet[side] = base, (0, pitch, side * (10 + 22 * tuck))
        poles[side] = (.05, side * 1.2, -.42)
    legs(deltas, rest, feet, poles, floor=9.4)
    return arms(deltas, rest, gun, {1: (-.22, .68 + .12 * wave, -.77), -1: (-.22, -.75 + .12 * wave, -.77)})


def climb(name, t, rest):
    phase = tau * t
    rise = 2 * RUNG * t
    pelvis = Vector((3, 2.6 * cos(phase - .5), 88 + 1.5 * sin(2 * phase)))
    deltas = trunk(rest, pelvis, (4 * cos(phase - .4), 4, 6 * cos(phase - .4)),
                   (-3 * cos(phase - .4), 13, -5 * cos(phase - .4)), (0, -14, -3 * cos(phase - .4)),
                   shrug=4 * cos(phase - .4), reach=(-4, 4), lift=(9, -9))
    feet, poles, free, fingers = {}, {}, {}, {}

    def rung(offset, first, hold):
        """Height of a contact that skips one rung each cycle, relative to the climbing feet."""
        p = (t + offset) % 1
        top = RUNG_BASE + first * RUNG
        if p <= hold:
            return top - 2 * RUNG * p, 0
        u = (p - hold) / (1 - hold)
        return top - 2 * RUNG * (p - ease(u)), sin(pi * u)

    for side in (1, -1):
        z, away = rung(0 if side > 0 else .5, 1, .62)
        feet[side] = Vector((RUNG_X - 15 - 9 * away, 15 * side, z + 3.1 + 9 + 2 * away)), (0, 14 * away, 14 * side)
        poles[side] = (.7, 1.1 * side, .1)
        z, away = rung(.5 if side > 0 else 0, 5, .64)
        wrist = Vector((RUNG_X - 9.2 - 7 * away, 19 * side, z + 1.9 + 3 * away))
        free[side] = palm(rest, side, wrist, (.951, 0, .309), (0, side, 0))
        fingers[side] = digits.mix(RUNG_GRIP, digits.POSES["open"], away)
    legs(deltas, rest, feet, poles)
    # The rifle hangs across the back, muzzle down to the left.
    gun = deltas["spine_03"] @ at((-27, -9, 137), (90, 58, 90), GRIP + Vector((8, 0, 4)))
    return arms(deltas, rest, gun, {1: (-.5, .9, -1), -1: (-.5, -.9, -1)}, free, fingers=fingers)


def kneel(name, t, rest):
    """On one knee, with both hands at work on the case in front of the feet."""
    phase = tau * t
    pelvis = Vector((-14 + .6 * sin(phase), -2, 47.8 + .4 * cos(phase)))
    deltas = trunk(rest, pelvis, (2, 30, -6), (sin(phase), 54 + 1.2 * cos(phase - .5), -3 + 1.5 * sin(phase - .4)),
                   (3 * sin(phase - .8), 46 + 3 * cos(phase - .8), 2), reach=(6, 6), lift=(-4, -4))
    feet = {1: (Vector((17, 15, 9)), (0, 0, 8)), -1: (Vector((-43, -15, 21.7)), (0, 62, -4))}
    legs(deltas, rest, feet, {1: (1, .22, .3), -1: (1, -.25, -.5)})
    free, fingers = {}, {}
    for side in (1, -1):
        # The right hand works the keypad, the left one steadies the case.
        tap = sum(pulse(t, start, start + .05, start + .08, start + .14) for start in (.06, .24, .4, .62, .8)) if side < 0 else 0
        shift = Vector((2.5 * sin(2 * phase), 2.5 * sin(phase), 0)) if side < 0 else Vector()
        wrist = Vector((34, 12 * side, 21)) + shift - Vector((0, 0, 3 * tap))
        free[side] = palm(rest, side, wrist, (1, -.3 * side, -.42), (-.25, side, 0))
        fingers[side] = digits.mix(digits.POSES["flat"], digits.POSES["open"], .5)
    gun = deltas["spine_03"] @ at((-27, -9, 137), (90, 58, 90), GRIP + Vector((8, 0, 4)))
    return arms(deltas, rest, gun, {1: (-.5, .9, -.5), -1: (-.5, -.9, -.5)}, free, fingers=fingers)


# ---------------------------------------------------------------- obstacles

def track(keys, s):
    """Smooth curve through keys of (s, value, value, ...)."""
    keys = [(k[0], Vector(k[1:])) for k in keys]
    if s <= keys[0][0]:
        return keys[0][1]
    if s >= keys[-1][0]:
        return keys[-1][1]
    i = next(i for i in range(len(keys) - 1) if s <= keys[i + 1][0])

    def slope(j):
        if j in (0, len(keys) - 1):
            return keys[j][1] * 0
        return (keys[j + 1][1] - keys[j - 1][1]) / (keys[j + 1][0] - keys[j - 1][0])
    (a, p), (b, q) = keys[i], keys[i + 1]
    u, h = (s - a) / (b - a), b - a
    return (p * (2 * u ** 3 - 3 * u ** 2 + 1) + slope(i) * h * (u ** 3 - 2 * u ** 2 + u)
            + q * (3 * u ** 2 - 2 * u ** 3) + slope(i + 1) * h * (u ** 3 - u ** 2))


# Keys by the centimetres travelled: 0 with the edge 145 cm above the feet, 145 at the edge, then across it.
# Angles are (roll, pitch, yaw), positions from the feet. The wall is 35 cm ahead until the edge is reached.
OBSTACLES = {
    "Mantle": dict(
        pelvis=((0, -6, -1, 87), (45, -10, -1, 87), (85, -8, -2, 82), (115, 1, -3, 71), (145, 9, -4, 63),
                (180, 7, -3, 71), (220, 3, -1, 83)),
        hip=((0, 0, 3, -4), (45, 2, 7, -6), (85, 4, 20, -8), (115, 5, 38, -6), (145, 3, 36, 2), (180, 0, 24, 2), (220, 0, 9, -4)),
        chest=((0, 0, 4, -14), (45, -3, 12, -16), (85, -7, 40, -14), (115, -7, 62, -8), (145, -2, 58, -4), (180, 0, 38, -8), (220, 0, 13, -16)),
        head=((0, 0, -12, 0), (45, 0, -6, 0), (85, 0, 6, 0), (115, 0, 14, 0), (145, 0, 14, 0), (180, 0, 10, 0), (220, 0, 7, 0)),
        right=((0, 3, -13, 10, 14), (45, 8, -13, 17, 26), (85, 11, -14, 40, 24), (112, 14, -15, 52, 6), (130, 27, -15, 38, -4), (145, 38, -15, 9, 0)),
        left=((0, -7, 12, 10, 22), (45, -9, 12, 6, 38), (85, -9, 13, 7, 44), (115, -14, 13, 11, 52), (145, -20, 13, 17, 58),
              (172, -16, 13, 33, 48), (198, 13, 13, 24, 6), (220, 25, 13, 9, 0)),
        hand=(122, 150)),
    "Vault": dict(
        pelvis=((0, -6, -1, 87), (45, -10, -1, 87), (85, -9, -6, 79), (115, -4, -11, 62), (145, 2, -14, 46),
                (172, 1, -14, 46), (215, 2, -4, 70), (240, 0, 0, 82)),
        hip=((0, 0, 3, -4), (45, -3, 7, -6), (85, -14, 18, 2), (115, -30, 26, 14), (145, -40, 22, 20), (185, -36, 8, 14), (215, -14, 6, 2), (240, 0, 8, -4)),
        chest=((0, 0, 4, -14), (45, -4, 12, -14), (85, -12, 36, -8), (115, -24, 60, -2), (145, -36, 70, 6), (170, -34, 60, 4), (215, -8, 22, -10), (240, 0, 13, -16)),
        head=((0, 0, -12, 0), (45, 0, -6, 0), (85, -3, 4, 0), (115, -6, 12, 0), (145, -12, 24, 0), (175, -10, 20, 0), (215, -2, 9, 0), (240, 0, 7, 0)),
        right=((0, 3, -13, 10, 14), (45, 6, -16, 18, 26), (85, 2, -34, 38, 30), (115, 8, -52, 40, 18), (145, 28, -54, 36, 6),
               (185, 42, -36, 28, 0), (215, 34, -18, 12, 4), (240, 22, -13, 12, 6)),
        left=((0, -7, 12, 10, 22), (45, -9, 8, 9, 38), (85, -14, -8, 24, 46), (115, -8, -28, 36, 40), (145, 6, -34, 32, 24),
              (185, 22, -14, 24, 14), (215, 2, 8, 20, 18), (240, -12, 12, 19, 24)),
        hand=(168, 200)),
}


def obstacle_at(name, t):
    """Height left to the edge and distance across it."""
    if t < RISE:
        return EDGE * (1 - t / RISE), 0
    return 0, ACROSS[name] * (t - RISE) / (1 - RISE)


def obstacle(name, t, rest):
    """The left hand carries the body over the edge while the right keeps the rifle against the chest."""
    key = OBSTACLES[name]
    left, across = obstacle_at(name, t)
    s = EDGE - left + across
    deltas = trunk(rest, track(key["pelvis"], s), track(key["hip"], s), track(key["chest"], s), track(key["head"], s),
                   shrug=3 * ease(s, 20, 90) * (1 - ease(s, 160, 215)), reach=(4, 2))
    feet = {}
    for side, foot in ((1, "left"), (-1, "right")):
        x, y, z, pitch = track(key[foot], s)
        if name == "Mantle" and side < 0:
            # The boot stands on the ledge while the body moves on.
            heel = ease(across, 42, 75)
            x, z, pitch = x - across + 4 * heel, z + 9 * heel, pitch + 34 * heel
        feet[side] = Vector((x, y, z)), (0, pitch, 9 * side)
    out = {1: (1, .16, .1), -1: (1, -.2, .1)}
    if name == "Vault":
        swing = ease(s, 60, 110) * (1 - ease(s, 190, 232))
        out = {side: Vector(out[side]).lerp(Vector((.8, -.25, .75)), swing) for side in out}
    legs(deltas, rest, feet, out)
    spot = deltas["spine_03"] @ Vector((21, -9.5, 121))
    gun = translate(spot) @ deltas["spine_03"].to_3x3().to_4x4() @ at((0, 0, 0), (18, -34, 50 + 24 * (1 - ease(s, 0, 40))), GRIP)
    stay, go = key["hand"]
    wrist = Vector((WALL + 4 - across, 21, left + 6))
    flat = palm(rest, 1, wrist, (1, .12, -.02), (-.12, 1, 0))
    free = blend(flat, gun @ HOLD[1][0], ease(s, stay, go), rest["hand_l"].translation)
    # The elbow starts above the edge and turns down as the shoulder comes over it.
    elbow = Vector((-.2, 1, .5)).lerp(Vector((-.5, .8, -.4)), ease(s, 25, 80))
    return arms(deltas, rest, gun, {1: elbow, -1: (-.5, -.8, -.8)}, {1: free},
                fingers={1: digits.mix(digits.POSES["flat"], HOLD[1][1], ease(s, stay, go))})


# ---------------------------------------------------------------- falls

# Final rest of each fall. Angles are (roll, pitch, yaw), positions from the feet.
LYING = {
    "FallBack": dict(
        pelvis=(-34, 2, 21.8), hip=(4, -82, 8), chest=(-4, -86, -12), head=(8, -80, 26),
        feet={1: ((40, 24, 9), (18, -68, 22)), -1: ((15, -33, 11), (-38, -48, -30))},
        poles={1: (.25, .5, 1), -1: (.2, -1, .55)},
        hands={1: ((-72, 62, 7), (-.35, 1, .02), (-1, -.3, 0)), -1: ((-41, -52, 7), (.55, -1, .02), (1, .5, 0))},
        gun=((14, -56, 5), (88, 0, 24))),
    "FallFront": dict(
        pelvis=(4, -2, 21.5), hip=(-5, 84, -9), chest=(4, 86, 8), head=(-26, 78, 34),
        feet={1: ((-74, 20, 16), (0, 128, 14)), -1: ((-58, -30, 14), (24, 112, -34))},
        poles={1: (.1, .7, -.6), -1: (.2, -1, -.35)},
        hands={1: ((86, 34, 7), (1, .25, -.04), (-.25, 1, 0)), -1: ((28, -48, 7), (-.3, -1, -.04), (1, -.3, 0))},
        gun=((74, -20, 5), (-88, 0, -34))),
    "FallLeft": dict(
        pelvis=(2, 26, 24.6), hip=(-80, 8, -10), chest=(-76, 16, -22), head=(-88, 14, -12),
        feet={1: ((26, -38, 9), (-78, 24, -18)), -1: ((-3, -48, 17), (-72, 34, -6))},
        poles={1: (1, .1, -.1), -1: (1, .2, .4)},
        hands={1: ((52, 86, 7), (1, .5, 0), (.4, -1, 0)), -1: ((44, 48, 8), (1, .1, -.12), (-.1, -1, 0))},
        gun=((62, 22, 5), (86, 0, 62))),
    "FallProne": dict(
        pelvis=(-37, 0, 19), hip=(-2, 82, -4), chest=(3, 82, 5), head=(-22, 76, 30),
        feet={1: ((-116, 24, 16), (0, 126, 6)), -1: ((-111, -28, 15), (10, 121, -18))},
        poles={1: (0, 1.3, -.5), -1: (0, -1.3, -.5)},
        hands={1: ((52, 25, 7), (1, .1, -.04), (-.1, 1, 0)), -1: ((22, -38, 7), (1, -.6, -.04), (-.6, -1, 0))},
        gun=((44, -14, 5), (-86, 0, -12))),
}


def lying(name):
    if name != "FallRight":
        return LYING[name]
    # Mirror the left side. Roll and yaw change sign, pitch does not.
    def side(v):
        return Vector((v[0], -v[1], v[2]))

    def turn(a):
        return -a[0], a[1], -a[2]
    end = LYING["FallLeft"]
    return dict(
        pelvis=side(end["pelvis"]), hip=turn(end["hip"]), chest=turn(end["chest"]), head=turn(end["head"]),
        feet={s: (side(end["feet"][-s][0]), turn(end["feet"][-s][1])) for s in (1, -1)},
        poles={s: side(end["poles"][-s]) for s in (1, -1)},
        hands={s: tuple(map(side, end["hands"][-s])) for s in (1, -1)},
        gun=((60, -30, 5), (-86, 0, -58)))


def fall(name, t, rest):
    """Knees give first, then the hips land, and the chest, head and arms follow."""
    end = lying(name)
    prone = name == "FallProne"
    idle = field_pose("Prone" if prone else "Idle", 1 if prone else 0, rest)

    def angles(bone):
        e = idle[bone].to_euler()
        return Vector(degrees(v) for v in e)

    if prone:
        hips = chest = ease(t, 0, .5)
        head, limbs, let_go = ease(t, .04, .55), ease(t, .1, .75), ease(t, .1, .55)
        jolt = pulse(t, 0, .14, .16, .5)
        settle = 0
    else:
        hips, chest = ease(t, .06, .50) ** 1.25, ease(t, .16, .62) ** 1.3
        head, limbs, let_go = ease(t, .20, .69), ease(t, .20, .74), ease(t, .13, .60)
        jolt = pulse(t, 0, .09, .10, .32)
        settle = pulse(t, .60, .67, .68, .86)
    start = idle["pelvis"] @ rest["pelvis"].translation
    front = name == "FallFront"
    pelvis = start.lerp(Vector(end["pelvis"]), hips)
    kneel = 0 if prone else pulse(t, .04, .30, .32, .62)
    if front:
        # Drop onto the knees before the body tips over them.
        pelvis = Vector((mix(start.x, end["pelvis"][0], ease(t, .2, .62)),
                         mix(start.y, end["pelvis"][1], hips), pelvis.z))
    pelvis.z += 1.8 * settle
    if name in ("FallLeft", "FallRight"):
        # Room for the hip and the pouches while the body rolls onto its side.
        pelvis.z += 4 * pulse(t, .36, .5, .55, .72)
    away = {"FallBack": (0, -13, 5), "FallFront": (0, 15, -6), "FallLeft": (-9, 6, -10),
            "FallRight": (9, 6, 10), "FallProne": (5, -7, 5)}[name]
    hip = angles("pelvis").lerp(Vector(end["hip"]), hips if not front else ease(t, .2, .62) ** 1.1)
    hip.y += (9 if front else 0) * kneel
    body = angles("spine_03").lerp(Vector(end["chest"]), chest) + Vector(away) * jolt
    face = angles("head").lerp(Vector(end["head"]), head) + Vector(away) * 1.5 * jolt
    if not prone:
        face.y += (-9 if name == "FallBack" else 12) * settle
    deltas = trunk(rest, pelvis, hip, body, face, lift=(mix(-4, 6, chest), mix(0, -6, chest)))

    feet, poles = {}, {}
    for side in (1, -1):
        if prone:
            spot, turn = foot_pose("Prone", 1, side)
        else:
            spot, turn = foot_pose("Idle", 0, side)
        slip = limbs if prone else ease(t, .26, .72) if side > 0 else ease(t, .32, .78)
        goal, final = end["feet"][side]
        spot, turn = Vector(spot), Vector(turn)
        if front:
            # The heels lift while the toes stay where they were.
            heel = ease(t, .06, .34)
            turn.y += 62 * heel
            spot += Vector((3, 0, 13)) * heel
        feet[side] = spot.lerp(Vector(goal), slip), tuple(turn.lerp(Vector(final), slip))
        poles[side] = Vector((1, .3 * side, 0)).lerp(Vector(end["poles"][side]), slip)
    legs(deltas, rest, feet, poles, floor=8.5)

    held = deltas["spine_03"] @ idle["spine_03"].inverted() @ idle["weapon_r"]
    spot, turn = end["gun"]
    ground = at(Vector(spot) + Vector((0, 0, 2.5 * settle)), turn, GRIP)
    gun = blend(held, ground, let_go, GRIP)
    if not prone:
        # Drop the rifle clear of the face and the legs.
        clear = {"FallBack": (24, -20, 0), "FallFront": (16, -8, 0)}.get(name, (18, 0, 0))
        gun.translation += Vector(clear) * sin(pi * let_go)
    free, fingers = {}, {}
    for side, suffix in ((1, "_l"), (-1, "_r")):
        wrist, along, across = end["hands"][side]
        loose = palm(rest, side, wrist, along, across)
        loose.translation.z += 5 * settle
        free[side] = blend(held @ HOLD[side][0], loose, limbs, rest["hand" + suffix].translation)
        fingers[side] = digits.mix(HOLD[side][1], digits.POSES["open"], let_go)
        # Swing around the chest instead of through it.
        free[side].translation += deltas["spine_03"].to_3x3() @ Vector((9, 7 * side, 0)) * sin(pi * limbs) * (not prone)
    gun = above(gun, [GRIP + Vector(p) for p in ((-24, 3, 0), (-24, -3, 8), (40, 3, 5), (40, -3, 9), (12, 3, -14), (12, -3, -14))], .5)
    return arms(deltas, rest, gun, {1: Vector((-.3, .8, -1)).lerp(Vector((-.2, 1, .25)), limbs),
                                    -1: Vector((-.3, -.8, -1)).lerp(Vector((-.2, -1, .25)), limbs)}, free, floor=7, fingers=fingers)


def pose(name, t, rest):
    if name == "Dash":
        return dash(name, t, rest)
    if name == "Climb":
        return climb(name, t, rest)
    if name == "Kneel":
        return kneel(name, t, rest)
    if name in LEDGES:
        return obstacle(name, t, rest)
    for prefix, build in (("Walk", walk), ("Crouch", crouch_walk), ("Crawl", crawl), ("Fall", fall)):
        if name.startswith(prefix):
            deltas = build(name, t, rest)
            break
    return deltas

"""The owner's view of a climb: the left hand takes the edge, pushes down and returns to the weapon.

The camera rises with the player, so a hand that stays on the edge sinks out of view. The game stretches the clip
over the whole climb, see UFieldView::SetMantle. The clip starts and ends in the resting pose of Idle.
"""

from math import radians

from mathutils import Euler, Matrix, Quaternion, Vector

import digits
import grips
from handling.hands import wrist_report
from motion import GRIP, field_pose, pulse, solve, stretch, translate, view_weapon_pose

DURATIONS = {"Mantle": 24}
# Fingers over the edge and the palm on top of it.
GRAB = {"index": (6, 26, 16, 7), "middle": (6, 28, 18, 1), "ring": (8, 29, 18, -5), "pinky": (10, 30, 18, -10),
        "thumb": (46, 12, 25, 6, 8)}
PRESS = {"index": (-6, 12, 8, 9), "middle": (-6, 13, 8, 2), "ring": (-5, 14, 8, -6), "pinky": (-4, 15, 8, -12),
         "thumb": (52, 8, 20, 4, 6)}
REACH = {"index": (-4, 14, 8, 8), "middle": (-3, 15, 8, 2), "ring": (-2, 17, 9, -5), "pinky": (0, 19, 10, -11),
         "thumb": (52, 14, 25, 0, 4)}
# Time, place of the wrist, then the pitch, yaw and roll of a flat hand with its fingers forward. Up and left are positive.
PATH = (
    (.12, (45, 9, 158.5), (24, -14, -14), REACH),
    (.21, (50, 10.5, 153), (4, -16, -5), GRAB),
    (.34, (49.5, 10.5, 151), (6, -17, -4), PRESS),
    (.47, (46.5, 12, 138), (12, -19, -3), PRESS),
    (.61, (39, 14, 121), (16, -22, 0), PRESS),
    (.74, (38, 12, 121), (4, -14, -20), REACH),
)


def hand(place, turn):
    """Left wrist and the direction of the palm in rig space, as a movement from the rest pose."""
    pitch, yaw, roll = (radians(a) for a in turn)
    frame = (Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(-pitch, 3, 'Y') @ Matrix.Rotation(roll, 3, 'X')
             @ Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1))))
    m = frame.to_4x4()
    m.translation = Vector(place) - GRIP
    return grips.matrix(digits.rig_delta("l", [list(row) for row in m]))


def turn_about(point, axis, degrees):
    return translate(point) @ Matrix.Rotation(radians(degrees), 4, axis) @ translate(-point)


def weapon(t):
    """One hand keeps the weapon up and out of the way, muzzle high."""
    lower = pulse(t, 0, .2, .7, 1)
    load = pulse(t, .2, .34, .36, .62)
    pose = view_weapon_pose("Idle", 0)
    place, turn = pose @ GRIP, pose.to_euler()
    turn = [a + radians(b) for a, b in zip(turn, (24 * lower + 5 * load, -20 * lower + 6 * load, -9 * lower))]
    place += Vector((-3, -4.5, -7)) * lower + Vector((-1, 0, -3.5)) * load
    return translate(place) @ Euler(turn).to_matrix().to_4x4() @ translate(-GRIP)


def spline(times, values, t):
    """Smooth curve through all keys that never overshoots them."""
    i = max(0, min(len(times) - 2, sum(t >= x for x in times) - 1))

    def slope(j):
        if j in (0, len(times) - 1):
            return Vector.Fill(len(values[0]))
        a = (values[j] - values[j - 1]) / (times[j] - times[j - 1])
        b = (values[j + 1] - values[j]) / (times[j + 1] - times[j])
        return Vector([2 * x * y / (x + y) if x * y > 0 else 0 for x, y in zip(a, b)])

    h = times[i + 1] - times[i]
    u = (t - times[i]) / h
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * values[i] + (u ** 3 - 2 * u ** 2 + u) * h * slope(i)
            + (3 * u ** 2 - 2 * u ** 3) * values[i + 1] + (u ** 3 - u ** 2) * h * slope(i + 1))


def left(t, rest):
    """Movement of the left hand and the angles of its fingers. The hand starts and ends on the moving weapon."""
    wrist = rest["hand_l"].translation
    held, shape = grips.hand(grips.SHARED, "l"), grips.read(grips.SHARED, "l")[1]
    keys = [(0., weapon(t) @ held, shape)] + [(k[0], hand(k[1], k[2]), k[3]) for k in PATH]
    keys.append((1., weapon(t) @ held, shape))
    times = [k[0] for k in keys]
    turns = [k[1].to_quaternion() for k in keys]
    for a, b in zip(turns, turns[1:]):
        if a.dot(b) < 0:
            b.negate()
    q = Quaternion(spline(times, [Vector(x) for x in turns], t)).normalized()
    place = spline(times, [k[1] @ wrist for k in keys], t)
    pose = {d: tuple(spline(times, [Vector(k[2][d]) for k in keys], t)) for d in digits.DIGITS}
    return translate(place) @ q.to_matrix().to_4x4() @ translate(-wrist), pose


def pose(name, t, rest):
    deltas = field_pose("Idle", 0, rest, True)
    gun = weapon(t)
    palms = {"r": (gun @ grips.hand(grips.SHARED, "r"), grips.read(grips.SHARED, "r")[1]), "l": left(t, rest)}
    for side, (palm, shape) in palms.items():
        clavicle, arm, elbow, wrist = chain = [f"{key}_{side}" for key in ("clavicle", "upperarm", "lowerarm", "hand")]
        goal = palm @ rest[wrist].translation
        deltas[clavicle] = deltas["spine_03"]
        deltas[clavicle] = stretch(deltas, rest, chain, goal)
        deltas[arm] = deltas[clavicle]
        # The elbow comes out and up while the arm carries the body.
        load = pulse(t, .2, .5, .6, .85) if side == "l" else 0
        pole = Vector((-.3, .8 if side == "l" else -.8, -1)).lerp(Vector((-.7, 1, -.1)), load)
        reach = solve(deltas, rest, (arm, elbow, wrist), goal, pole)
        deltas[wrist] = translate(reach - goal) @ palm
        if side == "l":
            # The forearm takes over half of the turn, or the sleeve wrings at the wrist.
            fore = (rest[wrist].translation - rest[elbow].translation).normalized()
            turned = wrist_report(side, fore, deltas[elbow], deltas[wrist])[1]
            free = pulse(t, 0, .12, .88, 1)
            deltas[elbow] = deltas[elbow] @ turn_about(rest[elbow].translation, fore, .55 * turned * free)
        for key, delta in grips.fingers(side, shape).items():
            deltas[key] = deltas[wrist] @ delta
    deltas["weapon_r"] = gun
    return deltas

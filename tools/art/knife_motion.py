"""The knife attack: the left hand leaves the weapon, slashes from the upper left to the lower right and returns.

The game shows the knife from the moment the hand darts up until it is below the owner's view, and lays the clip over
the hold of any weapon, see UFieldView::SetKnife. It starts and ends in the resting pose of Idle.
build_body.py exports the clip and prints the place of the knife for KnifePlace in Equipment/FieldView.cpp.
"""

from functools import lru_cache
from math import radians

from mathutils import Euler, Matrix, Quaternion, Vector
import numpy as np

import digits
import grasp
import grips
from handling.hands import wrist_report
from mantle_motion import spline, turn_about
from motion import GRIP, field_pose, pulse, solve, stretch, translate, view_weapon_pose

DURATIONS = {"Melee": 24}
# The left hand on the knife: X along the blade, Z away from the edge, origin in the middle of the handle.
# Fitted to SM_Nuthatch with grasp.seat and grasp.close.
WRIST, FINGERS, FACES = (-1.82, 2.75, 5.83), (.5, 0, -.87), (0, -1, 0)
FIST = {"index": (30, 88, 50, 0), "middle": (74, 89, 45, 0), "ring": (73, 84, 46, 0), "pinky": (66, 79, 44, 0),
        "thumb": (14, 52, 62, 30, 42)}
# Time, middle of the handle in rig space, then the pitch, yaw and roll of the blade. Up and left are positive.
PATH = (
    (.08, (41, 22, 159), (84, 0, -35)),
    (.16, (53, 14, 162), (58, -10, -42)),
    (.25, (58, 0, 158), (32, -28, -54)),
    (.34, (54, -10, 151), (12, -44, -62)),
    (.43, (45, -10, 138), (10, -36, -62)),
    (.56, (38, 0, 123), (34, -6, -50)),
    (.70, (40, 5, 122), (50, 0, -40)),
)


@lru_cache
def hold():
    """Hand frame in knife space."""
    m = grasp.place("l", (0, 0, 0), FINGERS, FACES)
    m[:3, 3] = WRIST
    return m


def rest_knife():
    """The knife in rig space while the hand is at rest."""
    frame = np.eye(4)
    frame[:3, :3], frame[:3, 3] = digits.BASIS["l"], digits.WRIST["l"]
    return grips.matrix(frame @ np.linalg.inv(hold()))


def unreal():
    """rest_knife() as a place and a quaternion (x, y, z, w) in Unreal, which mirrors the Y axis."""
    m = rest_knife()
    p, q = m.translation, m.to_quaternion()
    return (p.x, -p.y, p.z), (-q.x, q.y, -q.z, q.w)


def knife(place, turn):
    pitch, yaw, roll = (radians(a) for a in turn)
    return translate(place) @ (Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-pitch, 4, 'Y') @ Matrix.Rotation(roll, 4, 'X'))


def weapon(t):
    """The right hand pulls the weapon back and out of the way."""
    away = pulse(t, 0, .18, .46, .9)
    pose = view_weapon_pose("Idle", 0)
    place, turn = pose @ GRIP, pose.to_euler()
    turn = [a + radians(b) for a, b in zip(turn, (20 * away, -38 * away, -14 * away))]
    return translate(place + Vector((-6, -9, -8)) * away) @ Euler(turn).to_matrix().to_4x4() @ translate(-GRIP)


def left(t, rest):
    """Movement of the left hand and the angles of its fingers. The hand starts and ends on the moving weapon."""
    wrist = rest["hand_l"].translation
    held, shape = grips.hand(grips.SHARED, "l"), grips.read(grips.SHARED, "l")[1]
    back = rest_knife().inverted()
    keys = [(0., weapon(t) @ held, shape)] + [(k[0], knife(*k[1:]) @ back, FIST) for k in PATH]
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
        pole = Vector((-.3, .8 if side == "l" else -.8, -1))
        reach = solve(deltas, rest, (arm, elbow, wrist), goal, pole)
        deltas[wrist] = translate(reach - goal) @ palm
        if side == "l":
            # The forearm takes over half of the turn, or the sleeve wrings at the wrist.
            fore = (rest[wrist].translation - rest[elbow].translation).normalized()
            turned = wrist_report(side, fore, deltas[elbow], deltas[wrist])[1]
            free = pulse(t, 0, .1, .8, 1)
            deltas[elbow] = deltas[elbow] @ turn_about(rest[elbow].translation, fore, .55 * turned * free)
        for key, delta in grips.fingers(side, shape).items():
            deltas[key] = deltas[wrist] @ delta
    deltas["weapon_r"] = gun
    return deltas

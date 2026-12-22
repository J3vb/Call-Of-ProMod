"""The fitted holds of holds.json and the named poses of digits.py for the clip builders.

Fitted("Kestrel", rest) answers in the palm frame of the builder: X along the fingers, Z out of the palm,
origin in the middle of the palm. Gun space is centimetres from the grip, +X forward, +Y left, +Z up.
"""

from functools import lru_cache
import json
from pathlib import Path

from mathutils import Matrix, Vector
import numpy as np

import digits

FILE = Path(__file__).with_name("holds.json")
# The shared clips hold every weapon without clips of its own this way.
SHARED = "Shared"


@lru_cache
def table():
    return json.loads(FILE.read_text())


def read(name, side):
    """Hand frame in gun space and the angles of all digits."""
    row = table().get(name, table()[SHARED])[side]
    return np.array(row["place"] + [[0, 0, 0, 1]], float), {d: tuple(row["pose"][d]) for d in digits.DIGITS}


def matrix(m):
    return Matrix([[float(x) for x in row] for row in m])


def hand(name, side):
    """Movement of the hand bone from its rest while the gun stays at its rest grip."""
    return matrix(digits.rig_delta(side, read(name, side)[0]))


def fingers(side, pose):
    """Movement of every finger bone from its rest, before the hand moves."""
    return {key: matrix(m) for key, m in digits.deltas(side, pose).items()}


def palm_frame(rest, side):
    """Palm frame of the bind pose in rig space."""
    knuckles = [rest[f"{digit}_01_{side}"].translation for digit in digits.FINGERS]
    thumb = (knuckles[0] - knuckles[-1]).normalized()
    center = sum(knuckles, Vector()) / 4
    reach = center - rest["hand_" + side].translation
    ahead = (reach - thumb * reach.dot(thumb)).normalized()
    palm = ahead.cross(thumb) if side == "l" else thumb.cross(ahead)
    m = Matrix((ahead, palm.cross(ahead), palm)).transposed().to_4x4()
    m.translation = center - ahead * 3 + palm * 1.4
    return m


class Fitted:
    """Resting hold of one gun. Works in place of rig.Hold in tools/art/handling."""

    def __init__(self, name, rest):
        self.name, self.frames = name, {side: palm_frame(rest, side) for side in digits.SIDES}
        self.places = {}
        for side in digits.SIDES:
            m = hand(name, side) @ self.frames[side]
            m.translation -= Vector(map(float, digits.GRIP))
            self.places[side] = m

    def palm(self, side):
        return self.places[side].copy()

    def shape(self, side):
        return self._turns(side, read(self.name, side)[1])

    def pose(self, side, name):
        return self._turns(side, digits.POSES[name])

    def _turns(self, side, pose):
        """Rotation of each finger bone in the palm frame, on top of the bind pose."""
        frame = self.frames[side].to_3x3()
        return {key: (frame.transposed() @ m.to_3x3() @ frame).to_quaternion() for key, m in fingers(side, pose).items()}


# The owner's view shows no shoulders. They sit where the arms come into view from below with an easy bend.
# Equipment/FieldHands.cpp uses the same numbers.
SHOULDERS = {"l": Vector((0, -4, -4)), "r": Vector((0, -1, -8))}
TRAVEL = -20, 12
EXTENT = .87
STRETCH = .97
POLES = {"l": Vector((-.3, .8, -1)), "r": Vector((-.3, -.8, -1))}


def shoulder(rest, side, start, goal):
    """Place of the shoulder joint in the owner's view for a wrist at goal. start is its place in the pose."""
    arm, elbow, wrist = (rest[f"{key}_{side}"].translation for key in ("upperarm", "lowerarm", "hand"))
    length = (elbow - arm).length + (wrist - elbow).length
    place = start + SHOULDERS[side]
    across = (goal.y - place.y) ** 2 + (goal.z - place.z) ** 2
    place.x = goal.x - max(0, (EXTENT * length) ** 2 - across) ** .5
    place.x = start.x + min(TRAVEL[1], max(TRAVEL[0], place.x - start.x))
    way = goal - place
    return place + way.normalized() * max(0, way.length - STRETCH * length)

"""One anatomical hand for every operator: bones, joint limits, poses and skin.

Both hands share the same measurements, mirrored. A hand is described in its own frame:
F runs from the wrist to the knuckles, T to the thumb side and P out of the palm.
Angles are degrees from a flat, open hand. Positive flexion closes a finger into the palm.
"""

import numpy as np

SIDES = ("l", "r")
FINGERS = ("index", "middle", "ring", "pinky")
DIGITS = ("thumb",) + FINGERS

# Wrist and grip are the same points as in arms.py. The frames keep the palms of the shared rifle pose.
GRIP = np.array((33., -12., 134.))
WRIST = {"l": np.array((48., -7., 132.)), "r": np.array((27., -15., 130.))}
_AIM = {"l": ((6.1, -5.67, 3.0), (6.3, 0, 0)), "r": ((6.35, .19, 3.39), (1.71, -.36, 6.39))}

# Knuckle in F, T, P. Bone lengths to the last joint, then to the fingertip. A 19.4 cm adult hand.
KNUCKLE = {"index": (8.9, 2.55, .05), "middle": (9.05, .5, -.2), "ring": (8.55, -1.5, -.08), "pinky": (7.75, -3.3, .25)}
LENGTH = {"index": (4.3, 2.55, 2.25), "middle": (4.75, 2.95, 2.4), "ring": (4.4, 2.8, 2.4), "pinky": (3.5, 2.05, 2.1),
          "thumb": (4.5, 3.35, 2.85)}
RADIUS = {"index": .95, "middle": .97, "ring": .92, "pinky": .82, "thumb": 1.08}
FAN = {"index": 5., "middle": .5, "ring": -4.5, "pinky": -11.}
THUMB_ROOT = (1.7, 2.0, .75)

# Flexion of the three joints and the sideways spread. The thumb has its own saddle joint:
# out (away from the index), front (out of the palm), roll (pad turned to the fingers), then two joints.
LIMITS = {"finger": ((-15, 92), (0, 108), (-5, 72), (-14, 14)), "thumb": ((-6, 62), (-8, 62), (0, 100), (-10, 58), (-15, 78))}
# The rest pose keeps the fingers apart, so that a thick glove has skin between them.
REST = {"index": (34, 40, 22, 6), "middle": (36, 42, 24, 1), "ring": (38, 44, 24, -4), "pinky": (38, 44, 24, -8),
        "thumb": (32, 34, 45, 15, 20)}


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def turn(axis, degrees):
    """Rotation matrix around a unit axis."""
    x, y, z = axis
    a = np.radians(degrees)
    k = np.array(((0, -z, y), (z, 0, -x), (-y, x, 0)))
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * (k @ k)


def _basis(side):
    """Columns F, T, P in rig space."""
    aim, thumb = (np.array(v, float) for v in _AIM[side])
    f = unit(aim)
    t = unit(thumb - thumb @ f * f)
    p = np.cross(f, t) * (1 if side == "l" else -1)
    return np.stack((f, t, p), 1)


BASIS = {side: _basis(side) for side in SIDES}
F, T, P = np.eye(3)


def _flex(axis_from, axis_to, degrees):
    """Turn in the hand frame that carries one unit direction toward another. Free of handedness."""
    a, b = unit(axis_from), np.asarray(axis_to, float)
    b = unit(b - b @ a * a)
    c, s = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
    return np.eye(3) + (c - 1) * (np.outer(a, a) + np.outer(b, b)) + s * (np.outer(b, a) - np.outer(a, b))


def chain(digit, angles):
    """Joint positions (4, 3) and the direction, pad side and orientation of each bone, in the hand frame."""
    long = LENGTH[digit]
    if digit == "thumb":
        out, front, roll, *bends = angles
        o, f, r = np.radians((out, front, roll))
        way = np.cos(f) * (np.cos(o) * F + np.sin(o) * T) + np.sin(f) * P
        # The pad faces the index finger. Rolling the saddle joint turns it down to the palm.
        side = unit(way * (T @ way) - T)
        down = np.cross(way, side)
        pad = np.cos(r) * side + np.sin(r) * down * (-1 if down @ P > 0 else 1)
        start, bends = np.array(THUMB_ROOT), [0, *bends]
    else:
        a, b, c, spread = angles
        way = _flex(F, T, FAN[digit] + spread) @ F
        pad = P
        start, bends = np.array(KNUCKLE[digit]), [a, b, c]
    joints, ways, pads = [start], [], []
    for bend, size in zip(bends, long):
        m = _flex(way, pad, bend)
        way, pad = m @ way, m @ pad
        ways.append(way)
        pads.append(pad)
        joints.append(joints[-1] + way * size)
    axes = [np.stack((w, p, np.cross(w, p)), 1) for w, p in zip(ways, pads)]
    return np.array(joints), ways, pads, axes


_CHAINS = {digit: chain(digit, REST[digit]) for digit in DIGITS}


def names(digit, side):
    return [f"{digit}_{i:02}_{side}" for i in (1, 2, 3)]


def to_rig(side, points):
    return WRIST[side] + np.asarray(points) @ BASIS[side].T


def bones():
    """Rest heads, tails and parents for the fingers of both hands."""
    out = {}
    for side in SIDES:
        for digit in DIGITS:
            spots = to_rig(side, _CHAINS[digit][0])
            parent = "hand_" + side
            for name, a, b in zip(names(digit, side), spots, spots[1:]):
                out[name] = tuple(map(float, a)), tuple(map(float, b)), parent
                parent = name
    return out


def clamp(digit, angles):
    limits = LIMITS["thumb" if digit == "thumb" else "finger"]
    return tuple(float(min(hi, max(lo, a))) for a, (lo, hi) in zip(angles, limits))


def deltas(side, pose):
    """Movement of every finger bone from its rest, as 4x4 matrices in rig space before the hand moves.

    pose maps a digit to its angles. Digits that are left out keep the rest pose. Multiply from the
    left with the movement of the hand bone to place the fingers.
    """
    b, wrist, out = BASIS[side], WRIST[side], {}
    for digit in DIGITS:
        rest, now = _CHAINS[digit], chain(digit, clamp(digit, pose.get(digit, REST[digit])))
        for i, name in enumerate(names(digit, side)):
            spin = b @ (now[3][i] @ rest[3][i].T) @ b.T
            m = np.eye(4)
            m[:3, :3] = spin
            m[:3, 3] = wrist + b @ now[0][i] - spin @ (wrist + b @ rest[0][i])
            out[name] = m
    return out


def rig_delta(side, m):
    """A hand frame in gun space as the movement of the hand bone from its rest, with the gun at its rest grip."""
    rest, grip = np.eye(4), np.eye(4)
    rest[:3, :3], rest[:3, 3] = BASIS[side], WRIST[side]
    grip[:3, 3] = GRIP
    return grip @ np.asarray(m) @ np.linalg.inv(rest)


def mix(a, b, t):
    """Blend two poses joint by joint."""
    return {d: tuple(x + (y - x) * t for x, y in zip(a.get(d, REST[d]), b.get(d, REST[d]))) for d in DIGITS}


# Named shapes. solve() in grasp.py closes them further round a real object.
POSES = {
    "rest": REST,
    "flat": {"index": (2, 4, 2, 0), "middle": (2, 5, 2, 0), "ring": (3, 6, 3, 0), "pinky": (4, 7, 3, 0), "thumb": (38, 10, 20, 4, 4)},
    "open": {"index": (12, 18, 9, 4), "middle": (14, 20, 10, 0), "ring": (16, 22, 11, -2), "pinky": (18, 24, 12, -5), "thumb": (48, 30, 35, 6, 10)},
    "fist": {"index": (78, 98, 52, 0), "middle": (82, 100, 54, 0), "ring": (84, 100, 54, 0), "pinky": (84, 96, 52, 0), "thumb": (14, 52, 62, 30, 42)},
    "pinch": {"index": (48, 48, 22, 0), "middle": (54, 54, 28, 0), "ring": (62, 66, 34, 0), "pinky": (66, 68, 36, 0), "thumb": (16, 46, 80, 16, 14)},
    # Round a box magazine, with the thumb along its near side.
    "magazine": {"index": (30, 48, 26, 2), "middle": (34, 50, 28, 0), "ring": (38, 50, 28, -1), "pinky": (42, 50, 28, -3), "thumb": (34, 48, 55, 8, 14)},
    # Hooked round a bolt knob or a charging handle: the bent index and middle finger pull, the thumb closes from the other side.
    "bolt": {"index": (46, 74, 38, 0), "middle": (56, 78, 42, 0), "ring": (68, 86, 46, 0), "pinky": (72, 86, 46, 0), "thumb": (18, 50, 78, 14, 24)},
    # A strip of cartridges or a clip between thumb and the first two fingers.
    "clip": {"index": (50, 40, 16, 0), "middle": (52, 44, 18, 0), "ring": (62, 62, 32, 0), "pinky": (68, 68, 36, 0), "thumb": (20, 44, 80, 8, 6)},
    # Thumb straight down on the top cartridge, fingers folded out of the way against the side of the receiver.
    "press": {"index": (40, 62, 30, 4), "middle": (50, 70, 34, 0), "ring": (58, 74, 38, 0), "pinky": (62, 74, 38, 0), "thumb": (30, 26, 40, 0, -4)},
    "trigger": {"index": (28, 42, 20, 4), "middle": (62, 74, 36, 0), "ring": (64, 76, 38, 0), "pinky": (64, 74, 38, 0), "thumb": (14, 40, 75, 14, 18)},
}

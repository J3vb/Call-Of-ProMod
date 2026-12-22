"""Anatomical hand frames and finger poses, so a gun file can say where a palm goes and which way it faces."""

from math import cos, degrees, radians, sin

from mathutils import Matrix, Quaternion, Vector

DIGITS = ("thumb", "index", "middle", "ring", "pinky")
FINGERS = DIGITS[1:]


def frame(fingers, palm, origin):
    """X along the fingers, Z out of the palm. Y is the thumb side of a left hand, the little finger side of a right hand."""
    m = Matrix((fingers, palm.cross(fingers), palm)).transposed().to_4x4()
    m.translation = origin
    return m


def rest_frame(rest, side):
    """Palm frame of the bind pose."""
    knuckles = [rest[f"{digit}_01_{side}"].translation for digit in FINGERS]
    thumb = (knuckles[0] - knuckles[-1]).normalized()
    center = sum(knuckles, Vector()) / 4
    reach = center - rest["hand_" + side].translation
    fingers = (reach - thumb * reach.dot(thumb)).normalized()
    palm = fingers.cross(thumb) if side == "l" else thumb.cross(fingers)
    # The middle of the skin of the palm.
    return frame(fingers, palm, center - fingers * 3 + palm * 1.4)


def place(palm, fingers, facing):
    """Palm centre, the way the straight fingers would point and the way the palm looks."""
    facing = Vector(facing).normalized()
    fingers = Vector(fingers)
    fingers = (fingers - facing * fingers.dot(facing)).normalized()
    return frame(fingers, facing, Vector(palm))


# Degrees of spread to the thumb side and bend of the three joints. The thumb has one direction per
# bone along (fingers, thumb side, palm).
SHAPES = {
    "flat": dict(index=(4, 6, 8, 6), middle=(1, 6, 9, 6), ring=(-2, 8, 10, 7), pinky=(-6, 10, 12, 8),
                 thumb=((.55, .8, .2), (.8, .6, .1), (.9, .4, .1))),
    "open": dict(index=(6, 14, 24, 14), middle=(2, 18, 28, 16), ring=(-2, 22, 32, 18), pinky=(-7, 24, 34, 20),
                 thumb=((.35, .8, .5), (.65, .7, .3), (.8, .55, .2))),
    "magazine": dict(index=(3, 30, 52, 28), middle=(1, 34, 54, 30), ring=(-1, 38, 54, 30), pinky=(-3, 42, 52, 30),
                     thumb=((.3, .62, .72), (.6, .3, .74), (.75, .05, .66))),
    "bolt": dict(index=(0, 44, 72, 40), middle=(-1, 56, 78, 44), ring=(-1, 64, 80, 46), pinky=(-2, 70, 80, 46),
                 thumb=((.5, .55, .67), (.72, .2, .66), (.85, -.05, .52))),
    "pinch": dict(index=(1, 52, 46, 22), middle=(0, 56, 48, 24), ring=(-1, 66, 62, 36), pinky=(-3, 70, 66, 40),
                  thumb=((.5, .45, .74), (.72, .05, .69), (.86, -.1, .5))),
    "fist": dict(index=(1, 72, 84, 48), middle=(0, 76, 86, 50), ring=(-1, 78, 86, 50), pinky=(-3, 80, 84, 48),
                 thumb=((.4, .45, .8), (.6, -.3, .74), (.45, -.8, .4))),
}


def shape_pose(rest, side, shape):
    """Rotation of each digit bone in the palm frame, on top of the bind pose."""
    inner = 1 if side == "l" else -1
    palm = rest_frame(rest, side).to_3x3()
    back = palm.transposed()
    turns = {}
    for digit in DIGITS:
        names = [f"{digit}_{i:02}_{side}" for i in (1, 2, 3)]
        heads = [back @ rest[name].translation for name in names]
        # The last bone has no child. Its bind direction continues the bend of the joint before it.
        ways = [(heads[1] - heads[0]).normalized(), (heads[2] - heads[1]).normalized()]
        ways.append((back @ (rest[names[2]].to_3x3() @ Vector((0, 1, 0)))).normalized())
        spec = SHAPES[shape][digit]
        if digit == "thumb":
            turn = Quaternion()
            for name, way, goal in zip(names, ways, spec):
                now = turn @ way
                turn = now.rotation_difference(Vector((goal[0], goal[1] * inner, goal[2])).normalized()) @ turn
                turns[name] = turn
            continue
        spread, *bends = spec
        total = 0
        swing = Quaternion((0, 0, 1), radians(spread * inner))
        for name, way, bend in zip(names, ways, bends):
            total += bend
            goal = swing @ Vector((cos(radians(total)), 0, sin(radians(total))))
            axis = swing @ Vector((0, 1, 0))
            flat = Vector((0, 1, 0))
            flat = (flat - way * flat.dot(way)).normalized()
            old = Matrix((way, flat, way.cross(flat))).transposed()
            new = Matrix((goal, axis, goal.cross(axis))).transposed()
            turns[name] = (new @ old.transposed()).to_quaternion()
    return turns


class Tip(tuple):
    """A point held between thumb and index finger, for use as the palm of a key. Tip(x, y, z, shape)."""

    def __new__(cls, x, y, z, shape="pinch"):
        self = super().__new__(cls, (x, y, z))
        self.shape = shape
        return self


def pinch_point(rest, side, turns):
    """Where the pads of thumb and index finger meet, in the palm frame."""
    palm = rest_frame(rest, side)
    pads = []
    for digit in ("thumb", "index"):
        point = None
        for i in (1, 2, 3):
            key = f"{digit}_{i:02}_{side}"
            head = palm.inverted() @ rest[key].translation
            if i == 1:
                point = head
            nail = rest[key] @ Vector((0, 1.8, 0)) if i == 3 else rest[f"{digit}_{i + 1:02}_{side}"].translation
            point = point + turns[key] @ ((palm.inverted() @ nail) - head)
        pads.append(point)
    return (pads[0] + pads[1]) / 2


def wrist_report(side, fore_rest, fore, hand):
    """Bend and twist in degrees of the hand against the forearm, relative to the bind pose.

    The bind pose holds the left palm up, at the end of its range, so its twist only runs one way.
    """
    turn = (fore.to_quaternion().inverted() @ hand.to_quaternion())
    axis = fore_rest.normalized()
    along = Vector((turn.x, turn.y, turn.z)).dot(axis)
    twist = Quaternion((turn.w, *(axis * along)))
    if twist.magnitude < 1e-6:
        return 180.0, 180.0
    twist.normalize()
    swing = turn @ twist.inverted()
    signed = degrees(twist.angle) * (1 if along * twist.w >= 0 else -1)
    middle = 90 if side == "l" else 0
    signed = (signed - middle + 180) % 360 - 180 + middle
    bend = degrees(swing.angle)
    return min(bend, 360 - bend), signed

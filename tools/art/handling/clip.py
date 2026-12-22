"""One weapon action: keys for the gun, its parts, both palms and the fingers."""

from math import radians

from mathutils import Euler, Matrix, Quaternion, Vector

import hands
import style
from curves import Track, follow, ring


# Where an elbow points without a pole: back and a little out and down, which keeps the wrists straight.
ELBOW = -1.5, .5, -.4
# The left one while its hand works away from the hold: low, so the sleeve stays out of the player's eye.
LOW = -.3, .8, -1


def turn(angles):
    """Roll, pitch and yaw in degrees around X, Y and Z of the gun."""
    return Euler([radians(a) for a in angles]).to_matrix().to_4x4()


def move(pivot, offset, angles):
    pivot = Vector(pivot)
    return Matrix.Translation(Vector(offset) + pivot) @ turn(angles) @ Matrix.Translation(-pivot)


class Clip:
    """Times are seconds, places centimetres in gun space, angles degrees.

    A clip starts and ends in the Hold unless `opens` or `closes` names another clip whose first
    or last pose it shares.
    """

    def __init__(self, name, seconds, fps=30, pivot=(0, 0, 0)):
        self.name, self.seconds, self.fps, self.pivot = name, seconds, fps, pivot
        self.track = Track([(0, (0,) * 6)])
        self.parts, self.scales, self.jolts = {}, {}, []
        self.palms = {"l": [(0, "hold")], "r": [(0, "hold")]}
        self.shapes = {"l": [(0, "hold")], "r": [(0, "hold")]}
        self.poles = {}
        self.events = {}

    @property
    def frames(self):
        return round(self.seconds * self.fps)

    def gun(self, *keys):
        """(seconds, (forward, left, up), (roll, pitch, yaw)). Positive pitch lowers the muzzle."""
        self.track = Track(keys)
        return self

    def jolt(self, start, offset, angles, speed=7, damping=11):
        """A knock through the gun, such as a magazine that seats. It rings out by itself."""
        self.jolts.append((start, Vector((*offset, *angles)), speed, damping))
        return self

    def part(self, bone, *keys, pivot=None):
        """(seconds, (forward, left, up), (roll, pitch, yaw)) from the rest place of a gun bone."""
        self.parts[bone] = (Track(keys), pivot)
        return self

    def show(self, bone, *spans):
        """Seconds between which a loose part is visible."""
        self.scales[bone] = spans
        return self

    def hand(self, side, *keys):
        """(seconds, "hold"[, anchor bone]) or (seconds, anchor bone, palm, fingers, facing[, "hit" | "go"]).

        The place is written for the anchor at rest. The palm then follows the anchor.
        """
        self.palms[side] = list(keys)
        return self

    def fingers(self, side, *keys):
        """(seconds, shape). Keep a shape by repeating it."""
        self.shapes[side] = list(keys)
        return self

    def pole(self, side, *keys):
        """(seconds, direction of the elbow in view axes). None is the place at rest."""
        out = 1 if side == "l" else -1
        self.poles[side] = Track([(t, way or (ELBOW[0], ELBOW[1] * out, ELBOW[2])) for t, way in keys])
        return self

    def pole_at(self, side, t):
        if side not in self.poles:
            self.pole(side, *[(key[0], None if key[1] == "hold" or side == "r" else LOW) for key in self.palms[side]])
        return self.poles[side].at(t)

    def event(self, name, seconds):
        """A moment the game or the sound needs, for the table in the report."""
        self.events[name] = seconds
        return self

    # Evaluation

    def gun_at(self, t):
        value = self.track.at(t) * style.share(self.name, t)
        fade = min(1, max(0, (self.seconds - t) / .12))
        for start, amount, speed, damping in self.jolts:
            value = value + style.KNOCK * amount * ring(t, start, speed, damping) * fade
        return move(self.pivot, value[:3], value[3:])

    def part_at(self, bone, t, rig):
        if bone not in self.parts:
            return Matrix.Identity(4)
        track, pivot = self.parts[bone]
        value = track.at(t)
        return move(pivot or rig.bones.get(bone, (0, 0, 0)), value[:3], value[3:])

    def shown(self, bone, t):
        return any(a <= t <= b for a, b in self.scales.get(bone, ((0, self.seconds),)))

    def palm_at(self, side, t, rig):
        keys = self.palms[side]
        times, points, turns, words = [], [], [], []
        for key in keys:
            if key[1] == "hold":
                world = rig.hold.palm(side)
                if len(key) > 2:
                    world = self.part_at(key[2], t, rig) @ world
            else:
                spot = hands.place(*key[2:5])
                if isinstance(key[2], hands.Tip):
                    held = hands.pinch_point(rig.rest, side, rig.shape(side, key[2].shape))
                    spot.translation -= spot.to_3x3() @ held
                world = self.part_at(key[1], t, rig) @ spot
                if key[1] == "world":
                    world = self.gun_at(t).inverted() @ world
            q = world.to_quaternion()
            if turns and Vector(q).dot(turns[-1]) < 0:
                q.negate()
            times.append(key[0])
            points.append(world.translation)
            turns.append(Vector(q))
            words.append(key[-1] if key[-1] in ("hit", "go") else "")
        q = Quaternion(follow(times, turns, t)).normalized()
        return Matrix.LocRotScale(follow(times, points, t, words), q, None)

    def fingers_at(self, side, t, rig):
        keys = self.shapes[side]
        i = max([k for k, key in enumerate(keys) if key[0] <= t], default=0)
        now = rig.shape(side, keys[i][1])
        if i + 1 == len(keys) or keys[i][1] == keys[i + 1][1]:
            return now
        after = rig.shape(side, keys[i + 1][1])
        u = (t - keys[i][0]) / (keys[i + 1][0] - keys[i][0])
        u = u * u * (3 - 2 * u)
        return {bone: now[bone].slerp(after[bone], u) for bone in now}


def chain(name, *clips):
    """Join clips end to end, such as a start, two rounds and a finish. Each keeps its own keys."""
    return Chain(name, clips)


class Chain:
    def __init__(self, name, clips):
        self.name, self.clips, self.fps = name, clips, clips[0].fps
        self.seconds = sum(c.seconds for c in clips)
        self.events, base = {}, 0
        for i, c in enumerate(clips):
            for key, when in c.events.items():
                self.events[f"{key} {i + 1}"] = base + when
            base += c.seconds

    frames = Clip.frames

    def _find(self, t):
        for c in self.clips[:-1]:
            if t < c.seconds:
                return c, t
            t -= c.seconds
        return self.clips[-1], t

    @property
    def parts(self):
        return {bone: None for c in self.clips for bone in c.parts}

    @property
    def scales(self):
        return {bone: None for c in self.clips for bone in c.scales}

    def pole_at(self, side, t):
        c, t = self._find(t)
        return c.pole_at(side, t)

    def gun_at(self, t):
        c, t = self._find(t)
        return c.gun_at(t)

    def part_at(self, bone, t, rig):
        c, t = self._find(t)
        return c.part_at(bone, t, rig)

    def shown(self, bone, t):
        c, t = self._find(t)
        return c.shown(bone, t)

    def palm_at(self, side, t, rig):
        c, t = self._find(t)
        return c.palm_at(side, t, rig)

    def fingers_at(self, side, t, rig):
        c, t = self._find(t)
        return c.fingers_at(side, t, rig)

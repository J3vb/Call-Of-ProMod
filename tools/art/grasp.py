"""Close the hand of digits.py round real geometry.

Everything here is in gun space: centimetres, grip at the origin, +X forward, +Y left, +Z up.
A placement is a 4x4 matrix that carries the hand frame (wrist, F, T, P) into gun space.

    body = Body(vertices, triangles)
    hold = place("r", palm=(-1, -3, -2), fingers=(1, .3, -.2), faces=(0, 1, 0))
    pose = close(hold, body, "fist")
"""

from functools import lru_cache

from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

import digits as anatomy
from digits import DIGITS, FINGERS, LENGTH, POSES, RADIUS, REST, unit

PALM = np.array((6.1, -.5, 1.55))  # The point of the palm that place() puts somewhere.
SOFT = .1  # Flesh gives way this far before a joint stops.


class Body:
    """Surface that the hand may touch."""

    def __init__(self, vertices, triangles):
        self.points = np.asarray(vertices, float)
        self.tree = BVHTree.FromPolygons(self.points.tolist(), np.asarray(triangles).tolist())

    def away(self, point, reach=30.):
        """Distance to the surface, negative behind it."""
        spot, normal, _, far = self.tree.find_nearest(Vector(point), reach)
        if spot is None:
            return reach
        return -far if far < 1.2 and (Vector(point) - spot).dot(normal) < -.35 * far else far

    def hit(self, start, way, reach=60.):
        found = self.tree.ray_cast(Vector(start), Vector(way), reach)
        return found[3] if found[0] is not None else None


def place(side, palm, fingers, faces):
    """Placement from the middle of the palm, the way the fingers point and the way the palm faces."""
    p = unit(faces)
    f = np.asarray(fingers, float)
    f = unit(f - f @ p * p)
    t = np.cross(p, f) * (1 if side == "l" else -1)
    m = np.eye(4)
    m[:3, :3] = np.stack((f, t, p), 1)
    m[:3, 3] = np.asarray(palm, float) - m[:3, :3] @ PALM
    return m


def side_of(m):
    return "l" if np.linalg.det(m[:3, :3]) > 0 else "r"


def tilt(m, axis, degrees, about=PALM):
    """Turn a placement about one of its own axes: 0 F, 1 T, 2 P."""
    spin = anatomy.turn(np.eye(3)[axis], degrees)
    out = m.copy()
    out[:3, :3] = m[:3, :3] @ spin
    out[:3, 3] = m[:3, 3] + m[:3, :3] @ about - out[:3, :3] @ about
    return out


def shift(m, f=0., t=0., p=0.):
    out = m.copy()
    out[:3, 3] += m[:3, :3] @ np.array((f, t, p), float)
    return out


@lru_cache
def _palm_skin():
    """Points on the skin of the flat of the hand, with the thumb and heel left out."""
    from hand_skin import Hand
    hand = Hand("r", (7, -27, 112))
    f, t = np.meshgrid(np.arange(2.5, 9.1, .6), np.arange(-3.3, 2.6, .6), indexing="ij")
    keep = np.abs(t + .4) < 1.6 + .2 * f
    f, t = f[keep], t[keep]
    p = np.full(f.shape, 4.)
    for _ in range(40):
        p -= .8 * hand.palm(np.stack((f, t, p), 1))
    return np.stack((f, t, p), 1)[(p > .4) & (p < 3)]


def _to_gun(m, points):
    return np.asarray(points) @ m[:3, :3].T + m[:3, 3]


def seat(m, body, press=.12, share=8):
    """Slide the hand along its palm until the flesh rests on the surface."""
    skin, way = _palm_skin(), m[:3, 2]
    back = 9.
    far = [body.hit(q - way * back, way) for q in _to_gun(m, skin)]
    far = [d - back for d in far if d is not None and d < back + 16]
    if len(far) < 2:
        return m
    out = m.copy()
    out[:3, 3] += way * (np.percentile(far, share) + press)
    return out


def _probes(digit, joints, pads):
    """Points along each bone with the radius of the flesh around them."""
    r = RADIUS[digit]
    for i in range(3):
        end = joints[i + 1] - (joints[i + 1] - joints[i]) / LENGTH[digit][i] * (.75 * r if i == 2 else 0)
        for t in (.3, .55, .8, 1.) if i < 2 else (.25, .6, 1.):
            yield i, joints[i] + (end - joints[i]) * t, r * (.98 - .1 * i)


def gaps(m, body, digit, angles):
    """Smallest free space next to each of the three bones."""
    joints, _, pads, _ = anatomy.chain(digit, angles)
    out = [30.] * 3
    for i, point, r in _probes(digit, joints, pads):
        if digit == "thumb" and i == 0:
            continue
        out[i] = min(out[i], body.away(_to_gun(m, point)) - r + SOFT)
    return out


def close(m, body, shape="fist", start="open", digits=DIGITS, stride=3.):
    """Close digits from one named pose toward another. Each joint stops where its bone meets the body."""
    a, b = (POSES[x] if isinstance(x, str) else x for x in (start, shape))
    pose = {}
    for digit in digits:
        now, goal = np.array(a.get(digit, REST[digit]), float), np.array(b.get(digit, REST[digit]), float)
        thumb = digit == "thumb"
        joints = {0: 3, 1: 4} if thumb else {0: 0, 1: 1, 2: 2}
        # Begin outside. Open a digit that starts inside the body.
        for _ in range(16):
            if min(gaps(m, body, digit, now)) >= 0:
                break
            if thumb:
                now[1] = min(60, now[1] + 4)
                now[0] = min(60, now[0] + 2)
            else:
                now[:2] -= (5, 3)
            now = np.array(anatomy.clamp(digit, now))
        if thumb:
            # The saddle joint first, then the two hinges.
            for part in ((0, 1, 2), (3,), (4,)):
                for _ in range(int(90 / stride)):
                    todo = goal - now
                    move = np.zeros(5)
                    for k in part:
                        move[k] = np.clip(todo[k], -stride, stride)
                    if not move.any() or min(gaps(m, body, digit, now + move)) < 0:
                        break
                    now = now + move
        else:
            live = {0, 1, 2}
            pace = np.array((1., 1.15, .62)) * stride
            for _ in range(90):
                if not live:
                    break
                for k in sorted(live):
                    if now[k] >= goal[k]:
                        live.discard(k)
                        continue
                    trial = now.copy()
                    trial[k] = min(goal[k], trial[k] + pace[k])
                    free = gaps(m, body, digit, trial)
                    hurt = [i for i in range(k, 3) if free[i] < 0]
                    if hurt:
                        # A bone on the surface holds every joint before it.
                        live -= set(range(0, hurt[0] + 1))
                        if hurt[0] == k:
                            live.discard(k)
                    else:
                        now = trial
            now[3] = goal[3]
        pose[digit] = anatomy.clamp(digit, now)
    return pose


def reach(m, digit, target, faces=None, start="trigger", weight=1.2, body=None):
    """Bend one digit so that its pad lands on a point, turned as far as possible toward a direction."""
    now = np.array((POSES[start] if isinstance(start, str) else start)[digit], float)
    r = RADIUS[digit]
    limits = np.array(anatomy.LIMITS["thumb" if digit == "thumb" else "finger"], float)
    middle = np.array(REST[digit], float)

    def miss(angles):
        joints, ways, pads, _ = anatomy.chain(digit, angles)
        pad = joints[3] - ways[2] * .95 * r + pads[2] * .78 * r
        out = [_to_gun(m, pad) - np.asarray(target, float)]
        if faces is not None:
            out.append(weight * (m[:3, :3] @ pads[2] - unit(faces)))
        out.append((angles - middle) * .004)
        if digit != "thumb":
            out.append([.02 * (angles[2] - .55 * angles[1])])
        if body is not None:
            out.append([1.5 * min(0, g) for g in gaps(m, body, digit, angles)[:2]] + [0])
        return np.concatenate(out)

    for _ in range(40):
        e = miss(now)
        j = np.stack([(miss(now + d) - e) / 1. for d in np.eye(len(now))], 1)
        move = np.linalg.solve(j.T @ j + 2e-4 * np.eye(len(now)), -j.T @ e)
        now = np.clip(now + np.clip(move, -12, 12), limits[:, 0], limits[:, 1])
    joints, ways, pads, _ = anatomy.chain(digit, now)
    left = np.linalg.norm(_to_gun(m, joints[3] - ways[2] * .95 * r + pads[2] * .78 * r) - target)
    return tuple(map(float, now)), float(left)


def report(m, body, pose):
    """Deepest overlap in cm and the number of finger bones that touch."""
    deep, touch = 0., 0
    for digit in DIGITS:
        free = gaps(m, body, digit, pose[digit])
        deep = max(deep, -min(free))
        touch += sum(-.4 < g < .3 for g in free)
    return deep, touch

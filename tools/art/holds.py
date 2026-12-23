"""How each weapon rests in both hands. Writes holds.json for the clips.

    python tools/art/holds.py ArtSource/Weapons/Service/SKM_Falcon.fbx ...

A row names the kind of hold for the right and the left hand and, where needed, a nudge in centimetres
or degrees. fit() seats the palms and closes the fingers round the real mesh.
"""

from functools import lru_cache
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np

import digits
import grasp
from digits import DIGITS, unit

FILE = Path(__file__).with_name("holds.json")

# Palm centre, finger direction and palm direction in gun space, then the closing pose.
RIGHT = {
    "pistol": dict(palm=(-1.6, -3.2, -1.6), fingers=(.86, -.42, -.22), faces=(.42, .9, 0), shape="fist"),
    "wrist": dict(palm=(-3.6, -3.0, 1.2), fingers=(.90, -.25, -.34), faces=(.24, .93, .25), shape="fist"),
}
LEFT = {
    "foreend": dict(palm=(0, 1.0, -4.5), fingers=(.42, -.86, .1), faces=(-.05, -.30, 1), shape="fist"),
    "wrap": dict(palm=(1.2, 3.6, -3.2), fingers=(.90, -.10, .12), faces=(.12, -.99, .05), shape="fist"),
    "column": dict(palm=(-1.5, 3.4, -5.), fingers=(.72, -.12, .55), faces=(.12, -.99, 0), shape="fist"),
}

# Gun: right hold, left hold and optional changes. "at" is the place of the left palm along the barrel. Without it
# the hand goes to the support bone of the model. "along" lays the left thumb beside the weapon, out of the line of sight.
# "top" is the greatest height of the right thumb, which then lies along the right side of a stock instead of over it.
REACH = 26.5  # Furthest "at" that leaves the left arm a bend. A longer fore-end is held further back.
SIDEARMS = ("Harrier", "Wren", "Martin", "Dove", "Finch", "Stint", "Puffin")
ROWS = {
    # Modern rifles and light weapons with a pistol grip
    "Kestrel": ("pistol", "column", dict(at=29.9, drop=-.5)),
    "Falcon": ("pistol", "foreend"), "Heron": ("pistol", "foreend"), "Shrike": ("pistol", "foreend", dict(at=24)),
    "Swift": ("pistol", "foreend", dict(at=24)), "Egret": ("pistol", "foreend"),
    "Ibis": ("pistol", "foreend", dict(at=24)),
    "Petrel": ("pistol", "foreend"), "Nightjar": ("pistol", "foreend"), "Buzzard": ("pistol", "foreend"),
    "Condor": ("pistol", "foreend"), "Osprey": ("pistol", "foreend", dict(at=20)), "Grouse": ("pistol", "foreend"),
    "Ptarmigan": ("pistol", "foreend"), "Cormorant": ("pistol", "foreend"),
    "Twite": ("pistol", "column", dict(at=10, drop=.5)),
    "Dipper": ("pistol", "wrap"), "Albatross": ("pistol", "column"),
    # Rifles with the hand round the wrist of the stock
    "Alder": ("wrist", "foreend", dict(at=26.8)), "Merlin": ("wrist", "foreend", dict(at=REACH)),
    "Linnet": ("wrist", "foreend"),
    "Jay": ("wrist", "foreend"), "Siskin": ("wrist", "foreend"), "Magpie": ("wrist", "foreend", dict(at=27.2)),
    "Tern": ("wrist", "foreend", dict(at=28.5, along=True, top=3)),
    "Lark": ("wrist", "foreend", dict(at=26.5, along=True)), "Plover": ("wrist", "foreend", dict(at=25.5, along=True)),
    "Lapwing": ("wrist", "foreend", dict(at=26)),
    "Goshawk": ("wrist", "foreend", dict(at=29.3, along=True)), "Curlew": ("wrist", "foreend", dict(at=28.5, along=True, top=3)),
    "Bustard": ("wrist", "foreend", dict(at=28.5, top=4)),
    "Gannet": ("wrist", "foreend", dict(at=26.5, along=True, top=3)), "Bittern": ("wrist", "foreend", dict(at=28.6, along=True)),
    # Older weapons with a pistol grip
    "Raven": ("pistol", "foreend", dict(at=28)), "Rook": ("pistol", "foreend", dict(at=27.5, along=True)),
    "Sparrow": ("pistol", "foreend", dict(at=22)),
    "Starling": ("pistol", "foreend", dict(at=34, along=True)), "Pipit": ("pistol", "column"), "Dunlin": ("pistol", "column"),
    "Crane": ("pistol", "foreend", dict(at=28.5)), "Pelican": ("pistol", "foreend"),
    # The hold of the shared clips: a Falcon with the left hand further back, where every stance reaches it
    "Shared": ("pistol", "foreend", dict(at=28, close=True)),
    # Sidearms in two hands
    **{name: ("pistol", "wrap") for name in SIDEARMS},
    "Puffin": ("pistol", "wrap", dict(top=2.5)),
}


class Gun:
    def __init__(self, name, vertices, triangles, groups, part, bones):
        self.name, self.bones = name, bones
        self.v, self.t = np.asarray(vertices, float), np.asarray(triangles)
        self.part = np.array([groups[i] for i in part])
        self.body = grasp.Body(self.v, self.t)

    def spots(self, bone):
        return self.v[self.part == bone]

    def without(self, *bones):
        keep = ~np.isin(self.part[self.t[:, 0]], bones)
        return grasp.Body(self.v, self.t[keep])

    @property
    def trigger(self):
        """Middle of the front of the blade."""
        spots = self.spots("trigger")
        if not len(spots):
            return np.asarray(self.bones["trigger"], float)
        low, high = spots[:, 2].min(), spots[:, 2].max()
        z = low + .38 * (high - low)
        row = spots[np.abs(spots[:, 2] - z) < .3 * (high - low)]
        return np.array((row[:, 0].max(), 0., z))


def _start(hold, at=None):
    palm = np.array(hold["palm"], float)
    if at is not None:
        palm = palm + at
    return palm


def _touching(m, body):
    skin = grasp._to_gun(m, grasp._palm_skin())
    return float(np.mean([abs(body.away(q)) < .4 for q in skin]))


def _thumb(m, body):
    """Close the thumb from several sides and keep the way in which it lies flattest on the weapon."""
    best = None
    for start in ((30, 58, 60, 0, 0), (45, 40, 60, 0, 0), (50, 15, 40, 0, 0), (20, 58, 80, 0, 0)):
        for goal in ((4, 44, 78, 16, 30), (4, 58, 85, 25, 45), (0, 20, 70, 10, 20), (12, 30, 60, 5, 10)):
            pose = grasp.close(m, body, {"thumb": goal}, {"thumb": start}, digits=("thumb",), stride=3)
            free = grasp.gaps(m, body, "thumb", pose["thumb"])[1:]
            joints = digits.chain("thumb", pose["thumb"])[0]
            up = float(unit(m[:3, :3] @ (joints[3] - joints[1]))[2])
            score = sum(min(2., abs(g)) for g in free) + 3 * max(0, -min(free) - .05) + 2 * max(0, up - .35)
            if best is None or score < best[0]:
                best = score, pose["thumb"]
    return best[1]


def _stuck(pose):
    """A thumb spread as far as it goes, or stretched off the weapon."""
    out, front, _, middle, end = pose
    return min(out, front) >= 55 or (out > 30 and middle + end < 2)


def _thumb_along(m, body, way, seed=7, side=1, top=None):
    """Lay the thumb along the left (1) or right (-1) side of the weapon, pointing forward and not above top."""
    low, high = np.array(digits.LIMITS["thumb"], float).T
    low, high = low + (2, 2, 5, 14, 0), high - (6, 4, 5, 13, 23)
    easy, way = np.array((25, 38, 55, 12, 18.)), unit(way)

    def cost(pose):
        joints, _, _, _ = digits.chain("thumb", pose)
        spots = grasp._to_gun(m, joints)
        # Stay outside the wall of the weapon. A thumb that passes through it comes out on the other side.
        wrong = 0
        for x, y, z in spots[2:]:
            wall, y = body.hit((x, 30 * side, z), (0, -side, 0)), y * side
            wrong += max(0, .9 - y, 30 - wall + .75 - y if wall is not None and wall < 30 else 0)
            wrong += max(0, z - top) if top is not None else 0
        free = grasp.gaps(m, body, "thumb", pose)[1:]
        lies = 2.5 * (1 - unit(spots[3] - spots[2]) @ way) + 1.5 * (1 - unit(spots[2] - spots[1]) @ way)
        return (sum(min(2.5, g) if g > 0 else -12 * g for g in free) + 6 * wrong + 3 * lies
                + .12 * float(np.sum(((pose - easy) / 20) ** 2)))

    dice = np.random.default_rng(seed)
    tries = sorted(((cost(p), tuple(p)) for p in dice.uniform(low, high, (1500, 5))))[:6]
    best = tries[0]
    for value, pose in tries:
        pose, step = np.array(pose), 8.
        while step > .4:
            near = [np.clip(pose + step * d, low, high) for d in np.concatenate((np.eye(5), -np.eye(5), dice.normal(size=(6, 5))))]
            found = min((cost(p), tuple(p)) for p in near)
            if found[0] < value:
                value, pose = found[0], np.array(found[1])
            else:
                step /= 2
        best = min(best, (value, tuple(pose)))
    return tuple(map(float, best[1]))


def right(gun, kind, nudge=(0, 0, 0, 0), fast=False):
    """Firing hand with the index finger on the trigger. Returns placement, pose and score."""
    hold, body, best = RIGHT[kind], gun.body, None
    base = grasp.place("r", hold["palm"], hold["fingers"], hold["faces"])
    trigger = gun.trigger

    def attempt(x):
        yaw, pitch, up, ahead = x
        m = grasp.tilt(base, 1, yaw)
        m = grasp.tilt(m, 2, pitch)
        m[:3, 3] += (ahead, 0, up)
        m = grasp.seat(m, body)
        pose = grasp.close(m, body, hold["shape"], digits=("middle", "ring", "pinky"), stride=6 if fast else 4)
        index, miss = grasp.reach(m, "index", trigger + (.0, -.1, 0), (-1, .25, 0))
        pose["index"] = index
        deep, touch = 0., 0
        for d in ("middle", "ring", "pinky"):
            free = grasp.gaps(m, body, d, pose[d])
            deep = max(deep, -min(free))
            touch += sum(g < .3 for g in free)
        forearm = m[:3, :3] @ (1, 0, 0)
        score = touch + 9 * _touching(m, body) - 5 * min(miss, 2) - 8 * max(0, deep - .15)
        score -= .002 * (x[0] ** 2 + x[1] ** 2) + .25 * abs(up) + 6 * max(0, forearm[2] - .15)
        return score, x, m, pose, miss, deep, touch

    best = attempt(np.array(nudge, float))
    for size in (1., .5) if fast else (1., .5, .25):
        for k, d in ((0, 12), (3, 1.2), (2, 1.2), (1, 10), (3, .8), (0, 8)):
            for s in (-1, 1):
                x = best[1].copy()
                x[k] += s * d * size
                new = attempt(x)
                if new[0] > best[0]:
                    best = new
    score, x, m, pose, miss, deep, touch = best
    pose = grasp.close(m, body, hold["shape"], digits=("middle", "ring", "pinky"), stride=2)
    pose["index"] = grasp.reach(m, "index", trigger + (.0, -.1, 0), (-1, .25, 0), start={"index": best[3]["index"]})[0]
    pose["thumb"] = _thumb(m, body)
    return m, pose, dict(score=score, x=x.round(1).tolist(), miss=round(miss, 2), deep=round(deep, 2), touch=touch)


def left(gun, kind, x0, nudge=(0, 0, 0, 0), body=None, shape=None, drop=0., fast=False, rest=None):
    """Supporting hand. x0 is where the middle of the palm sits along the barrel. The palm may lean on rest only."""
    hold, body = LEFT[kind], body or gun.body
    base = grasp.place("l", np.array(hold["palm"]) + (x0, 0, drop), hold["fingers"], hold["faces"])
    shape = shape or hold["shape"]

    def attempt(x):
        roll, yaw, ahead, side = x
        m = grasp.tilt(base, 0, roll)
        m = grasp.tilt(m, 2, yaw)
        m[:3, 3] += (ahead, side, 0)
        m = grasp.seat(m, rest or body)
        pose = grasp.close(m, body, shape, stride=6 if fast else 4)
        deep, touch = grasp.report(m, body, pose)
        curl = np.mean([sum(pose[d][:3]) for d in digits.FINGERS])
        score = touch + 9 * _touching(m, body) - 8 * max(0, deep - .15) - .02 * max(0, curl - 190)
        return score - .002 * (roll ** 2 + yaw ** 2) - .3 * abs(ahead), x, m, pose, deep, touch

    best = attempt(np.array(nudge, float))
    for size in (1., .5):
        for k, d in ((3, 1.2), (0, 12), (2, 1.), (1, 10), (3, .6)):
            for s in (-1, 1):
                x = best[1].copy()
                x[k] += s * d * size
                new = attempt(x)
                if new[0] > best[0]:
                    best = new
    score, x, m, pose, deep, touch = best
    pose = grasp.close(m, body, shape, stride=2)
    return m, pose, dict(score=score, x=x.round(1).tolist(), deep=round(deep, 2), touch=touch)


@lru_cache
def _skin(side):
    from arms import _ARMS
    from hand_skin import sculpt
    hand, points, faces, local = sculpt(side, _ARMS[side][1], triangles=2000)
    return points, hand.weights(local), [(f[0], b, c) for f in faces for b, c in zip(f[1:], f[2:])]


def _flesh(m, pose):
    """Skin of a placed hand in gun space."""
    side = grasp.side_of(m)
    points, weights, faces = _skin(side)
    hand = digits.rig_delta(side, m)
    moves = {name: hand @ delta for name, delta in digits.deltas(side, pose).items()}
    still = np.c_[points, np.ones(len(points))]
    out = np.zeros((len(points), 3))
    for name in {key for row in weights for key in row}:
        share = np.array([row.get(name, 0) for row in weights])
        out += share[:, None] * (still @ moves.get(name, hand).T)[:, :3]
    return out - digits.GRIP, faces


def _clear(gun):
    """Nearest place for the middle of a palm in front of the magazine."""
    spots = gun.spots("magazine")
    spots = spots[(spots[:, 2] > -7) & (spots[:, 2] < 2)] if len(spots) else spots
    if not len(spots) or spots[:, 0].min() > 20:
        return -99
    return spots[:, 0].max() + 4.6


def fit(gun, fast=False):
    """Both hands of one weapon. On a sidearm the left hand closes round the right one."""
    kind, support, *more = ROWS[gun.name]
    more = more[0] if more else {}
    r = right(gun, kind, more.get("right", (0, 0, 0, 0)), fast)
    body = gun.body
    if support == "wrap":
        points, faces = _flesh(r[0], r[1])
        body = grasp.Body(np.concatenate((gun.v, points)), np.concatenate((gun.t, np.array(faces) + len(gun.v))))
        at = 0
    else:
        at = more.get("at", min(REACH, gun.bones["support_l"][0]))
    rest = gun.without("magazine") if support == "foreend" else None
    for _ in range(3):
        l = left(gun, support, at, more.get("left", (0, 0, 0, 0)), body, drop=more.get("drop", 0.), fast=fast, rest=rest)
        short = _clear(gun) - l[0][0, 3] if rest and not more.get("close") else 0
        if short < .4:
            break
        at += short
    # The left hand of a sidearm hides less of the thumb. Elsewhere only a thumb that found no place needs another.
    if gun.name in SIDEARMS or "top" in more or _stuck(r[1]["thumb"]):
        r[1]["thumb"] = _thumb_along(r[0], gun.body, (1, 0, .05), side=-1 if "top" in more and kind == "wrist" else 1, top=more.get("top"))
    if gun.name in SIDEARMS or more.get("along") or _stuck(l[1]["thumb"]):
        points, faces = _flesh(r[0], r[1])
        body = grasp.Body(np.concatenate((gun.v, points)), np.concatenate((gun.t, np.array(faces) + len(gun.v))))
        l[1]["thumb"] = _thumb_along(l[0], body, (1, 0, .12 if support == "wrap" else .3))
    return r, l


def load(path):
    """Gun from an exported skeletal FBX. One bone moves each vertex."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj, = (o for o in bpy.data.objects if o.type == 'MESH')
    rig, = (o for o in bpy.data.objects if o.type == 'ARMATURE')
    obj.data.calc_loop_triangles()
    world = np.array(obj.matrix_world)
    points = np.array([v.co for v in obj.data.vertices]) @ world[:3, :3].T + world[:3, 3]
    unit_scale = 100 if np.abs(points).max() < 3 else 1
    frame = np.array(rig.matrix_world)
    bones = {b.name: (frame @ (*b.head_local, 1))[:3] * unit_scale for b in rig.data.bones}
    triangles = [t.vertices[:] for t in obj.data.loop_triangles]
    return Gun(Path(path).stem.removeprefix("SKM_"), points * unit_scale, triangles,
               [g.name for g in obj.vertex_groups], [v.groups[0].group for v in obj.data.vertices], bones)


def main(paths):
    table = json.loads(FILE.read_text()) if FILE.exists() else {}
    for path in paths:
        gun = load(path)
        for name in (gun.name, "Shared") if gun.name == "Falcon" else (gun.name,):
            gun.name, entry = name, {}
            for side, (m, pose, report) in zip("rl", fit(gun)):
                print(name, side, report, flush=True)
                entry[side] = dict(place=[[round(float(x), 4) for x in row] for row in m[:3]],
                                   pose={d: [round(x, 1) for x in pose[d]] for d in DIGITS})
            table[name] = entry
    rows = []
    for name in sorted(table):
        sides = ",\n    ".join(f'"{side}": {json.dumps(table[name][side])}' for side in "rl")
        rows.append(f'  "{name}": {{\n    {sides}\n  }}')
    FILE.write_text("{\n" + ",\n".join(rows) + "\n}\n")


if __name__ == "__main__":
    main(sys.argv[1:])

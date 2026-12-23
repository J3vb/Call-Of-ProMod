"""Hit shapes of the operators: capsules on the bones, sampled from the clips that the game plays.

    python tools/art/hit_shapes.py          write Equipment/FieldHitboxPoses.inl
    python tools/art/hit_shapes.py --check  compare that file and the shapes with every outfit
    python tools/art/hit_shapes.py --check FieldModern  only that outfit

All outfits share one body. Every headgear has its own shape, Crowns in FieldFaction.cpp. It may lie at most
FIT beside the model and leave at most BARE of its outline uncovered. Packs, pouches and wide brims do not count. Needs Blender as a Python module, version 4.3 or later.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import body_motion as body
import motion

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource" / "Characters"
TARGET = ROOT / "CallOfProMod/Source/CallOfProMod/Equipment/FieldHitboxPoses.inl"
FACTIONS = TARGET.with_name("FieldFaction.cpp")
FPS = 30

# A point rides on one bone. The place is in the bind pose: X forward, Y left, Z up. None is the bone itself.
POINTS = {
    "Head": ("head", (1.5, 0, 169)), "HeadBack": ("head", (-3, 0, 169)),
    "Jaw": ("head", (3.5, 0, 160)), "JawBack": ("head", (-1.5, 0, 160.5)),
    "Throat": ("head", (0, 0, 157)), "Neck": ("neck_01", None),
    "Ribs": ("spine_03", None), "Waist": ("spine_01", None),
}
for side, name in ((1, "Left"), (-1, "Right")):
    suffix = "_l" if side > 0 else "_r"
    POINTS[name + "Chest"] = ("spine_03", (.5, 7.5 * side, 133))
    POINTS[name + "Belly"] = ("spine_02", (.5, 7 * side, 116))
    POINTS[name + "Pelvis"] = ("pelvis", (-1.5, 8 * side, 95))
    for joint, bone in (("Shoulder", "upperarm"), ("Elbow", "lowerarm"), ("Wrist", "hand"),
                        ("Hip", "thigh"), ("Knee", "calf"), ("Ankle", "foot")):
        POINTS[name + joint] = (bone + suffix, None)
    POINTS[name + "Hand"] = ("hand" + suffix, "middle_01" + suffix)
    POINTS[name + "Heel"] = ("foot" + suffix, (-3, 12 * side, 4.5))
    POINTS[name + "Toe"] = ("foot" + suffix, (15, 12 * side, 4.5))

# From, to, radius in centimetres and zone. The game replaces the first one by the shape of the headgear.
SHAPES = [
    ("HeadBack", "Head", 10.3, "Head"), ("JawBack", "Jaw", 6.6, "Head"), ("Neck", "Throat", 6.5, "Neck"),
    ("LeftChest", "RightChest", 12.5, "Torso"), ("LeftBelly", "LeftChest", 12, "Torso"),
    ("RightBelly", "RightChest", 12, "Torso"), ("LeftBelly", "RightBelly", 12, "Stomach"),
    ("LeftPelvis", "LeftBelly", 12, "Stomach"), ("RightPelvis", "RightBelly", 12, "Stomach"),
    ("LeftPelvis", "RightPelvis", 12, "Stomach"),
]
for name in ("Left", "Right"):
    SHAPES += [(name + a, name + b, radius, "Limb") for a, b, radius in (
        ("Shoulder", "Elbow", 6), ("Elbow", "Wrist", 5), ("Wrist", "Hand", 5),
        ("Hip", "Knee", 8.2), ("Knee", "Ankle", 6.8), ("Heel", "Toe", 4.8))]

# Poses per clip. A loop closes on its first pose, any other clip includes its last one.
KEYS = {"Idle": 1, "ADS": 3, "LeanL": 6, "LeanR": 6, "Crouch": 6, "Prone": 8, "Jump": 7, "Land": 8, "Walk": 10,
        "Dash": 10, "Climb": 8, "Kneel": 1, "Mantle": 11, "Vault": 11}
KEYS.update({name: 8 if name.startswith("Crawl") else 10 for name in body.LOOPS if name not in KEYS})
LOOPS = {*body.LOOPS, "Walk", "Idle"}

# Largest distance in centimetres from a shape to the visible soldier. The clip rows are checked between their keys.
LIMITS = {"Head": 4, "All": 7}
FIT, BARE = 2.2, .27
VIEWS = (0, 45, 90, 135)
SCALE = 2
WIDTH, HEIGHT = 300, 215


def length(name):
    return body.DURATIONS.get(name) or motion.DURATIONS[name]


def clip_pose(name, t, rest):
    return body.pose(name, t, rest) if name in body.DURATIONS else motion.field_pose(name, t, rest)


def points(name, t, rest):
    deltas = clip_pose(name, t, rest)
    result = []
    for bone, place in POINTS.values():
        spot = rest[place or bone].translation if place is None or isinstance(place, str) else Vector(place)
        result.append(deltas[bone] @ spot)
    return np.array(result)


def rows(rest):
    table = {}
    for name, count in KEYS.items():
        if count == 1:
            # Breathing moves less than the shapes can show.
            table[name] = np.mean([points(name, i / 12, rest) for i in range(12)], axis=0)[None]
        else:
            steps = count if name in LOOPS else count - 1
            table[name] = np.array([points(name, i / steps, rest) for i in range(count)])
    return table


def sample(table, name, t):
    """The same interpolation as FieldHitbox::Sample."""
    keys = table[name]
    if len(keys) == 1:
        return keys[0]
    loop = name in LOOPS
    at = t % 1 * len(keys) if loop else min(max(t, 0), 1) * (len(keys) - 1)
    first = min(int(at), len(keys) - 1)
    after = (first + 1) % len(keys) if loop else min(first + 1, len(keys) - 1)
    return keys[first] + (keys[after] - keys[first]) * (at - first)


def text(table):
    lines = ["// Written by tools/art/hit_shapes.py from the clips in motion.py and body_motion.py. Do not edit.", "",
             "#ifndef FIELD_HITBOX_TABLES", "enum EJoint : int32", "{"]
    lines += [f"\t{name}," for name in POINTS]
    lines += ["\tJointCount", "};", "#else", "constexpr FShape Shapes[] = {"]
    lines += [f"\t{{ {a}, {b}, {radius:g}, EZone::{zone} }}," for a, b, radius, zone in SHAPES]
    lines += ["};", "", "// Name, seconds, first pose, number of poses, loop.", "constexpr FClip Clips[] = {"]
    first = 0
    for name, keys in table.items():
        lines.append(f"\t{{ TEXT(\"{name}\"), {length(name)}. / {FPS}., {first}, {len(keys)}, "
                     f"{'true' if name in LOOPS else 'false'} }},")
        first += len(keys)
    lines += ["};", "", "// Millimetres from the feet: X forward, Y right, Z up.",
              f"constexpr int16 Poses[{first}][JointCount][3] = {{"]
    for name, keys in table.items():
        lines.append(f"\t// {name}")
        for key in keys:
            spots = [f"{{{round(x * 10)},{round(-y * 10)},{round(z * 10)}}}" for x, y, z in key]
            lines.append("\t{" + ",".join(spots) + "},")
    return "\n".join(lines + ["};", "#endif", ""])


# ---------------------------------------------------------------- check

def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    parents = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
    modules = []
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        spots = np.array([v.co for v in obj.data.vertices])
        weights = np.zeros((len(spots), len(obj.vertex_groups)))
        for i, vertex in enumerate(obj.data.vertices):
            for group in vertex.groups:
                weights[i, group.group] = group.weight
        obj.data.calc_loop_triangles()
        modules.append(([g.name for g in obj.vertex_groups], np.c_[spots, np.ones(len(spots))],
                        weights / weights.sum(1, keepdims=True), np.array([t.vertices for t in obj.data.loop_triangles])))
    return rest, parents, modules


def skin(module, deltas, parents):
    names, spots, weights, _ = module

    def find(bone):
        while bone and bone not in deltas:
            bone = parents[bone]
        return np.array(deltas[bone] if bone else Matrix.Identity(4))

    matrices = np.array([find(name) for name in names])
    return np.einsum('nb,bij,nj->ni', weights, matrices, spots, optimize=True)[:, :3]


def project(spots, view):
    a = np.radians(view)
    return np.c_[(spots[:, 1] * np.cos(a) - spots[:, 0] * np.sin(a) + WIDTH / 2) * SCALE,
                 (HEIGHT - 20 - spots[:, 2]) * SCALE]


def silhouette(parts, view):
    from PIL import Image, ImageDraw
    image = Image.new('1', (WIDTH * SCALE, HEIGHT * SCALE))
    draw = ImageDraw.Draw(image)
    for spots, triangles in parts:
        for corners in project(spots, view)[triangles].reshape(-1, 6).tolist():
            draw.polygon(corners, fill=1)
    return np.array(image)


def capsules(spots, shapes, view):
    from PIL import Image, ImageDraw
    image = Image.new('1', (WIDTH * SCALE, HEIGHT * SCALE))
    draw = ImageDraw.Draw(image)
    index = {name: i for i, name in enumerate(POINTS)}
    flat = project(spots, view)
    for a, b, radius, _ in shapes:
        ends, r = flat[[index[a], index[b]]], radius * SCALE
        for x, y in ends:
            draw.ellipse((x - r, y - r, x + r, y + r), fill=1)
        along = ends[1] - ends[0]
        size = np.hypot(*along)
        if size > 1e-6:
            out = np.array((-along[1], along[0])) / size * r
            draw.polygon([tuple(p) for p in (ends[0] + out, ends[1] + out, ends[1] - out, ends[0] - out)], fill=1)
    return np.array(image)


def beside(shape, soldier):
    """Largest distance from a shape to the soldier behind it."""
    outside = np.argwhere(shape & ~soldier)
    if not len(outside):
        return 0.
    inner = soldier.copy()
    inner[1:-1, 1:-1] &= ~(soldier[:-2, 1:-1] & soldier[2:, 1:-1] & soldier[1:-1, :-2] & soldier[1:-1, 2:])
    edge = np.argwhere(inner)
    return max(np.sqrt(((part[:, None] - edge[None]) ** 2).sum(2).min(1).max())
               for part in np.array_split(outside, len(outside) // 400 + 1)) / SCALE


def crowns(outfit):
    """Back, front, height and radius per headgear of one outfit, from the table of the game."""
    row = re.search(rf'TEXT\("{outfit}"\), {{[^}}]*}},\s*{{([^}}]*)}},\s*{{(.*?)}} }}', FACTIONS.read_text())
    sizes = [tuple(map(float, x.split(","))) for x in re.findall(r"{([^{}]+)", row[2])]
    return dict(zip(re.findall(r'"(\w+)"', row[1]), sizes))


def crowned(spots, crown):
    """Points and shapes with this headgear, placed like FieldHitbox::Trace."""
    index = {name: i for i, name in enumerate(POINTS)}
    front = spots[index["Head"]] - spots[index["HeadBack"]]
    front = front / np.linalg.norm(front)
    up = spots[index["Head"]] - spots[index["Throat"]] - 1.5 * front
    middle = spots[index["Head"]] - 1.5 * front + (crown[2] - 169) * up / np.linalg.norm(up)
    spots = spots.copy()
    spots[index["HeadBack"]], spots[index["Head"]] = middle + crown[0] * front, middle + crown[1] * front
    return spots, [(*SHAPES[0][:2], crown[3], SHAPES[0][3]), *SHAPES[1:]]


def fit(name, body, deltas, spots, crown, parents):
    """How well the shape suits the head of a standing soldier with this headgear."""
    parts, heads = [], []
    for module in body:
        skinned = skin(module, deltas, parents)
        on = module[2][:, [i for i, bone in enumerate(module[0]) if bone == "head"]].sum(1) > .5
        parts.append((skinned, module[3]))
        heads.append((skinned, module[3][on[module[3]].all(1)]))
    spots, shapes = crowned(spots, crown)
    gap = bare = 0
    for view in VIEWS:
        cover, head = capsules(spots, shapes[:2], view), silhouette(heads, view)
        gap = max(gap, beside(cover, silhouette(parts, view)))
        bare += (head & ~cover).sum() / head.sum() / len(VIEWS)
    print(f"{name} {gap:.1f} cm beside, {bare:.0%} of the head uncovered")
    return gap <= FIT and bare <= BARE


def check_heads(path):
    """Every headgear on the body of its outfit. A second blend holds only the headgear."""
    rest, parents, modules = read(path)
    names = [o.name for o in bpy.data.objects if o.type == 'MESH']
    body = [m for m, name in zip(modules, names) if "Helmet" not in name]
    gear = {"Helmet": [m for m, name in zip(modules, names) if "Helmet" in name]}
    for extra in SOURCE.glob(f"{path.stem}_*.blend"):
        gear["Helmet" + extra.stem.split("_")[1]] = read(extra)[2]
    deltas, spots = clip_pose("Idle", 0, rest), points("Idle", 0, rest)
    return all([fit(f"{path.stem} {head}", body + gear[head], deltas, spots, crown, parents)
                for head, crown in crowns(path.stem).items()])


def check(path):
    rest, parents, modules = read(path)
    crown = crowns(path.stem)["Helmet"]
    table = rows(rest)
    worst = {"Head": (0, "", 0), "All": (0, "", 0)}
    bare = missed = 0
    for name in KEYS:
        # Halfway between two keys the table is furthest from the clip.
        moments = [.5] if KEYS[name] == 1 else [(i + .5) / (len(table[name]) - (name not in LOOPS)) for i in (0, 2)]
        for t in moments:
            deltas = clip_pose(name, t, rest)
            parts = [(skin(module, deltas, parents), module[3]) for module in modules]
            spots, ours = crowned(sample(table, name, t), crown)
            for view in VIEWS:
                soldier = silhouette(parts, view)
                for key in worst:
                    shapes = [s for s in ours if key == "All" or s[3] == key]
                    cover = capsules(spots, shapes, view)
                    worst[key] = max(worst[key], (beside(cover, soldier), name, view))
                bare += soldier.sum()
                missed += (soldier & ~cover).sum()
    return path.stem, worst, missed / bare


def report(path):
    name, worst, missed = check(path)
    print(name, " ".join(f"{key} {gap:.1f} cm beside ({clip}, view {view})," for key, (gap, clip, view) in worst.items()),
          f"{missed:.0%} of the outline uncovered")
    bad = [key for key in worst if worst[key][0] > LIMITS[key]]
    for key in bad:
        print(f"FAIL {name} {key} shape lies {worst[key][0]:.1f} cm beside the model in {worst[key][1]}")
    heads = check_heads(path)
    if not heads:
        print(f"FAIL {name} Crowns in FieldFaction.cpp do not fit")
    return bool(bad) or not heads


def main():
    # The other blends hold a head module without a body. check_heads puts them on the body of their outfit.
    outfits = sorted(p for p in SOURCE.glob("Field*.blend") if "_" not in p.stem)
    table = text(rows(read(outfits[0])[0]))
    if "--check" not in sys.argv:
        TARGET.write_text(table, newline="\n")
        return 0
    chosen = [p for p in outfits if p.stem in sys.argv]
    if chosen:
        return any([report(p) for p in chosen])
    failed = TARGET.read_text() != table
    if failed:
        print("FAIL FieldHitboxPoses.inl does not match the clips. Run hit_shapes.py again.")

    # Blender keeps one file open per process.
    def run(path):
        return subprocess.run([sys.executable, __file__, "--check", path.stem], capture_output=True, text=True)

    with ThreadPoolExecutor(4) as pool:
        for path, result in zip(outfits, pool.map(run, outfits)):
            lines = [line for line in result.stdout.splitlines() if line.startswith((path.stem, "FAIL"))]
            print("\n".join(lines) if lines else f"FAIL {path.stem}\n{result.stderr}", flush=True)
            failed |= bool(result.returncode)
    return failed


if __name__ == "__main__":
    sys.exit(main())

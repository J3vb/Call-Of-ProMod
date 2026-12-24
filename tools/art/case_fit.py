"""Check that the objective case rests on the back of every outfit without sinking into it.

    python tools/art/case_fit.py [Outfit ...]

Reads the places from FieldFaction.cpp, moves the soldiers through their clips and measures how far the
case sinks into the clothes and how far it floats. Runs in Blender or with the bpy package.
"""

from math import cos, radians, sin
from pathlib import Path
import re
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource" / "Characters"
ROWS = ROOT / "CallOfProMod/Source/CallOfProMod/Equipment/FieldFaction.cpp"
CLIPS = ("Idle Walk WalkB WalkL WalkR Sprint Dash Jump LeanL LeanR ADS ReloadKestrel "
         "Crouch CrouchF CrouchB CrouchL CrouchR Prone CrawlF Climb").split()
CHEST = "spine_03"
LENGTH, WIDTH, THICK, HANDLE = 12, 20, 9, 17  # Half the length and width, the thickness, and how far the handle hangs below its middle.
SINK, FLOAT, SLEEVE = 1.6, 1.6, 1.6  # Cloth and pouches give way a little.


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    return next(o for o in bpy.data.objects if o.type == "ARMATURE")


def rigid(matrices):
    """Bone matrices in cm without the scale of the file."""
    matrices = np.array(matrices)
    matrices[..., :3, :3] /= np.linalg.norm(matrices[..., :3, :3], axis=-2, keepdims=True)
    matrices[..., :3, 3] *= 100
    return matrices


def outfit(name, parts):
    """Points on the surface behind the trunk, their bone weights, the bones and the bind pose."""
    points, weights = [], []
    for part in parts:
        rig = load(SOURCE / f"SKM_{name}_{part}.fbx")
        bones = [bone.name for bone in rig.data.bones]
        rest = rigid([np.array(rig.matrix_world @ bone.matrix_local) for bone in rig.data.bones])
        for item in [o for o in bpy.data.objects if o.type == "MESH"]:
            mesh = item.data
            mesh.calc_loop_triangles()
            spots = np.array([item.matrix_world @ v.co for v in mesh.vertices]) * 100
            skin = np.zeros((len(spots), len(bones)))
            for vertex in mesh.vertices:
                for group in vertex.groups:
                    skin[vertex.index, bones.index(item.vertex_groups[group.group].name)] += group.weight
            skin /= skin.sum(1, keepdims=True)
            faces = np.array([t.vertices for t in mesh.loop_triangles])
            for mix in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1 / 3, 1 / 3, 1 / 3)):
                points.append(np.einsum("k,nkj->nj", mix, spots[faces]))
                weights.append(np.einsum("k,nkj->nj", mix, skin[faces]))
    points, weights = np.vstack(points), np.vstack(weights)
    near = (points[:, 2] > 88) & (points[:, 2] < 170) & (points[:, 0] < 5)
    return np.c_[points[near], np.ones(near.sum())], weights[near], bones, rest


def poses(bones):
    found = {}
    for clip in CLIPS:
        rig = load(SOURCE / "Animations" / f"AS_Field_{clip}.fbx")
        start, end = (round(x) for x in rig.animation_data.action.frame_range)
        found[clip] = []
        for frame in range(start, end + 1, 6):
            bpy.context.scene.frame_set(frame)
            found[clip].append(rigid([np.array(rig.matrix_world @ rig.pose.bones[bone].matrix) for bone in bones]))
    return found


def seen(skin, frame, place):
    """The surface as seen from the case: out past its floor, up from its middle and sideways."""
    points, weights, bones, rest = skin
    height, depth, tilt = place
    c, s = cos(radians(tilt)), sin(radians(tilt))
    chest = bones.index(CHEST)
    moves = rest[chest] @ np.linalg.inv(frame[chest]) @ frame @ np.linalg.inv(rest)
    x, y, z = np.einsum("nb,bij,nj->in", weights, moves, points)[:3]
    return -c * x + s * (z - height) - depth, s * x + c * (z - height), y


def reach(skin, frame, place):
    """How far the back sticks out past the floor of the case. Below zero the case floats."""
    out, up, y = seen(skin, frame, place)
    shell = (abs(up) < LENGTH) & (abs(y) < WIDTH)
    handle = (up <= -LENGTH) & (up > -HANDLE) & (abs(y) < 7.4)
    return max(out[shell].max(initial=-99), out[handle].max(initial=-99) - 1.4)


def inside(skin, frame, place):
    """How deep something is inside the case, from the nearest side."""
    out, up, y = seen(skin, frame, place)
    return max(0, np.min([out, THICK - out, LENGTH - abs(up), WIDTH - abs(y)], axis=0).max())


def main():
    rows = {name: tuple(map(float, place.split(","))) for name, place in
            re.findall(r'TEXT\("(Field\w+)"\), \{ ([-\d., ]+) \}', ROWS.read_text(encoding="utf-8"))}
    names = [name for name in rows if not sys.argv[1:] or name.removeprefix("Field") in sys.argv[1:]]
    clips, wrong = None, []
    for name in names:
        parts = sorted(p.stem.split("_")[-1] for p in SOURCE.glob(f"SKM_{name}_*.fbx"))
        trunk = outfit(name, ["Body", "Vest", "Gear"])
        rest = outfit(name, [part for part in parts if part.startswith(("Arms", "Helmet"))])
        clips = clips or poses(trunk[2])
        back = {clip: [reach(trunk, frame, rows[name]) for frame in frames] for clip, frames in clips.items()}
        sleeve = max(inside(rest, frame, rows[name]) for frames in clips.values() for frame in frames)
        sink, clip = max((max(values), clip) for clip, values in back.items())
        gap, loose = max((-min(values), clip) for clip, values in back.items())
        good = sink <= SINK and gap <= FLOAT and sleeve <= SLEEVE
        print(f"{'PASS' if good else 'FAIL'} {name}: sinks {sink:.1f} cm ({clip}), floats {max(0, gap):.1f} cm ({loose}), "
              f"arms and helmet {sleeve:.1f} cm", flush=True)
        if not good:
            wrong.append(name)
    if len(rows) != 8 or wrong:
        raise SystemExit(f"Adjust the case for: {', '.join(wrong) or 'a missing outfit'}")


main()

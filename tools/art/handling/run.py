"""Build, check and preview the clips of one weapon.

    python tools/art/handling/run.py GUN_FILE OUT [--clips Reload,Fire] [--export] [--video] [--sheet N]
                                     [--weapons DIR] [--arms BLEND] [--size 960] [--samples 12] [--view eye|left|right|front|top|under]
                                     [--reel Draw,Hold:.3,Fire:.085*5,Reload]

GUN_FILE is a module such as guns/kestrel.py. --export writes AS_FieldFP_<Gun>_<Clip>.fbx and
AS_<Gun>_<Clip>.fbx. --video and --sheet render what the player sees, with the lens of the game.
Runs in Blender or with the bpy package.
"""

import argparse
import copy
import importlib.util
from math import radians
from pathlib import Path
import subprocess
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import clip as clipping
import rig as rigging

ART = HERE.parents[2] / "ArtSource"
VIEWS = {  # Eye and target in rig space, None for the camera of the game.
    "eye": None,
    "left": ((55, 75, 160), (52, -8, 146)),
    "right": ((45, -90, 160), (52, -11, 148)),
    "front": ((120, 25, 165), (52, -8, 146)),
    "top": ((50, -5, 230), (52, -8, 146)),
    "under": ((70, 40, 95), (52, -8, 146)),
}


def options():
    p = argparse.ArgumentParser()
    p.add_argument("gun", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--clips", default="")
    p.add_argument("--export", action="store_true")
    p.add_argument("--video", action="store_true")
    p.add_argument("--sheet", type=int, default=0)
    p.add_argument("--times", default="")
    p.add_argument("--weapons", type=Path, default=ART / "Weapons")
    p.add_argument("--arms", type=Path, default=ART / "Characters" / "FieldModern.blend")
    p.add_argument("--size", type=int, default=960)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--view", default="eye")
    p.add_argument("--reel", default="", help="clips in a row as one preview, such as Draw,Hold:.3,Fire:.085*5,Reload")
    p.add_argument("--slow", type=float, default=1)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    return p.parse_args(args)


def module(path):
    spec = importlib.util.spec_from_file_location("gun_" + path.stem, path)
    found = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(found)
    return found


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = .01
    s.unit_settings.length_unit = 'CENTIMETERS'
    return s


def assemble(spec, args):
    s = scene()
    arms = rigging.load(args.arms)
    body = next(o for o in arms if o.type == 'ARMATURE')
    skin = [o for o in arms if o.type == 'MESH']
    for o in skin:
        o.hide_render = not o.name.endswith("_Arms")
    gun = None
    for i, name in enumerate(spec.MODELS):
        found = rigging.load(args.weapons / name)
        root = next((o for o in found if o.type == 'ARMATURE'), None)
        if i == 0:
            gun = root
        else:
            for o in found:
                o.parent = gun
    extra = getattr(spec, "extra", None)
    if extra:
        extra(gun)
    return s, rigging.Rig(body, gun, spec)


def reel(clips, plan):
    """Clips in a row. Name:seconds cuts a clip short, as the next shot does in the game, *5 repeats it."""
    named, row = {c.name: c for c in clips}, []
    for word in plan.split(","):
        word, _, times = word.partition("*")
        name, _, seconds = word.partition(":")
        part = copy.copy(named[name])
        part.seconds = float(seconds) if seconds else part.seconds
        row += [part] * int(times or 1)
    joined = clipping.chain("Reel", *row)
    joined.fps = 60
    return joined


def report(clip, rows):
    """Print what a viewer would call a broken wrist or a hand that comes loose."""
    bad = []
    for t, sides in rows:
        for side, (slip, bend, twist) in sides.items():
            if slip > .15:
                bad.append(f"{t:.2f}s {side} hand misses its place by {slip:.1f} cm")
            if bend > 75:
                bad.append(f"{t:.2f}s {side} wrist bends {bend:.0f}")
            if not (-45 < twist < 200 if side == "l" else -130 < twist < 130):
                bad.append(f"{t:.2f}s {side} wrist turns {twist:.0f}")
    top = {side: tuple(round(max(abs(row[1][side][i]) for row in rows), 1) for i in range(3)) for side in "lr"}
    print(f"{clip.name}: {clip.seconds:.3f} s, {clip.frames} frames, slip/bend/twist {top}, events {clip.events}")
    for line in bad[::max(1, len(bad) // 8)]:
        print("   ", line)
    return bad


def export(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # Unreal drops the object above the root bone only when it is called Armature.
    for other in bpy.data.objects:
        if other is not obj and other.name == "Armature":
            other.name = "Other"
    obj.name = "Armature"
    bpy.ops.export_scene.fbx(
        filepath=str(path), use_selection=True, axis_forward='-Y', axis_up='Z', object_types={'ARMATURE'},
        add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0, path_mode='STRIP', use_custom_props=False)


def stage(s, args):
    s.render.engine = 'CYCLES'
    s.cycles.samples = args.samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.cycles.use_fast_gi = True
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = args.size, args.size * 9 // 16
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    world = s.world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.42, .47, .53, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .8
    lens = bpy.data.cameras.new("Eye")
    camera = s.camera = bpy.data.objects.new("Eye", lens)
    s.collection.objects.link(camera)
    lens.clip_start = 1
    lens.sensor_fit = 'HORIZONTAL'
    view = VIEWS[args.view]
    if view:
        eye, target = map(Vector, view)
        lens.angle = radians(40)
        camera.location = eye
        camera.rotation_euler = (target - eye).to_track_quat('-Z', 'Y').to_euler()
    else:
        lens.angle = radians(70)
        camera.location = rigging.EYE
        camera.rotation_euler = Vector((1, 0, 0)).to_track_quat('-Z', 'Y').to_euler()
    for place, color, size, power in (((60, 130, 290), (1, .95, .88), 110, 430000),
                                      ((-60, -140, 230), (.75, .86, 1), 120, 330000),
                                      ((210, 40, 150), (.9, .95, 1), 150, 240000)):
        lamp = bpy.data.lights.new("Lamp", 'AREA')
        lamp.energy, lamp.size, lamp.color = power, size, color
        obj = bpy.data.objects.new("Lamp", lamp)
        s.collection.objects.link(obj)
        obj.location = place
        obj.rotation_euler = (Vector((50, -8, 146)) - Vector(place)).to_track_quat('-Z', 'Y').to_euler()


def shoot(s, frame, path):
    s.frame_set(int(frame), subframe=frame - int(frame))
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    args = options()
    spec = module(args.gun)
    s, rig = assemble(spec, args)
    wanted = [c for c in args.clips.split(",") if c]
    clips = [c for c in spec.clips() if not wanted or c.name in wanted]
    if args.reel:
        clips = [reel(spec.clips(), args.reel)]
    rigging.mount(rig)
    args.out.mkdir(parents=True, exist_ok=True)
    staged = False
    for clip in clips:
        arms, parts, rows = rigging.bake(rig, clip)
        report(clip, rows)
        rigging.assign(rig.arms, arms)
        rigging.assign(rig.gun, parts)
        s.render.fps = clip.fps
        s.frame_start, s.frame_end = 1, clip.frames + 1
        if args.export:
            holder, basis = rig.gun.parent, rig.gun.matrix_basis.copy()
            rig.gun.parent = None
            rig.gun.matrix_basis = Matrix.Identity(4)
            export(args.out / f"AS_FieldFP_{spec.NAME}_{clip.name}.fbx", rig.arms)
            export(args.out / f"AS_{spec.NAME}_{clip.name}.fbx", rig.gun)
            rig.gun.parent = holder
            rig.gun.matrix_basis = basis
        if not (args.video or args.sheet or args.times):
            continue
        if not staged:
            stage(s, args)
            staged = True
        folder = args.out / "frames" / f"{spec.NAME}_{clip.name}_{args.view}"
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("*.png"):
            old.unlink()
        if args.video:
            count = round(clip.seconds * 30 * args.slow)
            frames = [1 + clip.frames * i / count for i in range(count + 1)]
        elif args.times:
            frames = [1 + float(x) * clip.fps for x in args.times.split(",")]
        else:
            frames = [1 + clip.frames * i / (args.sheet - 1) for i in range(args.sheet)]
        for i, frame in enumerate(frames):
            shoot(s, frame, folder / f"{i:04}.png")
        name = args.out / f"{spec.NAME}_{clip.name}_{args.view}"
        quiet = ["ffmpeg", "-y", "-loglevel", "error"]
        if args.video:
            subprocess.run([*quiet, "-framerate", "30", "-i", str(folder / "%04d.png"), "-c:v", "libx264",
                            "-crf", "18", "-pix_fmt", "yuv420p", str(name) + ".mp4"], check=True)
        else:
            wide = min(4, len(frames)) if len(frames) != 6 else 3
            subprocess.run([*quiet, "-i", str(folder / "%04d.png"), "-vf",
                            f"tile={wide}x{-(-len(frames) // wide)}:padding=4", "-frames:v", "1", str(name) + ".png"], check=True)


if __name__ == "__main__":
    main()

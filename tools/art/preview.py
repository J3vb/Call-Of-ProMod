"""Render the Blender sources. Pass -- quick pair hands to proof two views."""

from math import cos, radians, sin, tau
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import ART, GUNS, clear
from motion import DURATIONS

DEST = ART.parent / "docs" / "art"
QUICK = "quick" in sys.argv
MOVE = Matrix.Translation


def append(name):
    folder = "Weapons" if name in GUNS else "Characters"
    with bpy.data.libraries.load(str(ART / folder / (name + ".blend"))) as (src, dst):
        dst.objects = src.objects
        dst.actions = src.actions
    for ob in dst.objects:
        bpy.context.collection.objects.link(ob)
    root = next(ob for ob in dst.objects if ob.type == 'ARMATURE')
    return root


def pose(body, weapon, clip, frame, placement, fp=False):
    body.matrix_world = placement
    body.animation_data.action = bpy.data.actions[("AN_FieldFP_" if fp else "AN_Field_") + clip]
    if clip.startswith("Reload"):
        weapon.animation_data.action = bpy.data.actions["AN_" + weapon.data.name[3:] + "_" + clip]
    else:
        weapon.animation_data.action = None
        for bone in weapon.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
    for child in body.children:
        child.hide_render = fp and not child.name.endswith("_Arms")
    bpy.context.scene.frame_set(frame)
    socket = body.pose.bones["weapon_r"]
    rest = socket.bone.matrix_local
    weapon.matrix_world = placement @ socket.matrix @ rest.inverted() @ MOVE(rest.translation)


def studio(target, eye, width, resolution, samples=8):
    scene = clear()
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 4 if QUICK else samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 2
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 55 if QUICK else 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.color = (.33, .39, .46)
    bpy.ops.object.camera_add(location=eye)
    camera = scene.camera = bpy.context.object
    camera.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    camera.data.clip_start = 5
    if width:
        camera.data.type = 'ORTHO'
        camera.data.ortho_scale = width
    else:
        camera.data.angle = radians(70)
    for position, color, size, power in (
            ((180, -145, 235), (.94, .95, 1), 155, 1170000),
            ((-110, 125, 145), (.63, .80, 1), 94, 1680000),
            ((-200, -50, 90), (1, .61, .32), 83, 720000),
            ((55, 180, 95), (1, .85, .67), 140, 400000)):
        bpy.ops.object.light_add(type='AREA', location=Vector(target) + Vector(position))
        lamp = bpy.context.object
        lamp.rotation_euler = (-Vector(position)).to_track_quat('-Z', 'Y').to_euler()
        lamp.data.energy = power
        lamp.data.size = size
        lamp.data.color = color
    return scene


def render(name):
    scene = bpy.context.scene
    scene.render.filepath = str(DEST / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def watch():
    from rainshot import portrait
    portrait(studio, append, pose, render)


def weapons():
    studio((0, 0, 0), (12, -240, 33), 120, (1800, 1080), 48)
    for name, pos in (("Alder", (-27, 0, 13)), ("Kestrel", (-14, 0, -12))):
        gun = append(name)
        gun.animation_data.action = None
        gun.location = pos
    render("Weapons")


def pair_stage(moving=False):
    if moving:
        scene = studio((0, 0, 87), (480, 0, 109), 368, (960, 540), 7)
    else:
        scene = studio((0, 0, 89), (480, 0, 111), 268, (1600, 1200), 48)
    profile = [(475, 0), (-90, 0)]
    profile += [(-90 - 80 * sin(i * tau / 64), 80 - 80 * cos(i * tau / 64)) for i in range(1, 17)]
    profile.append((-170, 400))
    surface = bpy.data.meshes.new("Cyclorama")
    surface.from_pydata([(x, y, z) for x, z in profile for y in (-350, 350)], [],
                        [(i, i + 1, i + 3, i + 2) for i in range(0, 2 * len(profile) - 2, 2)])
    for poly in surface.polygons:
        poly.use_smooth = True
    mat = bpy.data.materials.new("Ground")
    # A matte sweep with contact shadows keeps the silhouette readable.
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    connect = mat.node_tree.links.new
    ambient = nodes.new("ShaderNodeAmbientOcclusion")
    ambient.inputs["Distance"].default_value = 40
    ambient.samples = 2
    # A graduated backdrop separates dark kit and boots from the sweep.
    geometry = nodes.new("ShaderNodeNewGeometry")
    xyz = nodes.new("ShaderNodeSeparateXYZ")
    connect(geometry.outputs["Position"], xyz.inputs[0])
    gradient = nodes.new("ShaderNodeMapRange")
    gradient.inputs["From Max"].default_value = 205
    connect(xyz.outputs["Z"], gradient.inputs["Value"])
    colors = nodes.new("ShaderNodeValToRGB")
    ramp = colors.color_ramp
    ramp.elements[0].color = (.10, .145, .19, 1)
    ramp.elements[1].color = (.055, .085, .12, 1)
    ramp.elements.new(.44).color = (.255, .33, .39, 1)
    ramp.interpolation = 'B_SPLINE'
    connect(gradient.outputs[0], colors.inputs[0])
    connect(colors.outputs[0], ambient.inputs["Color"])
    emission = nodes.new("ShaderNodeEmission")
    connect(ambient.outputs["Color"], emission.inputs["Color"])
    connect(emission.outputs[0], nodes.get("Material Output").inputs["Surface"])
    surface.materials.append(mat)
    bpy.context.collection.objects.link(bpy.data.objects.new("Cyclorama", surface))
    return scene


def load_pair():
    for kit, rifle, offset, yaw in (("FieldHeritage", "Alder", -62, 33),
                                    ("FieldModern", "Kestrel", 47, 54)):
        placement = MOVE((0, offset, 0)) @ Matrix.Rotation(radians(yaw), 4, 'Z')
        yield append(kit), append(rifle), placement


def pair():
    pair_stage()
    # All rigs share one scene clock. Evaluate both sockets on the same frame.
    for (body, weapon, placement), clip in zip(load_pair(), ("Idle", "ADS")):
        pose(body, weapon, clip, 8, placement)
    render("Field")


def hands():
    studio((60, 0, 164), (9, 0, 164), 0, (1280, 720), 28)
    body, weapon = append("FieldModern"), append("Kestrel")
    for clip, frame in (("Idle", 1), ("ADS", 8), ("ReloadKestrel", 19)):
        pose(body, weapon, clip, frame, Matrix.Identity(4), True)
        render(clip)


def detail():
    studio((32, -5, 132), (146, 195, 175), 122, (1400, 1050), 36)
    pose(append("FieldModern"), append("Alder"), "Idle", 1, Matrix.Identity(4))
    render("Mixed")


def shoulder():
    studio((42, -5, 134), (103, -290, 155), 130, (1400, 980), 40)
    pose(append("FieldModern"), append("Kestrel"), "ADS", 8, Matrix.Identity(4))
    render("Shoulder")


def alder():
    studio((60, 0, 164), (9, 0, 164), 0, (1280, 720), 28)
    body, weapon = append("FieldHeritage"), append("Alder")
    for clip, frame in (("ADS", 8), ("ReloadAlder", 16)):
        pose(body, weapon, clip, frame, Matrix.Identity(4), True)
        render("AlderADS" if clip == "ADS" else clip)


def encode(folder, name, rate):
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-framerate", str(rate), "-i", str(folder / "%04d.png"),
        "-vf", "hqdn3d=3:2:4:3", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(DEST / (name + ".mp4")),
    ], check=True)


def turntable():
    scene = studio((0, 0, 91), (480, 0, 120), 364, (904, 516), 6)
    scene.render.use_persistent_data = True
    models = [(append("FieldHeritage"), append("Kestrel"), -87, 30),
              (append("FieldModern"), append("Alder"), 82, 45)]
    with TemporaryDirectory(dir=DEST) as temp:
        # Raise and lower twice at the authored rate, seen from either side.
        for i in range(120):
            phase = i % 60
            frame = 1 + max(0, min(7, phase - 5, 41 - phase))
            for body, gun, y, pivot in models:
                rotation = Matrix.Rotation(tau * (i / 120 + .10), 4, 'Z')
                placement = MOVE((0, y, 0)) @ rotation @ MOVE((-pivot, 6, 0))
                pose(body, gun, "ADS", frame, placement)
            render(str(Path(temp) / f"{i:04d}"))
        encode(Path(temp), "Turntable", 30)


def stride():
    """Play both gaits at the authored rate in profile and from behind."""
    scene = pair_stage(moving=True)
    scene.render.use_persistent_data = True
    models = [(append("FieldHeritage"), append("Alder"), -92, 24),
              (append("FieldModern"), append("Kestrel"), 92, 14)]
    with TemporaryDirectory(dir=DEST) as temp:
        folder = Path(temp)
        start = 0
        for yaw in (76, 148):
            rotation = Matrix.Rotation(radians(yaw), 4, 'Z')
            for clip, repeats in (("Walk", 3), ("Sprint", 4)):
                # Omit the duplicated end key. Reuse identical frames between loops.
                count = DURATIONS[clip]
                for i in range(count):
                    for body, gun, y, pivot in models:
                        placement = MOVE((0, y, 0)) @ rotation @ MOVE((-pivot, 0, 0))
                        pose(body, gun, clip, i + 1, placement)
                    still = folder / f"{start + i:04d}"
                    render(str(still))
                    for repeat in range(1, repeats):
                        copyfile(still.with_suffix(".png"), folder / f"{start+i+repeat*count:04d}.png")
                start += count * repeats
        encode(folder, "Stride", 30)


def handling():
    with TemporaryDirectory(dir=DEST) as temp:
        i = 0
        for outfit, rifle, reload_end in (("FieldHeritage", "Alder", 32), ("FieldModern", "Kestrel", 37)):
            scene = studio((60, 0, 164), (9, 0, 164), 0, (768, 432), 6)
            scene.render.use_persistent_data = True
            body, weapon = append(outfit), append(rifle)
            shots = [("Equip", range(1, 11)), ("Reload" + rifle, range(1, reload_end + 1)),
                     ("ADS", [*range(1, 9), *([8] * 11), *range(7, 0, -1)])]
            for clip, frames in shots:
                for frame in frames:
                    pose(body, weapon, clip, frame, Matrix.Identity(4), True)
                    render(str(Path(temp) / f"{i:04d}"))
                    i += 1
        encode(Path(temp), "Handling", 30)


if __name__ == "__main__":
    views = (watch, pair, detail, shoulder, weapons, hands, alder, turntable, handling, stride)
    requested = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for view in views:
        if view.__name__ in requested or not requested and view not in (turntable, handling, stride):
            view()

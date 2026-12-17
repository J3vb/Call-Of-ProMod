"""Render the Blender sources. Pass -- quick pair hands to proof two views."""

from math import cos, radians, sin, tau
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import ART, GUNS, clear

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
    body.animation_data.action = bpy.data.actions["AN_Field_" + clip]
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
    scene.cycles.max_bounces = 3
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
            ((180, -145, 235), (1, .90, .77), 170, 1350000),
            ((-110, 125, 145), (.68, .84, 1), 115, 1650000),
            ((-200, -50, 90), (.72, .87, 1), 95, 550000),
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


def weapons():
    studio((0, 0, 0), (12, -240, 33), 120, (1800, 1080), 48)
    for name, pos in (("Alder", (-27, 0, 13)), ("Kestrel", (-14, 0, -12))):
        gun = append(name)
        gun.animation_data.action = None
        gun.location = pos
    render("Weapons")


def pair():
    studio((0, 0, 91), (480, 0, 139), 245, (1440, 1188), 36)
    profile = [(220, 0), (-90, 0)]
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
    ambient.samples = 8
    ambient.inputs["Color"].default_value = (.20, .26, .32, 1)
    emission = nodes.new("ShaderNodeEmission")
    connect(ambient.outputs["Color"], emission.inputs["Color"])
    connect(emission.outputs[0], nodes.get("Material Output").inputs["Surface"])
    surface.materials.append(mat)
    bpy.context.collection.objects.link(bpy.data.objects.new("Cyclorama", surface))
    for outfit, rifle, offset, yaw in (("FieldHeritage", "Alder", -48, 32),
                                       ("FieldModern", "Kestrel", 55, 42)):
        pose(append(outfit), append(rifle), "Idle", 1,
             MOVE((0, offset, 0)) @ Matrix.Rotation(radians(yaw), 4, 'Z'))
    render("Field")


def hands():
    studio((60, 0, 164), (9, 0, 164), 0, (1280, 720), 28)
    body, weapon = append("FieldModern"), append("Kestrel")
    for clip, frame in (("Idle", 1), ("ADS", 8), ("ReloadKestrel", 19)):
        pose(body, weapon, clip, frame, Matrix.Identity(4), True)
        render(clip)


def detail():
    studio((39, -5, 147), (106, 170, 239), 88, (1320, 880), 32)
    pose(append("FieldModern"), append("Alder"), "Idle", 1, Matrix.Identity(4))
    render("Mixed")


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
    scene = studio((0, 0, 91), (480, 0, 120), 356, (864, 500), 6)
    scene.render.use_persistent_data = True
    models = [(append("FieldHeritage"), append("Kestrel"), -82, 25),
              (append("FieldModern"), append("Alder"), 76, 43)]
    with TemporaryDirectory(dir=DEST) as temp:
        for i in range(90):
            for body, gun, y, pivot in models:
                rotation = Matrix.Rotation(tau * (i / 90 + .10), 4, 'Z')
                placement = MOVE((0, y, 0)) @ rotation @ MOVE((-pivot, 6, 0))
                pose(body, gun, "Idle", 1 + i, placement)
            render(str(Path(temp) / f"{i:04d}"))
        encode(Path(temp), "Turntable", 24)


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
    views = (weapons, pair, hands, detail, alder, turntable, handling)
    requested = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for view in views:
        if view.__name__ in requested or not requested and view not in (turntable, handling):
            view()

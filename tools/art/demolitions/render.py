"""Light the actual Osprey master, with Field arms in the two player views."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from field_source import DOCS, HERE, WORK, mirror

sys.path.insert(0, str(HERE.parent))
import preview
from verify import require

DRAFT = "draft" in sys.argv
VIEWS = {
    # Camera position, orthographic width, output size
    "Hero": ((103, 113, 46), 0, (2640, 1150)),
    "Left": ((16, 200, 2), 94, (1600, 450)),
    "Right": ((16, -200, 2), 94, (1600, 450)),
    "Rear": ((-148, 0, 2), 24, (300, 612)),
    "FirstPerson": ((9, 0, 164), 0, (1920, 1080)),
    "Sight": ((9, 0, 164), 0, (1440, 810)),
}


def light(scene, target):
    scene.world.color = (.14, .18, .24)
    scene.cycles.use_denoising = True
    scene.cycles.samples = 4 if DRAFT else 20
    scene.cycles.max_bounces = 3
    for lamp, (pos, rgb, w, h, power) in zip((o for o in scene.objects if o.type == "LIGHT"), (
            ((-21, 64, 86), (.81, .9, 1), 138, 72, 254000),
            ((32, -40, 35), (.55, .74, 1), 95, 14, 123000),
            ((-73, -12, 27), (1, .52, .23), 79, 27, 122000),
            ((75, 58, 18), (1, .81, .59), 82, 75, 104000))):
        lamp.location = Vector(target) + Vector(pos)
        lamp.rotation_euler = (-Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        lamp.data.shape = 'RECTANGLE'
        lamp.data.color, lamp.data.size, lamp.data.size_y, lamp.data.energy = rgb, w, h, power


def render(name):
    fp = name in ("FirstPerson", "Sight")
    eye, width, resolution = VIEWS[name]
    target = (60, 0, 164) if fp else (16, 0, 2)
    if name == "Hero":
        target = (20, 0, 2.8)
    scene = preview.studio(target, eye, width, resolution)
    scene.render.film_transparent = not fp
    scene.render.resolution_percentage = 45 if DRAFT else 100
    scene.render.image_settings.color_mode = "RGBA" if not fp else "RGB"
    light(scene, target)
    if name == "Hero":
        scene.camera.data.lens = 60
        scene.camera.rotation_euler.rotate_axis("Z", radians(-3))
    with bpy.data.libraries.load(str(preview.ART / "Weapons/Demolitions/Osprey.blend")) as (src, dst):
        dst.objects = src.objects
    for obj in dst.objects:
        scene.collection.objects.link(obj)
    gun = next(o for o in dst.objects if o.type == "ARMATURE")
    gun.animation_data_create()
    mesh = next(o for o in dst.objects if o.type == "MESH")
    check_textures_preview(mesh)
    if fp:
        body = preview.append("FieldModern")
        clip, frame = ("Idle", 1) if name == "FirstPerson" else ("ADS", 8)
        preview.pose(body, gun, clip, frame, Matrix.Identity(4), True)
        check_textures_preview(next(o for o in body.children if o.name.endswith("_Arms")))
        from yard import backdrop
        backdrop(scene, name == "Sight")
    dest = DOCS if fp and not DRAFT else WORK
    scene.render.filepath = str(dest / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    if name == "Hero":
        (WORK / "stats.txt").write_text(
            f"{len(mesh.data.loop_triangles)} {len(gun.data.bones)} {len(mesh.material_slots)}",
            encoding="ascii")


def check_textures_preview(obj):
    for node in obj.data.materials[0].node_tree.nodes:
        if node.type == 'TEX_IMAGE':
            require(tuple(node.image.size) in {(2048, 2048), (4096, 4096)}, node.image.name)


if __name__ == "__main__":
    preview.ART = mirror(arms=True)
    for name in [v for v in VIEWS if v in sys.argv] or VIEWS:
        render(name)

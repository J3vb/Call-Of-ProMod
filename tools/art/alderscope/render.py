"""Blender review cameras. Only load the saved optic and existing Field sources."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import ART, AXIS, DEST, HERE, NAME
import preview
import harbour
from rainshot import light_card, mesh

OUT = HERE / "__pycache__" / "proofs"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
preview.ART = ART
MOVE = Matrix.Translation


def studio(target, eye, width, resolution):
    scene = preview.studio(target, eye, width, resolution, 36)
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.resolution_percentage = 45 if 'proof' in ARGS else 100
    scene.camera.data.clip_end = 5000
    scene.world.color = (.19, .23, .29)
    scene.view_settings.exposure = .35
    if "gpu" in ARGS:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == 'OPTIX'
        scene.cycles.device = 'GPU'
    return scene


def render(label):
    scene = bpy.context.scene
    scene.render.filepath = str(OUT / (label + ".png"))
    bpy.ops.render.render(write_still=True)


def optic():
    with bpy.data.libraries.load(str(DEST / "AlderScope.blend")) as (_, dst):
        dst.objects = [NAME]
    obj, = dst.objects
    bpy.context.collection.objects.link(obj)
    return obj


def equip(outfit, fp=False, ads=False):
    body, gun = preview.append(outfit), preview.append("Alder")
    offset = MOVE((0, 0, 12 - AXIS if ads else -3.4 if fp else 0))
    preview.pose(body, gun, "ADS" if ads else "Idle", 8 if ads else 1, offset, fp)
    obj = optic()
    obj.matrix_world = gun.matrix_world
    bpy.context.view_layer.update()
    if ads:
        centre = obj.matrix_world @ Vector((0, 0, AXIS))
        print("ADS lens axis", tuple(centre))
        assert (centre - Vector((46, 0, 164))).length < .01
    return obj


def softbox(obj, front):
    # A strip seen only in glossy reflections. Follow the moving cup.
    bpy.context.view_layer.update()
    camera = bpy.context.scene.camera
    c = Vector((25.76 if front else -7.33, 0, AXIS))
    incoming = (obj.matrix_world.inverted() @ camera.location - c).normalized()
    ray = Vector((incoming.x, -incoming.y, -incoming.z))
    x, y, z = c + 60 * ray
    card, _ = light_card("Cool strip", (.61, .83, 1), 30)
    strip = mesh("Reflection", [(x, y+a, z+b) for a, b in
                 ((-30, -1), (12, 4), (12, 12), (-30, 7))], [(0, 1, 2, 3)], card)
    strip.visible_camera = False
    strip.matrix_world = obj.matrix_world


def bench(label, eye, width, res, centre=(10.45, 0, 14), rifle=False):
    studio(centre, eye, width, res)
    obj = optic()
    if label in ("hero", "rear"):
        softbox(obj, label == "hero")
    if rifle:
        gun = preview.append("Alder")
        gun.animation_data.action = None
        for bone in gun.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
    render(label)


def kit(outfit):
    studio((47, -7, 136), (185, -272, 161), 145, (1160, 800))
    equip(outfit)
    render(outfit)


def first_person(ads):
    def frame(angle):
        scene = studio((60, 0, 164), (9, 0, 164), 0, (1920, 1080))
        scene.render.film_transparent = False
        scene.camera.data.angle = radians(angle)
        harbour.waterfront(wide=angle > 40)
        return scene.camera.data

    if ads:
        frame(10)
        harbour.sight_picture()
        bpy.context.scene.render.image_settings.file_format = 'OPEN_EXR'
        bpy.context.scene.cycles.use_denoising = False
        bpy.context.scene.render.filepath = str(OUT / "view.exr")
        bpy.ops.render.render(write_still=True)
    camera = frame(21.5 if ads else 70)
    obj = equip("FieldModern" if ads else "FieldHeritage", True, ads)
    if ads:
        harbour.project(obj, OUT / "view.exr")
    else:
        softbox(obj, False)
    camera.dof.use_dof = True
    camera.dof.focus_distance = 30 if ads else 43
    camera.dof.aperture_fstop = .75 if ads else .09
    render("ads" if ads else "ready")


VIEWS = {
    "hero": lambda: bench("hero", (114, -90, 43), 38, (1690, 715)),
    "left": lambda: bench("left", (10.45, 165, 14), 40, (1140, 355)),
    "right": lambda: bench("right", (10.45, -165, 14), 40, (1140, 355)),
    "rear": lambda: bench("rear", (-111, 0, 13.4), 13, (620, 620), (10.45, 0, 13.4)),
    "full": lambda: bench("full", (27, -275, 16), 118, (2240, 625), (27, 0, 5), True),
    "modern": lambda: kit("FieldModern"),
    "heritage": lambda: kit("FieldHeritage"),
    "ready": lambda: first_person(False),
    "ads": lambda: first_person(True),
}


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    for name, view in VIEWS.items():
        if name in ARGS or not VIEWS.keys() & set(ARGS):
            view()

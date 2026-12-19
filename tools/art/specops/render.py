"""Blender-only studio views and camera tests. No changes to the Field masters."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import preview
from deliver import MASTER
from verify import close

DOC = MASTER.parents[3] / "docs" / "art" / "SpecOps"
PROOF = HERE / "proof"
QUICK = "quick" in sys.argv


def load_prop():
    with bpy.data.libraries.load(str(MASTER)) as (src, dst):
        dst.objects = src.objects
    for ob in dst.objects:
        bpy.context.collection.objects.link(ob)
    rig, = (ob for ob in dst.objects if ob.type == 'ARMATURE')
    rig.animation_data_create()
    return rig


def quality(scene):
    scene.cycles.use_denoising = True
    scene.cycles.samples = 4 if QUICK else 32
    scene.cycles.max_bounces = 3
    scene.render.resolution_percentage = 45 if QUICK else 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    if "gpu" in sys.argv:
        devices = bpy.context.preferences.addons["cycles"].preferences
        devices.compute_device_type = 'OPTIX'
        devices.refresh_devices()
        for device in devices.devices:
            device.use = device.type == 'OPTIX'
        if any(device.use for device in devices.devices):
            scene.cycles.device = 'GPU'


def expose(scene, name, size, folder=PROOF):
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = str(folder / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def studio():
    scene = preview.studio((4, 0, 0), (0, -180, 0), 74, (1500, 720))
    quality(scene)
    scene.render.film_transparent = True
    scene.world.color = (.28, .34, .41)
    if scene.world.node_tree:
        scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.21, .26, .32, 1)
    scene.view_settings.exposure = .38
    load_prop()
    bpy.ops.object.light_add(type='AREA', location=(-24, -98, 56))
    lamp = bpy.context.object
    lamp.rotation_euler = (-lamp.location).to_track_quat('-Z', 'Y').to_euler()
    lamp.data.energy = 320000
    lamp.data.size = 82
    lamp.data.color = (.8, .91, 1)
    cam = scene.camera
    for name, pos, center, width, size, roll in (
            ("Hero", (60, 86, 33), (6.2, 0, -.45), 65, (2160, 1230), -5),
            ("Left", (0, 160, 0), (4, 0, -1.2), 66, (1500, 705), 0),
            ("Right", (0, -160, 0), (4, 0, -1.2), 66, (1500, 705), 0),
            ("Rear", (-150, 0, 0), (0, 0, -1.2), 31, (480, 1440), 0),
            ("Crown", (-29, 15, 20), (3, .5, 7.3), 16, (1200, 750), 0)):
        cam.location = Vector(center) + Vector(pos)
        view = (-Vector(pos)).to_track_quat('-Z', 'Y').to_matrix()
        cam.rotation_euler = (view @ Matrix.Rotation(radians(roll), 3, 'Z')).to_euler()
        cam.data.type = 'PERSP' if name == "Hero" else 'ORTHO'
        cam.data.ortho_scale = width
        cam.data.lens = 36 * Vector(pos).length / width
        expose(scene, name, size)


def finish(name, rgb, glow=0):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    surface = nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (*rgb, 1)
    surface.inputs["Roughness"].default_value = .79
    surface.inputs["Emission Color"].default_value = (*rgb, 1)
    surface.inputs["Emission Strength"].default_value = glow
    return mat


def block(mat, position, dimensions, angle=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    piece = bpy.context.object
    piece.dimensions = dimensions
    piece.rotation_euler.z = radians(angle)
    piece.data.materials.append(mat)
    if min(dimensions) > 8:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bevel = piece.modifiers.new("Light catch", "BEVEL")
        bevel.width = 2.4
        bevel.segments = 2


def yard(scene):
    """Unexported camera context. A warm, shallow-focus loading court."""
    plaster = finish("Plaster", (.37, .33, .24))
    cement = finish("Cement", (.19, .2, .19))
    iron = finish("Steel", (.054, .069, .074))
    teal = finish("Paint", (.045, .141, .174))
    clay = finish("Oxide", (.45, .114, .04))
    sunlit = finish("Dust", (.67, .57, .41))
    lamp = finish("Light", (1, .52, .17), 9)
    block(cement, (1180, 0, -8), (3000, 3200, 16))
    for y in (-168, 168):
        block(sunlit, (920, y, .3), (1900, 8, 1))
    for i in range(10):
        block(iron, (120 + i * 225, 0, .09), (2, 2400, .2))
    for x, y, h, color in [(660, 645, 545, plaster), (1640, -739, 756, cement),
                           (2130, 373, 531, sunlit), (2620, -472, 787, plaster)]:
        block(color, (x, y, h / 2), (630, 926, h))
        block(iron, (x, y, h - 4), (668, 954, 19))
        block(iron, (x - 324, y, 309), (24, 961, 10))
        for sign in (-1, 1):
            block(teal, (x, y + sign * 464, 70), (638, 6, 140))
            block(iron, (x - 318, y + sign * 442, h / 2), (13, 14, h))
            for j in range(5):
                block(iron, (x - 240 + 120 * j, y + sign * 464, 412), (93, 5, 146))
        for j in range(7):
            block(iron, (x - 316, y + 120 * j - 357, 418), (6, 92, 130))
            block(teal, (x - 320, y + 120 * j - 357, 421), (4, 75, 110))
        block(iron, (x - 347, y, 274), (93, 567, 9))
        block(lamp, (x - 357, y, 266), (19, 151, 6))
        block(teal, (x - 317, y, 130), (15, 502, 260))
        for j in range(16):
            block(iron, (x - 326, y, 8 + j * 16), (4, 500, 3))
    for x, y, color in ((836, -437, clay), (1422, 337, teal), (2120, -185, clay)):
        block(color, (x, y, 129), (420, 271, 258))
        for j in range(12):
            block(color, (x - 214, y - 116 + 21 * j, 130), (14, 11, 243))
        for dy in (-117, 117):
            block(iron, (x - 219, y + dy, 130), (8, 8, 247))
        block(sunlit, (x - 224, y + 72, 196), (3, 54, 25))
    for x, y in ((583, 154), (1136, -361), (1580, 164)):
        block(cement, (x, y, 46), (95, 162, 92))
        block(clay, (x, y, 72), (98, 165, 18))
    for x, y in ((1530, -254), (2040, 272)):
        block(iron, (x, y, 425), (12, 12, 850))
        for z in (751, 825):
            block(iron, (x, y, z), (12, 178, 9))
    for y in (194, 245):
        block(iron, (436, y, 269), (11, 12, 537))
        for z in (175, 450):
            block(teal, (436, y, z), (18, 19, 16))
    for z in (222, 243, 264):
        block(iron, (650, 182, z), (580, 7, 7))
    block(iron, (671, 146, 362), (674, 112, 16))
    for x in range(365, 1010, 95):
        block(teal, (x, 142, 348), (10, 112, 16))
        block(lamp, (x, 138, 338), (6, 65, 5))
    scene.world.color = (.49, .6, .76)
    if scene.world.node_tree:
        scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.57, .68, .78, 1)
    block(sunlit, (2330, -35, 241), (12, 340, 482))
    block(cement, (2330, -35, 94), (15, 340, 188))
    block(iron, (2320, -35, 489), (30, 365, 18))
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.object
    sun.rotation_euler = Vector((.45, .74, -1)).to_track_quat('-Z', 'Y').to_euler()
    sun.data.energy = 3.2
    sun.data.angle = radians(6)
    sun.data.color = (1, .8, .57)


def first_person():
    scene = preview.studio((60, 0, 164), (9, 0, 164), 0, (1920, 1080))
    quality(scene)
    body, weapon = preview.append("FieldModern"), load_prop()
    arms, = [obj for obj in body.children if obj.name.endswith("_Arms")]
    count = len(weapon.children[0].data.polygons)
    owner = count + len(arms.data.polygons)
    world = count + sum(len(obj.data.polygons) for obj in body.children if obj.type == "MESH")
    print(f"FieldModern with Shrike: owner {owner}, world {world} triangles")
    if owner > 41000 or world > 73000:
        raise ValueError("Field loadout exceeds the near budget")
    dof = scene.camera.data.dof
    dof.use_dof = True
    scene.camera.data.clip_end = 10000
    dof.aperture_fstop = .095
    dof.focus_distance = 35
    yard(scene)
    for clip, frame, name in (("Idle", 1, "FirstPerson"), ("ADS", 8, "Aim")):
        preview.pose(body, weapon, clip, frame, Matrix.Identity(4), True)
        bpy.context.view_layer.update()
        if clip == "ADS":
            line = weapon.matrix_world @ weapon.pose.bones["sight"].head
            close(line, (46, 0, 164), "Sight alignment")
        expose(scene, name, (1920, 1080), PROOF if QUICK else DOC)


if __name__ == "__main__":
    PROOF.mkdir(exist_ok=True)
    if "hands" not in sys.argv:
        studio()
    if "studio" not in sys.argv:
        first_person()

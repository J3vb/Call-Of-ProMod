"""Photograph the reopened master. Stage only geometry is never exported."""

from math import radians
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harrier
from build import arms, shade, skeleton
import rainshot

PROOF = HERE / "proof"
DOC = HERE.parents[2] / "docs" / "art" / "Sidearm"
QUICK = "quick" in sys.argv
STILLS = {
    # Camera, point of interest, horizontal orthographic span, raster.
    "Hero": ((46.6, 64, 23.6), (6.8, 0, 1.8), 29.5, (2100, 1560)),
    "Left": ((6.85, 80, .4), (6.85, 0, .4), 29, (1392, 1032)),
    "Right": ((6.85, -80, .4), (6.85, 0, .4), 29, (1392, 1032)),
    "Rear": ((-80, 0, .4), (0, 0, .4), 21.5, (528, 1032)),
    "Quarter": ((-39, -39, 24.7), (7, 0, .35), 31.7, (1344, 1152)),
}


def studio():
    bpy.ops.wm.open_mainfile(filepath=str(harrier.MASTER))
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    if "optix" in sys.argv:
        devices = bpy.context.preferences.addons['cycles'].preferences
        devices.compute_device_type = 'OPTIX'
        devices.refresh_devices()
        for device in devices.devices:
            device.use = device.type == 'OPTIX'
        scene.cycles.device = 'GPU'
    scene.cycles.samples = 5 if QUICK else 48
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.resolution_percentage = 53 if QUICK else 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.use_stamp_filename = False
    scene.render.use_stamp_hostname = False
    scene.render.film_transparent = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new("Overcast")
    scene.world.color = (.43, .52, .66)
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.clip_start = 5
    scene.camera.data.clip_end = 5000
    for pos, rgb, w, h, power in (
            ((-18, 30, 43), (1, .9, .8), 38, 21, 50300),
            ((30, -23, 36), (.69, .85, 1), 35, 18, 41100),
            ((15, -5, 39), (.74, .89, 1), 31, 5, 15900),
            ((-39, -11, 12), (.81, .94, 1), 15, 23, 17600),
            ((2, -15, -21), (1, .55, .25), 27, 8, 10700),
            ((42, 17, -3), (1, .62, .34), 25, 4, 12200)):
        bpy.ops.object.light_add(type='AREA', location=pos)
        obj = bpy.context.object
        obj.rotation_euler = (Vector((7, 0, 3)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        obj.data.energy = power
        obj.data.shape = 'RECTANGLE'
        obj.data.size, obj.data.size_y, obj.data.color = w, h, rgb
    return scene


def photograph(scene, name, eye, focus, span, size):
    cam = scene.camera
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    if span:
        cam.data.type = 'ORTHO'
        cam.data.ortho_scale = span
    else:
        cam.data.type = 'PERSP'
        cam.data.angle = radians(70)
    scene.render.resolution_x, scene.render.resolution_y = size
    folder = DOC if not QUICK and name in ('Hero', 'FirstPerson', 'Sight') else PROOF
    scene.render.filepath = str(folder / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def hand():
    # Build just the visible, relaxed right hand from the project's Field kit.
    g = harrier.Geometry()
    arms._cuff(g, 'r', True)
    arms._palm(g, 'r', True)
    for key, path in arms._PATHS.items():
        if key.endswith('_r'):
            arms._digit(g, key, path, True)
    operator = skeleton('FieldModern')
    material = bpy.data.materials.new("Kit")
    g.bind('Arms', 'SKM_FieldModern_Arms', operator, material)
    shade(material, True)
    operator.matrix_world = (Matrix.Translation((.15, -.04, .72))
                             @ Matrix.Rotation(radians(3), 4, 'Y')
                             @ Matrix.Translation(tuple(-x for x in arms._GRIP)))
    assert all(abs(n - 1) < 1e-6 for n in operator.matrix_world.to_scale())


def yard(scene):
    """Unbranded review set. Broad wet paving, warehouse bays and sodium lights."""
    scene.render.film_transparent = False
    scene.world.color = (.45, .59, .84)
    scene.camera.data.dof.use_dof = True
    scene.camera.data.dof.focus_distance = 39
    scene.camera.data.dof.aperture_fstop = .030
    rng = Random(162)
    def finish(name, rgb, fog=0):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        shader = nodes.get("Principled BSDF")
        shader.inputs["Roughness"].default_value = .53
        shader.inputs["Emission Color"].default_value = (.61, .78, 1, 1)
        shader.inputs["Emission Strength"].default_value = fog
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 7
        noise.inputs["Detail"].default_value = 6
        ramp = nodes.new("ShaderNodeValToRGB")
        for stop, amount in zip(ramp.color_ramp.elements, (.25, 1.6)):
            stop.color = (*(c*amount for c in rgb), 1)
        mat.node_tree.links.new(noise.outputs["Fac"], ramp.inputs[0])
        mat.node_tree.links.new(ramp.outputs[0], shader.inputs["Base Color"])
        return mat

    dark = finish("Deep shade", (.035, .043, .048))
    haze = finish("Haze", (.217, .235, .254), .096)
    wall = finish("Zinc", (.179, .20, .216), .025)
    glow, _ = rainshot.light_card("Lamps", (19, 8.1, 1.74))
    clay = finish("Rust", (.53, .16, .046))
    sky = set(scene.objects)
    rainshot.dusk()
    backdrop, = set(scene.objects) - sky
    backdrop.matrix_world = (Matrix.Translation((0, 0, -422)) @ Matrix.Rotation(radians(180), 4, 'Z')
                             @ Matrix.Diagonal((1, 2.2, 2.95, 1)))

    def slab(mat, x, y, z, dx, dy, dz):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
        obj = bpy.context.object
        obj.dimensions = dx, dy, dz
        obj.data.materials.append(mat)

    for i in range(-4, 5):
        y = 130*i
        h = rng.uniform(165, 235)
        slab(haze, 590, y, -140+h/2, 36, 130, h)
        slab(wall, 595, y, h-117, 18, 30, 66)
        slab(dark, 563, y, 43, 6, 126, 48)
        for j in range(5):
            slab(glow if rng.random() < .26 else wall, 558, y+24*j-48, 45, 4, 19, 34)
        slab(wall, 564, y, -16, 6, 126, 9)
        slab(wall, 568, y, -70, 5, 6, 100)
    for sign, depth in ((1, 254), (-1, 380)):
        y = sign * 226
        slab(wall, depth, y, 0, 139, 236, 305)
        slab(dark, depth, y, 153, 165, 256, 10)
        slab(dark, depth-71, y, -68, 8, 152, 165)
        slab(clay, depth, y, 51, 146, 242, 22)
        for z in range(-122, 12, 14):
            slab(wall, depth-76, y, z, 4, 144, 10)
        slab(glow, depth-78, y, 31, 8, 67, 6)
        for j in range(9):
            slab(dark, depth-71, y-96+24*j, 97, 8, 21, 54)
        slab(dark, depth-72, y-104*sign, 0, 9, 9, 306)
        slab(glow, depth-76, y-104*sign, 6, 6, 10, 15)
        bpy.ops.object.light_add(type='POINT', location=(depth-97, y-92*sign, 9))
        bulb = bpy.context.object.data
        bulb.color, bulb.energy, bulb.shadow_soft_size = (1, .32, .055), 8900, 19
        for i in range(8):
            slab(dark, depth - 59 + 17*i, y - 118*sign, -44, 3, 7, 173)
    for y in (-83, 91):
        slab(dark, 421, y, 11, 6, 6, 336)
        slab(dark, 421, y, 119, 8, 62, 18)
        for dy in (-22, -9, 9, 22):
            slab(glow, 416, y+dy, 119, 6, 10, 10)
    for i in range(3):
        path = bpy.data.curves.new("Cable", 'CURVE')
        path.dimensions = '3D'
        path.bevel_depth = .88
        cable = path.splines.new('POLY')
        cable.points.add(28)
        for j, p in enumerate(cable.points):
            t = j/28
            p.co = (196+98*t+50*i, -137+275*t, 99+15*i-183*t*(1-t), 1)
        path.materials.append(dark)
        scene.collection.objects.link(bpy.data.objects.new("Cable", path))
    wet = bpy.data.materials.new("Wet paving")
    wet.use_nodes = True
    shader = wet.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (.085, .105, .135, 1)
    shader.inputs["Roughness"].default_value = .235
    noise = wet.node_tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 57
    bump = wet.node_tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = 1.65
    wet.node_tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    wet.node_tree.links.new(bump.outputs[0], shader.inputs['Normal'])
    slab(wet, 296, 0, -125, 700, 1000, 10)
    for i in range(6):
        slab(clay, 40 + i*93, 73, -119, 62, 8, .6)
    for i, y in enumerate((106, 49, -132)):
        x = 299+i*63
        slab(clay if i == 1 else wall, x, y, -76, 52, 50, 88)
        for z in (-104, -47):
            slab(dark, x, y, z, 54, 53, 6)
    for lamp in [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'AREA']:
        lamp.data.energy *= .61
        if lamp.location.y > 20:
            lamp.data.color = (.55, .81, 1)


def shoot():
    scene = studio()
    PROOF.mkdir(exist_ok=True)
    if "fp" not in sys.argv:
        for name, spec in STILLS.items():
            photograph(scene, name, *spec)
    if "profiles" not in sys.argv:
        hand()
        yard(scene)
        photograph(scene, "FirstPerson", (-39, 11, 15), (1, 10.8, 11.4), None, (1920, 1080))
        scene.camera.data.dof.focus_distance = 33
        scene.camera.data.dof.aperture_fstop = .052
        photograph(scene, "Sight", (-35, 0, 9), (0, 0, 9), None, (1920, 1080))


if __name__ == "__main__":
    shoot()

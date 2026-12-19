"""An original warehouse lane for camera proofs. Never exported with the prop."""

from math import radians
from random import Random

import bpy
from mathutils import Vector

from rainshot import dusk, light_card


def paint(name, rgb, rough=.72):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Roughness'].default_value = rough
    return mat


def block(mat, x, y, z, w, d, h):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
    box = bpy.context.object
    box.scale = (w, d, h)
    box.data.materials.append(mat)
    return box


def backdrop(scene, aimed):
    cam = scene.camera.data
    cam.clip_end = 4500
    cam.dof.use_dof = True
    cam.dof.focus_distance = 42 if aimed else 37
    cam.dof.aperture_fstop = .089 if aimed else .055
    cam.dof.aperture_blades = 8
    scene.world.color = (.19, .23, .32)
    dusk()
    sky = bpy.data.objects["Dusk"]
    sky.rotation_euler.z = radians(180)
    sky.scale = (4, 8, 8)
    sky.location.z = -604
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.object
    sun.rotation_euler = Vector((-1, .41, -.49)).to_track_quat('-Z', 'Y').to_euler()
    sun.data.energy = 3.1
    sun.data.angle = radians(5)
    sun.data.color = (1, .69, .41)
    concrete = paint("Concrete", (.27, .29, .3))
    blue = paint("Painted steel", (.058, .125, .17))
    dark = paint("Lintels", (.028, .038, .046))
    orange = paint("Oxide", (.61, .15, .043))
    yellow = paint("Apron", (.67, .42, .14))
    lamp, _ = light_card("Canopy", (1, .45, .16), 5)
    glass, _ = light_card("Glass", (.19, .27, .32))
    fog, _ = light_card("Silos", (.095, .137, .18))
    haze, _ = light_card("Haze", (.18, .24, .26))
    block(paint("Pavement", (.09, .12, .14), .29), 1000, 0, -6, 2500, 1800, 12)
    for s in (-1, 1):
        block(yellow, 790, s * 122, .12, 1510, 6, .2)
        block(dark, 790, s * 159, .13, 1510, 9, .2)
    for i in range(10):
        block(concrete, 72 + 132 * i, 0, .13, 69, 6, .2)

    # Break the two sides at different depths and keep the central lane clear.
    for s, x, y, h, color in [(1, 427, 191, 379, blue), (-1, 562, -180, 469, orange)]:
        block(color, x + 401, y + s * 160, h/2, 800, 320, h)
        block(dark, x + 401, y + s * 160, h, 838, 351, 19)
        block(dark, x + 22, y + s * 163, h + 25, 27, 21, 95)
        block(concrete, x + 391, y + s * 126, 40, 821, 300, 80)
        block(orange, x - 23, y + s * 142, 59, 15, 281, 23)
        for i in range(14):
            block(color, x, y + s * (12 + 23 * i), h * .54, 6, 5, h * .88)
        for i in range(3):
            px = x + 153 + 245 * i
            block(dark, px, y, 108, 189, 12, 216)
            block(blue, px, y - 5 * s, 99, 164, 6, 198)
            for k in range(8):
                block(dark, px, y - 9 * s, 17 + k * 23, 164, 3, 4)
            block(dark, px, y - 15 * s, 233, 221, 78, 12)
            block(lamp, px, y - 49 * s, 224, 122, 8, 6)
            block(dark, px, y, h - 68, 208, 12, 60)
            for j in range(5):
                block(glass, px - 80 + 40 * j, y - s * 6, h - 68, 34, 3, 46)
        for j in range(3):
            block(yellow, x - 52, y + s * (j * 91 + 6), 49, 13, 13, 98)
            block(dark, x - 52, y + s * (j * 91 + 6), 76, 14, 14, 17)
        block(lamp, x - 4, y + s * 142, h - 103, 11, 82, 9)
    rng = Random(783)
    for i in range(9):
        z = rng.uniform(209, 396)
        y = 657 - 166 * i
        block(haze, 2280, y, z/2, 195, 168, z)
        block(haze, 2280, y, z, 42, 29, rng.uniform(60, 292))
    for y, h in ((298, 442), (-202, 205), (-372, 316), (106, 174)):
        block(fog, 1930, y, h/2, 116, 196, h)
        block(fog, 1890, y, h+12, 208, 212, 21)
        for i in range(6):
            block(lamp if i % 5 == 0 else glass, 1867, y + i * 32 - 86, h - 48, 15, 17, 26)
    for y, h in ((-131, 570), (227, 487)):
        block(fog, 1720, y, h/2, 24, 21, h)
        for z in (h, h-49):
            block(fog, 1720, y, z, 19, 122, 8)
            for step in range(12):
                t = (step + .5) / 12
                wire = block(fog, 1720, -131 + 358*t, 570 + z-h - 83*t - 71*4*t*(1-t),
                             4, 45, 4)
                wire.rotation_euler.x = radians(-13 + (2*t-1)*42)
    for y in (-240, 233):
        for i in range(5):
            block(dark, 544 if y < 0 else 412, y, 168 + 21*i, 9, 47, 7)
    for x, y in ((385, 238), (385, 251), (522, -259), (522, -238)):
        block(blue, x, y, 175, 12, 11, 350)
        for h in range(16, 345, 84):
            block(dark, x, y, h, 17, 15, 8)
    for y, h in ((138, 281), (-161, 206)):
        block(blue, 1459, y, h/2, 207, 238, h)
        for i in range(10):
            block(dark, 1355, y + i * 22 - 99, h/2, 6, 5, h-18)
        block(lamp, 1348, y, h - 32, 8, 107, 6)
    for x, y, z in ((675, 130, 52), (780, 130, 52), (715, 130, 157), (1044, -93, 52)):
        block(orange, x, y, z, 104, 100, 103)
        for dy in (-38, 38):
            block(dark, x, y + dy, z, 106, 9, 104)
        for dy in (-1, 1):
            block(blue, x - 53, y, z, 3, 106, 8).rotation_euler.x = radians(48 * dy)
        block(yellow, x - 55, y, z + 9, 2, 27, 21)
        block(dark, x, y, z + 49, 107, 105, 7)

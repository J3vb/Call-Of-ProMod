"""An original clock tower and waterfront for the two review cameras only."""

from math import cos, pi, sin, tau
from random import Random

import bpy
from mathutils import Matrix

from rainshot import dusk, light_card, mesh, skyline


def panel(x, points, material):
    mesh("Backdrop", [(x, y, z) for y, z in points], [tuple(range(len(points)))], material)


def rect(x, left, bottom, right, top, mat):
    panel(x, [(left, bottom), (right, bottom), (right, top), (left, top)], mat)


def circle(x, y, z, radius, mat):
    panel(x, [(y + radius*cos(i*tau/48), z + radius*sin(i*tau/48)) for i in range(48)], mat)


def waterfront(wide):
    # Turn the Field portrait skyline around to face the player camera.
    rng = Random(21)
    old = set(bpy.context.scene.objects)
    dusk()
    skyline(rng)
    for obj in set(bpy.context.scene.objects) - old:
        obj.matrix_world = (Matrix.Translation((0, 0, -180)) @ Matrix.Rotation(pi, 4, 'Z')
                            @ Matrix.Scale(3, 4))
    wall, _ = light_card("Masonry", (.091, .124, .148))
    roof, _ = light_card("Slates", (.027, .048, .072))
    shade, _ = light_card("Deep blue", (.013, .023, .036))
    glow, _ = light_card("Lantern", (1, .37, .091), 3.8)
    gold, _ = light_card("Sky edge", (.7, .39, .15))
    rect(1860, -600, -400, 600, 68, roof)
    city = set(bpy.context.scene.objects)
    # Clock, cornices and a slender weather vane.
    rect(1200, 4, -140, 62, 207, wall)
    rect(1199, 44, -140, 62, 207, roof)
    for a in (7, 40, 59):
        rect(1198, a, 60, a + 1.4, 201, shade)
    for z in (131, 135, 168, 201, 205):
        rect(1197, 1, z, 65, z + 2.4, shade)
        rect(1196, 1, z + 2, 65, z + 2.4, gold)
    for y in (10, 19, 28, 48, 54):
        for z in (101, 144, 178):
            rect(1195, y, z, y + 4, z + 14, shade)
            if z == 178 and y < 40:
                continue
            if y < 44:
                rect(1194, y + .5, z + 1, y + 3.5, z + 13, glow)
                rect(1193, y, z + 9, y + 4, z + 10, shade)
    for r, mat in ((14, shade), (12, gold), (11.4, roof), (10.4, glow)):
        circle(1170 + r, 24, 185, r, mat)
    rect(1179, 23.45, 184, 24.55, 193, shade)
    panel(1178, [(23, 185), (28, 181), (29, 182), (24, 186)], shade)
    panel(1197, [(-2, 207), (17, 232), (47, 232), (68, 207)], roof)
    panel(1196, [(-2, 207), (17, 232), (47, 232), (40, 207)], wall)
    rect(1195, 15, 232, 49, 234, shade)
    rect(1194, 31, 232, 32, 257, shade)
    panel(1193, [(31, 253), (43, 251), (31, 248)], gold)
    for obj in set(bpy.context.scene.objects) - city:
        obj.matrix_world = Matrix.Translation((0, -10, -8))
    # Foreground eaves, overhead wires and a few pools of warm light.
    for sign, start in ((1, 76), (-1, 37)):
        for i in range(4):
            y = sign * (start + i * 75)
            h = rng.uniform(126, 181)
            x = 989 - i * 80
            rect(x, y - 32, -130, y + 32, h, shade)
            panel(x - 1, [(y - 36, h - 1), (y, h + 18), (y + 36, h - 1)], roof)
            for column in range(-2, 3):
                u = y + 12 * column
                for level in range(3):
                    v = h - level * 17 - 16
                    rect(x - 2, u - 3, v, u + 3, v + 10, glow if rng.random() < .24 else roof)
                    rect(x - 3, u - 3, v + 7, u + 3, v + 7.7, shade)
    for x, y, z in ((844, -55, 209), (911, 88, 225)):
        rect(x, y, 0, y + 2, z, shade)
        for h in (z - 5, z - 11):
            rect(x - 1, y - 8, h, y + 9, h + 1.5, shade)
    for offset in (0, 6, 15):
        arc = [(y, 198 + .10*(y+55) + .0036*(y+55)*(y-88) + offset) for y in range(-250, 251, 5)]
        panel(810, arc + [(y, z + .37) for y, z in reversed(arc)], shade)
    if wide:
        for obj in set(bpy.context.scene.objects) - old:
            obj.matrix_world = Matrix.Diagonal((.34, 1, 1, 1)) @ obj.matrix_world


def sight_picture():
    # A graphic for the Blender preview, seen by the background camera only.
    ink, _ = light_card("Ink", (.001, .002, .003))
    amber, _ = light_card("Ember", (1, .245, .032), 2)
    for sign in (-1, 1):
        for start, end, size in ((.33, 2.6, .038), (2.6, 12, .095)):
            rect(219, sign*start, 164-size, sign*end, 164+size, ink)
        rect(219, -.038, 164 + sign*.33, .038, 164 + sign*10, ink)
    circle(218, 0, 164, .105, ink)
    circle(217, 0, 164, .062, amber)


def project(obj, image):
    # The mock-up replaces only the rear amber cap in this scene.
    material, emission = light_card("Preview only", (1, 1, 1))
    nodes = material.node_tree.nodes
    wire = material.node_tree.links.new
    uv = nodes.new('ShaderNodeTexCoord').outputs['Window']
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(image))
    wire(uv, tex.inputs["Vector"])
    wire(tex.outputs["Color"], emission.inputs[0])
    obj.data.materials.append(material)
    for poly in obj.data.polygons:
        if any(abs(obj.data.vertices[i].co.x + 7.33) < .001 for i in poly.vertices):
            poly.material_index = 1

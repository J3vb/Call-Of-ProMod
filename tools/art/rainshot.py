"""Small Cycles portrait set for checking cloth under a warm rim and cold sky.

All scenery is built here. The distant facades and rain are review geometry
only and never enter an operator master or export.
"""

from math import radians
from random import Random

import bpy
from mathutils import Matrix, Vector


def mesh(name, verts, faces, material):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.visible_shadow = False
    obj.visible_diffuse = False
    return obj


def light_card(name, rgb, power=1):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    emission = mat.node_tree.nodes.new('ShaderNodeEmission')
    emission.inputs[0].default_value = (*rgb, 1)
    emission.inputs[1].default_value = power
    output = mat.node_tree.nodes['Material Output']
    mat.node_tree.links.new(emission.outputs[0], output.inputs[0])
    mat.cycles.emission_sampling = 'NONE'
    return mat, emission


def dusk():
    mat, emission = light_card("Twilight", (1, 1, 1))
    nodes = mat.node_tree.nodes
    wire = mat.node_tree.links.new
    uv = nodes.new('ShaderNodeTexCoord').outputs['Generated']
    axes = nodes.new('ShaderNodeSeparateXYZ')
    wire(uv, axes.inputs[0])
    noise = nodes.new('ShaderNodeTexNoise')
    wire(uv, noise.inputs['Vector'])
    for key, value in (("Scale", 7.8), ("Detail", 9), ("Roughness", .64), ("Distortion", .5)):
        noise.inputs[key].default_value = value
    wave = nodes.new('ShaderNodeMath')
    wave.operation = 'MULTIPLY_ADD'
    wire(noise.outputs['Fac'], wave.inputs[0])
    wave.inputs[1].default_value = .38
    wire(axes.outputs['Z'], wave.inputs[2])
    ramp = nodes.new('ShaderNodeValToRGB')
    colors = ramp.color_ramp
    colors.elements[0].color = (.035, .063, .096, 1)
    colors.elements[1].color = (.028, .054, .081, 1)
    for position, color in ((.42, (.13, .20, .29)), (.54, (.61, .46, .39)),
                            (.61, (3.4, .94, .31)), (.65, (.59, .40, .37)),
                            (.72, (.23, .32, .44)), (.86, (.062, .103, .155))):
        colors.elements.new(position).color = (*color, 1)
    wire(wave.outputs[0], ramp.inputs[0])
    wire(ramp.outputs[0], emission.inputs[0])
    mesh("Dusk", [(-700, y, z) for y, z in ((-294, -28), (294, -28), (294, 302), (-294, 302))],
         [(0, 1, 2, 3)], mat)


def skyline(rng):
    for depth, x in enumerate((-630, -456)):
        t = 1 - depth * .44
        slate, _ = light_card("Roofline", (.084*t, .123*t, .162*t))
        glow, _ = light_card("Windows", (1, .41, .115), 1.65 + 1.3*depth)
        y = -209
        while y < 220:
            z = rng.uniform(74, 111) - depth * 16
            width = rng.uniform(32, 54)
            top = [(y, 0), (y+width, 0), (y+width, z), (y+width*.48, z+12), (y, z)]
            mesh("Gable", [(x, v, h) for v, h in top], [tuple(range(5))], slate)
            for i in range(5):
                a = y + width * (i + .4) / 5
                for j in (0, 1, 2):
                    b = z - 10 - j * 13
                    if rng.random() < .23:
                        mesh("Window", [(x+1, a+u, b+v) for u, v in ((0, 0), (3, 0), (3, 6), (0, 6))],
                             [(0, 1, 2, 3)], glow)
            if rng.random() < .65:
                a = y + .84 * width
                h = z + rng.uniform(20, 70)
                mesh("Stack", [(x-1, a+u, v) for u, v in ((-5, 5), (5, 5), (3, h), (-3, h))],
                     [(0, 1, 2, 3)], slate)
            y += width - 1


def rain(rng):
    for count, value, period in ((2700, .34, 9), (450, .69, 6)):
        verts, faces = [], []
        streaks, _ = light_card("Drizzle", (.63, .78, 1), value)
        for _ in range(count):
            x = rng.uniform(-202, 79)
            y = rng.uniform(-150, 150)
            z = rng.uniform(45, 219)
            width, length = rng.uniform(.013, .043), rng.uniform(1, 7)
            i = len(verts)
            verts.extend(((x, y-width, z), (x, y+width, z), (x, y+.22*length, z+length)))
            faces.append((i, i+1, i+2))
        # Extend the drop field by one tile above the frame. At the end
        # of each descent the upper tile occupies the lower tile exactly.
        drift = Vector((0, .22 * 174, 174))
        tile = len(verts)
        verts += [tuple(Vector(p) + drift) for p in verts]
        faces += [tuple(i + tile for i in tri) for tri in faces]
        obj = mesh("Drizzle", verts, faces, streaks)
        obj.keyframe_insert(data_path="location", frame=29)
        obj.location = -drift
        obj.keyframe_insert(data_path="location", frame=29 + period)
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = 'LINEAR'
            curve.modifiers.new('CYCLES')


def stage(studio):
    scene = studio((0, 0, 132), (335, 0, 132), 0, (1680, 1050), 64)
    camera = scene.camera.data
    camera.clip_end = 2000
    camera.angle = radians(25)
    camera.dof.use_dof = True
    camera.dof.focus_distance = 335
    # In centimetre scene units the entrance pupil is about 2.6 cm.
    camera.dof.aperture_fstop = .031
    scene.world.color = (.066, .103, .144)
    target = Vector((0, 0, 135))
    lights = [obj for obj in scene.objects if obj.type == 'LIGHT']
    for lamp, (position, color, size, power) in zip(lights, (
            ((80, -89, 107), (.55, .74, 1), 93, 153000),
            ((-118, 80, 52), (1, .46, .18), 40, 1260000),
            ((-54, -90, 99), (.47, .68, 1), 48, 251000),
            ((95, 117, 12), (.91, .75, .59), 108, 106000))):
        lamp.location = target + Vector(position)
        lamp.rotation_euler = (-Vector(position)).to_track_quat('-Z', 'Y').to_euler()
        lamp.data.color, lamp.data.size, lamp.data.energy = color, size, power
    rng = Random(1977)
    dusk()
    skyline(rng)
    rain(rng)
    return scene


def subjects(append):
    for kit, gun, origin, yaw in (("FieldHeritage", "Alder", (-409, 130, -26), 170),
                                  ("FieldModern", "Kestrel", (0, -15, 0), 138)):
        place = Matrix.Translation(origin) @ Matrix.Rotation(radians(yaw), 4, 'Z')
        yield append(kit), append(gun), place


def portrait(studio, append, pose, render):
    stage(studio)
    for body, gun, place in subjects(append):
        pose(body, gun, "Idle", 29, place)
    render("Watch")

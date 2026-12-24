"""Blender materials, meshes and winter light, shared by studio.py and render.py."""
from math import radians

import bpy
import numpy as np
from mathutils import Vector

import frost
import meshes as finish

ROUGH = {"glass": .28, "metal": .64, "tarp": .58, "paint": .5, "snow": .78, "trodden": .8, "lumps": .5, "slates": .7}


def surface(key, spec, folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/f"T_{key}.png"
    stamp = folder/f"T_{key}.txt"
    if not path.exists() or not stamp.exists() or stamp.read_text() != repr(spec):
        frost.create(folder, key, spec)
        stamp.write_text(repr(spec))
    normal = (folder/f"T_{key}_N.png").exists()
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes["Principled BSDF"]
    rough = ROUGH.get(spec[1], .9)
    bs.inputs["Roughness"].default_value = rough
    mat.diffuse_color = [*(float(c/255)**2.2 for c in bytes.fromhex(spec[0].strip("#"))), 1]

    def texture(suffix):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(folder/f"T_{key}{suffix}.png"))
        node.image.pack()
        return node
    paint = texture("")
    if key == "glow":
        emit = nodes.new("ShaderNodeEmission")
        emit.inputs["Strength"].default_value = 1.6
        links.new(paint.outputs[0], emit.inputs[0])
        links.new(emit.outputs[0], nodes["Material Output"].inputs[0])
    else:
        links.new(paint.outputs[0], bs.inputs["Base Color"])
    if normal:
        n = texture("_N")
        n.image.colorspace_settings.name = "Non-Color"
        flip = nodes.new("ShaderNodeVectorMath")
        flip.operation = "MULTIPLY_ADD"
        flip.inputs[1].default_value = (1, -1, 1)
        flip.inputs[2].default_value = (0, 1, 0)
        bump = nodes.new("ShaderNodeNormalMap")
        links.new(n.outputs[0], flip.inputs[0])
        links.new(flip.outputs[0], bump.inputs["Color"])
        links.new(bump.outputs[0], bs.inputs["Normal"])
    return mat, dict(bump=normal, rough=rough, glow=key == "glow")


def mesh_of(name, part, materials):
    faces, indices, coords, used, offset = [], [], [], set(), 0
    for face, slot in zip(part["faces"], part["ids"], strict=True):
        signature = tuple(sorted(face))
        if signature not in used:
            used.add(signature)
            faces.append(face)
            indices.append(slot)
            coords.extend(part["uv"][offset:offset+len(face)])
        offset += len(face)
    mesh = bpy.data.meshes.new("SM_"+name)
    mesh.from_pydata(part["verts"], [], faces)
    for slot in part["slots"]:
        mesh.materials.append(materials[slot][0])
    mesh.polygons.foreach_set("material_index", np.array(indices, dtype="i"))
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(coords, dtype="f").ravel())
    if mesh.validate(verbose=False):
        raise ValueError(name+" has invalid geometry")
    mesh.update()
    finish.smooth(mesh)
    return mesh


def assemble(sc, g, tex):
    names = sorted({n for n, _, _ in g.layout})
    materials = {k: surface(k, g.materials[k], tex) for k in sorted({s for n in names for s in g.parts[n]["slots"]})}
    made = {n: mesh_of(n, g.parts[n], materials) for n in names}
    for name, pos, yaw in g.layout:
        ob = bpy.data.objects.new(name, made[name])
        sc.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler.z = radians(yaw)
    print("models", len(names), "placed", len(g.layout), "tris", sum(len(m.loop_triangles) for m in made.values()), flush=True)


def light(sc, mood="day", lamps=()):
    """Low winter sun through haze, with the camera look of our Crash."""
    sun_dir, power, color, fill, amount, seen = dict(
        day=((-.62, .74, -.62), 3.3, (1, .88, .72), (.60, .76, 1), .72, (.68, .75, .81)),
        dusk=((-.8, .5, -.28), 1.3, (1, .62, .38), (.45, .6, .95), .34, (.42, .5, .62)))[mood]
    world = sc.world = bpy.data.worlds.new("Haze")
    world.use_nodes = True
    n, l = world.node_tree.nodes, world.node_tree.links
    bg = n["Background"]
    bg.inputs[0].default_value = (*fill, 1)
    bg.inputs[1].default_value = amount
    haze, mix, path = n.new("ShaderNodeBackground"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeLightPath")
    haze.inputs[0].default_value = (*seen, 1)
    l.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    l.new(bg.outputs[0], mix.inputs[1])
    l.new(haze.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["World Output"].inputs[0])
    data = bpy.data.lights.new("Sun", "SUN")
    data.energy, data.angle, data.color = power, radians(3.2), color
    sun = bpy.data.objects.new("Sun", data)
    sc.collection.objects.link(sun)
    sun.rotation_euler = Vector(sun_dir).to_track_quat("-Z", "Y").to_euler()
    for x, y, z, watts in lamps:
        data = bpy.data.lights.new("Lamp", "POINT")
        data.energy, data.shadow_soft_size, data.color = watts, .12, (1, .72, .42)
        ob = bpy.data.objects.new("Lamp", data)
        sc.collection.objects.link(ob)
        ob.location = (x, y, z)
    sc.render.engine = "CYCLES"
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = True
    sc.render.use_persistent_data = True
    sc.view_settings.look = "AgX - Medium High Contrast"

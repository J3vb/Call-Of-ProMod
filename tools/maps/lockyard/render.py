"""Render a Lockyard export with Blender 4.3 Cycles. Camera coordinates are UE cm."""

import argparse
import json
from math import cos, radians, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Euler, Vector


def metres(position):
    x, y, z = position
    return Vector((x, -y, z)) * 0.01


def build_mesh(parts, palette):
    """Batch the primitives. UV coordinates measure metres along each face."""
    vertices, faces, indices, uv = [], [], [], []
    names = list(palette)
    sphere = bmesh.new()
    bmesh.ops.create_icosphere(sphere, subdivisions=2, radius=0.5)
    sphere.verts.index_update()
    for part in parts:
        pos = metres(part["center"])
        width, depth, height = (v / 100 for v in part["size"])
        pitch, yaw, roll = map(radians, part["rotation"])
        rot = Euler((roll, -pitch, -yaw)).to_matrix()
        name = part["material"]
        if part["shape"] == "sphere":
            base = len(vertices)
            for vertex in sphere.verts:
                x, y, z = vertex.co
                vertices.append(pos + rot @ Vector((x * width, y * depth, z * height)))
            for triangle in sphere.faces:
                faces.append([base + v.index for v in triangle.verts])
                indices.append(names.index(name))
                uv.extend([0.0] * 6)
            continue
        if part["shape"] == "cylinder":
            ring = [(cos(tau * i / 32), sin(tau * i / 32)) for i in range(32)]
        else:
            ring = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        base, n = len(vertices), len(ring)
        for z in (-height / 2, height / 2):
            for x, y in ring:
                vertices.append(pos + rot @ Vector((x * width / 2, y * depth / 2, z)))

        def face(ids, u, v):
            # Even the pitched gable infill needs horizontal courses.
            normal = u.cross(v)
            if name.startswith("brick") and abs(normal.z) < 0.01:
                v = Vector((0, 0, 1))
                u = v.cross(normal).normalized()
            faces.append([base + i for i in ids])
            indices.append(names.index(name))
            for i in ids:
                p = vertices[base + i]
                uv.extend((u.dot(p), v.dot(p)))

        # Keep the bond continuous across adjoining wall panels and paving slabs.
        x, y, z = rot.col
        face(range(n, 2 * n), x, y)
        face(range(n - 1, -1, -1), x, y)
        for i in range(n):
            j = (i + 1) % n
            along = (vertices[base + j] - vertices[base + i]).normalized()
            if name in {"timber", "oak"} and height > max(width, depth):
                face((i, j, j + n, i + n), z, along)
            else:
                face((i, j, j + n, i + n), along, z)

    sphere.free()
    mesh = bpy.data.meshes.new("Lockyard")
    mesh.from_pydata(vertices, [], faces)
    for name in names:
        mesh.materials.append(material(name, palette[name]))
    mesh.polygons.foreach_set("material_index", indices)
    mesh.uv_layers.new().data.foreach_set("uv", uv)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    bevel = obj.modifiers.new("Edge highlights", "BEVEL")
    bevel.width = 0.004
    bevel.segments = 2
    bevel.use_clamp_overlap = False
    return obj


def node(tree, kind, **inputs):
    result = tree.nodes.new("ShaderNode" + kind)
    for key, value in inputs.items():
        socket = result.inputs[key.replace("_", " ")]
        if isinstance(value, bpy.types.NodeSocket):
            tree.links.new(value, socket)
        else:
            socket.default_value = value
    return result


def noise(tree, position, scale, detail=3):
    return node(tree, "TexNoise", Vector=position, Scale=scale, Detail=detail).outputs["Fac"]


def mix(tree, factor, a, b, mode="MIX"):
    result = node(tree, "MixRGB", Fac=factor, Color1=a, Color2=b)
    result.blend_type = mode
    return result.outputs[0]


def scale_vector(tree, field, scale):
    op = node(tree, "VectorMath", Vector=field)
    op.operation = "MULTIPLY"
    op.inputs[1].default_value = scale
    return op.outputs[0]


# Unit width, course height, half joint and joint colour, all dimensions in metres.
BONDS = {
    "brick": (0.23, 0.075, 0.005, (0.26, 0.22, 0.18, 1)),
    "limestone": (0.62, 0.30, 0.006, (0.12, 0.11, 0.10, 1)),
    "cobble": (0.21, 0.145, 0.009, (0.045, 0.041, 0.03, 1)),
    "tile": (0.19, 0.29, 0.009, (0.048, 0.018, 0.012, 1)),
    "slate": (0.24, 0.18, 0.007, (0.015, 0.019, 0.026, 1)),
    "timber": (3.4, 0.18, 0.003, (0.034, 0.022, 0.01, 1)),
    "oak": (3.1, 0.17, 0.003, (0.041, 0.023, 0.013, 1)),
}


def material(name, hex_colour):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    tex = node(tree, "TexCoord")
    uv, pos = tex.outputs["UV"], tex.outputs["Object"]
    rgb = [((c / 255 + 0.055) / 1.055) ** 2.4 for c in bytes.fromhex(hex_colour.lstrip("#"))]

    mat.diffuse_color = (*rgb, 1)

    def tint(value):
        return (*(c * value for c in rgb), 1.0)

    colour, metal, rough, relief = tint(1), 0.0, 0.74, 0.009
    bond = "brick" if name.startswith("brick") else name
    fine = noise(tree, pos, 58, 2)
    if bond in BONDS:
        w, h, gap, joint = BONDS[bond]
        # Disturb the joints more strongly on the stone setts.
        jitter = 0.05 if bond == "cobble" else 0.012
        warped = mix(tree, jitter, uv, node(tree, "TexNoise", Vector=pos, Scale=7).outputs["Color"], "ADD")
        pattern = node(tree, "TexBrick", Vector=warped, Color1=tint(0.5), Color2=tint(1.46),
                       Mortar=joint, Scale=1, Mortar_Size=gap, Mortar_Smooth=0.93,
                       Brick_Width=w, Row_Height=h)
        colour = pattern.outputs["Color"]
        if bond in {"timber", "oak"}:
            fine = noise(tree, scale_vector(tree, uv, (3, 92, 1)), 1, 4)
        height = mix(tree, 0.45, pattern.outputs["Fac"], fine, "SUBTRACT")
        relief = 0.015 if bond == "cobble" else 0.006
    elif name == "water":
        height = noise(tree, scale_vector(tree, uv, (1.4, 5, 1)), 1, 4)
        metal, rough, relief = 0.22, 0.105, 0.031
        colour = tint(0.45)
    elif name == "glass":
        height = noise(tree, pos, 1)
        metal, rough, relief = 0.51, 0.086, 0.19
        colour = tint(0.3)
    else:
        height = fine
        if name in {"zinc", "iron", "copper", "brass", "teal"}:
            metal, rough, relief = 0.62, 0.42, 0.002
    bump = node(tree, "Bump", Strength=0.78, Distance=relief, Height=height)
    bump.invert = bond in BONDS
    if name not in {"water", "glass", "lamp"}:
        # Weathering in world space avoids identical patches across repeated modules.
        weather = noise(tree, pos, 0.64, 5)
        variation = mix(tree, weather, (0.19, 0.18, 0.15, 1), (1.78, 1.8, 1.74, 1))
        colour = mix(tree, 0.98, colour, variation, "MULTIPLY")
        colour = mix(tree, 0.41, colour, fine, "MULTIPLY")
        if bond in {"brick", "plaster", "limestone"}:
            z = node(tree, "SeparateXYZ", Vector=pos).outputs["Z"]
            stain = node(tree, "MapRange", Value=z, From_Min=-0.3, From_Max=weather,
                         To_Min=1, To_Max=0).outputs[0]
            colour = mix(tree, stain, colour, (0.32, 0.41, 0.26, 1), "MULTIPLY")
        if name in {"concrete", "cobble", "asphalt", "gravel"}:
            wet = node(tree, "MapRange", Value=weather, From_Min=0.33, From_Max=0.49,
                       To_Min=0.16, To_Max=0.81)
            rough = wet.outputs[0]
    bsdf = node(tree, "BsdfPrincipled", Base_Color=colour, Metallic=metal, Roughness=rough,
                Normal=bump.outputs[0])
    if name == "lamp":
        bsdf.inputs["Emission Color"].default_value = (1, 0.62, 0.29, 1)
        bsdf.inputs["Emission Strength"].default_value = 1.7
    node(tree, "OutputMaterial", Surface=bsdf.outputs[0])
    return mat


def afternoon(scene):
    scene.world = bpy.data.worlds.new("High clouds")
    scene.world.use_nodes = True
    scene.world.cycles.sampling_method = "NONE"
    tree = scene.world.node_tree
    tree.nodes.clear()
    direction = node(tree, "TexCoord").outputs["Normal"]
    clouds = noise(tree, scale_vector(tree, direction, (1, 1, 2.8)), 4.3, 5)
    fac = node(tree, "MapRange", Value=clouds, From_Min=0.40, From_Max=0.59).outputs[0]
    sky = mix(tree, fac, (0.32, 0.65, 1.14, 1), (1.17, 1.18, 1.2, 1))
    bg = node(tree, "Background", Color=sky, Strength=0.97)
    node(tree, "OutputWorld", Surface=bg.outputs[0])

    sun = bpy.data.lights.new("Afternoon", type="SUN")
    sun.energy = 3.6
    sun.angle = radians(6)
    sun.color = (1, 0.86, 0.69)
    obj = bpy.data.objects.new(sun.name, sun)
    obj.rotation_euler = Vector((-0.55, 0.72, -0.8)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(obj)


def render(args):
    if not bpy.app.background:
        raise RuntimeError("Run render.py with blender --background in a separate process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    data = json.loads(args.scene.read_text(encoding="utf-8"))
    model = build_mesh(data["parts"], data["materials"])
    if args.glb:
        # glTF has no Cycles node graph. Give reviewers a portable, flat colour
        # model in metres and leave out the render-only bevel, camera and sun.
        for mat in model.data.materials:
            mat.use_nodes = False
        bpy.ops.export_scene.gltf(filepath=str(args.glb.resolve()), export_format="GLB",
                                  export_apply=False, export_texcoords=False)
        for mat in model.data.materials:
            mat.use_nodes = True
    afternoon(scene)
    camera = bpy.data.cameras.new("View")
    eye = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(eye)
    scene.camera = eye
    eye.location = metres(args.eye)
    eye.rotation_euler = (metres(args.target) - eye.location).to_track_quat("-Z", "Y").to_euler()
    camera.lens = args.lens
    if args.ortho:
        camera.type = "ORTHO"
        camera.ortho_scale = args.ortho / 100
    scene.render.engine = "CYCLES"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    scene.cycles.sample_clamp_indirect = 3
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(args.output.resolve())
    if args.output.suffix.lower() in {".jpg", ".jpeg"}:
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 96
    else:
        scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("--eye", type=float, nargs=3, default=(50, -1500, 164))
    parser.add_argument("--target", type=float, nargs=3, default=(500, -2500, 320))
    parser.add_argument("--lens", type=float, default=30)
    parser.add_argument("--ortho", type=float, help="Orthographic width in cm")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--glb", type=Path, help="Also write a flat colour review model")
    parser.add_argument("--output", type=Path, default=Path("lockyard.png"))
    render(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]))

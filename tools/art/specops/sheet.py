"""Typeset the original Cycles views in a disposable orthographic Blender scene."""

from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render import DOC, PROOF, QUICK, expose, load_prop, preview

PAPER = "D1DADD"
INK = "15222C"
MUTED = "94AAB2"
FIRE = "FF793C"
WHITE = "F3F4EF"
LAGOON = "548087"
WIDTH, HEIGHT = 2400, 2400


def rgb(code):
    return tuple((v / 255) ** 2.2 for v in bytes.fromhex(code)) + (1,)


def ink(code, photo):
    mat = bpy.data.materials.new(code)
    if not mat.node_tree:
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    wire = mat.node_tree.links.new
    paint = nodes.new('ShaderNodeEmission')
    paint.inputs[0].default_value = rgb(code)
    shader = paint.outputs[0]
    if photo:
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(photo), check_existing=True)
        wire(tex.outputs["Color"], paint.inputs[0])
        mix = nodes.new('ShaderNodeMixShader')
        wire(tex.outputs["Alpha"], mix.inputs[0])
        wire(nodes.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
        wire(shader, mix.inputs[2])
        shader = mix.outputs[0]
    wire(shader, nodes.get('Material Output').inputs[0])
    return mat


def panel(x, y, w, h, color, z=0, photo=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x + w / 2, -y - h / 2, z))
    obj = bpy.context.object
    obj.scale = w, h, 1
    obj.data.materials.append(ink(color, photo))


def picture(name, x, y, width, folder=PROOF):
    path = folder / (name + ".png")
    source = bpy.data.images.load(str(path), check_existing=True)
    panel(x, y, width, width * source.size[1] / source.size[0], WHITE, 4, path)


def label(body, x, y, height, color, tracking=1.16, align='LEFT'):
    bpy.ops.object.text_add(location=(x, -y, 7))
    text = bpy.context.object
    text.data.body = body
    text.data.align_x = align
    text.data.space_character = tracking
    text.data.size = height / .68
    text.data.offset = .012
    text.data.materials.append(ink(color, None))


def sheet():
    preview.clear()
    prop = load_prop()
    mesh, = prop.children
    counts = (f"{len(mesh.data.polygons):,}", f"{len(prop.data.bones):02}", f"{len(mesh.data.materials):02}")
    scene = preview.clear()
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 4 if QUICK else 20
    scene.cycles.max_bounces = 0
    scene.render.resolution_percentage = 50 if QUICK else 100
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    bpy.ops.object.camera_add(location=(WIDTH / 2, -HEIGHT / 2, 20))
    scene.camera = bpy.context.object
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = WIDTH

    panel(-2, -2, WIDTH + 4, HEIGHT + 4, INK, -2)
    panel(0, 0, 1610, 1030, PAPER)
    panel(0, 0, 26, 171, FIRE, 1)
    label("CALL OF PROMOD     /     FIELD COLLECTION", 78, 71, 23, INK)
    label("SHRIKE", 71, 219, 114, INK, 1.03)
    label("SPEC OPS    /    COMPACT AUTOMATIC", 78, 277, 26, INK, 1.09)
    picture("Hero", 27, 122, 1560)
    label("01    /    THREE-QUARTER", 1540, 973, 21, INK, align='RIGHT')

    label("02    /    SPLIT SIGHT", 1667, 77, 24, WHITE)
    panel(1666, 123, 678, 424, "728B97")
    picture("Crown", 1666, 123, 678)
    label("FIELD   /   FINISHES", 1666, 625, 21, MUTED)
    for i, (color, name) in enumerate(((LAGOON, "COATING"), ("343C42", "RUBBER"),
                                       ("88949F", "STEEL"), (FIRE, "ACCENT"))):
        panel(1666 + i * 172, 664, 162, 63, color)
        label(name, 1666 + i * 172, 767, 18, WHITE, 1.07)
    panel(1666, 823, 678, 2, "40545E")
    for x, name, value in zip((1666, 1975, 2183), ("TRIANGLES", "BONES", "SLOTS"), counts):
        label(name, x, 889, 19, MUTED)
        label(value, x, 973, 50, WHITE, 1.02)

    panel(0, 1030, WIDTH, 611, WHITE)
    for x, name in ((37, "Left"), (1316, "Right")):
        picture(name, x, 1128, 1047)
    picture("Rear", 1120, 1115, 160)
    label("03    /    LEFT", 61, 1101, 23, INK)
    label("04    /    REAR", 1200, 1101, 23, INK, align='CENTER')
    label("05    /    RIGHT", 2339, 1101, 23, INK, align='RIGHT')
    for x in (1083, 1316):
        panel(x, 1146, 2, 433, PAPER, 1)

    for x, name, caption in ((0, "FirstPerson", "06    /    FIRST PERSON"),
                             (1204, "Aim", "07    /    AIM")):
        panel(x + 54, 1679, 48, 9, FIRE)
        label(caption, x + 131, 1696, 21, WHITE)
        picture(name, x, 1727, 1196, PROOF if QUICK else DOC)
    expose(scene, "Shrike", (WIDTH, HEIGHT), PROOF if QUICK else DOC)


def profiles():
    """Compare negative space at the same scale and grip position."""
    scene = preview.clear()
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 8
    scene.cycles.max_bounces = 0
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    bpy.ops.object.camera_add(location=(800, -500, 300))
    scene.camera = bpy.context.object
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = 1600
    panel(-1, -1, 1602, 1002, WHITE, -80)
    panel(-1, 499, 1602, 2, PAPER, -70)
    for name, rig, y in (("SHRIKE", load_prop(), 240), ("KESTREL", preview.append("Kestrel"), 740)):
        rig.animation_data_clear()
        rig.location = (675, -y, 0)
        rig.scale = (16, 16, 16)
        rig.rotation_euler.x = -1.57079633
        obj, = rig.children
        obj.data.materials[0] = ink(INK, None)
        print(name, "length in game units", max(v.co.x for v in obj.data.vertices)
              - min(v.co.x for v in obj.data.vertices))
        panel(52, y - 165, 47, 8, FIRE)
        label(name, 52, y - 95, 26, INK, 1.04)
    expose(scene, "Profiles", (1600, 1000), PROOF if QUICK else DOC)


if __name__ == "__main__":
    if "profiles" not in sys.argv:
        sheet()
    profiles()

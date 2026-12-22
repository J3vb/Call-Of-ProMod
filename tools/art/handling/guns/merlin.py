"""Merlin, a bolt-action rifle that loads one round at a time through the port on the right."""

import bmesh
import bpy
from math import cos, sin, tau

from clip import Clip, chain
from hands import Tip

NAME = "Merlin"
MODELS = ["Service/Masters/Merlin.blend", "Service/Masters/MerlinScope.blend"]
SIGHT = 12.7

ZERO = (0, 0, 0), (0, 0, 0)
UP = (0, 0, 0), (-68, 0, 0)
BACK = (-9.2, 0, 0), (-68, 0, 0)
# The knob between thumb and index finger. The palm looks at the stock and turns down with the handle.
KNOB = ("bolt", Tip(.6, -5.2, 3.8, "bolt"), (.9, .3, -.25), (-.15, .85, .5))
REACH = ("bolt", Tip(-1.5, -8.5, 3, "bolt"), (.9, .25, -.2), (-.1, .9, .4))
# A cartridge lies hidden in the magazine at rest. These are places from there.
PORT = (0, -2.6, 4.6), (-12, 0, 8)
CHAMBER = (0, -.2, 2.8), (0, 0, 0)
AWAY = (-9, -15, -13), (-8, 10, 12)
ELBOW = (-.35, -1, -.25)
ROUND = ("round", Tip(8.8, -.3, 4.6), (.85, .3, -.42), (.1, .72, -.68))
CLEAR = ("gun", (.5, -10, 7), (.88, .3, -.3), (.05, .78, -.62))
TILT = (6, 2.5, 2.5), (-24, -2, 3)


def extra(gun):
    """The cartridge, until the model carries it: 7.62 x 51 mm on a bone of its own."""
    bpy.context.view_layer.objects.active = gun
    bpy.ops.object.mode_set(mode='EDIT')
    bone = gun.data.edit_bones.new("round")
    bone.head, bone.tail, bone.parent = (8.8, 0, 4.6), (10.8, 0, 4.6), gun.data.edit_bones["root"]
    bpy.ops.object.mode_set(mode='OBJECT')
    profile = ((-3.55, .3), (-3.55, .59), (-3.42, .59), (-3.35, .5), (-3.2, .59), (.35, .565), (.75, .43), (1.6, .43),
               (1.6, .39), (2.4, .36), (3.1, .2), (3.5, .04))
    bm = bmesh.new()
    rings = [[bm.verts.new((8.8 + x, r * cos(tau * i / 20), 4.6 + r * sin(tau * i / 20))) for i in range(20)] for x, r in profile]
    for a, b in zip(rings, rings[1:]):
        for i in range(20):
            face = bm.faces.new((a[i], a[(i + 1) % 20], b[(i + 1) % 20], b[i]))
            face.smooth = True
            face.material_index = 0 if rings.index(a) < 7 else 1
    bm.faces.new(rings[0])
    mesh = bpy.data.meshes.new("Round")
    bm.to_mesh(mesh)
    for name, color, rough in (("Brass", (.72, .47, .16, 1), .28), ("Copper", (.62, .27, .13, 1), .3)):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = color
        shader.inputs["Metallic"].default_value = 1
        shader.inputs["Roughness"].default_value = rough
        mesh.materials.append(material)
    obj = bpy.data.objects.new("Round", mesh)
    bpy.context.collection.objects.link(obj)
    obj.vertex_groups.new(name="round").add(range(len(mesh.vertices)), 1, 'REPLACE')
    obj.parent = gun
    obj.modifiers.new("Armature", 'ARMATURE').object = gun


def recoil(t0=0):
    return [(t0, *ZERO), (t0 + .04, (-4.2, .1, .9), (1.6, -3.4, -.8)), (t0 + .12, (-2.2, .1, .9), (-.8, -2.4, .4))]


def clips():
    hold = Clip("Hold", 1 / 30)
    fire = Clip("Fire", .4, fps=60).gun(*recoil(), (.28, (.2, 0, -.15), (.2, .4, 0)), (.4, *ZERO))

    cycle = Clip("Cycle", 1.05).gun(
        *recoil(), (.3, *TILT), (.40, (5.8, 2.6, 2.9), (-28, -2.4, 3.5)), (.52, (4.6, 2.4, 2.7), (-25, -4.4, 2)),
        (.67, (6.8, 2.4, 2.3), (-25, -1, 3)), (.76, (5.8, 2.2, 1.7), (-20, -1.5, 2.6)), (.93, (.2, .3, -.3), (-1, .9, .4)), (1.05, *ZERO),
    ).part("bolt", (0, *ZERO), (.31, *ZERO), (.40, *UP), (.42, *UP), (.52, *BACK, "hit"), (.56, *BACK), (.68, *UP, "hit"),
           (.70, *UP), (.78, *ZERO, "hit"),
    ).part("round", (0, *ZERO), (.42, *CHAMBER), (.52, (-6, -.6, 2.9), (0, 0, 0), "go"), (.60, (-9, -11, 9), (20, -120, 60)),
           (.72, (-13, -24, 2), (40, -330, 100)), (.74, *ZERO)).show("round", (.41, .72),
    ).jolt(.52, (-.6, 0, 0), (0, -.8, .5)).jolt(.68, (.5, 0, 0), (0, .8, -.4)).hand(
        "r", (0, "hold"), (.06, "hold"), (.2, *REACH), (.3, *KNOB), (.79, *KNOB), (.86, *REACH), (1.0, "hold"),
    ).fingers("r", (0, "hold"), (.06, "hold"), (.16, "open"), (.22, "open"), (.31, "bolt"), (.79, "bolt"), (.86, "open"),
              (.9, "open"), (1.0, "hold")).event("bolt open", .52).event("bolt closed", .78)

    # One round at a time. The opening brings the first one.
    start = Clip("ReloadStart", 1.1333).gun(
        (0, *ZERO), (.24, *TILT), (.36, (5.8, 2.6, 3.1), (-28, -2.4, 3.5)), (.48, (4.6, 2.6, 3.4), (-29, -4.4, 2.5)),
        (.8, (6, 3.6, 4.6), (-36, -5, 4)), (.97, (6, 3.6, 3.9), (-37, -4.2, 4)), (1.1333, (6, 3.6, 4.4), (-36, -4.9, 4)),
    ).part("bolt", (0, *ZERO), (.25, *ZERO), (.35, *UP), (.37, *UP), (.48, *BACK, "hit"),
    ).part("round", (0, *AWAY), (.62, *AWAY), (.82, *PORT), (.88, *CHAMBER), (.96, *ZERO, "hit"),
    ).show("round", (.6, 1.1333)).jolt(.48, (-.6, 0, 0), (0, -.8, .5)).jolt(.95, (0, 0, -.3), (.8, .5, 0)).hand(
        "r", (0, "hold"), (.14, *REACH), (.24, *KNOB), (.49, *KNOB), (.62, *ROUND), (.88, *ROUND), (.95, "gun", (2.6, -5.5, 11), (.85, .3, -.45), (.1, .72, -.68)),
        (1.1333, *CLEAR),
    ).fingers("r", (0, "hold"), (.12, "open"), (.17, "open"), (.25, "bolt"), (.49, "bolt"), (.6, "pinch"), (1.0, "pinch"),
              (1.1333, "open")).pole("r", (0, None), (.25, None), (.6, ELBOW), (1.1333, ELBOW)).event("bolt open", .48).event("round in", .96)

    ready = (6, 3.6, 4.4), (-36, -4.9, 4)
    one = Clip("ReloadRound", .4333).gun(
        (0, *ready), (.13, (6.2, 3.6, 4.8), (-35, -5.5, 4)), (.27, (6, 3.6, 3.9), (-37, -4.2, 4)), (.4333, *ready),
    ).part("bolt", (0, *BACK)).part("round", (0, *AWAY), (.07, *AWAY), (.18, *PORT), (.22, *CHAMBER), (.28, *ZERO, "hit"),
    ).show("round", (.05, .4333)).jolt(.27, (0, 0, -.3), (.8, .5, 0)).hand(
        "r", (0, *CLEAR), (.075, *ROUND), (.22, *ROUND), (.28, "gun", (2.6, -5.5, 11), (.85, .3, -.45), (.1, .72, -.68)), (.4333, *CLEAR),
    ).fingers("r", (0, "open"), (.07, "pinch"), (.3, "pinch"), (.4333, "open")).pole("r", (0, ELBOW)).event("round in", .27)

    end = Clip("ReloadEnd", .7667).gun(
        (0, *ready), (.14, (5.6, 3, 3.4), (-30, -4, 3.5)), (.30, (6.8, 2.6, 2.5), (-26, -1, 3)), (.40, (5.8, 2.3, 1.8), (-20, -1.5, 2.6)),
        (.62, (.2, .3, -.3), (-1, .9, .4)), (.7667, *ZERO),
    ).part("bolt", (0, *BACK), (.17, *BACK), (.30, *UP, "hit"), (.32, *UP), (.41, *ZERO, "hit"),
    ).jolt(.30, (.5, 0, 0), (0, .8, -.4)).hand(
        "r", (0, *CLEAR), (.15, *KNOB), (.42, *KNOB), (.5, *REACH), (.68, "hold"),
    ).fingers("r", (0, "open"), (.06, "open"), (.15, "bolt"), (.42, "bolt"), (.5, "open"), (.56, "open"), (.68, "hold")).pole("r", (0, ELBOW), (.15, ELBOW), (.5, None), (.7667, None)).event("bolt closed", .41)

    draw = Clip("Draw", .4667).gun(
        (0, (-7, -4, -30), (-20, 30, 16)), (.26, (-.5, -.4, -2.5), (-4, 1, 2.5)), (.36, (.3, .1, .6), (1, -1.2, -.4)), (.4667, *ZERO))
    return [hold, fire, cycle, start, one, end, chain("Reload", start, one, one, end), draw]

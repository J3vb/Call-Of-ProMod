"""Gannet. Pump-action trench shotgun: exposed hammer, drilled heat shield, ribbed slide handle.

Proportions follow a public side view of the real Model 1897 trench gun, 997 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.1
EYE = -16
CARRY = (-20, 10, 21)
BONES = {"sight": (0, 0, SIGHT), "bolt": (12, -1, 8), "pump": (39.7, 0, 4.2), "magazine": (14, 0, 3), "trigger": (5, 0, 1.5), "support_l": (39.7, 0, 3.5), "muzzle": (67.2, 0, 7), "round": (8.7, 0, 1.1)}
LOOSE = {"round": (-34.7, 0, -4.25)}


def build(g):
    d = Draft(g, 313, 37)
    stock = d.body([(6, 86, 215, 18.6, 2.6), (12, 84.5, 213.5, 20, 2.5), (60, 80, 196.5, 21, 2.4), (110, 76, 178.5, 20.6, 2.3), (150, 73, 163.5, 19.8, 2.2), (190, 70, 150, 18.8, 2.2), (215, 68.5, 143, 18.2, 2.2),
                    (238, 68, 141.5, 17.6, 2.2), (256, 69, 143, 17, 2.2), (268, 69, 142, 16.6, 2.2), (277, 67.5, 129, 16.2, 2.2), (290, 65, 113.5, 16, 2.2), (308, 60.5, 102, 15.8, 2.3), (328, 55.5, 96, 15.4, 2.6), (346, 53, 95.5, 14.6, 3)], step=11, soften=1)
    g.cut(stock, d.plate([(-20, 60), (9, 60), (8, 240), (-20, 240)], 100))
    g.add(stock, "oiled", bevel=.05)
    pad = d.body([(4, 86, 215.4, 18.8, 2.6), (9.4, 84.6, 214.4, 20.2, 2.6)], step=4)
    g.add(pad, "soot", bevel=.06)
    for v in (104, 192):
        g.add(g.lathe([(d.X(3.2), .4), (d.X(8), .4)], (0, 0, d.Z(v)), 16), "worn", bevel=.02)
    # Receiver: high rounded back, port on the right, open underside for the carrier.
    body = d.plate([(341, 95), (342, 57, 2), (351, 46.5, 8), (368, 35, 6), (386, 26.5, 4), (396, 23.6, 3), (484, 22.6, 1), (484, 84, 2), (410, 85, 3), (386, 90, 4), (352, 95.5, 2)], 60)
    g.meet(body, d.body([(338, 24, 97, 14.8, 2.6), (400, 22.8, 97, 15.4, 2.7), (490, 22, 97, 15.4, 2.9)], step=20, n=48))
    g.cut(body, d.plate([(405, 26, 2), (482, 26), (482, 46, 1), (418, 46, 3), (405, 40, 3)], 30, -13))
    g.cut(body, d.plate([(330, 62), (330, 14), (400, 14), (400, 26, 4), (392, 46, 4), (372, 52, 3), (352, 64)], 12))
    g.cut(body, d.box(400, 470, 78, 100, -10, 10))
    g.add(body, "soot", bevel=.1, segments=3)
    for u, v, r in ((374, 62, .42), (433, 61, .3), (384, 74, .3), (360, 54, .26), (465, 74, .26)):
        for s in (-1, 1):
            g.pin(d.X(u), d.Z(v), s, 1.46, r, "worn", slot=r > .4)
    g.add(d.plate([(396, 25, 1), (478, 25, 1), (478, 45, 1), (414, 45, 2), (398, 40, 2)], 20, 0), "worn", "bolt", bevel=.12, segments=3)
    g.add(d.plate([(420, 32, 1), (474, 32, 1), (474, 37, 1), (420, 37, 1)], 2, -10.6), "worn", "bolt", bevel=.06)
    g.add(d.plate([(402, 80, 1), (468, 80, 1), (468, 84, 1), (404, 86.5, 1)], 18), "worn", bevel=.06)
    # Exposed hammer with a cut spur.
    hammer = d.plate([(374, 58), (372, 46, 4), (358, 41, 3), (348, 44, 1.4), (346, 40.5, 1.4), (355, 34, 4), (370, 29, 5), (383, 26, 3), (390, 30, 3), (391, 58)], 8.4)
    g.add(hammer, "worn", "bolt", bevel=.09, segments=3)
    g.add(d.plate([(347, 41.6), (346.6, 39.6, 1), (355, 33.2, 4), (365, 29.6, 1), (365.4, 32)], 7.4), "knurled", "bolt", bevel=.05)
    # Side walls of the trough step down once.
    for s in (-1, 1):
        g.add(d.plate([(349, 62), (356, 49, 4), (374, 38, 5), (392, 33, 2), (396, 60)], 1.6, 5.8 * s), "soot", bevel=.05)
    # Chamber ring, barrel, magazine tube.
    g.add(d.plate([(480, 24.2, 3), (515, 24.2, 3), (515, 80.5, 3), (480, 80.5, 3)], 27), "soot", bevel=.55, segments=5)
    g.add(d.drill(d.turn([(500, 13), (560, 12.4), (984, 10.8), (985, 10.2)], n=36), 985, 9.2), "soot", bevel=.03)
    g.add(d.turn([(505, 12), (868, 12), (870, 11)], 65, 36), "soot", bevel=.03)
    g.add(d.turn([(868, 12.8), (870, 13.4), (880, 13.4), (882, 11.6), (884, 0)], 65, 36), "worn", bevel=.03)
    # Slide handle with eighteen rings, arms run back to the receiver.
    rows = [(624, 14)]
    for i in range(18):
        u = 628 + i * 9.4
        rows += [(u, 19.4), (u + .8, 20.2), (u + 5.6, 20.2), (u + 6.4, 19.4), (u + 6.9, 17.6), (u + 8.8, 17.6)]
    rows += [(797, 19), (798.4, 14)]
    handle = d.turn(rows, 65, 36)
    g.cut(handle, d.turn([(610, 12.2), (810, 12.2)], 65, 28))
    g.add(handle, "oiled", "pump", bevel=0)
    for u0, u1 in ((618, 626), (797, 803)):
        ring = d.turn([(u0, 15.8), (u1, 15.8)], 65, 32)
        g.cut(ring, d.turn([(u0 - 4, 12.2), (u1 + 4, 12.2)], 65, 28))
        g.add(ring, "soot", "pump", bevel=.06)
    g.add(d.plate([(470, 62, 1), (622, 60, 1), (622, 70, 1), (470, 70, 1)], 2.6, 13.6), "soot", "pump", bevel=.06)
    # Heat shield: half pipe with rows of round holes.
    shield = d.turn([(547, 17.6), (920, 17.6)], n=48)
    g.cut(shield, d.turn([(540, 16.2), (930, 16.2)], n=48), d.box(540, 930, 38, 70, -30, 30))
    holes = [g.move(g.rod((0, 0, 1.2), (0, 0, 2.4), .31, 10), (d.X(566 + i * 15.8 + (j % 2) * 7.9), 0, 7), (a, 0, 0))
             for j, a in enumerate((-62, -31, 0, 31, 62)) for i in range(22 - j % 2)]
    g.cut(shield, *[merged(g, holes[k::4]) for k in range(4)])
    g.add(shield, "soot", bevel=0)
    for u in (562, 700, 838):
        band = d.turn([(u, 18.6), (u + 11, 18.6)], n=44)
        g.cut(band, d.turn([(u - 4, 17.3), (u + 14, 17.3)], n=44), d.box(u - 4, u + 14, 45, 70, -30, 30))
        g.add(band, "soot", bevel=.04)
        for s in (-1, 1):
            g.pin(d.X(u + 5.5), d.Z(43), s, 1.8, .24, "worn", slot=True)
    # Bayonet lug assembly under the muzzle.
    lug = d.plate([(853, 30, 2), (924, 30, 2), (926, 46, 4), (962, 50, 3), (984, 54, 2), (984, 62, 2), (960, 64, 4), (930, 66, 5), (905, 84, 6), (880, 86, 5), (858, 84, 4)], 27)
    g.cut(lug, d.turn([(840, 17.4), (1000, 17.4)], n=36), d.box(840, 1000, 0, 37, -40, 40), d.turn([(840, 12), (884, 12)], 65, 28))
    for s in (-1, 1):
        g.cut(lug, d.plate([(938, 40), (1000, 40), (1000, 80), (934, 80)], 10, 11 * s))
    g.add(lug, "soot", bevel=.12, segments=3)
    for u in (872, 908):
        for s in (-1, 1):
            g.pin(d.X(u), d.Z(47), s, 1.34, .4, "worn", slot=True)
    collar = d.turn([(924, 14.4), (926, 15), (936, 15), (938, 14.4)], n=36)
    g.cut(collar, d.turn([(910, 10.8), (950, 10.8)], n=32))
    g.add(collar, "soot", bevel=.04)
    g.add(g.lathe([(-.87, .2), (0, .2), (.12, .26), (.26, .24), (.36, .12), (.39, 0)], (d.X(966), 0, SIGHT - .39), 18, (0, -90, 0)), "brass", bevel=0)
    # Notch at the back of the barrel.
    rear = d.plate([(486, 26), (487, 15.8, 1), (497, 15.8, 1), (502, 26)], 13)
    g.cut(rear, g.box((d.X(492), 0, d.Z(15.9)), (3, .4, .5)))
    g.add(rear, "soot", bevel=.05)
    g.add(g.bar(d.L((934, 62), (930, 74, 4), (944, 82, 5), (954, 74, 4), (950, 60)), 2.6, .28), "soot", bevel=.07)
    # Guard, trigger, swivel.
    g.add(d.plate([(336, 92), (412, 82), (412, 88, 2), (384, 92.6, 3), (336, 97, 2)], 15), "soot", bevel=.08)
    g.add(g.bar(d.L((343, 93), (341, 106, 7), (350, 117.5, 10), (368, 120, 12), (384, 114, 10), (391, 102, 8), (390, 88)), 1.3, .28), "soot", bevel=.08)
    g.add(g.bar(d.L((367, 88), (362, 98, 10), (358, 107, 8), (362, 114)), .7, .34), "worn", "trigger", bevel=.08, segments=3)
    g.add(d.plate([(74, 186), (94, 180), (94, 186, 2), (76, 194, 2)], 9), "soot", bevel=.07)
    g.add(g.bar(d.L((78, 188), (79, 202, 5), (96, 198, 5), (92, 182)), 3, .26), "soot", bevel=.07)
    # One shell just below the loading gate.
    g.add(d.turn([(400, 0), (400, 10.4), (400.4, 11), (401.8, 11), (402.2, 10.35), (416, 10.35), (416.4, 0)], 96, 32), "cartridge", "round", bevel=0)
    g.add(d.turn([(416, 0), (416, 10.1), (463, 10.1), (465, 9.4), (464, 8.2), (463.4, 0)], 96, 32), "hull", "round", bevel=0)


def merged(g, objects):
    """One cutter from loose solids that do not touch."""
    import bmesh
    import bpy
    bm = bmesh.new()
    for obj in objects:
        bm.from_mesh(obj.data)
        bpy.data.objects.remove(obj)
    mesh = bpy.data.meshes.new("cutter")
    bm.to_mesh(mesh)
    bm.free()
    out = bpy.data.objects.new("cutter", mesh)
    bpy.context.collection.objects.link(out)
    return out

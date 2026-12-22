"""Pelican. Shoulder rocket launcher: long camouflaged tube, blast shield with a window, wire guards.

Proportions follow a public side view of the real RPzB 54, 1640 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 14.6
SIDE = 11.5
EYE = -52
CARRY = (-60, 17, 24)
BONES = {"sight": (0, SIDE, SIGHT), "bolt": (-3, 0, 2), "magazine": (-60, 0, 7), "trigger": (4, 0, 1), "support_l": (31, 0, -1), "muzzle": (90, 0, 7)}


def wire(g, points, r, finish="gunblue", bone="root"):
    """Bent round wire through 3D points."""
    for a, b in zip(points, points[1:]):
        g.add(g.rod(a, b, r, 12), finish, bone, bevel=0)
    for p in points[1:-1]:
        g.add(g.lathe([(-r, 0), (-r * .7, r * .71), (0, r), (r * .7, r * .71), (r, 0)], p, 12), finish, bone, bevel=0)


def build(g):
    d = Draft(g, 700, 0)
    tube = d.turn([(56, 46.6), (57, 47.4), (1588, 47.4), (1589, 46.6)], n=56)
    g.cut(tube, d.turn([(40, 44.4), (1610, 44.4)], n=48))
    g.add(tube, "sheet", bevel=.03)
    for u0, u1 in ((56, 70), (500, 520), (1210, 1226), (1572, 1589)):
        band = d.turn([(u0, 49.6), (u1, 49.6)], n=52)
        g.cut(band, d.turn([(u0 - 5, 47), (u1 + 5, 47)], n=48))
        g.add(band, "sheet", bevel=.05)
    # Wire hoops guard both ends.
    from math import cos, radians, sin
    for u, out, step in ((56, -52, 1), (1589, 58, -1)):
        x, tip = d.X(u), d.X(u + out)
        hoop = [(tip, 6.4 * cos(radians(i * 15)), 7 + 6.4 * sin(radians(i * 15))) for i in range(25)]
        wire(g, hoop, .3)
        for a in (45, 135, 225, 315):
            c, s = cos(radians(a)), sin(radians(a))
            wire(g, [(x + step * 5, 4.95 * c, 7 + 4.95 * s), (x, 4.95 * c, 7 + 4.95 * s), (tip, 6.4 * c, 7 + 6.4 * s)], .3)
            g.add(g.move(g.box((x + step * 2.6, 0, 5.1), (3.6, 1.3, .3)), (0, 0, 7), (a - 90, 0, 0)), "sheet", bevel=.08)
    # Rear catch and contact box.
    g.add(d.box(70, 128, -66, -44, -11, 11), "sheet", bevel=.16, segments=3)
    g.add(d.plate([(60, -60, 3), (82, -74, 5), (120, -74, 4), (124, -64, 3), (90, -64, 4), (66, -48, 3)], 8), "gunblue", bevel=.1)
    g.add(g.bar(d.L((146, 44), (146, 104, 5), (186, 104, 5), (186, 44)), 2.6, .5), "sheet", bevel=.1)
    # Blast shield: curved sheet, wide on the left of the tube.
    outline = [(-13.5, -13, 4), (-13.5, 16, 5), (-8, 26, 5), (20, 28.5, 5), (29.5, 23, 5), (29.5, -9, 6), (22, -17.5, 5), (-7, -18, 5)]
    shield = g.extrude([(y, z) if r is None else (y, z, r) for y, z, r in outline], d.X(436), d.X(439), "x")
    window = lambda k: g.extrude([(SIDE - 4.6 - k, SIGHT - 4.2 - k, .6), (SIDE + 4.6 + k, SIGHT - 4.2 - k, .6), (SIDE + 4.6 + k, SIGHT + 4.2 + k, .6), (SIDE - 4.6 - k, SIGHT + 4.2 + k, .6)], d.X(420), d.X(450), "x")
    g.cut(shield, window(0), d.turn([(400, 47), (470, 47)], n=48))
    rim = g.extrude([(y, z, r) for y, z, r in outline], d.X(431), d.X(439), "x")
    g.cut(rim, g.extrude([(8 + (y - 8) * .972, 5 + (z - 5) * .966, r) for y, z, r in outline], d.X(420), d.X(450), "x"))
    g.join(shield, rim)
    g.add(shield, "sheet", bevel=.1, segments=3)
    frame = window(1.1)
    g.meet(frame, d.box(430, 446, -200, 200, -200, 400))
    g.cut(frame, window(0))
    g.add(frame, "redlead", bevel=.12, segments=3)
    # Shield clamp, ribs and bolts.
    clamp = d.turn([(424, 55), (450, 55)], n=52)
    g.cut(clamp, d.turn([(400, 47), (470, 47)], n=48))
    g.add(clamp, "sheet", bevel=.12, segments=3)
    g.add(d.box(420, 454, -70, -50, -14, 14), "gunblue", bevel=.12)
    for y, z in ((-9, 18), (4, 24), (24, 24), (25, -8), (-9, -11), (19, 6), (4, -12)):
        g.add(g.rod((d.X(433), y, z), (d.X(441.5), y, z), .7, 20), "sheet", bevel=.12, segments=3)
    for y in (3.2, 21):
        g.add(g.box((d.X(434.6), y, SIGHT + .5), (.5, .9, 17)), "sheet", bevel=.12, segments=3)
    # Shoulder rest and firing grip under the tube.
    g.add(g.bar(d.L((534, 44), (534, 186, 9), (748, 186, 9), (748, 160)), 3.4, .55), "sheet", bevel=.12, segments=3)
    g.add(g.bar(d.L((534, 60), (560, 60, 5), (640, 60)), 3.0, .5), "sheet", bevel=.1)
    g.add(d.box(530, 1140, 45, 56, -13, 13), "sheet", bevel=.14, segments=3)
    grip = d.plate([(668, 54), (712, 54), (706, 84, 8), (688, 128, 8), (682, 146, 6), (644, 134, 7), (650, 112, 10), (664, 82, 9)], 27)
    g.add(grip, "sheet", bevel=.42, segments=5)
    g.add(g.bar(d.L((704, 60), (742, 150, 5), (748, 186)), 2.6, .3), "sheet", bevel=.08)
    g.add(g.bar(d.L((738, 56), (728, 78, 9), (727, 94, 9), (736, 108)), .95, .5), "gunblue", "trigger", bevel=.11, segments=3)
    g.add(g.bar(d.L((680, 140), (712, 158, 8), (800, 164, 8), (822, 156, 5), (816, 54)), 2.2, .3), "sheet", bevel=.08)
    g.add(d.box(818, 886, 54, 86, -16, 16), "sheet", bevel=.22, segments=4)
    # Front hand grip.
    g.add(g.bar(d.L((968, 54), (1000, 92, 9), (1040, 170, 9), (1062, 170, 6), (1058, 54)), 2.4, .5), "sheet", bevel=.12, segments=3)
    wood = g.lathe([(-4.4, 1.1), (-4, 1.5), (0, 1.75), (4, 1.5), (4.4, 1.1)], n=28)
    g.add(g.move(wood, (d.X(1060), 0, d.Z(114)), (0, 88, 0)), "oiled", bevel=0)
    # Cable along the tube and a leather sling on the right.
    wire(g, [(d.X(886), 1.2, 1.4), (d.X(1150), 2.6, 2.1), (d.X(1400), 4.2, 3.6), (d.X(1560), 4.7, 5.6), (d.X(1584), 4.9, 7)], .22, "rubber")
    sling = [(560, -4.9, 6.6), (640, -6.0, 2.0), (760, -6.8, -2.6), (900, -7.0, -4.4), (1040, -6.8, -2.8), (1160, -6.0, 1.8), (1216, -5.0, 6.4)]
    path = d.curve(*sling, count=5)
    verts, faces = [], []
    for u, y, z in path:
        for dy, dz in ((0, 1.3), (.28, 1.3), (.28, -1.3), (0, -1.3)):
            verts.append((d.X(u), y - dy, z + dz))
    n = len(path)
    for i in range(n - 1):
        faces += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
    faces += [(0, 1, 2, 3), tuple(4 * n - 4 + k for k in range(4))]
    g.add(g._solid(verts, faces), "umber", bevel=.05)
    # Front sight: ladder frame on an arm to the left, in line with the window.
    x = d.X(1540)
    g.add(g.box((x, 7.0, 10.2), (1.2, 5.6, .6)), "sheet", bevel=.1)
    ladder = g.extrude([(SIDE - 2.6, 9.6, .2), (SIDE + 2.6, 9.6, .2), (SIDE + 1.5, 18.2, .3), (SIDE - 1.5, 18.2, .3)], x - .25, x + .25, "x")
    g.cut(ladder, *[g.box((x, SIDE, z), (2, w, 1.7)) for z, w in ((11.4, 3.7), (13.7, 3.1), (16.2, 2.4))])
    g.add(ladder, "straw", bevel=.06)

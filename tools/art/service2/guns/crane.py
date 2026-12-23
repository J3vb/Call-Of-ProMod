"""Crane. Light machine gun: curved top magazine, sights offset to the left, folding carrying handle.

Proportions follow a public side view of the real Bren Mk II, 1156 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIDE = 2.6
SIGHT = 12.0
EYE = -22
CARRY = (-28, 13, 25)
BONES = {"sight": (0, SIDE, SIGHT), "bolt": (9, -1, 5), "magazine": (13, 0, 10), "trigger": (5.2, 0, 1), "support_l": (45, 0, 3), "muzzle": (81.8, 0, 7)}


def build(g):
    d = Draft(g, 338, 219.5)
    # Butt: deep comb, steel plate, side bar.
    stock = d.body([(2, 206, 336, 19, 3), (8, 204, 338.5, 21, 3), (40, 203, 331, 22.5, 2.8), (80, 204, 318.5, 22.5, 2.6), (112, 208, 309, 22, 2.5), (125, 213, 304.5, 21.6, 2.5),
                    (142, 222, 298, 21, 2.5), (160, 226, 292, 20.4, 2.5), (185, 225, 286, 19.6, 2.6), (220, 223, 280.5, 19, 2.8), (254, 222, 279.5, 18.6, 3)], step=12, soften=1)
    for s in (-1, 1):
        g.cut(stock, d.slot(142, 270, 239.5, 254.5, 18.6 * s, 30 * s))
    g.add(stock, "oiled", bevel=.05)
    g.add(d.body([(-.5, 206, 336, 18, 3), (3.4, 203.5, 338.5, 20.6, 3)], step=4), "phosphate", bevel=.05)
    for s in (-1, 1):
        g.add(d.slot(143, 256, 240, 254, 14 * s, 19.8 * s), "worn", bevel=.08, segments=3)
        g.add(d.plate([(74, 256, 8), (92, 250, 8), (105, 262, 9), (103, 286, 9), (90, 290, 6), (76, 272, 8)], 2, 22.4 * s), "phosphate", bevel=.07)
        for u, v in ((80, 262), (97, 266)):
            g.pin(d.X(u), d.Z(v), s, 2.34, .3, "worn", slot=True)
        loop = d.plate([(88, 252, 7), (105, 252, 7), (99, 288, 7), (82, 288, 7)], 3, 25.6 * s)
        g.cut(loop, d.plate([(92, 256, 4), (101, 256, 4), (95.5, 284, 4), (86.5, 284, 4)], 9, 25.6 * s))
        g.add(loop, "worn", bevel=.08, segments=1)
    # Upper receiver: stepped top, long side groove.
    body = d.plate([(251, 206, 3), (286, 206, 5), (293, 199, 2), (388, 199), (389, 192, 1), (409, 191.5, 1), (412, 180, 2), (548, 192, 2), (548, 243), (251, 243)], 44)
    g.meet(body, g.extrude([(-1.55, d.Z(178)), (1.55, d.Z(178)), (1.95, d.Z(195), .3), (2.2, d.Z(203), .3), (2.2, d.Z(250)), (-2.2, d.Z(250)), (-2.2, d.Z(203), .3), (-1.95, d.Z(195), .3)], -12, 24, "x"))
    g.cut(body, d.box(424, 512, 160, 215, -13, 13))
    g.add(body, "phosphate", bevel=.08)
    low = d.plate([(250, 239), (800, 239, 2), (800, 266, 3), (770, 268, 2), (770, 278, 2), (262, 279.5, 3), (250, 276, 2)], 35)
    for s in (-1, 1):
        g.cut(low, d.slot(284, 446, 244, 258, 15.4 * s, 30 * s), d.slot(625, 704, 244, 256, 15.8 * s, 30 * s))
        g.cut(low, d.box(250, 780, 266.5, 268, 16.6 * s, 30 * s))
    g.add(low, "phosphate", bevel=.07)
    for s in (-1, 1):
        for i in range(6):
            for v in (249, 255):
                g.add(d.cross(746 + i * 5.4, v, 17 * s, 17.56 * s, 1.5, 10), "void", bevel=0)
        g.add(d.slot(289, 425, 245.5, 256, 13 * s, 17.4 * s), "worn", bevel=.08)
        g.add(d.plate([(252, 222, 1), (268, 222, 1), (270, 238, 3), (285, 240, 2), (282, 257, 3), (270, 258), (270, 264, 2), (252, 264, 2)], 4, 21.4 * s), "phosphate", bevel=.08)
        g.pin(d.X(264), d.Z(217), s, 2.18, .42, "worn")
        for u, v, r in ((352, 268, .26), (374, 269.5, .34), (389, 277, .24)):
            g.pin(d.X(u), d.Z(v), s, 1.75, r, "worn")
        # Barrel nut shroud that slopes to the gas tube.
        g.add(d.plate([(536, 211), (545, 214), (592, 214, 2), (598, 230, 8), (614, 242, 3), (614, 250, 1), (545, 250), (545, 238), (536, 236)], 6, 18 * s), "phosphate", bevel=.08)
    # Cocking handle, folded on the right.
    g.add(d.plate([(414, 244, 1), (432, 244, 1), (440, 246, 1), (440, 257, 1), (414, 257, 1)], 7, -20), "worn", "bolt", bevel=.09)
    g.add(d.cross(436, 251.5, -40, -20, 4.2, 24), "worn", "bolt", bevel=.12, segments=3)
    # Pistol grip, guard, trigger.
    grip = [g.pill(d.Z(v), d.X((a + b) / 2), 0, (b - a) / 20, w / 10, 2.7, 32) for v, a, b, w in
            ((380.5, 311, 358, 13), (376, 306, 361, 15), (366, 305, 361.5, 15.8), (340, 312.5, 362, 15.4), (322, 317, 364, 15), (306, 318, 369, 14.8), (296, 313, 368, 14.8), (286, 306, 356, 14.8), (278, 300, 348, 14.4))]
    g.add(g.loft(grip, "z"), "oiled", bevel=0)
    frame = d.plate([(300, 276), (424, 276), (418, 280, 5), (413, 294, 6), (412, 306, 12), (400, 319, 14), (382, 319, 10), (364, 312, 4), (368, 299, 3), (360, 287, 4), (344, 281, 3), (303, 280)], 20)
    g.cut(frame, d.plate([(368, 289, 7), (384, 286.5, 10), (404, 287, 11), (410, 302, 12), (398, 316, 13), (380, 315.5, 12), (367.5, 303, 10)], 60))
    g.add(frame, "phosphate", bevel=.08)
    g.add(g.bar(d.L((392, 282), (385, 296, 12), (388, 306, 9), (396, 312)), .8, .4), "worn", "trigger", bevel=.09, segments=3)
    g.add(d.plate([(546, 277), (562, 277), (562, 300, 7), (546, 300, 7)], 11), "phosphate", bevel=.09)
    # Magazine catch with its serrated tail, then the curved magazine.
    g.add(d.plate([(500, 186), (550, 190), (566, 190), (640, 205), (640, 208, 1), (560, 200), (500, 198)], 24), "phosphate", bevel=.06)
    g.add(d.plate([(556, 194), (563, 184, 3), (572, 192)], 24), "phosphate", bevel=.1)
    for i in range(5):
        g.add(d.cross(583 + i * 11.5, 196 + i * 2.2, -11, 11, 3.6, 16), "phosphate", bevel=.05)
    outer = Draft.curve((420, 196), (419.5, 176), (423, 139), (437, 95), (460, 51), (487, 16), (506, 1), count=2)
    inner = Draft.curve((511, 196), (510.5, 180), (516, 143), (528, 118), (542, 96), (555, 80), (568, 67), count=2)
    g.add(d.plate([*outer, (521, 1.5), *reversed(inner)], 22), "phosphate", "magazine", bevel=.12)
    mix = lambda t: [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(outer, inner)][2:]
    for s in (-1, 1):
        for a, b in ((-.01, .16), (.68, 1.0)):
            g.add(d.plate([*mix(a), *reversed(mix(b))], 2.6, 11.4 * s), "phosphate", "magazine", bevel=.07, segments=1)
        g.add(d.plate([*mix(.20), *reversed(mix(.235))], 1.6, 11.2 * s), "phosphate", "magazine", bevel=.04)
    g.add(d.plate([(505, -1.5, 1), (522, -1, 1), (571, 67, 1), (567, 70, 1), (520, 3)], 26), "phosphate", "magazine", bevel=.06)
    # Rear sight: ring aperture on the left and the tall drum ladder behind it.
    side = SIDE * 10
    g.add(d.plate([(390, 196), (391, 189, 3), (404, 184, 4), (418, 184, 2), (420, 196)], 12, side), "phosphate", bevel=.09)
    g.add(d.cross(411, 185, side - 8.5, side + 8.5, 3.4, 20), "worn", bevel=.06)
    ring = d.turn([(404, 5.4), (405, 6), (408, 6), (409, 5.4)], 169.5, 36, side)
    g.join(ring, d.plate([(404.5, 173), (408.5, 173), (412, 186), (408, 186)], 5, side))
    g.cut(ring, d.turn([(390, 4), (420, 4)], 169.5, 28, side))
    g.add(ring, "worn", bevel=.05)
    g.add(d.plate([(290, 204), (292, 195, 2), (312, 194, 3), (316, 204)], 40), "phosphate", bevel=.08)
    for s in (-1, 1):
        g.add(d.plate([(293, 200), (294, 187, 5), (306, 187, 5), (308, 200)], 4, 15.5 * s), "phosphate", bevel=.07)
    g.add(d.cross(301, 193, -20, 20, 2.6, 20), "worn", bevel=.05)
    ladder = d.plate([(297.5, 124), (305, 124), (306, 196, 2), (297, 196, 2)], 24)
    g.cut(ladder, d.box(280, 320, 134, 178, -5, 5))
    g.add(ladder, "phosphate", bevel=.07)
    g.add(g.rod((d.X(301.5), 0, d.Z(180)), (d.X(301.5), 0, d.Z(128)), .22, 14), "worn", bevel=0)
    for s in (-1, 1):
        for i in range(8):
            g.add(d.box(296.3, 297.6, 136 + i * 6.4, 136.9 + i * 6.4, 6.4 * s, 10.6 * s), "worn", bevel=0)
    g.add(d.plate([(294, 170, 1), (309, 170, 1), (309, 178, 1), (294, 178, 1)], 17), "worn", bevel=.07)
    g.add(d.plate([(294, 120, 1), (312, 120, 1), (312, 126, 1), (294, 126, 1)], 22), "phosphate", bevel=.07)
    g.add(g.rod((d.X(303), 0, d.Z(121)), (d.X(303), 0, d.Z(113)), .74, 24), "worn", bevel=.08)
    # Barrel, its nut, carrying handle, gas block and flash cone.
    barrel = d.turn([(540, 17.5), (582, 17.5), (585, 14.6), (590, 14.6), (592, 13.8), (640, 13.6), (795, 13.6), (800, 11.5), (882, 11.5), (1070, 10), (1092, 10), (1156, 16)], n=36)
    g.add(d.drill(barrel, 1156, 9, depth=26), "phosphate", bevel=.03)
    g.add(d.turn([(882, 13), (883, 14), (917, 14), (918, 13)], n=36), "worn", bevel=.03)
    gas = d.plate([(884, 226), (917, 226), (917, 256, 13), (884, 256, 13)], 20)
    g.add(gas, "worn", bevel=.1)
    for s in (-1, 1):
        g.add(d.slot(890, 911, 246.5, 251.5, 9 * s, 13.6 * s), "worn", bevel=.08)
    g.add(d.turn([(798, 11), (826, 11), (827, 14), (836, 14), (837, 9), (848, 9), (849, 14), (876, 14), (878, 9), (886, 9)], 252, 28), "phosphate", bevel=.04)
    g.add(d.turn([(833, 27), (835.5, 28), (838, 27)], 238, 36), "phosphate", bevel=.04)
    turned = lambda o: g.move(g.move(o, (0, 0, -7)), (0, 0, 7), (-52, 0, 0))
    clamp = d.turn([(697, 15.4), (698, 16), (735, 16), (736, 15.4)], n=36)
    g.join(clamp, turned(d.plate([(697, 212), (735, 212), (735, 203, 2), (704, 174, 4), (686, 151, 4), (677, 156, 3), (694, 184, 6)], 9)))
    g.add(clamp, "phosphate", bevel=.07)
    a, b = Vector3(d, 572, 128), Vector3(d, 676, 158)
    grip = g.lathe([(0, 1.2), (.25, 1.35), (.7, 1.35), (.95, 1.05), (3, 1.3), (5.5, 1.35), (7.6, 1.05), (8.7, 1.0), (9.6, 1.65), (10.3, 1.7), (10.8, 1.3)], n=32)
    grip.data.transform(aim(a, b))
    g.add(turned(grip), "oiled", bevel=.02)
    for x0, x1, r in ((-.18, .1, 1.3), (10.7, 11.2, 1.15)):
        cap = g.lathe([(x0, r * .85), (x0 + .06, r), (x1, r)], n=28)
        cap.data.transform(aim(a, b))
        g.add(turned(cap), "phosphate", bevel=.02)
    # Front sight, offset with its two ears.
    foot = d.turn([(1069, 11.6), (1070, 12.4), (1091, 12.4), (1092, 11.6)], n=32)
    g.join(foot, d.g.extrude([(.2, d.Z(214)), (1.6, d.Z(196)), (3.6, d.Z(196)), (3.6, d.Z(204)), (1.1, d.Z(222))], d.X(1070), d.X(1091), "x"))
    g.add(foot, "phosphate", bevel=.07)
    for s in (-1, 1):
        ear = d.plate([(1070, 199), (1070, 166, 3), (1088, 166, 3), (1091, 180), (1091, 199)], 2, side + 7.6 * s)
        g.cut(ear, d.cross(1081, 178, side - 20, side + 20, 2.6, 16))
        g.add(ear, "phosphate", bevel=.05)
    g.add(d.plate([(1077, 198), (1078, 170), (1082, 170), (1084, 198)], 2, side), "black", bevel=.02)
    # Bipod head and folded legs under the gas tube.
    g.add(d.plate([(853, 262), (878, 262), (884, 282, 5), (880, 292, 5), (858, 292, 5), (853, 282, 5)], 19), "phosphate", bevel=.1)
    g.add(d.cross(868, 282, -13, 13, 4.4, 24), "worn", bevel=.05)
    for s in (-1, 1):
        g.add(g.rod((d.X(866), s * 1.35, d.Z(286)), (d.X(640), s * 1.5, d.Z(292)), .72, 20, .56), "phosphate", bevel=.05)
        g.add(d.turn([(815, 8.6), (832, 8.6)], 287.2, 20, 13.8 * s), "phosphate", bevel=.05)
        g.add(d.plate([(634, 280, 3), (642, 280, 2), (644, 306, 3), (636, 308, 4)], 13, 15 * s), "phosphate", bevel=.12, segments=3)


def Vector3(d, u, v):
    from mathutils import Vector
    return Vector((d.X(u), 0, d.Z(v)))


def aim(a, b):
    from mathutils import Matrix
    return Matrix.Translation(a) @ (b - a).to_track_quat('X', 'Z').to_matrix().to_4x4()

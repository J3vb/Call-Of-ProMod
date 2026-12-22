"""Shrike exterior art in the Field coordinate system. Run through deliver.py."""

from math import cos, sin, tau

import numpy as np
from mathutils import Vector

from geometry import Geometry, _bands

MUZZLE = (35, 0, 7)
SIDES = (-1, 1)
# Tinted Field swatches. Keep a single shader and the existing three maps.
COAT = {
    "lagoon": ("tan", (.12, .45, .68)),
    "ash": ("tan", (.38, .56, .64)),
    "enamel": ("edge", (.18, .32, .40)),
    "tangerine": ("brass", (1, .31, .07)),
    "soot": ("rubber", (.32, .35, .39)),
    "slate": ("polymer", (.63, .82, .94)),
    "chalk": ("edge", (.94, 1, .89)),
}


class Finish(Geometry):
    def __init__(self):
        super().__init__()
        self.tints = []

    def mesh(self, mat, verts, faces, smooth=False, ring_size=None):
        tile, tint = COAT.get(mat, (mat, (1, 1, 1)))
        verts = list(verts)
        self.tints.extend([(*tint, 1)] * len(verts))
        super().mesh(tile, verts, faces, smooth, ring_size)

    def bind(self, rig, material):
        return self.wrap("Shrike", "SKM_Shrike", rig, material)

    def wrap(self, group, name, rig, material):
        obj = super().bind(group, name, rig, material)
        mesh = obj.data
        layer = mesh.color_attributes.new(name="FieldWear", type='FLOAT_COLOR', domain='CORNER')
        indices = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", indices)
        colors = np.array(self.tints, dtype=np.float32)[indices]
        layer.data.foreach_set("color", colors.ravel())
        return obj

    def panel(self, mat, points, width, y=0, lip=0, axis=1):
        """Extrude a graphic contour. Inset the end faces along corner bisectors."""
        half = width * .5
        profile = [(half, 0), (-half, 0)]
        if lip:
            profile = [(half, lip), (half - lip, 0), (lip - half, 0), (-half, lip)]
        p = list(map(Vector, points))
        sign = 1 if sum(a.x * b.y - a.y * b.x for a, b in zip(p, p[1:] + p[:1])) > 0 else -1
        offsets = []
        for i, point in enumerate(p):
            a = (point - p[i - 1]).normalized()
            b = (p[(i + 1) % len(p)] - point).normalized()
            offsets.append(sign * Vector((-a.y - b.y, a.x + b.x)) / max(.45, 1 + a.dot(b)))
        verts = []
        for depth, inset in profile:
            for pt, offset in zip(p, offsets):
                v = list(pt + inset * offset)
                v.insert(axis, y + depth)
                verts.append(v)
        self.mesh(mat, verts, _bands(len(profile), len(p)))

    def stud(self, x, y, z, r=.29):
        side = 1 if y > 0 else -1
        for mat, start, end, size, n in (
                ("soot", -.08, .045, 1.16, 12), ("steel", .025, .09, 1, 12),
                ("soot", .082, .102, .52, 6)):
            self.rod(mat, (x, y + start * side, z), (x, y + end * side, z), r * size, n=n)
        self.rod("black", (x, y + .099 * side, z), (x, y + .111 * side, z), .36 * r, n=6)


def stock(g):
    # A cantilevered comb. The narrow, undercut heel leaves daylight below.
    g.panel("slate", [(-26, 7.6), (-23, 8.15), (-20, 7.8), (-15, 5.2),
                      (-5, 5.1), (-5, 3.95), (-19, 3.3), (-21.6, 2.1),
                      (-23.1, -2.05), (-25.5, -2.95)], 3.46, lip=.24)
    g.panel("rubber", [(-27, 7), (-26.5, 7.86), (-24.96, 7.7),
                       (-24.74, 3), (-24.96, -2.97), (-26.7, -3.2),
                       (-26.45, 2.66)], 4.12, lip=.21)
    for i in range(12):
        z = -2.62 + i * .835
        x = -26.39 - abs(z - 2.66) * (.129 if z > 2.66 else .045)
        g.box("slate", (x, 0, z), (.48, 3.54, .38), .088)
    g.panel("lagoon", [(-24.6, 7.8), (-22.94, 8.54), (-10.72, 8.54), (-8.88, 7.43),
                       (-9.53, 5.36), (-19.6, 5.26), (-23.42, 3.04), (-24.6, 3.29)],
            4.1, lip=.24)
    g.panel("polymer", [(-24.7, 7.92), (-22.83, 8.87), (-12, 8.87),
                        (-10.1, 8.18), (-10.32, 7.61), (-24.66, 7.45)], 4.36, lip=.21)
    g.box("slate", (-17.4, 0, 8.86), (10.45, 3.78, .23), .1)
    g.box("soot", (-17.4, 0, 8.97), (9.94, 2.36, .061), .024)
    for i in range(12):
        for s in SIDES:
            g.box("rubber", (-21.66 + .766 * i, .55 * s, 9.02), (.45, 1.12, .109),
                  .053, rot=(0, 0, 19 * s))
    g.box("slate", (-13.36, 0, 5.19), (7.23, 2.97, .68), .14)
    g.box("steel", (-8.23, 0, 6.43), (7.5, 3.47, 2.69), .36)
    g.box("black", (-6.89, 0, 6.04), (2.92, 4.3, 5), .55)
    g.box("enamel", (-7.16, 0, 8.47), (1.21, 3.32, .25), .114)
    for i in range(7):
        g.box("black", (-7.14, -.96 + .32 * i, 8.59), (.88, .16, .089), .04)
    g.box("enamel", (-7.68, 0, 6.03), (.58, 4.49, 4.59), .19)
    for s in SIDES:
        g.panel("soot", [(-22.8, 6.83), (-11.6, 6.83), (-12.5, 5.98),
                         (-21.19, 5.98)], .16, 2.07 * s, .05)
        for i in range(6):
            g.box("slate", (-13.9 - .9 * i, 2.15 * s, 6.41), (.25, .085, .76),
                  rot=(0, 39, 0))
        g.panel("ash", [(-24.66, 2.93), (-21.32, 4.9), (-22.98, .28),
                        (-24.45, -.62)], .26, 1.81 * s, .095)
        g.stud(-23.56, 1.94 * s, 1.52, .43)
        g.stud(-6.19, 2.15 * s, 6.68, .37)
        g.box("tangerine", (-19.92, 2.15 * s, 6.41), (1.32, .095, .48), .04)
        for i in range(3):
            g.box("rubber", (-22.11 + .57 * i, 2.07 * s, 8.13), (.23, .28, .74),
                  .06, rot=(0, 18, 0))


def handle(g):
    g.loft("rubber", "z", [
        (-7.9, -2.11, 0, 1.66, 1.38), (-7.5, -2.17, 0, 2.28, 1.68),
        (-6.84, -2.02, 0, 2.19, 1.64), (-6.13, -1.7, 0, 1.97, 1.54),
        (-2.72, -.85, 0, 2.17, 1.75), (.5, .15, 0, 2.06, 1.49),
        (2, -.22, 0, 2.65, 1.78), (3.3, -.48, 0, 2.9, 1.86)], power=.63)
    g.panel("slate", [(-4.5, -7.95), (-4.2, -6.79), (.23, -6.6),
                      (.12, -7.95)], 3.65, lip=.26)
    for s in SIDES:
        g.panel("polymer", [(-2.87, -5.97), (-.93, .77), (.55, 1.32),
                            (.89, .64), (-1.09, -6.32)], .32, s * 1.53, .13)
        for i in range(9):
            g.box("black", (-1.91 + .21 * i, s * 1.69, -5.48 + i * .67), (1.58, .12, .28),
                  .05, rot=(0, -16, 0))
    g.panel("black", [(1.58, -.98), (5.49, -.83), (6.28, -.16), (6.72, 3.1),
                      (7.54, 2.83), (6.96, -.53), (5.83, -1.48), (1.58, -1.56)],
            1.58, lip=.12)
    g.part("Shrike", "trigger")
    g.panel("steel", [(3.92, 3.22), (4.38, 1.22), (5.05, .28), (5.57, .17),
                      (5.08, 1.34), (5.24, 3.02)], .92, lip=.11)
    g.part("Shrike", "root")


def magazine(g):
    g.part("Shrike", "magazine")

    def arc(material, left, right, half, top, end, y=0, bevel=.065, n=10):
        # Curved strips share the same graphic sweep, including the molded ribs.
        section = [(left + bevel, -half), (left, -half + bevel), (left, half - bevel),
                   (left + bevel, half), (right - bevel, half), (right, half - bevel),
                   (right, -half + bevel), (right - bevel, -half)]
        verts = []
        for j in range(n + 1):
            t = top + (end - top) * j / n
            for u, v in section:
                angle = t * .584
                verts.append((37 - (26 - u) * cos(angle), y + v, 2.58 - (26 - u) * sin(angle)))
        g.mesh(material, verts, _bands(n + 1, 8), True)

    arc("slate", -3.57, 3.57, 1.74, -.12, 1.06, bevel=.37)
    arc("black", -3.81, 3.81, 1.99, -.08, .17, bevel=.36, n=4)
    arc("enamel", -3.72, 3.72, 1.84, .17, .216, bevel=.27, n=2)
    arc("rubber", -3.83, 3.83, 2.03, .962, 1.09, bevel=.34, n=3)
    arc("steel", -3.89, 3.89, 2.08, 1.032, 1.074, bevel=.38, n=2)
    for s in SIDES:
        arc("soot", -2.72, 2.7, .07, .27, .91, 1.74 * s, .04)
        for i in range(3):
            x = -1.76 + 1.74 * i
            arc("polymer", x - .61, x + .59, .156, .29, .878, 1.85 * s, .098)
        for i in range(5):
            arc("tangerine" if i == 0 else "slate", 2.42, 3.23, .12,
                .326 + i * .11, .38 + i * .11, 1.81 * s, .045, 2)
        arc("tangerine", -2.42, -.14, .09, .978, 1.021, 2.04 * s, .06, 2)
    for i in range(9):
        arc("black", -3.72, -3.46, 1.44, .25 + i * .08, .283 + i * .08, n=2)
    g.part("Shrike", "root")

def housing(g):
    g.panel("slate", [(-5.89, 8.44), (-4.65, 9.02), (14.71, 8.96), (17.08, 7.24),
                      (16.88, 3.28), (15.9, 2.71), (14.81, .77), (7.69, .66),
                      (6.2, 2.43), (-2.97, 2.43), (-5.89, 4)], 4.33, lip=.29)
    g.panel("black", [(-6.07, 8.47), (-3.88, 9.33), (13.94, 9.33), (16.2, 8.3),
                      (16.08, 5.37), (-5.9, 5.36)], 4.74, lip=.26)
    # Continuous convex crown. Two small inlaid tracks converge toward the front.
    g.loft("steel", "x", [
        (-6.22, 0, 7.5, 1.77, .98), (-5.82, 0, 7.64, 2.12, 1.42),
        (-4.27, 0, 7.78, 2.29, 1.83), (11.4, 0, 7.78, 2.29, 1.83),
        (15.22, 0, 7.58, 2.06, 1.57)], n=20, power=.61)
    g.box("slate", (7.9, 0, 9.57), (12.29, 2.83, .51), .21)
    g.box("black", (-3.81, 0, 9.54), (2.24, 2.75, .32), .14)
    for i in range(4):
        g.box("slate", (-4.46 + .399 * i, 0, 9.71), (.2, 2.14, .124), .05)
    g.box("soot", (7.96, 0, 9.82), (11.22, 1.55, .095), .038)
    for i in range(7):
        g.box("black", (3.32 + .75 * i, 0, 9.88), (.52, 1.43, .13), .04)
    for s in SIDES:
        g.box("enamel", (9.07, s * .97, 9.82), (8.81, .12, .063), .018, rot=(0, 0, -s * 2))
        g.panel("lagoon", [(-5.9, 5.72), (-4.44, 5.72), (-1.71, 3.78), (7.26, 3.78),
                           (9.2, 4.9), (15.41, 4.9), (16, 3.53), (14.63, 1.17),
                           (8.15, 1.17), (6.6, 2.65), (-3.31, 2.65), (-5.9, 4.15)],
                .61, 2.19 * s, .106)
        g.panel("ash", [(-5.87, 5.82), (-5.87, 7.78), (-4.99, 8.39), (-1.1, 8.39),
                        (-2.15, 5.82)], .42, s * 2.35, .117)
        g.stud(-4.44, s * 2.57, 7.11, .65)
        g.stud(-2.51, s * 2.49, 3.32)
        g.stud(14.03, s * 2.485, 3.87, .33)
        g.box("soot", (10.91, s * 2.48, 2.49), (4.38, .16, 1.29), .06)
        for i in range(5):
            g.box("steel", (9.46 + .69 * i, s * 2.57, 2.49), (.37, .13, .94),
                  .047, rot=(0, -17, 0))
        g.box("enamel", (3.01, s * 2.2, 4.63), (7.52, .22, .74), .09)
        g.box("black", (11.32, s * 2.41, 1.05), (7.01, .38, .42), .094)
    g.panel("enamel", [(-1.61, 5.77), (-.55, 8.14), (12.29, 8.14),
                       (14.72, 6.7), (14.72, 5.77)], .38, 2.38, .082)
    g.box("soot", (5.82, 2.583, 6.96), (11.82, .13, .99), .04)
    g.box("steel", (5.9, 2.642, 6.94), (11.4, .061, .5), .024)
    g.box("soot", (6.98, -2.37, 6.89), (15.76, .2, 2.26), .09)
    g.part("Shrike", "bolt")
    g.box("steel", (8.33, -2.47, 6.93), (8.42, .25, 1.64), .108)
    for i in range(6):
        g.box("black", (5.01 + .54 * i, -2.6, 6.93), (.22, .095, 1.29),
              .04, rot=(0, 24, 0))
    g.box("black", (3.54, 2.97, 6.95), (2.65, 1.17, .85), .23)
    g.box("slate", (3.28, 3.57, 7), (3.5, 1.27, 1.06), .25)
    for i in range(4):
        g.box("steel", (2.28 + i * .58, 4.16, 7), (.29, .15, .81), .067)
    g.box("tangerine", (3.29, 3.59, 7.53), (1.89, .43, .072), .025)
    g.part("Shrike", "root")


def nose(g):
    g.loft("black", "x", [
        (14.42, 0, 6.58, 2.29, 2.84), (15.37, 0, 6.39, 2.57, 3.28),
        (26.1, 0, 6.39, 2.57, 3.28), (28.61, 0, 6.82, 2.39, 2.83),
        (29.41, 0, 6.91, 2.26, 2.38)], power=.49)
    g.panel("lagoon", [(15.65, 7.72), (16.84, 8.5), (27.87, 8.5), (29.24, 7.49),
                       (29.02, 4.34), (26.11, 2.47), (16.15, 2.47), (15.19, 3.97)],
            5.39, lip=.32)
    g.box("rubber", (21, 0, 2.98), (10.15, 4.81, 1.41), .54)
    for i in range(11):
        g.box("slate", (17.15 + .77 * i, 0, 2.34), (.47, 4.46, .42), .14)
    g.box("slate", (19.9, 0, 9.17), (10.13, 3.94, 1.36), .46)
    for i in range(4):
        g.box("black", (16.61 + i * 1.91, 0, 9.66), (1.19, 3.83, .62), .19)
        g.box("soot", (16.61 + i * 1.91, 0, 9.964), (.58, 2.65, .054), .022)
    for s in SIDES:
        g.panel("soot", [(16.07, 6.17), (17.08, 7.71), (26.14, 7.71), (25.17, 6.17)],
                .19, s * 2.71, .074)
        for i in range(3):
            g.box("enamel", (18.54 + 2.87 * i, s * 2.8, 6.93), (2.23, .12, .57), .052)
            g.box("soot", (18.54 + 2.87 * i, s * 2.864, 6.93), (2.01, .042, .34))
        for i in range(10):
            g.box("slate", (16.24 + i * .863, 2.705 * s, 4.39), (.49, .19, 2.36),
                  .084, rot=(0, 18, 0))
        g.panel("enamel", [(23.75, 3.14), (26.91, 8.37), (28.89, 7.41),
                           (26.24, 3.14)], .36, 2.71 * s, .116)
        g.panel("tangerine", [(24.52, 3.5), (27.17, 7.89), (28.41, 7.34),
                              (26.02, 3.5)], .19, 2.89 * s, .07)
        g.stud(26.55, 2.989 * s, 5.69, .39)
        g.stud(15.27, s * 2.57, 7.47)
    # Solid-ended prop with a dark inset, bevel highlights and a fluted cuff.
    for mat, x, end, r, r2, n in (
            ("steel", 28.83, 30.14, 2.32, 1.99, 16), ("black", 30.1, 31.52, 1.58, 1.58, 24),
            ("tangerine", 30.66, 31.07, 1.8, 1.8, 24), ("steel", 31.33, 31.86, 1.82, 2.11, 16),
            ("black", 31.85, 34.54, 2.105, 2.105, 16), ("steel", 34.52, 34.89, 2.109, 1.84, 16),
            ("soot", 34.88, 34.97, 1.52, 1.49, 24)):
        g.rod(mat, (x, 0, 7), (end, 0, 7), r, n, r2)
    for i in range(16):
        a = tau * i / 16
        g.box("slate", (33.09, 2.08 * sin(a), 7 + 2.08 * cos(a)), (1.83, .42, .18),
              .075, rot=(-360 * i / 16, 0, 0))
    g.loft("steel", "x", [(34.91, 0, 7, 1.08, 1.08), (35, 0, 7, 1.01, 1.01)], n=20)
    g.rod("soot", (34.98, 0, 7), (35.01, 0, 7), .81, 24)


def crown(g):
    g.box("black", (-.41, 0, 9.66), (4.19, 4.22, .9), .19)
    g.box("enamel", (-.53, 0, 10.1), (3.27, 3.62, .39), .11)
    g.box("black", (26.45, 0, 9.48), (4.02, 3.92, 1.12), .31)
    for s in SIDES:
        # Split, upswept rear silhouette, pale tabs pointing inward.
        def ear(mat, points, width, x, lip):
            g.panel(mat, [(s * y, z) for y, z in points], width, x, lip, axis=0)

        ear("black", [(.42, 10.12), (1.87, 9.78), (2.12, 10.77), (1.79, 12.31),
                      (1.26, 12.51), (.52, 12.07), (.29, 11.02)], 1.35, -.99, .103)
        ear("steel", [(.58, 10.54), (1.67, 10.36), (1.82, 11.01), (1.61, 12.08),
                      (1.32, 12.21), (.71, 11.87)], .19, -1.7, .07)
        ear("chalk", [(.76, 11.57), (1.47, 11.91), (1.51, 11.63), (.71, 11.25)],
            .104, -1.825, .033)
        g.stud(-.93, s * 2.06, 10.68, .43)
        g.box("soot", (-2.04, s * 1.14, 10.02), (.92, 1.21, .29), .09)
        for i in range(5):
            g.box("steel", (-2.48, s * (.7 + i * .218), 10.02), (.18, .088, .22), .04)
        ear("black", [(.92, 9.72), (1.74, 9.72), (1.56, 12.31), (1.11, 12.82),
                      (.91, 12.65), (1.14, 11.81)], 1.53, 26.38, .082)
        g.stud(26.42, s * 1.93, 9.53, .29)
        g.box("black", (-5.74, s * .93, 8.83), (1.09, .78, .34), .119, rot=(0, -21, 0))
        g.box("tangerine", (-5.92, s * .93, 8.97), (.52, .43, .118), .048, rot=(0, -21, 0))
    g.box("slate", (-.95, 0, 10.43), (1.64, 1.3, .65), .11)
    g.box("soot", (-1.8, 0, 10.38), (.11, .87, .32), .035)
    g.rod("black", (26.38, 0, 9.95), (26.38, 0, 10.87), .47, 10, .36)
    g.box("black", (26.38, 0, 11.33), (.43, .31, 1.34), .063)
    g.box("tangerine", (26.17, 0, 11.69), (.074, .2, .56), .028)


def assemble(rig, material):
    g = Finish()
    g.part("Shrike", "root")
    for group in (stock, handle, magazine, housing, nose, crown):
        group(g)
    return g.bind(rig, material)

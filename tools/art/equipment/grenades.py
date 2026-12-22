"""Frag and flash props in centimetres. The body centre sits at the origin, +Z up.

Both are about 30% larger than a real object so they read at throwing range,
and stay inside the 6 cm collision sphere in FieldGrenadeTuning.h except for
the head of the canister.
"""

from math import cos, pi, sin, tau

import bpy

from geometry import _bands
from specops.shrike import COAT, Finish

COAT.update({
    "olive": ("tan", (.40, .56, .30)),
    "olive_dark": ("tan", (.24, .34, .19)),
    "zinc": ("edge", (.46, .48, .47)),
    "pale": ("edge", (.80, .83, .84)),
    "gunmetal": ("steel", (.52, .50, .46)),
    "mark_frag": ("edge", (.92, .58, .07)),
    "mark_flash": ("edge", (.22, .62, .95)),
    "void": ("rubber", (.22, .22, .22)),
})


def turned(g, mat, profile, n):
    """Lathe a radius profile around Z. Distance levels use fewer sides."""
    n = max(6, round(n * (1, .6, .38)[g.level]))
    g.loft(mat, "z", [(z, 0, 0, r, r) for z, r in profile], n=n)


def ribbon(g, mat, path, width, thick):
    """Sweep a flat strip along an XZ path. The strip is centred on Y = 0."""
    verts = []
    for i, (x, z) in enumerate(path):
        ax, az = path[max(0, i - 1)]
        bx, bz = path[min(len(path) - 1, i + 1)]
        length = ((bx - ax) ** 2 + (bz - az) ** 2) ** .5
        nx, nz = (bz - az) / length, -(bx - ax) / length
        for side, y in ((-1, -width), (1, -width), (1, width), (-1, width)):
            verts.append((x + side * nx * thick / 2, y / 2, z + side * nz * thick / 2))
    g.mesh(mat, verts, _bands(len(path), 4))


def loop(g, mat, center, radius, wire, tilt, n=20, sides=6):
    """Closed wire ring facing +Y, leaned back by tilt radians."""
    verts, faces = [], []
    for i in range(n):
        a = tau * i / n
        for j in range(sides):
            b = tau * j / sides
            r = radius + wire * cos(b)
            x, y, z = r * cos(a), wire * sin(b), r * sin(a)
            verts.append((center[0] + x, center[1] + y * cos(tilt) - z * sin(tilt),
                          center[2] + y * sin(tilt) + z * cos(tilt)))
            k, m = (i + 1) % n, (j + 1) % sides
            faces.append((i * sides + j, k * sides + j, k * sides + m, i * sides + m))
    g.mesh(mat, verts, faces, True)


def frag(g):
    r, steps = 4.3, (14, 8, 6)[g.level]
    ball = [(r * .98 * sin(t), r * cos(t)) for t in
            [(-.5 + i / steps) * pi * .94 for i in range(steps + 1)]]
    turned(g, "olive", ball, 28)
    # Weld seam, marking band and the threaded neck.
    if g.level < 2:
        turned(g, "olive_dark", [(-.17, 4.26), (-.11, 4.39), (.11, 4.39), (.17, 4.26)], 28)
    turned(g, "mark_frag", [(1.62, 3.87), (1.67, 3.99), (2.16, 3.78), (2.2, 3.64)], 28)
    turned(g, "gunmetal", [(3.75, 1.75), (3.85, 1.95), (4.35, 1.95), (4.45, 1.6)], 18)
    turned(g, "zinc", [(4.4, 1.35), (5.1, 1.35), (5.2, 1.5), (5.85, 1.5), (6.0, 1.3)], 16)
    head(g, 5.75, [(1.2, 6.62), (2.1, 6.55), (2.95, 6.05), (3.6, 5.1), (4.25, 3.6),
                   (4.75, 1.9), (4.95, 0), (4.8, -1.7), (4.35, -2.9)], "olive_dark")


def head(g, z, lever, mat):
    """Fuse block, safety lever, cross pin and pull ring."""
    g.box("gunmetal", (.05, 0, z + .35), (2.7, 1.7, 1.15), 0 if g.level else .2)
    if g.level == 2:
        lever = lever[::3] + ([] if (len(lever) - 1) % 3 == 0 else lever[-1:])
    ribbon(g, mat, [(-1.25, lever[0][1] + .02), (-.2, lever[0][1] + .12)] + lever, 1.5, .2)
    if g.level == 2:
        return
    g.rod("zinc", (-.75, -1.02, z + .5), (-.75, 1.02, z + .5), .3, 8)
    g.rod("zinc", (.7, -1.45, z + .25), (.7, 1.25, z + .25), .13, 6)
    loop(g, "zinc", (.7, -1.5, z - 1.15), 1.4, .13, .16, *((20, 6) if g.level == 0 else (10, 3)))


def flash(g):
    bottom, top, r = -5.1, 4.1, 2.62
    if g.level == 2:
        turned(g, "pale", [(bottom, r), (top, r)], 24)
    else:
        ports(g, bottom, top, r)
    for z, s in ((bottom, -1), (top, 1)):
        ring = [(z - .1 * s, 2.7), (z + .1 * s, 3.0), (z + 1.0 * s, 3.0), (z + 1.25 * s, 2.72)]
        turned(g, "gunmetal", sorted(ring), 6 if s < 0 else 18)
    turned(g, "mark_flash", [(-.86, 2.6), (-.8, 2.76), (-.2, 2.76), (-.14, 2.6)], 24)
    turned(g, "zinc", [(5.2, 1.7), (5.3, 1.8), (5.75, 1.8), (5.85, 1.5)], 16)
    head(g, 5.75, [(1.2, 6.62), (2.0, 6.55), (2.75, 6.1), (3.25, 5.2), (3.42, 4),
                   (3.42, 1.5), (3.42, -1), (3.3, -2.6)], "gunmetal")


def ports(g, bottom, top, r):
    """Perforated tube. Distance level 1 keeps the ports as flat dark discs."""
    n, rows = 8, 4
    if g.level:
        turned(g, "pale", [(bottom, r), (top, r)], 24)
        for i in range(n):
            a = tau * (i + .5) / n
            for k in range(rows):
                z = bottom + (top - bottom) * (k + .5) / rows
                g.rod("void", (cos(a) * (r - .3), sin(a) * (r - .3), z),
                      (cos(a) * (r + .03), sin(a) * (r + .03), z), .64, 6)
        return
    step = (top - bottom) / rows
    verts, faces, lookup = [], [], {}

    def add(a, z, radius, key=None):
        if key is not None and key in lookup:
            return lookup[key]
        verts.append((radius * cos(a), radius * sin(a), z))
        if key is not None:
            lookup[key] = len(verts) - 1
        return len(verts) - 1

    # Each cell carries one recessed port. Corners and edge midpoints of the
    # cell meet the eight points of the port, so the shell stays one closed skin.
    rim = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
    for i in range(n):
        for k in range(rows):
            mid_a, mid_z = tau * (i + .5) / n, bottom + step * (k + .5)
            cell, port, floor = [], [], []
            for j, (u, v) in enumerate(rim):
                column, row = (2 * i + 1 + u) % (2 * n), 2 * k + 1 + v
                cell.append(add(tau * column / (2 * n), bottom + step * row / 2, r, (column, row)))
                t = tau * j / 8
                a, z = mid_a + .58 * cos(t) / r, mid_z + .74 * sin(t)
                port.append(add(a, z, r - .03))
                floor.append(add(a, z, r - .55))
            for j in range(8):
                m = (j + 1) % 8
                faces.append((cell[j], cell[m], port[m], port[j]))
                faces.append((port[j], port[m], floor[m], floor[j]))
            faces.append(tuple(floor))
            g.rod("void", (cos(mid_a) * (r - .7), sin(mid_a) * (r - .7), mid_z),
                  (cos(mid_a) * (r - .5), sin(mid_a) * (r - .5), mid_z), .56, 8)
    for row, flip in ((0, 1), (2 * rows, -1)):
        # Mid rows hold no vertex on the outer rings, both ends are complete.
        faces.append(tuple(lookup[c, row] for c in range(2 * n))[::flip])
    g.mesh("pale", verts, faces, True)


BUILDERS = {"SM_FieldFrag": frag, "SM_FieldFlash": flash}


def assemble(name, material, level=0):
    """Return a static object. The trim projection is shared with the weapons."""
    rig = bpy.data.objects.new("Temp", bpy.data.armatures.new("Temp"))
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    bone = rig.data.edit_bones.new("root")
    bone.tail = (0, 5, 0)
    bpy.ops.object.mode_set(mode='OBJECT')
    g = Finish()
    g.level = level
    g.part("Prop", "root")
    BUILDERS[name](g)
    obj = g.wrap("Prop", name, rig, material)
    obj.modifiers.clear()
    obj.vertex_groups.clear()
    obj.parent = None
    data = rig.data
    bpy.data.objects.remove(rig)
    bpy.data.armatures.remove(data)
    return obj

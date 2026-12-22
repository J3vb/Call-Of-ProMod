"""Modelled head and part tailoring for Raven and Taiga, in centimetres.

Skin, hair and eyes sample one flat, pale texel so the dye alone sets the colour.
"""

from contextlib import contextmanager
from math import copysign, cos, exp, pi, radians, sin, tau

from mathutils import Vector

import arms
import wardrobe

PAINT = "twill"
# A light, level spot in the twill tile. Width stays inside one thread.
TEXEL, SPAN = (.341064, .90625), .0016
TEXEL_RGB = (252, 244, 217)
TILES = {
    "wool": (143, 139, 129), "webbing": (149, 132, 102), "canvas": (157, 141, 111),
    "leather": (79, 53, 39), "tan": (100, 88, 70), "polymer": (54, 58, 57),
    "walnut": (136, 75, 40), "steel": (87, 97, 108), "brass": (191, 144, 78),
}


def dye(**targets):
    """Dye measured tiles toward an sRGB target."""
    linear = wardrobe._linear
    return {tile: tuple(max(.02, min(1, linear(to) / linear(base)))
                        for to, base in zip(target, TILES[tile]))
            for tile, target in targets.items()}


class Paint(tuple):
    """A dye that marks its mesh as flat paint."""


def paint(*rgb):
    linear = wardrobe._linear
    return Paint(max(.01, min(1, linear(to) / linear(base))) for to, base in zip(rgb, TEXEL_RGB))


@contextmanager
def tailor(g, swap=None, keep=None, move=None, colors=None, shape=None):
    """Reuse shared parts with other cloth, without some trims or at another place."""
    inner, before = g.mesh, g.dye

    def mesh(mat, verts, faces, smooth=False, ring_size=None):
        if keep and not keep(mat, verts, ring_size):
            return
        if shape:
            verts = shape(verts, ring_size)
        if move:
            verts = [move @ Vector(v) for v in verts]
        inner((swap or {}).get(mat, mat), verts, faces, smooth, ring_size)

    g.mesh = mesh
    g.dye = {**before, **(colors or {})}
    try:
        yield
    finally:
        g.mesh, g.dye = inner, before


@contextmanager
def painted(g, color):
    before = g.dye
    g.dye = {**before, PAINT: color}
    try:
        yield
    finally:
        g.dye = before


def flat_paint(g, tint=None):
    """Collapse the coordinates of painted parts and add hand tinted detail."""
    inner = g.bind

    def bind(group, name, rig, material):
        obj = inner(group, name, rig, material)
        flags = []
        for part in g.parts[group]:
            flags.extend([isinstance(part[6], Paint)] * len(part[0]))
        mesh = obj.data
        uv = mesh.uv_layers.active.data
        wear = mesh.color_attributes["FieldWear"].data
        for edge in mesh.edges:
            if flags[edge.vertices[0]]:
                edge.use_edge_sharp = False
        for loop in mesh.loops:
            if not flags[loop.vertex_index]:
                continue
            local = [value * 4 % 1 for value in uv[loop.index].uv]
            uv[loop.index].uv = [c + (value - .5) * SPAN for c, value in zip(TEXEL, local)]
            if tint and group == 'Body':
                scale = tint(*mesh.vertices[loop.vertex_index].co)
                color = wear[loop.index].color
                wear[loop.index].color = (*(max(.004, min(1, c * s)) for c, s in zip(color, scale)), 1)
        return obj

    g.bind = bind


def power(t, p):
    return copysign(abs(t) ** p, t)


def bump(value, center, width):
    return exp(-((value - center) / width) ** 2)


def rise(value, low, high):
    t = min(1, max(0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


# ---- Head -------------------------------------------------------------------

def _angles():
    """Dense columns over the features, wide ones around the back."""
    front = [radians(a) for a in (0, 4, 8, 12, 16, 20, 24, 28, 33, 38, 44, 51, 60, 72, 86, 101, 118, 138, 159)]
    return front + [pi] + [tau - a for a in reversed(front[1:])]


def _skull(z):
    """Half width, front and rear reach of the head at one height."""
    rows = ((151.6, 4.6, 4.6, 6.8), (153, 5.0, 6.7, 7.2), (154, 5.4, 7.9, 7.5), (155.4, 5.95, 8.35, 7.9),
            (157, 6.5, 8.6, 8.3), (159, 7.2, 8.8, 8.8), (161.5, 7.55, 9.0, 9.4), (164, 7.6, 9.0, 9.8),
            (167, 7.7, 9.2, 10.1), (170, 7.6, 8.8, 10), (173, 6.8, 7.5, 9), (175.6, 4.9, 5.2, 6.7),
            (177, 2.4, 2.6, 3.6))
    if z <= rows[0][0]:
        return rows[0][1:]
    for a, b in zip(rows, rows[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(u + (v - u) * t for u, v in zip(a[1:], b[1:]))
    return rows[-1][1:]


def _face(z, a):
    half, front, back = _skull(z)
    c, s = cos(a), sin(a)
    x = power(c, .84) * (front if c > 0 else back)
    y = power(s, .9) * half
    if c <= 0:
        return x, y, z
    side = abs(y)
    relief = 0
    # Bridge and nose, undercut above the lip, with nostrils at the wings.
    length = rise(z, 159.0, 160.3) * (1 - rise(z, 161, 167.4))
    relief += (.45 * bump(z, 165.6, 2.2) + 2.35 * length) * bump(y, 0, .8 + .55 * bump(z, 160.6, 1.8))
    relief += .62 * bump(side, 1.35, .55) * bump(z, 160.3, .85)
    # Sockets below a heavier brow, cheekbones and the hollow under them.
    relief -= 1.25 * bump(side, 3.25, 1.55) * bump(z, 164.8, 1.35)
    relief += .5 * bump(side, 3, 2.6) * bump(z, 167, 1)
    relief += .55 * bump(side, 5, 1.7) * bump(z, 162.3, 1.35)
    relief -= .5 * bump(side, 5, 1.6) * bump(z, 158.4, 1.9)
    relief -= .22 * bump(side, 2.5 + .3 * (160.5 - z), .42) * bump(z, 159, 1.7)
    # Mouth and chin.
    lips = 1 - rise(side, 1.6, 2.9)
    relief += lips * (.42 * bump(z, 157.55, .5) + .5 * bump(z, 156.25, .55) - .42 * bump(z, 156.9, .24))
    relief -= .4 * bump(z, 155.3, .5) * bump(side, 0, 1.9)
    relief += .8 * bump(z, 153.9, 1.05) * bump(side, 0, 1.9)
    return x + relief, y, z


def head(g, skin, hair, eyes=(74, 92, 104), chinstrap=None):
    """Bare head with modelled features. Hair stays below the helmet line."""
    def neck_weights(x, y, z):
        t = min(1, max(0, (z - 146.5) / 6.5))
        return {'neck_01': 1 - t, 'head': t} if 0 < t < 1 else {'head' if t else 'neck_01': 1}

    g.part('Body', neck_weights)
    with painted(g, paint(*skin)):
        g.loft(PAINT, 'z', [(141.5, -.6, 0, 7.6, 8), (145, -.6, 0, 6.6, 6.7), (149, -.3, 0, 6.2, 6.1),
                            (153, -.6, 0, 5.8, 5.2), (156.5, -1.6, 0, 5.6, 5.2)], n=20)
        g.part('Body', 'head')
        heights = [151.6, 152.3, 153, 153.6, 154.2, 154.8, 155.3, 155.7, 156.1, 156.45, 156.72, 156.95, 157.2,
                   157.5, 157.85, 158.3, 158.8, 159.2, 159.6, 160, 160.4, 160.9, 161.5, 162.1, 162.7, 163.3,
                   163.9, 164.5, 165.1, 165.7, 166.3, 166.9, 167.6, 168.6, 170.2, 172.6, 175, 176.6]
        angles = _angles()
        n = len(angles)
        verts = [_face(z, a) for z in heights for a in angles]
        faces = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i)
                 for r in range(len(heights) - 1) for i in range(n)]
        last = (len(heights) - 1) * n
        for start, step in ((0, -1), (last, 1)):
            tip = len(verts)
            ring = verts[start:start + n]
            verts.append(tuple(sum(axis) / n for axis in zip(*ring)))
            faces.extend((start + i, start + (i + step) % n, tip) for i in range(n))
        # The level of detail drops alternate columns, which the features tolerate.
        g.mesh(PAINT, verts, faces, smooth=True, ring_size=n)
        for s in (-1, 1):
            # Lids close over the eyeball from above and below.
            g.oval(PAINT, (7.0, s * 3.2, 165.62), (1.42, 1.72, .86), n=14, rings=8, rot=(0, 14, s * 14))
            g.oval(PAINT, (6.95, s * 3.2, 163.9), (1.3, 1.6, .62), n=14, rings=8, rot=(0, -10, s * 14))
            g.oval(PAINT, (-.6, s * 7.75, 162.7), (1.75, .75, 3), n=14, rings=8, rot=(s * -8, 12, s * 16))
            g.oval(PAINT, (-.1, s * 7.95, 160.4), (.9, .6, 1), n=10, rings=6)
    with painted(g, paint(*(c * .62 for c in skin))):
        for s in (-1, 1):
            g.oval(PAINT, (-.35, s * 8.28, 162.6), (.85, .32, 1.7), n=10, rings=6, rot=(s * -8, 12, s * 16))
            g.oval(PAINT, (9.95, s * .72, 159.45), (.5, .34, .22), n=8, rings=5)
    with painted(g, paint(196, 186, 172)):
        for s in (-1, 1):
            g.oval(PAINT, (6.85, s * 3.2, 164.75), (1.25, 1.35, 1.2), n=14, rings=10)
    for color, reach, size in ((eyes, 1.2, .56), ((14, 13, 13), 1.27, .27)):
        with painted(g, paint(*color)):
            for s in (-1, 1):
                g.oval(PAINT, (6.85 + reach, s * 3.15, 164.75), (.12, size, size), n=12, rings=6)
    with painted(g, paint(*hair)):
        for s in (-1, 1):
            rows = []
            for y, z, tall in ((1.6, 166.6, .13), (2.4, 166.9, .26), (3.6, 167.1, .26), (4.7, 166.8, .18), (5.5, 166.4, .12)):
                a = min(_angles()[:14], key=lambda t: abs(_face(z, t)[1] - y))
                x = _face(z, a)[0] - max(0, y - 4) * .22
                rows.append([(x + dx, s * y, z + dz * tall) for dx, dz in ((-.4, -1), (.28, -.8), (.28, .8), (-.4, 1))])
            arms._shell(g, PAINT, rows)
        # Cropped sides and nape. The front edge stops ahead of the ears.
        rows = []
        for i in range(25):
            a = radians(80 + i * 200 / 24)
            low = 159 - 1.5 * bump(cos(a), -1, .5) + 5.2 * bump(abs(sin(a)), 1, .035)
            row = []
            for z, lift in ((low, -.3), (low + .5, .22), (166, .38), (171, .4), (171, -.4), (166, -.4)):
                half, front, back = _skull(z)
                c, v = cos(a), sin(a)
                row.append((power(c, .84) * ((front if c > 0 else back) + lift), power(v, .9) * (half + lift), z))
            rows.append(row)
        arms._shell(g, PAINT, rows)
    if chinstrap:
        mat, color, angle = chinstrap
        g.part('Helmet', 'head')
        with tailor(g, colors=color):
            for s in (-1, 1):
                path = [((angle, s * 10.4, 166), .75, .22), ((angle + .35, s * 9.1, 162.4), .75, .2)]
                for z, a in ((159, 66), (156.4, 54), (154.4, 42), (152.6, 26)):
                    x, y, _ = _face(max(z, 151.6), radians(a))
                    path.append(((x + .28, s * (y + .28), z - .15), .75, .2))
                path.append(((path[-1][0][0] + .25, 0, 152.1), .75, .2))
                arms._sweep(g, mat, path, (1, 0, 0), 8, .5)


def complexion(x, y, z):
    """Tint skin by hand: stubble, ruddy cheeks and lips, dust on the brow."""
    if z < 150 or z > 180:
        return 1, 1, 1
    side, front = abs(y), rise(x, 1, 6)
    beard = rise(z, 151, 153) * (1 - rise(z, 158.2, 160.6)) * rise(x, -1, 4)
    lips = front * (1 - rise(side, 1.7, 2.7)) * bump(z, 156.9, .95) * rise(x, 8, 8.8)
    beard *= 1 - lips
    cheek = front * bump(side, 5, 2) * bump(z, 161.6, 2)
    nose = rise(x, 10, 11.4) * bump(z, 160.8, 2)
    socket = front * bump(side, 3.2, 1.9) * bump(z, 164.6, 1.7)
    red, green, blue = 1, 1, 1
    for amount, tint in ((beard * .8, (.50, .52, .55)), (lips, (.66, .36, .35)),
                         (cheek * .5, (1, .74, .70)), (nose * .5, (1, .76, .72)), (socket * .5, (.72, .64, .62))):
        red, green, blue = (c * (1 + (t - 1) * amount) for c, t in zip((red, green, blue), tint))
    return red, green, blue

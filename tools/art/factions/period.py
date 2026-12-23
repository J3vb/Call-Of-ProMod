"""Shared tailoring for the Second World War factions.

Bare heads and hands, shell helmets, turned collars and belt kit in centimetres.
Surfaces and colours come from finishes.py and are baked by outfit_skin.py.
"""

from contextlib import contextmanager
from math import atan2, copysign, cos, exp, hypot, pi, radians, sin, tau

import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import anatomy
import arms
import digits
import hand_skin
import visage
from finishes import PAINT, baked, dye, linear, paint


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


def power(t, p):
    return copysign(abs(t) ** p, t)


def bump(value, center, width):
    return exp(-((value - center) / width) ** 2)


def rise(value, low, high):
    t = min(1, max(0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


# ---- Head -------------------------------------------------------------------

class Shape(dict):
    """Changes to the shared face in centimetres. The eyes and the helmet line stay put.

    jaw and cheek widen the head, chin and nose reach forward, bridge bends the nose,
    wing widens the nostrils, brow and lips add volume, hollow sinks the cheeks and age
    runs from 0 to 1.
    """


def _tinted(g, kind, verts, faces, tints):
    """Add a mesh with its own colour per vertex."""
    color = paint(200, 160, 140, kind=kind)
    table = {tuple(v): t for v, t in zip(verts, tints)}
    color.painter = lambda *v: table[v]
    with painted(g, color):
        g.mesh(PAINT, verts, faces, smooth=True)


def head(g, skin, hair, eyes=(74, 92, 104), chinstrap=None, shape=None, stubble=.35, moustache=0, grime=.55, seed=1):
    """Bare head from visage.py with cropped hair that stays below the helmet line."""
    f = visage.features(shape, moustache)
    tone, locks, iris = (tuple(linear(c) for c in color) for color in (skin, hair, eyes))
    dull = sum(iris) / 3
    iris = tuple(.6 * (.6 * c + .4 * dull) for c in iris)
    visage.paint_plate(g.kit, f, tone, locks, stubble, moustache, grime, seed)

    def weights(x, y, z):
        if z < 151:
            t = rise(z, 146, 151)
            return {'spine_03': 1 - t, 'neck_01': t} if t else {'spine_03': 1}
        t = rise(z, 151, 154.5)
        return {'neck_01': 1 - t, 'head': t}

    g.part('Body', weights)
    verts, faces = visage.mesh(f)
    with painted(g, paint(*skin, kind='face')):
        g.mesh(PAINT, verts, faces, smooth=True)
    g.part('Body', 'head')
    for ball, tints, sides in visage.eyes(iris):
        _tinted(g, 'eye', ball, sides, tints)
    with painted(g, paint(*(c * k for c, k in zip(skin, (.98, .86, .82))))):
        with tailor(g, swap={'skin': PAINT}):
            for s in (-1, 1):
                anatomy.ear(g, s)
    with painted(g, paint(*hair, kind='hair')):
        rows = []
        for i in range(25):
            a = radians(84 + i * 192 / 24)
            side = bump(abs(sin(a)), 1, .035)
            low = 158.6 - 1.2 * bump(cos(a), -1, .5) + 5.4 * side
            rows.append([visage.face(a, z, lift, f) for z, lift in
                         ((low, -.3), (low + .7, .1), (min(166, low + 4), .32), (170, .4), (170, -.4), (min(166, low + 4), -.4))])
        arms._shell(g, PAINT, rows)
    if chinstrap:
        mat, color, angle = chinstrap
        g.part('Helmet', 'head')
        with tailor(g, colors=color):
            for s in (-1, 1):
                path = [((angle, s * 10.2, 166.4), .75, .22), ((angle + .5, s * 8.6, 163), .75, .2)]
                for z, a in ((159.4, 70), (156.6, 58), (154.6, 44), (153.2, 26)):
                    x, y, _ = visage.face(radians(a), z, .32, f)
                    path.append(((x, s * abs(y), z - .1), .75, .2))
                path.append(((path[-1][0][0] + .35, 0, 152.7), .75, .2))
                arms._sweep(g, mat, path, (1, 0, 0), 8, .5)


# ---- Hands and sleeves ------------------------------------------------------

def bare_arms(g, skin, cuff, shape=None, gloves=None):
    """Plain sleeves over sculpted hands in the shared rifle pose. gloves names a cloth finish."""
    for side in ('l', 'r'):
        cloth = g.cloth
        def fitted(verts, ring, side=side):
            verts = _slim_sleeve(verts, side)
            return shape(verts, ring) if shape else verts

        with tailor(g, keep=lambda mat, v, ring: mat == cloth and ring == 24, shape=fitted):
            arms._sleeve(g, side, False)
        _cuff(g, side, cuff)
        # Weathered hands are a little darker than the face.
        tone = [linear(c * k) for c, k in zip(skin, (1, 1, 1) if gloves else (.9, .88, .86))]
        hand, points, faces, local = hand_skin.sculpt(side, arms._ARMS[side][1], .09 if gloves else 0., 8.5)
        tints = [tone] * len(points) if gloves else hand.shade(local, np.array(tone))
        _bound(g, gloves or 'hand', points, faces, hand.weights(local), tints)
        for digit in () if gloves else digits.DIGITS:
            plate, faces, along = hand.nail(digit)
            if side == 'r':
                faces = [f[::-1] for f in faces]
            tints = [[c * k for c, k in zip(tone, (.72, .66, .62) if t > .95 else (1.12, 1.08, 1.05))] for t in along]
            _bound(g, 'nail', digits.to_rig(side, plate), faces, [{digits.names(digit, side)[2]: 1.0}] * len(plate), tints)


def _bound(g, kind, points, faces, weights, tints):
    """Add a part of the arms with its own weights and colour per vertex."""
    points = [tuple(map(float, p)) for p in points]
    rows = dict(zip(points, weights))
    g.part('Arms', lambda *p: rows[p])
    _tinted(g, kind, points, faces, [tuple(map(float, c)) for c in tints])


def _slim_sleeve(verts, side, n=24):
    """Bring the shared padded sleeve down to a plain uniform cut."""
    out, count = [], len(verts) // n
    for r in range(count):
        ring = verts[r * n:(r + 1) * n]
        center = [sum(axis) / n for axis in zip(*ring)]
        t = r / (count - 1)
        cap = 1 - rise(t, .08, .3)
        scale = .83 - .09 * cap - .05 * (1 - rise(t, 0, .12)) + .04 * bump(t, .5, .12) + .07 * rise(t, .75, 1)
        drop = -.9 - 5.4 * (1 - rise(t, .02, .26))
        tuck = (-1.3 if side == 'l' else 1.3) * (1 - rise(t, .05, .4))
        out.extend(tuple(c + (p - c) * scale + (0, tuck, drop)[k] for k, (p, c) in enumerate(zip(v, center))) for v in ring)
    return out + [tuple(v) for v in verts[count * n:]]


def _cuff(g, side, button):
    """Open sleeve end with its button."""
    _, elbow, wrist, _ = arms._ARMS[side]
    axis = arms._unit(arms._diff(wrist, elbow))
    g.part('Arms', lambda x, y, z: arms._blend('lowerarm_' + side, 'hand_' + side,
                                               (arms._dot(arms._diff((x, y, z), wrist), axis) + 2.4) / 5.2))
    up, across = arms._frame(axis, (0, 0, 1))
    n = 20
    arms._shell(g, g.cloth, [[arms._offset(arms._offset(arms._offset(wrist, axis, d), up, r * cos(tau * i / n)),
                                          across, .86 * r * sin(tau * i / n)) for i in range(n)]
                            for d, r in ((-11, 5.6), (-10.6, 6.3), (-7.4, 5.95), (-5.5, 5.2), (-5.1, 4.8), (-5.4, 4.1), (-6.4, 3.5))])
    spot = arms._offset(arms._offset(wrist, axis, -7.6), across, 5.05 if side == 'l' else -5.05)
    g.rod(button, spot, arms._offset(spot, across, .35 if side == 'l' else -.35), .55, 8)


# ---- Helmets ----------------------------------------------------------------

def shell_helmet(g, mat, rim, flare, size=(13.7, 12.1, 180.6), base=168.4, lip=.32, liner='webbing'):
    """Pressed steel shell. rim(a) sets the edge height and flare(a) its reach."""
    g.part('Helmet', 'head')
    n = 40
    rx, ry, top = size
    center = -.7

    def outside(t, a, inset=0):
        """t runs 0 to 1 over the skirt and 1 to 2 over the crown."""
        c, s = cos(a), sin(a)
        if t <= 1:
            edge = rim(a)
            z = edge + (base - edge) * t
            reach = flare(a) * (1 - t) ** 1.7
            shape = 1
        else:
            u = (t - 1) * tau / 4
            z = base + (top - base) * sin(u)
            reach, shape = 0, cos(u) ** .86
        return (center + ((rx - inset) * shape + reach) * c, ((ry - inset) * shape + reach) * s,
                z - (inset if t > 1 else 0))

    def surface(t, a, lift=0):
        p, q = Vector(outside(t, a)), Vector(outside(t, a + .02))
        r = Vector(outside(t + .02, a))
        return tuple(p + (q - p).cross(r - p).normalized() * lift)

    rows = [(1.55, .9), (1.2, .9), (.7, .9), (.1, .8)]
    verts = [outside(t, tau * i / n, inset) for t, inset in rows for i in range(n)]
    verts += [(*outside(0, tau * i / n, .5)[:2], rim(tau * i / n) - .12) for i in range(n)]
    verts += [outside(t, tau * i / n) for t in (0, .1, .25, .42, .6, .8, 1, 1.12, 1.26, 1.4, 1.55, 1.7, 1.84, 1.95)
              for i in range(n)]
    count = len(verts) // n
    faces = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i)
             for r in range(count - 1) for i in range(n)]
    for start, step in ((0, -1), ((count - 1) * n, 1)):
        tip = len(verts)
        ring = verts[start:start + n]
        verts.append(tuple(sum(axis) / n for axis in zip(*ring)))
        faces.extend((start + i, start + (i + step) % n, tip) for i in range(n))
    g.mesh(mat, verts, faces, smooth=True, ring_size=n)
    edge = []
    for i in range(n):
        a = tau * i / n
        p = Vector(outside(0, a))
        out = Vector((cos(a), sin(a), 0))
        edge.append([p + out * lip * cos(tau * k / 6) + Vector((0, 0, lip * sin(tau * k / 6))) for k in range(6)])
    closed_strip(g, mat, edge)
    # Leather or web sweatband between the shell and the brow.
    band = []
    for i in range(n):
        a = tau * i / n
        c, s = cos(a), sin(a)
        band.append([(center + r * c, (r - 1.9) * s, z + 1.2 * c)
                     for r, z in ((10.6, 167.2), (11.3, 167.2), (11.4, 170.2), (10.6, 170.2))])
    closed_strip(g, liner, band)
    return surface


def closed_strip(g, mat, rows):
    """Join a chain of equal cross-sections into a ring without end caps."""
    n, count = len(rows[0]), len(rows)
    faces = []
    for r in range(count):
        for i in range(n):
            a, b = r * n + i, r * n + (i + 1) % n
            c, d = (r + 1) % count * n + i, (r + 1) % count * n + (i + 1) % n
            faces.append((a, b, d, c))
    g.mesh(mat, [tuple(p) for row in rows for p in row], faces, smooth=True)


# ---- Uniform and load -------------------------------------------------------

def _between(x, y, z):
    """Follow the spine above the belt and the nearest thigh below it."""
    levels = ((97, 'pelvis'), (106, 'spine_01'), (121, 'spine_02'), (136, 'spine_03'))
    if z < 94:
        pull = min(.91, (94 - z) / 18) * min(1, abs(y) / 7)
        if pull > .001:
            return {'pelvis': 1 - pull, 'thigh_l' if y > 0 else 'thigh_r': pull}
        return {'pelvis': 1}
    low, name = levels[0]
    if z <= low:
        return {name: 1}
    for high, upper in levels[1:]:
        if z < high:
            t = (z - low) / (high - low)
            return {name: 1 - t, upper: t}
        low, name = high, upper
    return {name: 1}


spine = _between


def turned_collar(g, mat, open_front=24, fall=4.6, stand=151.2, spread=0, lining=None):
    """Stand and fall collar as one folded strip around the open neck."""
    def weights(x, y, z):
        t = min(1, max(0, (z - 146) / 9))
        return {'spine_03': 1 - t, 'neck_01': t} if t else {'spine_03': 1}

    g.part('Body', weights)
    rows = []
    for i in range(41):
        a = radians(open_front + i * (360 - 2 * open_front) / 40)
        c, s = cos(a), sin(a)
        dip = -2.6 * max(0, c) ** 1.5
        tip = 1.5 * bump(abs(cos(a / 2)), cos(radians(open_front / 2)), .035) if c > 0 else 0
        ripple = .16 * sin(5 * a)
        reach = fall + tip
        profile = [(8.4, 7.9, -7.4), (7.7, 7.6, -3.2), (7.4, 7.3, -.2), (8.1, 8, .45), (9, 8.9, 0),
                   (10.2 + spread, 10.5 + spread, -reach * .42), (10.9 + spread, 11.35 + spread, -reach * .68), (11.5 + spread, 12.1 + spread, -reach * .92),
                   (11.1 + spread, 11.6 + spread, -reach - .25), (9.5, 9.7, -reach * .7), (9, 8.7, -7.2)]
        rows.append([(-.6 + (rx + ripple) * c, (ry + ripple) * s, stand + dip + z) for rx, ry, z in profile])
        # Rest the fall on the shoulders and chest of the coat.
        for k, lift in ((4, 1.2), (5, 1.2), (6, 1.15), (7, .95), (8, .3)):
            x, y, z = rows[-1][k]
            top = g.torso.ray_cast(Vector((x, y, 170)), Vector((0, 0, -1)))[0]
            if top and top.z + lift > z:
                rows[-1][k] = x, y, min(top.z + lift, stand + dip + .3)
    arms._shell(g, mat, rows)
    if lining:
        # A shirt or tunic edge shows in the open front.
        rows = []
        for i in range(21):
            a = radians(12 + i * 336 / 20)
            c, s = cos(a), sin(a)
            dip = -2.3 * max(0, c) ** 1.5
            rows.append([(-.6 + r * c, (r - .3) * s, stand + .55 + dip + z)
                         for r, z in ((7.5, -7), (6.95, -2), (6.95, .3), (7.45, .3), (7.9, -7))])
        arms._shell(g, lining, rows)


def shoulder_strap(g, mat, button='brass', width=1.9):
    g.part('Body', 'spine_03')
    for s in (-1, 1):
        strap(g, mat, [(-.6, s * 12.6, 150.4), (-.8, s * 14.6, 149.4), (-.9, s * 17, 148), (-.9, s * 20, 145)], width * 2, .1, .3, 3)
        spot, normal, _, _ = g.torso.find_nearest(Vector((-.7, s * 13.6, 150)))
        g.rod(button, tuple(spot + normal * .3), tuple(spot + normal * .75), .55, 8)


BELT = (13.35, 18.1)


def belt_point(distance, lift=0, height=100):
    """Walk along the belt from the buckle. Positive distances run to the left."""
    steps, total, last = 720, 0, None
    goal = abs(distance)
    for i in range(steps):
        a = pi * i / steps
        c, s = cos(a), sin(a)
        point = BELT[0] * power(c, .77) - .35, BELT[1] * power(s, .77)
        if last:
            total += hypot(point[0] - last[0], point[1] - last[1])
            if total >= goal:
                break
        last = point
    x, y = point
    angle = atan2(y / BELT[1] ** 2, x / BELT[0] ** 2)
    if distance < 0:
        y, angle = -y, -angle
    return (Matrix.Translation((x + lift * cos(angle), y + lift * sin(angle), height))
            @ Matrix.Rotation(angle, 4, 'Z'))


def waist_belt(g, mat, half=2.4, lift=.5, height=100):
    g.loft(mat, 'z', [(height + z, -.35, 0, BELT[0] + r, BELT[1] + r)
                      for z, r in ((-half, 0), (-half + .2, lift), (half - .2, lift), (half, 0))], n=32, power=.77)


def no_piping(mat, verts, ring):
    """Small pouches skip the stitched welt."""
    return ring != 5


def strap(g, mat, points, width=2.2, lift=.12, thick=.32, steps=5, closed=False):
    """Lay a flat strap along the coat through a few hand placed points."""
    path = [Vector(p) for p in smooth_path(points, steps, closed)]
    spots = []
    for p in path:
        spot, normal, _, _ = g.torso.find_nearest(p)
        out = Vector((p.x + .5, p.y, 0)).normalized()
        if normal.dot(out) < 0 and spot.z < 145:
            normal = -normal
        spots.append((spot, normal))
    # Bridge small hollows the way a tight strap does.
    count = len(spots)
    normals = [sum((spots[max(0, min(count - 1, i + k))][1] for k in (-2, -1, 0, 1, 2)), Vector()).normalized() for i in range(count)]
    rows = []
    for i, (spot, _) in enumerate(spots):
        a, b = spots[max(0, i - 1)][0], spots[min(count - 1, i + 1)][0]
        middle = (a + 2 * spot + b) / 4
        normal = normals[i]
        middle += normal * max(0, (spot - middle).dot(normal))
        across = normal.cross((b - a).normalized()).normalized() * width / 2
        rows.append([middle + across * s + normal * h for s, h in
                     ((-1, lift - .5), (-1, lift + thick * .7), (-.86, lift + thick), (.86, lift + thick), (1, lift + thick * .7), (1, lift - .5))])
    arms._shell(g, mat, [[tuple(p) for p in row] for row in rows])
    return rows


def braces(g, mat, width=3.2, front=8.6, back=5.6):
    """Two shoulder straps from the belt, over the coat, to the belt at the back."""
    for s in (-1, 1):
        strap(g, mat, [(14, s * front, 101), (14.5, s * front, 114), (14, s * (front + .4), 128), (11, s * (front + 1.2), 141),
                       (4, s * (front + 2.6), 149), (-4, s * (front + 2.4), 149.4), (-11, s * (back + 3), 143), (-14, s * (back + 1), 128),
                       (-14, s * back, 114), (-13.5, s * back, 101)], width)


def trousers(g, boot_cut, shape=None):
    """Shared trousers and boots without the thigh pocket or gaiter."""
    from operator_mesh import _leg

    def keep(mat, verts, ring):
        low = min(v[2] for v in verts)
        if g.bone in ('thigh_l', 'thigh_r'):
            return False
        if mat == 'canvas' or low > 17.4 and mat in ('leather', 'brass'):
            return False
        high = max(v[2] for v in verts)
        if boot_cut:
            return high < 5.6 or high > 40
        # The loose heel cap and the tongue would stand clear of the shoe.
        return not (ring == 10 and low > 4 and high < 22 or low > 12.6 and high < 22)

    def tucked(verts, ring):
        """Narrow the calves so they stay inside tall boots."""
        verts = shape(verts, ring) if shape else verts
        if ring == 24:
            # Ease the sharp darts of the shared leg along its length.
            n = ring
            rows = [verts[i:i + n] for i in range(0, len(verts) // n * n, n)]
            eased = [[tuple(.5 * b + .25 * (a + c) for a, b, c in zip(*three)) for three in zip(up, row, down)]
                     for up, row, down in zip(rows, rows[1:], rows[2:])]
            verts = [v for row in (rows[0], *eased, rows[-1]) for v in row] + list(verts[len(rows) * n:])
        if not boot_cut or max(v[2] for v in verts) < 40:
            return verts
        out = []
        for x, y, z in verts:
            axis, scale = (12 if y > 0 else -12), 1 - .16 * (1 - rise(z, 34, 39))
            out.append((-.5 + (x + .5) * scale, axis + (y - axis) * scale, z))
        return out

    for s, side in ((1, 'l'), (-1, 'r')):
        with tailor(g, keep=keep, shape=tucked):
            _leg(g, s, side, False)


def smooth_path(points, steps, closed=False):
    """Catmull-Rom points through a few hand placed ones."""
    n, out = len(points), []
    at = (lambda i: points[i % n]) if closed else (lambda i: points[max(0, min(n - 1, i))])
    for i in range(n if closed else n - 1):
        a, b, c, d = (at(i + k) for k in (-1, 0, 1, 2))
        for k in range(steps):
            t = k / steps
            out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3)
                             for p, q, r, s in zip(a, b, c, d)))
    return out if closed else out + [tuple(points[-1])]


def cloth_roll(g, mat, half, radius, x, z, straps=(), strap='webbing'):
    """Blanket or cape rolled across the shoulders, with a spiral at both ends."""
    rows = [(-half, .55), (-half + .3, .92), (-half + 1.4, 1)]
    rows += [(-half + 1.4 + (2 * half - 2.8) * i / 12, 1 + .05 * sin(i * 2.3) + .03 * sin(i * 5.1)) for i in range(1, 12)]
    rows += [(half - 1.4, 1), (half - .3, .92), (half, .55)]
    g.loft(mat, 'y', [(y, x, z, radius * r, radius * r * .96) for y, r in rows], n=20)
    for s in (-1, 1):
        coil = [((x + r * cos(a), s * (half + .1), z + r * sin(a)), .34, .3)
                for a, r in ((i * .7, radius * (.86 - .055 * i)) for i in range(13))]
        arms._sweep(g, mat, coil, (0, 1, 0), 5, .8)
    for y in straps:
        g.loft(strap, 'y', [(y - .95, x, z, radius, radius), (y - .8, x, z, radius + .35, radius + .3),
                            (y + .8, x, z, radius + .35, radius + .3), (y + .95, x, z, radius, radius)], n=20)


def coat(g, long, plain=False, shape=None):
    """Shared jacket body. Belt, collar and buckles are cut separately."""
    from operator_mesh import _jacket

    def keep(mat, verts, ring):
        if getattr(g.bone, '__name__', '') != 'coat_weights':
            return False
        # Plain fronts lose the chest pockets with their studs and hem piping.
        return not plain or mat == 'black' or ring in (24, 6)

    def cut(verts, ring):
        # Slope the shoulders and take in the chest of the shared coat.
        out = []
        for x, y, z in (shape(verts, ring) if shape else verts):
            chest = rise(z, 104, 114)
            # Level the hem, which the shared cut drops into a tail at the back.
            z += 4.6 * (1 - rise(z, 82, 98)) * rise(-x, 2, 12)
            out.append((x * (1 - .04 * chest), y * (1 - .07 * chest), z - 1.6 * rise(z, 132, 143) * rise(abs(y), 9, 21)))
        return out

    with tailor(g, swap={'black': 'brass'}, keep=keep, shape=cut):
        _jacket(g, not long)
    # Straps are laid over the finished cloth.
    verts, faces, *_ = max(g.parts['Body'], key=lambda part: len(part[0]) if getattr(part[2], '__name__', '') == 'coat_weights' else 0)
    g.torso = BVHTree.FromPolygons(verts, faces)


def tall_boots(g):
    """One leather upper from the welt of the shared sole to below the knee."""
    from operator_mesh import _shell as sculpt
    for s, side in ((1, 'l'), (-1, 'r')):
        y = 12 * s

        def weights(x, v, z, side=side):
            t = rise(z, 7, 17)
            return {'foot_' + side: 1 - t, 'calf_' + side: t} if 0 < t < 1 else {('calf_' if t else 'foot_') + side: 1}

        g.part('Body', weights)

        def last(x, v, z, a, s=s, y=y):
            """Waist and toe of the foot below, creases around the ankle above."""
            leg = rise(z, 8, 15)
            arch = exp(-((x - 3.2) / 4.65) ** 2)
            wide = .77 + .17 * min(1, max(0, (x + 5) / 15)) - .08 * arch
            soft = _ankle(z)
            wave = soft * (.36 * sin(1.15 * z + 2 * sin(a + s)) + .1 * sin(2.1 * z - 3 * a))
            wave += .2 * bump(z, 9.6, .8) * max(0, cos(a)) - .2 * bump(z, 11.2, .8) * max(0, cos(a))
            return (x + wave * cos(a), y + (v - y) * (wide + (1 - wide) * leg) + s * x * .069 * (1 - leg) + wave * sin(a),
                    z + max(0, x - 16.4) ** 1.55 * .145 + .5 * soft * sin(a * 2 + s))

        sculpt(g, 'leather', [
            (2.95, 6.5, y, 14.3, 6), (4.2, 6.5, y, 14.3, 6.1), (5.4, 6.25, y, 13.9, 6.05), (6.4, 5.7, y, 13.1, 5.95), (7.4, 4.8, y, 12, 5.9),
            (8.4, 3.7, y, 10.8, 5.9), (9.4, 2.75, y, 9.8, 5.95), (10.4, 2, y, 9, 6), (11.6, 1.3, y, 8.35, 6.1), (13, .7, y, 7.8, 6.3),
            (14.5, .3, y, 7.5, 6.5), (16, 0, y, 7.4, 6.7), (17.5, 0, y, 7.45, 6.8),
            (19, -.1, y, 7.6, 7), (21, -.3, y, 7.9, 7.3), (24, -.5, y, 8.2, 7.6), (28, -.7, y, 8.6, 8), (32, -.8, y, 8.9, 8.2),
            (36, -.7, y, 9, 8.3), (39, -.5, y, 9, 8.3), (40.4, -.4, y, 8.9, 8.2), (40.8, -.4, y, 8.2, 7.5)], last, n=24, power=.92)


def _ankle(z):
    return rise(z, 10, 14) * (1 - rise(z, 26, 38))

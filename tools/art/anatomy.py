"""Original face, neck and ears shared by the soldiers. Centimetres, facing +X."""

from bisect import bisect_right
from math import cos, exp, pi, sin, sqrt, tau

# Height, front, back and half width of the bare skull and neck.
_OUTLINE = (
    (145, 5.2, -7.2, 6.5), (148, 4.5, -6.8, 5.8), (150.5, 4.6, -6.6, 5.6),
    (152.2, 5.5, -6.6, 5.6), (153.3, 7.9, -6.7, 5.7), (154.2, 9.3, -6.8, 5.95),
    (155.2, 9.55, -7, 6.25), (156.2, 9.3, -7.3, 6.45), (157.2, 9.45, -7.7, 6.6),
    (158, 9.5, -8, 6.7), (159, 9.6, -8.4, 6.8), (160.5, 9.4, -9, 6.95),
    (162, 9.25, -9.5, 7.1), (163.5, 9.2, -9.8, 7.2), (165.3, 9.2, -10, 7.2),
    (167.3, 9.75, -10.1, 7.2), (169, 9.8, -10, 7.3), (171, 9.4, -9.5, 7.25),
    (173, 8.3, -8.4, 6.6), (174.8, 6.4, -6.6, 5.4), (176.2, 3.8, -4.1, 3.5),
    (177, .9, -1.2, .9),
)
_HEIGHTS = (
    145, 147, 149, 150.5, 151.6, 152.4, 153, 153.6, 154.3, 155, 155.7, 156.3, 156.8,
    157.2, 157.5, 157.75, 158, 158.3, 158.7, 159.2, 159.7, 160.1, 160.5, 161, 161.6,
    162.3, 163, 163.6, 164.1, 164.5, 164.8, 165.1, 165.4, 165.7, 166, 166.4, 166.9,
    167.5, 168.2, 169.2, 170.6, 172.2, 173.8, 175.2, 176.3, 177,
)
EYE = (6.72, 3.12, 165.2)


def _outline(z):
    rows = _OUTLINE
    i = min(max(bisect_right([r[0] for r in rows], z) - 1, 0), len(rows) - 2)
    p0, p1, p2, p3 = (rows[max(0, min(len(rows) - 1, i + k))] for k in (-1, 0, 1, 2))
    t = min(1, max(0, (z - p1[0]) / (p2[0] - p1[0])))
    out = []
    for a, b, c, d in zip(p0[1:], p1[1:], p2[1:], p3[1:]):
        m = (c - a) / (p2[0] - p0[0]) * (p2[0] - p1[0])
        n = (d - b) / (p3[0] - p1[0]) * (p2[0] - p1[0])
        out.append((2*t**3 - 3*t*t + 1) * b + (t**3 - 2*t*t + t) * m +
                   (3*t*t - 2*t**3) * c + (t**3 - t*t) * n)
    return out


def _bump(d, s):
    return exp(-(d / s) ** 2)


def _step(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def lid(y, z):
    """One inside the almond between the lids, falling to zero over a thin rim."""
    v = abs(y) - EYE[1]
    h = z - EYE[2] - .07 * v
    top, low = .33 * (1 - (v / 1.42) ** 2), .32 * (1 - (v / 1.42) ** 2)
    return _step(1 + min(top - h, h + low) / .2)


def _relief(y, z):
    """Forward displacement of the front of the face."""
    s = abs(y)
    r = 0
    # Nose. The bridge narrows, the tip and wings swell and the base undercuts.
    along = _step((167 - z) / 5.6) * _step((z - 159.9) / 1.05)
    r += 2.05 * along * _bump(y, .72 + .4 * _step((164.8 - z) / 3.4))
    r += .5 * _bump(z - 161.35, .95) * _bump(y, .95)
    r += .95 * _bump(s - 1.36, .55) * _bump(z - 160.95, .68)
    r -= .5 * _bump(s - 2.35, .45) * _bump(z - 161.2, 1.3)
    # Brow ridge, orbit and lids.
    r += .5 * _bump(z - 167.35 + .06 * (s - 3) ** 2, .75) * _bump(s - 2.9, 2.2)
    r -= 1.05 * _bump(s - 2.85, 1.65) * _bump(z - 165.45, 1.25)
    r += .42 * _bump(z - 166.05 + .16 * (s - 3.15) ** 2, .28) * _bump(s - 3.2, 1.5)
    r += .22 * _bump(z - 164.25 - .1 * (s - 3.1) ** 2, .45) * _bump(s - 3.1, 1.5)
    r -= 1.3 * lid(y, z)
    # Cheekbones, hollow cheeks and the fold beside the mouth.
    r += .55 * _bump(s - 4.9, 1.5) * _bump(z - 162.7, 1.35)
    r -= .5 * _bump(s - 5, 1.35) * _bump(z - 158.2, 1.8)
    r -= .2 * _bump(s - 2.1 - .32 * (160.5 - z), .3) * _step((161 - z) / 1) * _step((z - 156.6) / 1)
    # Lips over a parted line, philtrum and chin.
    mouth = max(0, 1 - (s / 2.55) ** 2)
    r += .5 * mouth ** .6 * _bump(z - 158.32 + .1 * _bump(y, .3), .42)
    r += .62 * mouth ** .7 * _bump(z - 157.05, .5)
    r -= .55 * mouth ** .45 * _bump(z - 157.72 - .02 * s * s, .17)
    r -= .16 * _bump(y, .3) * _bump(z - 159.3, .55)
    r -= .3 * _bump(z - 156.05, .42) * _bump(y, 2)
    r += .35 * _bump(z - 154.6, .85) * _bump(y, 1.5)
    # Folds from the nose to the mouth, bags below the eyes and two furrows in the brow.
    r -= .2 * _bump(s - 2.5 - .42 * (160.6 - z), .34) * _step((z - 156.6) / .8) * _step((161 - z) / .8)
    r += .13 * _bump(z - 163.75, .34) * _bump(s - 3.1, 1.3)
    r -= .12 * _bump(z - 163.2, .3) * _bump(s - 3, 1.4)
    r -= .12 * (_bump(z - 169.2, .3) + _bump(z - 170.6, .3)) * _step((5 - s) / 1.5)
    r -= .16 * _bump(s - .55, .22) * _bump(z - 167.6, .8)
    return r


def surface(angle, z):
    """Point on the bare head. Angle zero faces forward."""
    front, back, half = _outline(z)
    ca, sa = cos(angle), sin(angle)
    # The jaw and face are flatter than an ellipse, the occiput is round.
    face = _step((z - 152.5) / 3) * _step((174 - z) / 5)
    power = 1 - .1 * face * (ca > 0) * _step((z - 155) / 6)
    x = (front if ca > 0 else -back) * (abs(ca) ** power) * (1 if ca > 0 else -1)
    y = half * abs(sa) ** (1 - .1 * face) * (1 if sa > 0 else -1)
    # Tuck the jaw below the ears so the angle of the mandible reads.
    # The cheeks close toward the chin, wide at the bone and lean below it.
    y *= 1 - (.2 * _step((160.5 - z) / 6) + .05 * _step((171 - z) / 9)) * max(0, ca) ** .7 * _step((z - 151) / 2)
    x += _relief(y, z) * _step((ca - .22) / .3) * _step((z - 152.6) / 1.2)
    if ca < 0:
        x -= .35 * _bump(z - 166, 4)
    return x, y, z


def _angles():
    """Crowd columns around the nose, mouth and eyes. Mirror them exactly."""
    half = [.0, .035, .07, .105, .14, .175, .21, .25, .285, .32, .355, .39, .425, .46,
            .495, .53, .57, .62, .69, .78, .89, 1.02, 1.18, 1.36, 1.57, 1.82, 2.1, 2.42, 2.76]
    return [-a for a in reversed(half[1:])] + half + [pi]


def complexion(tone, stubble=.35, hair=(.05, .035, .025), moustache=0, grime=.3, bald=False):
    """Return a painter with lips, lids, brows, shaved jaw and field dirt."""
    def paint(x, y, z):
        s = abs(y)
        front = _step((x - 1) / 4)
        color = list(tone)

        def mix(other, t):
            t = min(1, max(0, t))
            for i in range(3):
                color[i] += (other[i] - color[i]) * t

        flush = [tone[0] * 1.02, tone[1] * .76, tone[2] * .7]
        mix(flush, .5 * front * (_bump(s - 4.4, 1.7) * _bump(z - 162, 1.6) +
                                 _bump(y, 1.1) * _bump(z - 160.9, 1) + _bump(s - 7.3, .8)))
        lips = max(0, 1 - (s / 2.6) ** 2) ** .5 * _step((.85 - abs(z - 157.7)) / .3) * front
        mix([tone[0] * .78, tone[1] * .5, tone[2] * .47], .75 * lips)
        mix([tone[0] * .2, tone[1] * .12, tone[2] * .1],
            .9 * front * max(0, 1 - (s / 2.4) ** 2) ** .5 * _bump(z - 157.72, .15))
        socket = _bump(s - 3.1, 1.7) * _bump(z - 165.2, 1.1) * front
        mix([c * .55 for c in tone], .55 * socket)
        beard = front * _step((160.4 - z) / 1.2) * _step((z - 151.6) / 1.6) * (1 - lips)
        beard = max(beard, _step((x + 1) / 2) * _step((163 - z) / 2) * _step((s - 5.4) / 1) * _step((z - 152.5) / 2))
        mix([.55 * tone[0] * .7, .55 * tone[1] * .76, .55 * tone[2] * .85], .5 * stubble * beard)
        mix(hair, moustache * front * _step((2.7 - s) / .7) * _bump(z - 159.15 + .12 * s, .5))
        arch = z - 167.35 + .07 * (s - 3.4) ** 2 - .12 * (s - 3)
        brow = front * _bump(arch, .46) * _step((s - 1.1) / .5) * _step((5.3 - s) / .8)
        mix(hair, .55 * brow)
        scalp = _step((z - 170.6 + .5 * max(0, x) * .3 + 0) / .8) if x > 2 else _step((z - 160.5) / 1.6)
        scalp *= not bald
        mix(hair, .8 * scalp)
        dirt = .5 + .5 * sin(1.7 * x + 2.1 * y) * sin(1.3 * z + .8 * y)
        mix([.2, .15, .1], grime * .3 * dirt)
        return (*color, min(1, max(.45 * stubble * beard, brow, scalp, moustache * front * _bump(z - 159, .7) * (s < 2.8))))
    return paint


def _iris(side, color):
    cx, cy, cz = EYE

    def paint(x, y, z):
        d = sqrt((y - side * (cy - .06)) ** 2 + (z - cz - .06) ** 2)
        if d < .22:
            return .01, .01, .01
        if d < .64:
            return color
        return .27, .23, .2
    return paint


def head(g, tone, eyes=(.09, .045, .02), ears=True, **look):
    """Skinned bare head and neck with separate eyes. Call before headgear."""
    def weights(x, y, z):
        if z <= 146:
            return {'spine_03': 1.0}
        if z < 151:
            t = (z - 146) / 5
            return {'spine_03': 1 - t, 'neck_01': t}
        if z < 154.5:
            t = (z - 151) / 3.5
            return {'neck_01': 1 - t, 'head': t}
        return {'head': 1.0}

    g.part('Body', weights)
    keep, g.paint = g.paint, complexion(tone, **look)
    angles = _angles()
    n = len(angles)
    verts = [surface(a, z) for z in _HEIGHTS for a in angles]
    faces = [tuple(reversed(range(n)))]
    for j in range(len(_HEIGHTS) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range(len(verts) - n, len(verts))))
    g.mesh('skin', verts, faces, smooth=True)
    g.part('Body', 'head')
    if ears:
        g.paint = complexion(tone, stubble=0, bald=True)
        for s in (-1, 1):
            ear(g, s)
    for s in (-1, 1):
        g.paint = _iris(s, eyes)
        g.oval('eye', (EYE[0], s * EYE[1], EYE[2]), (1.22, 1.22, 1.22), n=16, rings=10,
               rot=(0, 90, 0))
    g.paint = keep


def ear(g, s):
    """Curled rim around a hollow bowl, tilted back from the jaw."""
    n = 18
    verts, faces = [], []
    for depth, scale in ((-.5, .72), (.05, .97), (.4, 1), (.45, .88), (.02, .76), (.2, .6), (.12, .5), (-.35, .36), (-.4, .12)):
        for i in range(n):
            t = tau * i / n
            wide = 1.3 + .38 * sin(t)
            x = -1.05 + scale * wide * cos(t) - .32 * scale * sin(t)
            z = 163.1 + scale * (2.95 if sin(t) > 0 else 2.75) * sin(t)
            flare = .85 * max(0, .5 - cos(t)) * scale + .1 * sin(3 * t) * (scale < .7)
            verts.append((x, s * (7 + depth + flare), z))
    for j in range(8):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.extend([tuple(reversed(range(n))), tuple(range(8 * n, 9 * n))])
    g.mesh('skin', verts, faces, smooth=True)

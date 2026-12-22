"""Raven and Taiga, two original modern teams on the shared Field skeleton.

Raven wears dark petrol cloth, a helmet with headset and pale recognition bands.
Taiga wears a pale hooded smock, an ochre face cloth and a tall field pack.
Dimensions in cm. Both use the shared atlas and no maps of their own.
"""

from math import cos, exp, pi, radians, sin, tau

from mathutils import Matrix

import arms
import modern_face as period
from headgear import _goggles, _helmet, _rings
from operator_mesh import _backbone, _jacket, _leg, _carrier, _pouch, _shell, _transition
from wardrobe import dye

RAVEN = dye(wool=(36, 58, 68), twill=(38, 54, 60), canvas=(58, 66, 70), webbing=(70, 78, 80),
            glove=(38, 42, 45), leather=(36, 33, 32))
RAVEN_TROUSERS = RAVEN | dye(wool=(47, 54, 60))
BANDS = {}  # The undyed wool tile is the palest cloth in the atlas.
TAIGA = dye(wool=(142, 143, 133), canvas=(78, 84, 56), webbing=(92, 90, 62),
            leather=(46, 38, 30), glove=(58, 56, 44)) | {'brass': (.16, .17, .17)}
OCHRE = TAIGA | dye(canvas=(140, 98, 46))


def _covered_head(g, skin, hair, eyes):
    """Modelled head without the parts that cloth and headgear always hide."""
    inner = g.mesh

    def mesh(mat, verts, faces, smooth=False, ring_size=None):
        n = ring_size
        mean = [sum(axis) / len(verts) for axis in zip(*verts)]
        if mean[2] < 150 or abs(mean[1]) > 7 or abs(mean[2] - 159.45) < .1 or len(verts) == 150:
            return
        if len(verts) > 1000:
            # Thin the rows of the jaw and crown. Keep the eye region dense.
            rows = [verts[i:i + n] for i in range(0, len(verts) - 2, n)]
            rows = [row for i, row in enumerate(rows)
                    if 158.5 < row[0][2] < 168 or i % 4 == 0 or i == len(rows) - 1]
            # Sink covered skin so it stays hidden at the coarse distance levels.
            rows = [[(x * .93, y * .93, z) for x, y, z in row] if row[0][2] < 161 else row for row in rows]
            count = len(rows)
            tips = [tuple(sum(axis) / n for axis in zip(*row)) for row in (rows[0], rows[-1])]
            verts = [v for row in rows for v in row] + tips
            faces = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
                     for k in range(count - 1) for i in range(n)]
            for start, step, tip in ((0, -1, count * n), ((count - 1) * n, 1, count * n + 1)):
                faces.extend((start + i, start + (i + step) % n, tip) for i in range(n))
        inner(mat, verts, faces, smooth, ring_size)

    g.mesh = mesh
    try:
        period.head(g, skin, hair, eyes=eyes)
    finally:
        g.mesh = inner


def _face_cloth(g, mat, top, lift=.45):
    """Gaiter over the nose and jaw, following the modelled face underneath."""
    def weights(x, y, z):
        return _transition(z, [(147, 'neck_01'), (153, 'head')])

    g.part('Body', weights)
    n = 30
    rows = []
    heights = [146, 148, 150, 151.6, 153, 154.4, 155.8, 157.2, 158.6, 159.8, 160.8, 161.6, 162.2]
    for k, h in enumerate(heights):
        row = []
        for i in range(n):
            a = tau * i / n
            c, v = cos(a), sin(a)
            # The hem peaks on the nose and dips under the eyes.
            t = max(0, (h - 157) / 5.2)
            z = h + t * (top - 162.2 + .9 * max(0, c) ** 30 - .5 * exp(-((abs(v) - .45) / .2) ** 2) * (c > 0))
            x, y, _ = period._face(max(z, 151.8), a)
            loose = max(0, (153 - h) / 7)
            crease = .26 * sin(2.3 * h + 2.6 * v + 1.2 * c) + .16 * sin(6 * a + 1.1 * h)
            grow = lift + .5 * loose + crease * (.35 + .65 * min(1, abs(v) * 1.6))
            grow += .75 * max(0, c) ** 24 * exp(-((h - 159.8) / 2.2) ** 2)
            if k == len(heights) - 1:
                grow = lift + .18
            row.append((x + c * grow - loose * .8, y + v * grow, z))
        rows.append(row)
    inner = [(x * .93, y * .93, z - .1) for x, y, z in rows[-1]]
    rows.append(inner)
    arms._shell(g, mat, rows)


def _balaclava(g, mat, lift=.95):
    """Knit hood with an open eye line, closed under the helmet."""
    g.part('Body', 'head')
    rows = []
    for i in range(29):
        a = radians(56 + 248 * i / 28)
        c, v = cos(a), sin(a)
        row = []
        for z, d in ((150.8, .1), (151.2, lift), (156, lift), (162, lift), (168, lift), (173, lift),
                     (173, .1), (162, .1)):
            x, y, _ = period._face(max(z, 151.8), a)
            fold = .16 * sin(1.4 * z + 3 * a) * (d == lift)
            row.append((x + c * (d + fold), y + v * (d + fold), z))
        rows.append(row)
    arms._shell(g, mat, rows)
    rows = []
    for z, d in ((167.3, .1), (167.1, .75), (168.4, .95), (171, .95), (173.5, .8), (173.6, .1)):
        row = []
        for i in range(22):
            a = tau * i / 22
            x, y, _ = period._face(z, a)
            row.append((x + cos(a) * d, y + sin(a) * d, z))
        rows.append(row)
    arms._shell(g, mat, rows)


def _raised_goggles(g):
    """Goggles pushed up on the cap, held by a band."""
    g.part('Helmet', 'head')
    lift = (Matrix.Translation((2.6, 0, 166)) @ Matrix.Rotation(radians(-32), 4, 'Y')
            @ Matrix.Diagonal((.93, .86, .86, 1)) @ Matrix.Translation((0, 0, -165)))
    with period.tailor(g, move=lift):
        _goggles(g, 'rubber', 'black')
    band = []
    for dz, d in ((-1.1, 0), (-1.1, .6), (1.1, .6), (1.1, 0)):
        band.append([(-.5 + (11.1 + d) * cos(tau * i / 28), (9 + d) * sin(tau * i / 28),
                      171 + dz + 1.2 * cos(tau * i / 28)) for i in range(28)])
    arms._shell(g, 'webbing', band)


def _tucked(verts, ring):
    """Draw the coat skirt in, so it stays under the outer smock."""
    return [(x * k, y * k, z) for x, y, z in verts
            for k in [1 - .17 * min(1, max(0, (95 - z) / 6))]]


def _legs(g, modern):
    for s, side in ((1, 'l'), (-1, 'r')):
        _leg(g, s, side, modern)


def _arm_bands(g):
    """Pale band around each upper arm, following the sleeve."""
    g.dye = BANDS
    for side in ('l', 'r'):
        shoulder, elbow = arms._ARMS[side][:2]
        axis = arms._unit(arms._diff(elbow, shoulder))
        up, across = arms._frame(axis, (0, 0, 1))
        g.part('Arms', 'upperarm_' + side)
        rows = []
        for d, r in ((1.8, 8.6), (2.1, 10.3), (5.4, 10), (5.7, 8.3)):
            rows.append([arms._offset(arms._offset(arms._offset(shoulder, axis, d), up,
                                                   r * cos(pi * i / 7)),
                                      across, .97 * r * sin(pi * i / 7)) for i in range(14)])
        arms._shell(g, 'wool', rows)


def _holster(g):
    g.part('Gear', 'thigh_r')
    g.loft('webbing', 'z', [(z, .2, -11.4, 11, 9.9) for z in (81.4, 83.6)], n=20, power=.9)
    g.loft('polymer', 'z', [(66, 2.4, -21.2, 2.6, 1.6), (68, 2.2, -21.3, 3.3, 2),
                            (78, 1.6, -21.6, 4.2, 2.2), (84, 1.2, -21.7, 4.4, 2.1)], n=12, power=.5)
    g.loft('black', 'z', [(83, -1, -21.7, 2.2, 1.3), (90, -2.8, -21.8, 2.3, 1.4),
                          (91, -3, -21.8, 1.9, 1.1)], n=10, power=.5)


def _raven_gear(g):
    """Front magazines, a radio and one flat back pack with a pale panel."""
    g.part('Gear', _backbone)
    for i in (-1, 0, 1):
        _pouch(g, 18.4, i * 8.82, 109.9, 8.58, 16.4 + i * .52, True)
        # Magazine floor plates show above the open top of each pouch.
        g.box('polymer', (18, i * 8.82, 127.4 + i * .52), (2.6, 6, 4.4), .5, rot=(0, -6, 0))
        g.box('rubber', (18, i * 8.82, 129.7 + i * .52), (3, 6.4, .9), .3, rot=(0, -6, 0))
    g.box('polymer', (-6, 20.6, 122), (6.6, 4.4, 15), .75)
    g.box('canvas', (-6, 20.6, 117.6), (7.6, 5.4, 9), .9)
    g.rod('rubber', (-7, 20.4, 129), (-9.6, 20.2, 150), .6, n=8, end_radius=.31)
    g.loft('canvas', 'z', [(106.4, -18.8, 0, 2.6, 10.6), (108, -19.4, 0, 3.8, 12.2),
                           (124, -19.8, 0, 3.8, 12.2), (138, -17.8, 0, 3.6, 11.6),
                           (143.6, -15.8, 0, 2.4, 9.6)], n=16, power=.42)
    for z in (111, 117):
        g.loft('webbing', 'z', [(z - 1.1, -19.5, 0, 4.1, 12.5), (z + 1.1, -19.6, 0, 4.1, 12.5)],
               n=16, power=.42)
    for s in (-1, 1):
        g.box('polymer', (-23.7, s * 7, 114), (1, 2.8, 3.4), .3)
    g.dye = BANDS
    g.box('wool', (-23.2, 0, 129), (1.2, 14, 4), .4, rot=(0, 6, 0))
    g.dye = RAVEN


def _comms(g):
    """Push-to-talk switch with its lead, a chest light and a rolled tourniquet."""
    g.part('Vest', _backbone)
    g.box('polymer', (14.6, 9.6, 133), (2, 3.6, 5), .5, rot=(0, -10, 0))
    g.rod('rubber', (15.4, 9.6, 133.4), (16.2, 9.6, 133.6), 1.1, n=12)
    lead = [(14.6, 10, 135), (13.4, 12.6, 139), (9, 15, 143), (2, 15.6, 141.5), (-5, 19.4, 129)]
    for a, b in zip(lead, lead[1:]):
        g.rod('rubber', a, b, .36, n=6)
    g.rod('black', (13.4, -12.8, 128), (13.4, -12.8, 136), 1.15, n=12)
    g.rod('steel', (13.4, -12.8, 136), (13.4, -12.8, 137.4), 1.5, n=12)
    g.rod('webbing', (16.4, -4.6, 129.4), (16.4, 4.6, 129.4), 1.2, n=10)
    g.rod('black', (17.3, -2.4, 129.9), (17.3, 2.4, 129.9), .4, n=6)


def raven(g):
    g.dye, g.cloth, g.neck = RAVEN, 'wool', 'glove'
    g.kit = 'raven'
    period.flat_paint(g, period.complexion)
    g.dye = RAVEN_TROUSERS
    _legs(g, True)
    g.dye = RAVEN
    # Keep the snug inner collar without the loose shoulder wrap and its tails.
    with period.tailor(g, keep=lambda mat, v, ring: mat != 'glove' or ring == 24):
        _jacket(g, True)
    _covered_head(g, (188, 142, 116), (62, 46, 34), eyes=(82, 104, 112))
    _face_cloth(g, 'glove', 162.3)
    _balaclava(g, 'glove')
    _helmet(g, True)
    _carrier(g, True)
    _comms(g)
    _raven_gear(g)
    _holster(g)
    with period.tailor(g, keep=lambda mat, v, ring: mat not in ('brass', 'edge')):
        arms.build(g, True)
    _arm_bands(g)


def _hood(g):
    """Raised smock hood, one closed skin from the lining to the outer cloth."""
    g.part('Helmet', 'head')

    def shape(up, y, x, a):
        top, side = cos(a), sin(a)
        front = max(0, (x + 6) / 15)
        fold = (.5 * sin(5 * a + .5 * x) + .3 * sin(9 * a - .8 * x)
                + .7 * exp(-((x + 5 + 3 * side * side) / 1.6) ** 2) * side * side)
        taper = 1 - .1 * max(0, top) ** 3
        return (x + front * (2.1 * top - 1.6 * max(0, -top)) + .25 * fold,
                y * taper + fold * side, up + fold * top + 1.1 * exp(-((x + 7) / 5) ** 2) * max(0, top))

    lining = [(-12.6, 165, 0, 2, 1.6), (-12, 165, 0, 7.4, 6), (-9.5, 165, 0, 11.6, 9.4),
              (-4, 165, 0, 13.4, 10.9), (3, 165, 0, 13.5, 11.2), (8.4, 165, 0, 12.6, 10.9)]
    outer = [(9.5, 165, 0, 12.8, 11.2), (9.9, 165, 0, 13.8, 12.1), (9, 165, 0, 14.6, 12.7),
             (7.6, 165, 0, 14.2, 12.3), (3, 165, 0, 14.9, 12.5), (-1, 164.9, 0, 15, 12.4),
             (-5, 164.7, 0, 14.8, 12), (-9, 164.3, 0, 13.7, 11), (-12.4, 163.6, 0, 11, 8.9),
             (-14.6, 162.8, 0, 6.8, 5.6), (-15.4, 162.3, 0, 2, 1.7)]
    _rings(g, 'wool', lining + outer, shape, n=44, power=1)
    edge = [shape(165 + 13.9 * cos(pi * i / 20), 12.2 * sin(pi * i / 20), 9.6, pi * i / 20)
            for i in range(41)]
    for a, b in zip(edge, edge[1:]):
        g.rod('canvas', a, b, .5, n=6)
    crown = [shape(165 + h, 0, x, 0) for x, h in ((9.4, 14.3), (3, 15), (-5, 14.6), (-9, 13), (-12.4, 9.6))]
    for a, b in zip(crown, crown[1:]):
        g.rod('wool', a, b, .34, n=6)
    for s in (-1, 1):
        g.rod('webbing', (11, s * 5.8, 152.8), (12.6, s * 5.2, 144), .3, n=6)
        g.box('black', (12.6, s * 5.2, 144.6), (1.3, 1.3, 2), .3)


def _cap(g):
    """Dark knit cap under the hood."""
    g.part('Helmet', 'head')
    _rings(g, 'canvas', [
        (168.4, -.4, 0, 10.4, 8.4), (168.2, -.4, 0, 11.5, 9.4), (170.4, -.4, 0, 11.6, 9.4),
        (171.2, -.4, 0, 11.2, 9), (174.4, -.6, 0, 9.2, 7.7), (177.2, -.6, 0, 5.2, 4.5),
        (178.2, -.6, 0, 1.6, 1.4)], lambda x, y, z, a: (x, y, z), n=24)


def _smock_hem(g):
    """Second layer over the hips that hides the trousers in a wide stance."""
    def weights(x, y, z):
        if z >= 97.5:
            return _backbone(x, y, z)
        pull = min(.97, (98 - z) / 17) * min(1, abs(y) / 5.5)  # Follow the trousers.
        return {'pelvis': 1 - pull, 'thigh_l' if y > 0 else 'thigh_r': pull} if pull > .001 else {'pelvis': 1}

    def drape(x, y, z, a):
        loose = min(1, max(0, (97 - z) / 12))
        r = loose * (.7 * sin(6 * a + .1 * z) + .4 * sin(11 * a))
        return x + r * cos(a), y + r * sin(a), z + loose * (2.2 * cos(a) + .7 * sin(4 * a))

    g.part('Body', weights)
    _shell(g, 'wool', [
        (76.6, -2.3, 0, 14.8, 22.2), (77.4, -2.3, 0, 15.3, 22.8), (80.4, -2.2, 0, 15.4, 22.8),
        (84, -2, 0, 15.3, 22.4), (88, -1.9, 0, 15.2, 21.6), (92, -1.6, 0, 14.8, 20.2),
        (96, -.9, 0, 13.5, 18.5), (98, -.3, 0, 12, 17)], drape, n=36)
    _shell(g, 'canvas', [(77.8, -2.3, 0, 14.8, 22.3), (78.6, -2.3, 0, 16, 23.6),
                         (81.4, -2.2, 0, 16.2, 23.6), (82, -2.2, 0, 14.9, 22.3)], drape, n=36)
    # Slanted hand pockets, and a buttoned fly.
    for s in (-1, 1):
        g.box('canvas', (12.6, s * 10.6, 91), (1.6, 7.6, 3), .5, rot=(s * 10, 4, s * 22))
    g.loft('wool', 'z', [(80.5, 13.2, 0, .9, 2.1), (88, 13.2, 0, .9, 2.1), (96, 12.7, 0, .9, 2.1)], n=10, power=.5)
    for z in (83, 90):
        g.rod('black', (13.6, 0, z), (14.6, 0, z), .7, n=10)


def _rig(g):
    """Moss chest rig with a wide H back."""
    g.part('Vest', _backbone)
    g.loft('canvas', 'z', [(107.4, 6.4, 0, 7.4, 17.4), (108.6, 6.4, 0, 8.1, 18.8),
                           (117.6, 6.5, 0, 8.3, 19.3), (118.8, 6.4, 0, 7.6, 18.2)], n=24, power=.62)
    g.loft('webbing', 'z', [(z, -.1, 0, 14.4, 20.7) for z in (111.6, 114.8)], n=24, power=.79)
    for s in (-1, 1):
        for front in (-1, 1):
            g.loft('canvas', 'z', [
                (112, front * 13.9, s * 9.6, 1.1, 2.7), (122, front * 13.7, s * 9.8, 1.2, 2.8),
                (131, front * 13.3, s * 10, 1.2, 2.8), (138, front * 12.3, s * 10.5, 1.4, 2.8),
                (143.5, front * 9.8, s * 11.5, 1.7, 2.8), (146.6, front * 6.4, s * 12, 2, 2.8),
                (148.5, front * 3.2, s * 12, 3.6, 2.6), (149.1, front * 1, s * 12, 1.8, 2.3)
            ], n=10, power=.47)
        g.box('black', (15, s * 9.8, 132.5), (1.3, 5.6, 3), .4, rot=(0, -5, 0))


def _field_pack(g):
    g.part('Gear', _backbone)
    g.loft('canvas', 'z', [(106, -19.8, 0, 4.4, 12), (107.6, -20.4, 0, 6.2, 13.8),
                           (122, -20.6, 0, 6.8, 14.2), (137, -19.2, 0, 6, 13.2),
                           (140.6, -18, 0, 4.2, 11.4)], n=20, power=.5)
    g.loft('webbing', 'z', [(130.5, -20.4, 0, 7.1, 14.5), (133, -20.4, 0, 7.4, 14.8),
                            (139.4, -18.7, 0, 6.2, 13.3), (142, -17.4, 0, 3.8, 10.8)], n=20, power=.5)
    g.loft('canvas', 'z', [(108.5, -26.7, 0, 1.4, 7.8), (110, -27.4, 0, 2.6, 9),
                           (121, -27.4, 0, 2.5, 9), (122.6, -26.8, 0, 1.4, 8)], n=14, power=.45)
    for s in (-1, 1):
        g.box('leather', (-27.8, s * 6.2, 126.4), (.9, 2.2, 11), .3, rot=(0, 2, 0))
        g.box('steel', (-28.4, s * 6.2, 123.4), (.7, 2.9, 2.4), .25)
    g.dye = OCHRE
    g.loft('canvas', 'y', [(-17.4, -21, 101.6, 3.6, 3.6), (-16, -21, 101.6, 5, 5),
                           (0, -21, 101.6, 4.9, 4.9), (16, -21, 101.6, 5, 5),
                           (17.4, -21, 101.6, 3.6, 3.6)], n=16)
    g.dye = TAIGA
    for s in (-1, 1):
        g.rod('leather', (-21, s * 8, 101.6), (-21, s * 10.4, 101.6), 5.35, n=16)


def _taiga_pouches(g):
    g.dye = TAIGA | dye(wool=(86, 90, 60))
    g.part('Gear', _backbone)
    for i, y in enumerate((-13.2, -4.4, 4.4, 13.2)):
        x = 16.6 if i in (1, 2) else 14.7
        _pouch(g, x, y, 105.4, 8.2, 14.6, True)
        g.box('webbing', (x + 3.7, y, 109.2), (.7, 7.4, 1.5), .2)
    g.dye = TAIGA
    # Radio with its aerial on the left strap, knife handle down on the right.
    g.box('polymer', (15.6, 10, 126.4), (3.4, 5, 9.6), .7, rot=(0, -4, 0))
    g.rod('black', (15.2, 11.2, 131), (14.4, 11.6, 146), .42, n=8, end_radius=.22)
    g.rod('black', (15.2, 8.6, 131), (15.1, 8.6, 132.6), .8, n=10)
    g.box('rubber', (17.3, 10, 127.8), (.5, 3.4, 3.6), .2, rot=(0, -4, 0))
    g.box('leather', (15.2, -10, 128.4), (1.4, 3.2, 12), .5, rot=(0, -4, 0))
    g.loft('black', 'z', [(114.6, 15.9, -10, .9, 1.2), (118, 15.8, -10, 1.1, 1.3),
                          (121.6, 15.6, -10, 1, 1.2), (122.4, 15.5, -10, 1.1, 2.3)], n=10, power=.7)


def taiga(g):
    g.kit, g.cloth, g.neck = 'taiga', 'twill', 'canvas'
    g.dye = TAIGA | dye(twill=(92, 96, 66))
    period.flat_paint(g, period.complexion)
    _legs(g, False)
    g.cloth, g.dye = 'wool', OCHRE
    with period.tailor(g, shape=_tucked):
        _jacket(g, False)
    _covered_head(g, (196, 152, 128), (112, 84, 56), eyes=(92, 112, 96))
    _face_cloth(g, 'canvas', 162.1)
    g.dye = TAIGA
    _smock_hem(g)
    _cap(g)
    _raised_goggles(g)
    _hood(g)
    _rig(g)
    _taiga_pouches(g)
    _field_pack(g)
    with period.tailor(g, keep=lambda mat, v, ring: mat not in ('brass', 'edge')):
        arms.build(g, True)


"""The two core factions: a light desert Marine and a dark militia fighter."""

from math import copysign, cos, exp, pi, sin, tau

import anatomy
from headgear import _band, _cover, _fastener, _visor, _panel, _rings, _welt as _piping
from operator_mesh import _backbone, _jacket, _leg, _shell, _transition, _welt
from finishes import baked, dye

# Light desert cloth and a covered round helmet against dark layers and a red
# head wrap. The pair stays distinct in shade and at the size of a far target.
MARINE = dye(twill=("camo", 170, 154, 126), canvas=(142, 124, 94), webbing=(128, 112, 84),
             leather=(126, 104, 76), polymer=(62, 62, 58), black=("strap", 40, 40, 38),
             rubber=(44, 43, 40), tan=(140, 124, 96), lens=("eye", 44, 38, 32), glove=(70, 60, 48),
             wool=(150, 134, 106), steel=(70, 70, 68), edge=(120, 116, 104), scarf=(150, 134, 106))
MILITIA = dye(wool=("shirt", 62, 59, 57), scarf=("check", 206, 194, 178), webbing=(96, 88, 64), canvas=(112, 101, 72),
              leather=(46, 38, 32), rubber=(34, 32, 30), polymer=(46, 47, 45), black=(34, 32, 30),
              steel=(74, 74, 72), walnut=("rubber", 176, 82, 38), edge=(112, 108, 100))
MILITIA_TROUSERS = MILITIA | dye(wool=("shirt", 76, 63, 51), leather=(30, 27, 25))
MILITIA_DARK = MILITIA | dye(canvas=(54, 49, 42), webbing=(62, 56, 46))
MILITIA_BINDING = MILITIA | dye(wool=(84, 92, 98))
MILITIA_BAND = MILITIA | dye(wool=(198, 184, 168))
MARINE_SKIN = (.36, .185, .11)
MILITIA_SKIN = (.24, .122, .066)


def _hand_paint(tone):
    def paint(x, y, z):
        blush = .5 + .5 * sin(1.9 * x + 1.1 * y) * sin(1.6 * z - .7 * y)
        return tone[0] * (.93 + .1 * blush), tone[1] * (.98 - .1 * blush), tone[2] * (.98 - .13 * blush)
    return paint


def _step(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def _ribbon(g, mat, at, path, width, lift=.35, base=-.25, ridges=0):
    """Lay a closed strip over a surface. Path holds angle and height pairs."""
    spots = [at(a, z) for a, z in path]
    rows = []
    for i, (a, _) in enumerate(path):
        p, q = spots[max(0, i - 1)], spots[min(len(spots) - 1, i + 1)]
        t = [v - u for u, v in zip(p, q)]
        out = cos(a), sin(a), .12
        side = t[1] * out[2] - t[2] * out[1], t[2] * out[0] - t[0] * out[2], t[0] * out[1] - t[1] * out[0]
        size = sum(v * v for v in side) ** .5
        half = (width(i / (len(path) - 1)) if callable(width) else width) / 2 / size
        steps = 4 + 4 * ridges
        row = []
        for k in range(steps + 1):
            u = 2 * k / steps - 1
            crown = lift * (1 - .55 * u ** 4) + (.22 * cos(ridges * tau * (u + 1) / 2) if ridges else 0)
            row.append(tuple(c + s * half * u + o * crown for c, s, o in zip(spots[i], side, out)))
        row += [tuple(c + s * half * u + o * base for c, s, o in zip(spots[i], side, out)) for u in (.9, -.9)]
        rows.append(row)
    n = len(rows[0])
    faces = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k)
             for j in range(len(rows) - 1) for k in range(n)]
    faces += [tuple(reversed(range(n))), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    g.mesh(mat, [p for row in rows for p in row], faces, smooth=True)


def _chinstrap(g):
    """Black strap drawn tight along the jaw and under the lip."""
    g.part('Helmet', 'head')
    down = [(1.52, 167.5), (1.45, 164), (1.36, 161), (1.24, 158.6), (1.05, 156.8), (.8, 155.6),
            (.5, 154.9), (.22, 154.6), (0, 154.55)]
    for path in (down + [(-a, z) for a, z in reversed(down[:-1])],):
        _ribbon(g, 'black', anatomy.surface, path, lambda t: 1.5 + .7 * exp(-((t - .5) / .1) ** 2), .32)
    for s in (-1, 1):
        _ribbon(g, 'black', anatomy.surface, [(s * a, z) for a, z in (
            (1.36, 160.4), (1.6, 160.6), (1.9, 161.6), (2.2, 163.4), (2.4, 165.6))], 1.3, .3)
        x, y, z = anatomy.surface(s * 1.33, 160.4)
        g.box('polymer', (x + .1, y + s * .35, z), (1.9, .6, 2.1), .2, rot=(0, 0, 0))


def _soft_pouch(g, mat, flap, x, y, z, size, yaw=0, buckle='black'):
    """A stuffed cloth pouch with a rounded base and an overlapping lid."""
    w, d, h = size
    ca, sa = cos(yaw), sin(yaw)

    def turn(u, v, k, a):
        sag = .5 * exp(-((k - .3 * h) / (.35 * h)) ** 2)
        u += (sag + .12 * sin(5 * a + .9 * k)) * cos(a)
        v += (.7 * sag + .12 * sin(4 * a - k)) * sin(a)
        return x + u * ca - v * sa, y + u * sa + v * ca, z + k + .2 * sin(2 * a)

    _shell(g, mat, [(0, 0, 0, d * .3, w * .34), (.25, 0, 0, d * .42, w * .43),
                    (.16 * h, 0, 0, d * .5, w * .49), (.5 * h, 0, 0, d * .5, w * .5),
                    (.86 * h, 0, 0, d * .47, w * .48), (h, 0, 0, d * .38, w * .42)],
           turn, n=16, power=.6)
    _shell(g, flap, [(.52 * h, .05 * d, 0, d * .53, w * .49), (.56 * h, .05 * d, 0, d * .57, w * .53),
                     (.86 * h, .04 * d, 0, d * .55, w * .53), (1.03 * h, 0, 0, d * .43, w * .47),
                     (1.07 * h, 0, 0, d * .3, w * .36)], turn, n=16, power=.58)
    if buckle:
        for v in (-.02 * w,):
            strap = [turn(.5 * d + e, v, k * h, 0) for k, e in ((.2, .5), (.45, .75), (.6, 1.1), (.85, .95), (1, .3))]
            _piping(g, 'webbing', strap, .5)
        a, b = turn(.62 * d, 0, .6 * h, 0), turn(.62 * d + .5, 0, .6 * h, 0)
        g.rod(buckle, a, b, .55, n=8)


def _shirt_collar(g, mat, lift=0):
    """Turned-down collar, open at the throat."""
    g.part('Body', lambda x, y, z: _transition(z, [(146, 'spine_03'), (153, 'neck_01')]))
    n = 26
    verts, faces = [], []
    course = [(144.5, 8.6, 9.6), (147.5, 7.2, 8), (150.6 + lift, 6.5, 7.1), (151.1 + lift, 6.9, 7.5),
              (150.2 + lift, 7.6, 8.3), (146.6, 8.9, 9.9), (145.9, 8.7, 9.7)]
    for i in range(n + 1):
        a = .34 + (tau - .68) * i / n
        front = max(0, cos(a))
        for k, (z, rx, ry) in enumerate(course):
            drop = 2.6 * front ** 2 + .25 * sin(5 * a + k)
            spread = 1.3 * front ** 3 * (k > 3)
            verts.append((-.6 + (rx + spread) * cos(a), (ry + spread) * sin(a), z - drop))
    m = len(course)
    for i in range(n):
        for k in range(m):
            a, b = i * m + k, i * m + (k + 1) % m
            faces.append((a, b, b + m, a + m))
    faces.extend([tuple(reversed(range(m))), tuple(range(n * m, n * m + m))])
    g.mesh(mat, verts, faces, smooth=True)


def _radio(g, x, y, z, case='polymer'):
    g.box('canvas', (x, y, z), (3.6, 5, 8.6), .8, rot=(0, -8, 0))
    g.box(case, (x - .3, y, z + 5.6), (2.7, 3.9, 4.6), .5, rot=(0, -8, 0))
    g.rod('black', (x - .9, y - 1, z + 7.5), (x - 1, y - 1, z + 9.6), .7, n=8)
    g.rod('rubber', (x - .7, y + 1, z + 7.5), (x - 1.6, y + 1.3, z + 21), .42, n=8, end_radius=.24)
    g.box('webbing', (x + .3, y, z + 5.2), (3.3, 1.5, 6), .3, rot=(0, -8, 0))


# Marine ---------------------------------------------------------------------

def _armor(g):
    """Soft vest with a high collar, laced flanks and three rows of webbing."""
    g.part('Vest', _backbone)

    def quilt(x, y, z, a):
        crease = .22 * sin(7 * a + .21 * z) + .16 * sin(4 * a - .33 * z)
        front = max(0, cos(a))
        crease += 1.7 * front * _step((z - 134) / 7)
        return x + crease * cos(a), y + crease * sin(a), z + .3 * sin(2 * a) - 5.4 * front ** 3 * _step((z - 137) / 7)

    _shell(g, 'canvas', [
        (104.6, 0, 0, 13.6, 18.6), (105.2, 0, 0, 14.6, 19.6), (109, 0, 0, 14.9, 20),
        (114, 0, 0, 15.1, 20.2), (119, 0, 0, 15.3, 20.3), (124, 0, 0, 15.5, 20.2),
        (127, 0, 0, 15.6, 18.6), (130, 0, 0, 15.5, 16.8), (134, -.1, 0, 15.2, 15.6),
        (138, -.2, 0, 14.6, 15.2), (141, -.3, 0, 13.7, 15.4), (143.6, -.5, 0, 12.2, 15.6),
        (145.4, -.6, 0, 10.6, 14.4), (146.4, -.6, 0, 9.6, 12.6)], quilt, n=36, power=.74)
    # Bound edge and front closure.
    g.loft('webbing', 'z', [(104.5, 0, 0, 14.9, 19.9), (106.1, 0, 0, 15.2, 20.3)], n=36, power=.74)
    g.box('canvas', (15.8, 0, 122.4), (.9, 7.4, 34), .4, rot=(0, -1, 0))
    # Stitched webbing leaves visible loops between the bar tacks.
    for z, dx, dy in ((109.4, 15.1, 20.2), (114.2, 15.3, 20.4), (119, 15.5, 20.5), (123.8, 15.7, 20.3)):
        g.loft('webbing', 'z', [(z - 1.25, 0, 0, dx + .12, dy + .1), (z - 1.1, 0, 0, dx + .4, dy + .34),
                                (z + 1.1, 0, 0, dx + .4, dy + .34), (z + 1.25, 0, 0, dx + .12, dy + .1)],
               n=36, power=.74)
    for s in (-1, 1):
        for z in (129, 133.4):
            g.box('webbing', (s * (15.5 if z < 130 else 15.1), 0, z), (.7, 22 if s < 0 else 20, 2.3), .2)
        # Lacing closes a gap below each arm.
        g.box('black', (-.6, s * 20.5, 115), (4.6, .5, 18), .2)
        for i in range(6):
            z = 107.6 + 2.9 * i
            for d in (-1, 1):
                g.rod('webbing', (-.6 - 2.3 * d, s * 20.95, z), (-.6 + 2.3 * d, s * 20.95, z + 2.9), .22, n=6)
        # Padded shoulders reach the sleeve head.
        g.loft('canvas', 'z', [
            (134, 12.6, s * 11, 2, 4.4), (139, 11.6, s * 11.6, 2.1, 4.5), (143.6, 9.2, s * 12.3, 2.3, 4.4),
            (147.4, 5.2, s * 12.7, 3.2, 4.2), (149.6, .4, s * 12.8, 4.6, 4), (150.3, -.6, s * 12.8, 3.4, 3.2)],
            n=16, power=.6)
        g.loft('canvas', 'z', [
            (134, -13, s * 11, 2, 4.4), (140, -11.8, s * 11.8, 2.1, 4.5), (144.4, -9.2, s * 12.4, 2.3, 4.4),
            (148, -5, s * 12.7, 3.2, 4.2), (150, -.6, s * 12.8, 4, 3.8)], n=16, power=.6)
        for x, tilt in ((7.6, 48), (3.6, 20)):
            g.box('webbing', (x, s * 12.6, 146.6 if x > 5 else 149.4), (2, 7.4, .9), .25, rot=(0, tilt, 0))
    # Stand collar, high at the nape and open below the chin.
    n, verts, faces = 30, [], []
    course = [(144.5, 9.8, 10.8), (148, 8.7, 9.5), (153.4, 9, 9.3), (154.2, 9.7, 10), (153, 10.6, 10.9),
              (148, 10.5, 11.3), (144.5, 11.2, 12.2)]
    for i in range(n + 1):
        a = .3 + (tau - .6) * i / n
        front = max(0, cos(a))
        for z, rx, ry in course:
            t = _step((z - 144.5) / 9)
            verts.append((-1.2 + (rx + .1 * sin(6 * a)) * cos(a), ry * sin(a),
                          z - t * 6.4 * front ** 1.5 - 1.5 * front + .25 * sin(4 * a)))
    m = len(course)
    for i in range(n):
        for k in range(m):
            a, b = i * m + k, i * m + (k + 1) % m
            faces.append((a, b, b + m, a + m))
    faces.extend([tuple(reversed(range(m))), tuple(range(n * m, n * m + m))])
    g.part('Vest', lambda x, y, z: _transition(z, [(146, 'spine_03'), (156, 'neck_01')]))
    g.mesh('canvas', verts, faces, smooth=True)
    # Back panel, drag handle and name tape.
    g.part('Vest', _backbone)
    g.box('canvas', (-15.6, 0, 128.5), (1.6, 23, 13.4), .7, rot=(0, 3, 0))
    g.box('webbing', (-16.5, 0, 132.6), (.4, 9.5, 2.3), .15, rot=(0, 3, 0))
    _welt(g, 'webbing', [(-14.4, -6.5, 141), (-14.9, -5, 144.6), (-15.1, 0, 145.6),
                         (-14.9, 5, 144.6), (-14.4, 6.5, 141)], .8)


def _marine_gear(g):
    g.part('Gear', _backbone)
    # Three open-topped double magazine pouches below the chest.
    for i, y in enumerate((-9.4, 0, 9.4)):
        x = 18 - .017 * y * y
        yaw = .035 * y
        _soft_pouch(g, 'canvas', 'webbing', x, y, 107.4 + .3 * i, (8.4, 5.2, 13.6), yaw)
        g.box('webbing', (x + 2.9, y, 111.5), (.5, 1.9, 8), .2, rot=(0, 0, yaw * 57.3))
    for y in (-15.6, 15.6):
        _soft_pouch(g, 'canvas', 'webbing', 11.4, y, 107.8, (7, 5, 10.4), .75 * (1 if y > 0 else -1))
    # Two fragmentation grenades and a rolled dressing on the upper chest.
    for y in (-5.4, -9.8):
        g.oval('steel', (17.7, y, 128.8), (2, 1.9, 2.3), n=14, rings=10)
        g.rod('black', (17.7, y, 130.7), (17.5, y, 132.4), .75, n=8)
        g.box('edge', (18.6, y, 130.7), (.35, .9, 3.4), .1, rot=(0, 18, 0))
        g.box('webbing', (17.7, y, 128.6), (4.3, 1.1, 4.7), .3)
    _radio(g, 16.4, 9.2, 130.5)
    # Rear utility pouch, canteen cover and pack roll.
    _soft_pouch(g, 'canvas', 'webbing', -18, 0, 107, (17, 6.4, 13), pi)
    _soft_pouch(g, 'canvas', 'webbing', -14.8, 13.6, 106.6, (9, 7.4, 15), pi - .75)
    _soft_pouch(g, 'canvas', 'webbing', -15, -13.4, 107, (8, 6, 11), pi + .75)
    # Shoulder pocket from the original silhouette sits high on the right blade.
    _soft_pouch(g, 'canvas', 'webbing', -14.6, -10.6, 137, (7, 4.6, 8), pi + .25)
    # Drop holster with two leg straps.
    g.part('Gear', 'thigh_r')
    g.box('canvas', (1.5, -23.2, 75), (9, 2.2, 17), .8, rot=(-3, 0, 0))
    g.box('black', (2.4, -24.7, 77), (4.6, 2.4, 15), .8, rot=(-3, 4, 0))
    g.box('rubber', (.6, -24.8, 86), (3.4, 2.3, 7.4), .7, rot=(-3, -14, 0))
    g.box('webbing', (1.5, -22.6, 90), (3.4, 1, 17), .3, rot=(5, 0, 0))
    for z in (70, 78.5):
        g.loft('webbing', 'z', [(z - 1.2, .6, -11.1, 10.5 + .07 * (z - 70), 10),
                                (z + 1.2, .6, -11.1, 10.6 + .07 * (z - 70), 10.1)], n=24, power=.92)


def _stowed_goggles(g, point):
    """Dust goggles pushed up on the cover, held by a broad elastic strap."""
    g.part('Helmet', 'head')
    _panel(g, 'rubber', point, [(a, 1.72, 2.9) for a in range(-180, 180, 9)], -.2, .85, closed=True)
    span = [(-46, .46), (-44, .66), (-38, .9), (-28, 1), (-14, .98), (-5, .86), (0, .8), (5, .86),
            (14, .98), (28, 1), (38, .9), (44, .66), (46, .46)]
    def strip(mat, k, base, lift):
        _panel(g, mat, point, [(a * k, 2.42 - .98 * w * k, 2.42 + 1.02 * w * k) for a, w in span], base, lift)
    strip('rubber', 1, .1, 2.2)
    strip('black', .93, 1.9, 2.75)
    strip('lens', .84, 2.4, 2.95)
    for s in (-1, 1):
        g.box('black', point(s * 49, 2.35, 1.1), (1.6, 2.6, 3), .4, rot=(0, 0, s * 49))


def _marine(g):
    g.cloth, g.neck, g.loose = 'twill', 'twill', .16
    g.dye = MARINE
    for s, side in ((1, 'l'), (-1, 'r')):
        _leg(g, s, side, True)
    _jacket(g, True)
    _shirt_collar(g, 'twill')
    anatomy.head(g, MARINE_SKIN, stubble=.85, grime=.8)
    MARINE_HEADS[g.headgear](g)
    g.dye = MARINE
    _armor(g)
    _marine_gear(g)
    g.hands, g.skin = 'skin', _hand_paint(MARINE_SKIN)


# Militia --------------------------------------------------------------------

def _shemagh(g):
    """One wrapped cloth around skull, jaw and shoulders with a slit for the eyes."""
    g.part('Helmet', lambda x, y, z: _transition(z, [(143, 'spine_03'), (149, 'neck_01'), (154.5, 'head')]))

    def slit(a, z):
        a = (a + pi) % tau - pi
        edge = 1 - _step((abs(a) - .5) / .2)
        low, high = 163.25 - .5 * abs(a), 167.15 + .55 * abs(a) - 1.2 * abs(a) ** 2
        return edge * _step((z - low) / .4) * _step((high - z) / .4)

    def drape(x, y, z, a):
        front, side = cos(a), sin(a)
        nose = max(0, front) ** 14 * exp(-((z - 161) / 2.6) ** 2)
        # Tension runs from the bridge of the nose down to the opposite shoulder.
        pull = _step((164 - z) / 4) * _step((z - 139) / 6)
        line = z + 4.4 * side - 2.6 * front
        fold = pull * (.72 * sin(1.1 * line + .5 * sin(3 * a)) + .34 * sin(2.3 * line + 2 * a))
        hang = _step((152 - z) / 8)
        fold += hang * (.8 * sin(6 * a + .3 * z) + .42 * sin(11 * a - .2 * z))
        crown = _step((z - 167) / 3) * _step((179 - z) / 5)
        fold += crown * (.2 * sin(5 * a + 1.1 * z) + .16 * sin(9 * a - .7 * z))
        gone = slit(a, z)
        shrink = 1 - .42 * gone
        drop = _step((147 - z) / 5) * (2.6 * max(0, front) ** 3 + 3.5 * max(0, -front) ** 4 - 1.6 * side ** 2)
        return ((x + (fold + 1.3 * nose) * front) * shrink, (y + fold * side) * shrink, z - drop)

    sections = [
        (141.6, .2, 0, 13.6, 14.8), (142.2, .2, 0, 14.6, 15.8), (143.6, 0, 0, 14.6, 15.8),
        (145.2, -.2, 0, 13.9, 15), (146.8, -.4, 0, 13, 13.8), (148.4, -.5, 0, 12.2, 12.6),
        (150, -.4, 0, 11.6, 11.5), (151.6, -.2, 0, 11.2, 10.6), (153.2, .1, 0, 11.1, 9.8),
        (154.8, .3, 0, 11, 9), (156.4, .3, 0, 11.2, 9), (158, .2, 0, 11.3, 9.1), (159.6, 0, 0, 11.5, 9.3),
        (161, -.1, 0, 11.7, 9.45), (162.2, -.2, 0, 11.8, 9.45), (162.9, -.2, 0, 11.8, 9.45), (163.3, -.2, 0, 11.8, 9.45),
        (163.7, -.2, 0, 11.8, 9.45), (164.6, -.2, 0, 11.8, 9.45), (165.8, -.2, 0, 11.7, 9.45), (166.7, -.2, 0, 11.7, 9.45),
        (167.1, -.2, 0, 11.7, 9.45), (167.5, -.2, 0, 11.7, 9.45), (168.6, -.3, 0, 11.6, 9.2), (170.4, -.4, 0, 11.4, 8.9),
        (172.4, -.6, 0, 10.7, 8.5), (174.4, -.7, 0, 9.4, 7.6), (176.2, -.8, 0, 7.3, 6), (177.6, -.8, 0, 4.7, 3.9),
        (178.3, -.8, 0, 1.8, 1.6)]
    _rings(g, 'scarf', sections, drape, n=56, power=.95)

    def cloth(a, z):
        z = min(max(z, sections[0][0]), sections[-1][0])
        k = max(i for i, row in enumerate(sections[:-1]) if row[0] <= z)
        p, q = sections[k], sections[k + 1]
        t = (z - p[0]) / (q[0] - p[0])
        _, cx, _, rx, ry = (u + (v - u) * t for u, v in zip(p, q))
        ca, sa = cos(a), sin(a)
        return drape(cx + rx * copysign(abs(ca) ** .95, ca), ry * copysign(abs(sa) ** .95, sa), z, a)

    # A flat folded band pins the wrap across the brow.
    def band(x, y, z, a):
        return x, y, z + 1.5 * cos(a) + 1.1 * sin(a) + .1 * sin(9 * a)

    keep = g.dye
    g.dye = MILITIA_BAND
    _rings(g, 'wool', [(168.7, -.3, 0, 11.7, 9.3), (169, -.3, 0, 12, 9.6), (170, -.35, 0, 12.05, 9.45),
                       (171, -.4, 0, 11.85, 9.3), (171.3, -.4, 0, 11.5, 9)], band, n=40, power=.95)
    # The striped selvedge crosses from the ear to the far collarbone.
    for path, wide in (
        ([(1.75, 162), (1.5, 160), (1.28, 157.6), (1.1, 155), (.95, 152.2), (.8, 149.4), (.6, 146.8), (.35, 145),
          (.05, 144.2), (-.3, 143.9), (-.65, 144.2), (-1, 145)], 2.7),
        ([(-1.8, 157.5), (-1.5, 155.2), (-1.2, 153), (-.85, 151), (-.45, 149.2), (0, 148), (.45, 147.6)], 1.9)):
        _ribbon(g, 'wool', cloth, path, lambda t, w=wide: w * (.45 + .55 * min(1, 6 * t, 6 * (1 - t))), .5, -.5, 2)
    g.dye = keep
    # The free end falls from behind the ear over the left shoulder.
    g.loft('scarf', 'z', [
        (139, -5.4, 12.6, 1, 5.6), (142, -5.6, 12, 1.5, 5.6), (146, -5.8, 10.6, 2, 5), (150, -5.8, 9.4, 2.2, 4),
        (155, -5.6, 8.8, 2.1, 3), (160, -5, 8.6, 1.7, 2.3), (165, -3.8, 8.6, 1.2, 1.6), (168.5, -2.8, 8.6, .6, 1)],
        n=16, power=.8)


def _waistcoat(g):
    """Sleeveless load vest, open at the shoulders, with a laced back."""
    g.part('Vest', _backbone)

    def worn(x, y, z, a):
        crease = .3 * sin(6 * a + .24 * z) + .22 * sin(3 * a - .31 * z) + .14 * sin(11 * a + .1 * z)
        front = max(0, cos(a))
        crease += 1.5 * front * _step((z - 134) / 7)
        return (x + crease * cos(a), y + crease * sin(a),
                z + .5 * sin(2 * a + .4) - 4 * front ** 3 * _step((z - 137) / 7))

    _shell(g, 'canvas', [
        (101.4, 0, 0, 13, 18), (102, 0, 0, 13.9, 18.8), (106, 0, 0, 14, 19), (111, 0, 0, 14, 19.2),
        (117, 0, 0, 14.1, 19.5), (122, 0, 0, 14.4, 19.8), (125.6, 0, 0, 14.6, 18.8), (129, 0, 0, 14.6, 16.8),
        (133, -.1, 0, 14.3, 15.4), (137, -.2, 0, 13.7, 15), (140.6, -.3, 0, 12.8, 15.1),
        (143.4, -.4, 0, 11.4, 14.8), (145.4, -.5, 0, 9.8, 13.2)], worn, n=36, power=.78)
    for s in (-1, 1):
        g.loft('canvas', 'z', [
            (133, 12.3, s * 10.8, 1.9, 4), (139, 11, s * 11.6, 2, 4.1), (143.6, 8.6, s * 12.3, 2.1, 4),
            (147.2, 4.8, s * 12.7, 2.9, 3.8), (149.2, .3, s * 12.8, 4, 3.6), (149.8, -.6, s * 12.8, 3, 3)],
            n=16, power=.62)
        g.loft('canvas', 'z', [
            (133, -12.4, s * 10.8, 1.9, 4), (139.6, -11, s * 11.8, 2, 4.1), (144.2, -8.6, s * 12.4, 2.1, 4),
            (147.8, -4.6, s * 12.7, 2.9, 3.8), (149.5, -.6, s * 12.8, 3.6, 3.4)], n=16, power=.62)
        # Faded binding turns around the armhole.
        keep = g.dye
        g.dye = MILITIA_BINDING
        _piping(g, 'wool', [(8.4, s * 16, 145), (10.6, s * 15.6, 141), (12.2, s * 15, 136), (12.4, s * 16, 131),
                            (11, s * 18.2, 126.6), (6, s * 20.2, 124), (0, s * 20.8, 123.2), (-6, s * 20.2, 124),
                            (-11, s * 18.2, 126.6), (-12.4, s * 16, 131), (-12.2, s * 15.2, 137),
                            (-10.4, s * 15.8, 142), (-6, s * 16.4, 146.8)], .55)
        g.dye = keep
        # Two wire loops ride on a sewn strap.
        g.box('webbing', (11.6, s * 12.2, 140), (1.4, 2.4, 9), .3, rot=(0, -20, 0))
        for z, x in ((138.4, 13.2), (142.2, 11.9)):
            _piping(g, 'black', [(x, s * 12.2 - 1.6, z + .8), (x + .5, s * 12.2 - 1.6, z - .8),
                                 (x + .5, s * 12.2 + 1.6, z - .8), (x, s * 12.2 + 1.6, z + .8),
                                 (x, s * 12.2 - 1.6, z + .8)], .2)
        # Snap tabs over the shoulder, a zip and stacked chest loops.
        g.box('webbing', (7.2, s * 12.5, 146.5), (2.2, 6.2, .8), .25, rot=(0, 46, 0))
        g.rod('black', (7.9, s * 12.5, 146.8), (8.3, s * 12.5, 147.2), .55, n=8)
        for i in range(3):
            g.box('webbing', (14.6 - .25 * i, s * 8.4, 128.6 + 4 * i), (.7, 8.4, 1.7), .2)
        for i in range(6):
            z = 105 + 2.9 * i
            for d in (-1, 1):
                g.rod('black', (-8.6 - 1.5 * d, s * (17.3 + .3 * d), z), (-8.6 + 1.5 * d, s * (17.3 - .3 * d), z + 2.9),
                      .2, n=6)
    g.box('black', (14.55, 0, 121), (.5, 1.2, 38), .15, rot=(0, -1, 0))
    g.box('steel', (14.95, 0, 134), (.4, .7, 1.8), .1)
    for z in (108, 116, 124):
        g.box('webbing', (-14.7, 0, z), (.7, 20, 1.9), .2)


def _militia_gear(g):
    g.part('Gear', _backbone)
    # Tall rifle magazine pouches on the left breast.
    for y in (5, 9.8):
        _soft_pouch(g, 'canvas', 'canvas', 16.4 - .012 * y * y, y, 121.5, (4.6, 4, 12), .03 * y)
    _radio(g, 15.2, -9.4, 128.4)
    g.part('Gear', 'pelvis')
    # Stuffed belt pouches hang unevenly around the hips.
    for x, y, z, w, d, h, yaw in ((13.2, -6.2, 92.6, 9.4, 5.2, 11, -.12), (13.3, 5.4, 91.8, 9.2, 5.2, 12, .1),
                                  (10, 16.6, 91.6, 9.6, 6.6, 11.6, .95), (10.4, -16.4, 92, 9, 6.2, 11, -.95)):
        _soft_pouch(g, 'canvas', 'canvas', x, y, z, (w, d, h), yaw)
    keep = g.dye
    g.dye = MILITIA_DARK
    _soft_pouch(g, 'canvas', 'canvas', -5.6, 20.4, 90.4, (13, 7, 16), pi / 2 + .25)
    g.dye = keep
    _soft_pouch(g, 'canvas', 'canvas', -14.8, -3, 92, (18, 6.4, 13), pi)
    # An orange signal flare hangs from the pouch on the left hip.
    g.box('webbing', (-6, 22.6, 86), (2.6, 1, 9), .3, rot=(3, 0, 0))
    g.rod('canvas', (-6, 22.6, 84.4), (-6.2, 22.8, 80.6), 1.3, n=12)
    g.rod('walnut', (-6.2, 22.8, 80.8), (-6.7, 23.2, 70), 1.1, n=12)


def _militia(g):
    g.cloth, g.neck, g.loose = 'wool', 'scarf', .3
    g.dye = MILITIA_TROUSERS
    for s, side in ((1, 'l'), (-1, 'r')):
        _leg(g, s, side, True)
    g.dye = MILITIA
    _jacket(g, True)
    _shirt_collar(g, 'wool')
    anatomy.head(g, MILITIA_SKIN, eyes=(.06, .03, .015), stubble=.9, moustache=1, grime=.6)
    _moustache(g)
    MILITIA_HEADS[g.headgear](g)
    g.dye = MILITIA
    _waistcoat(g)
    _militia_gear(g)
    g.dye = MILITIA
    g.hands, g.skin, g.rolled = 'skin', _hand_paint(MILITIA_SKIN), True


# Headgear per class ----------------------------------------------------------

def _wrap_head(g, mat, rows, lift):
    """Cloth stretched over the bare face. Rows map an angle to a height and a depth."""
    verts, faces = [], []
    half = (.07, .14, .21, .285, .355, .425, .495, .57, .64, .75, .92, 1.14, 1.4, 1.75, 2.15, 2.65)
    angles = [-a for a in reversed(half)] + [0, *half, pi]
    n = len(angles)
    for row in rows:
        for a in angles:
            z, share = row(a)
            # Cloth bridges the lips and the nostrils instead of sinking into them.
            near = [anatomy.surface(a + da, min(177, z + dz)) for da in (-.1, 0, .1) for dz in (-1.3, -.65, 0, .65, 1.3)]
            x, y, _ = anatomy.surface(a, z)
            if cos(a) > .3 and z < 176:
                x = max(p[0] for p in near)
            folds = lift + .12 * sin(5 * a + 1.3 * z) + .08 * sin(9 * a - 2.1 * z)
            verts.append(((x + folds * cos(a)) * share, (y + folds * sin(a)) * share, z + .5 * _step((z - 173) / 3)))
    m = len(rows)
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(m - 1) for i in range(n)]
    faces += [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))]
    g.mesh(mat, verts, faces, smooth=True)


def _marine_helmet(g):
    g.part('Helmet', 'head')
    _chinstrap(g)
    point = _cover(g, True)
    _band(g, point)
    for s in (-1, 1):
        _fastener(g, point, s * 100, 1.3, .3)
    return point


def _marine_assault(g):
    _stowed_goggles(g, _marine_helmet(g))


def _marine_specops(g):
    """Helmet over a dark face cover, dust goggles worn over the eyes."""
    g.part('Helmet', lambda x, y, z: _transition(z, [(148, 'neck_01'), (154.5, 'head')]))
    g.dye = MARINE | dye(wool=("shirt", 66, 60, 50), lens=("eye", 58, 50, 38))

    def top(a):
        front = max(0, cos(a))
        return 159.2 + 2.6 * front ** 3 + .5 * front ** 20

    steps = [i / 8 for i in range(9)]
    rows = [lambda a, t=t: (147.5 + t * (top(a) - 147.5), 1) for t in steps]
    rows.append(lambda a: (top(a) - .1, .9))
    _wrap_head(g, 'wool', rows, .42)
    g.part('Helmet', 'head')
    g.loft('rubber', 'z', [(162.6, -.6, 0, 10.7, 9.2), (166.2, -.6, 0, 11.1, 9.3)], n=16)
    _visor(g, plain=True)
    g.dye = MARINE
    _marine_helmet(g)


def _marine_demolitions(g):
    """Dark balaclava below ear defenders with a boom microphone."""
    g.part('Helmet', lambda x, y, z: _transition(z, [(148, 'neck_01'), (154.5, 'head')]))
    g.dye = MARINE | dye(wool=("shirt", 48, 46, 42))
    heights = (147, 149.5, 151.5, 153, 154.5, 156, 157.6, 159.2, 160.8, 162.2, 163, 163.4, 163.8, 165.1,
               166.4, 166.8, 167.2, 168.4, 170.2, 172, 173.8, 175.2, 176.2, 177)

    def row(z):
        def at(a):
            a = (a + pi) % tau - pi
            gone = (1 - _step((abs(a) - .52) / .16)) * _step((z - 163.2) / .4) * _step((167 - z) / .4)
            return z, 1 - .34 * gone
        return at
    _wrap_head(g, 'wool', [row(z) for z in heights], .4)
    g.part('Helmet', 'head')
    for s in (-1, 1):
        g.loft('rubber', 'y', [(y, -.9, 163.2, rx, rz) for y, rx, rz in sorted(
            ((s * 6.6, 3.2, 4), (s * 8.4, 3.3, 4.1), (s * 8.7, 2.9, 3.6)))], n=18, power=.8)
        g.loft('polymer', 'y', [(y, -.9, 163.2, rx, rz) for y, rx, rz in sorted(
            ((s * 8.5, 3, 3.8), (s * 9.9, 3.1, 3.9), (s * 11, 2.5, 3.2), (s * 11.3, 1.4, 2)))], n=18, power=.8)
        g.rod('black', (-.9, s * 9.8, 166.5), (-.9, s * 9.5, 169.4), .5, n=8)
    arc = [(-.9 + .3 * cos(3 * t), 9.5 * cos(t), 168.6 + 9.7 * sin(t)) for t in (pi * i / 14 for i in range(15))]
    for a, b in zip(arc, arc[1:]):
        g.rod('black', a, b, .62, n=8)
    boom = [(1.6, 10.4, 161), (5, 10, 158.4), (8.4, 7.6, 156.8), (10.6, 3.6, 156.6)]
    _piping(g, 'black', boom, .2)
    g.oval('rubber', boom[-1], (.7, .95, .7), n=10, rings=8)


def _marine_sniper(g):
    """Eight-pointed soft cap with a curved bill."""
    g.part('Helmet', 'head')

    def crown(x, y, z, a):
        point = _step((z - 171) / 3) * _step((177.4 - z) / 1.6)
        r = point * (.5 * cos(8 * a) + .2 * sin(3 * a)) + .14 * sin(7 * a + z)
        return x + r * cos(a), y + r * sin(a), z + .5 * cos(a) * _step((z - 171) / 4) + .25 * sin(2 * a) * point

    _rings(g, 'twill', [
        (166.8, -.2, 0, 10.2, 7.9), (167.1, -.2, 0, 10.7, 8.3), (168.8, -.2, 0, 10.8, 8.4),
        (170.4, -.3, 0, 10.9, 8.55), (172.2, -.3, 0, 11, 8.8), (174, -.3, 0, 11.05, 9), (175.2, -.3, 0, 10.8, 8.85),
        (176.2, -.4, 0, 9.4, 7.8), (177, -.4, 0, 7, 5.9), (177.7, -.4, 0, 4, 3.4), (178, -.4, 0, 1.2, 1)],
        crown, n=48, power=1)
    _rings(g, 'twill', [(166.7, -.2, 0, 10.7, 8.3), (166.9, -.2, 0, 11, 8.6), (169.6, -.25, 0, 11.1, 8.8),
                        (169.9, -.25, 0, 10.8, 8.5)], crown, n=48, power=1)
    verts, faces, n = [], [], 18
    for i in range(n + 1):
        t = 2 * i / n - 1
        a = 1.12 * t
        inner = 10.4 * cos(a) - .2, 8.2 * sin(a)
        reach = 6.3 * (1 - t * t) ** .95 + .1
        for share, drop in ((0, .25), (.5, .25), (1, .12), (1, -.12), (.5, -.2), (0, -.25)):
            x = inner[0] + share * reach
            y = inner[1] * (1 - .12 * share)
            verts.append((x, y, 167.4 + drop - 1.5 * share - .028 * y * y * share))
    for i in range(n):
        for k in range(6):
            p, q = i * 6 + k, i * 6 + (k + 1) % 6
            faces.append((p, q, q + 6, p + 6))
    faces += [tuple(reversed(range(6))), tuple(range(n * 6, n * 6 + 6))]
    g.mesh('twill', verts, faces, smooth=True)


def _moustache(g):
    """A thick clipped moustache that covers the upper lip."""
    g.part('Body', 'head')
    keep = g.dye
    g.dye = keep | dye(wool=("hair", 34, 26, 21))
    path = [(.36 * t, 159.45 - .6 * t * t) for t in (i / 6 - 1 for i in range(13))]
    _ribbon(g, 'wool', anatomy.surface, path, lambda t: .3 + 1.2 * (1 - (2 * t - 1) ** 2) ** .7, .32, -.3)
    g.dye = keep


def _neck_scarf(g, color):
    """Dusty cloth knotted loosely around the throat."""
    keep = g.dye
    g.dye = keep | dye(scarf=("shirt", *color))
    g.part('Helmet', lambda x, y, z: _transition(z, [(144, 'spine_03'), (152, 'neck_01')]))

    def fold(x, y, z, a):
        r = .45 * sin(1.7 * z + 2 * sin(a) + a) + .3 * sin(5 * a + 1.1 * z)
        return x + r * cos(a), y + r * sin(a), z - 1.6 * max(0, cos(a)) ** 2 + .5 * sin(a) + .3 * sin(3 * a)

    _rings(g, 'scarf', [(147.2, .2, 0, 8.4, 8.4), (147, .3, 0, 11.6, 11.4), (147.8, .3, 0, 12.7, 12.2),
                        (149, .2, 0, 12.5, 11.8), (150.2, .1, 0, 11.9, 11), (151.4, 0, 0, 11.3, 10.2),
                        (152.6, 0, 0, 10.4, 9.2), (153.4, 0, 0, 9.2, 8), (153.6, 0, 0, 8.2, 7), (152, 0, 0, 7, 6.2)],
           fold, n=40, power=.95)
    # A soft knot with two short ends.
    g.oval('scarf', (12.7, 1.4, 147.6), (1.6, 2, 1.7), n=14, rings=10)
    for y, z in ((.2, 141.6), (3.2, 142.6)):
        g.loft('scarf', 'z', [(z, 14.6, y, .3, 1.7), (z + 1.6, 14.7, y * .95 + .1, .5, 1.6), (z + 3.6, 14, y * .7 + .5, .7, 1.2),
                              (z + 5, 13.2, 1.4, .7, .9)], n=12, power=.7)
    g.dye = keep


def _militia_assault(g):
    """Bare olive steel helmet with a brown rim over a moustached face."""
    keep = g.dye
    g.dye = keep | dye(twill=("paint", 80, 82, 66), rubber=("leather", 78, 56, 38), black=("strap", 36, 34, 32))
    _chinstrap(g)
    point = _cover(g, True)
    for s in (-1, 1):
        for a in (28, 100, 150):
            _fastener(g, point, s * a, 1.5, .12)
    g.dye = keep
    _neck_scarf(g, (108, 48, 42))


def _militia_beret(g):
    """Dark red beret pulled down over the right ear."""
    keep = g.dye
    g.dye = keep | dye(wool=("felt", 82, 20, 24), leather=(32, 28, 26))
    g.part('Helmet', 'head')

    def pull(x, y, z, a):
        up = _step((z - 170.8) / 2.6)
        side = _step((-y - 1) / 9)
        z += .11 * y * (1 - up) + up * (.11 * y - 3 * side + .5 * exp(-((a - .55) / .5) ** 2))
        r = up * (.3 * sin(4 * a + .8 * z) + .2 * sin(7 * a - z))
        return x + r * cos(a), y - 2 * up + r * sin(a), z

    _rings(g, 'wool', [
        (169.6, -.1, 0, 10, 7.8), (171, -.1, 0, 10.5, 8.2), (171.6, -.1, 0, 11.4, 9.2), (172.6, -.2, 0, 12.5, 10.6),
        (173.8, -.3, 0, 12.8, 11), (175.2, -.4, 0, 12.1, 10.4), (176.6, -.4, 0, 10, 8.6), (177.7, -.4, 0, 6.6, 5.6),
        (178.2, -.4, 0, 3, 2.6), (178.3, -.4, 0, 1, .9)], pull, n=44, power=1)
    _rings(g, 'leather', [(168.7, -.1, 0, 10, 7.7), (168.9, -.1, 0, 10.45, 8.1), (170.4, -.1, 0, 10.6, 8.25),
                          (170.7, -.1, 0, 10.3, 8)], pull, n=44, power=1)
    g.dye = keep
    _neck_scarf(g, (74, 68, 58))


MARINE_HEADS = {None: _marine_assault, "SpecOps": _marine_specops, "Demolitions": _marine_demolitions,
                "Sniper": _marine_sniper}
MILITIA_HEADS = {None: _shemagh, "Assault": _militia_assault, "Beret": _militia_beret}


def build(g):
    baked(g)
    (_marine if g.kit == 'marine' else _militia)(g)

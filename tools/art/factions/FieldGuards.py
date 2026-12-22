"""Soviet infantry, winter 1942: quilted jacket, fur cap, tall boots, blanket roll."""

from math import cos, hypot, radians, sin, tau

from mathutils import Matrix

import arms
from factions import period
from factions.period import tailor
from finishes import baked, dye
from operator_mesh import _pouch

SKIN = True
FACE = (184, 136, 110)
HAIR = (44, 34, 28)
GLOVE = (84, 80, 56)
PADDED = dye(wool=('quilt', 108, 102, 71), webbing=(112, 96, 64), canvas=(110, 98, 68), leather=(86, 56, 40),
             tan=(74, 78, 52), brass=(70, 58, 40))
TROUSERS = {**PADDED, **dye(wool=('quilt', 93, 88, 62))}
BOOTS = {**TROUSERS, **dye(leather=(52, 50, 42))}
FUR = {**PADDED, **dye(wool=('fur', 54, 47, 38))}
CROWN = {**PADDED, **dye(wool=('felt', 70, 66, 48))}
BLANKET = dye(wool=('blanket', 128, 106, 62))
SLEEVES = {**PADDED, **dye(wool=('felt', 108, 102, 71))}


def _quilt(verts, ring):
    """Raise alternate columns so the padding stands between vertical seams."""
    if ring != 24 or max(v[2] for v in verts) < 40:
        return verts
    out = list(verts)
    for start in range(0, len(verts) // 24 * 24, 24):
        row = verts[start:start + 24]
        center = [sum(axis) / 24 for axis in zip(*row)]
        for i in range(0, 24, 2):
            v = row[i]
            away = [a - b for a, b in zip(v, center)]
            size = hypot(*away) or 1
            lift = .25 * period.rise(center[2], 41, 47)
            out[start + i] = tuple(a + b / size * lift for a, b in zip(v, away))
    return out


def _jacket(g):
    period.coat(g, True, plain=True, shape=_quilt)
    g.part('Body', period.spine)
    with tailor(g, colors=SLEEVES):
        period.turned_collar(g, 'wool', open_front=15, fall=2.8, stand=152.2, spread=.3, lining='canvas')
    for s in (-1, 1):
        with tailor(g, move=Matrix.Translation((5.6, s * 16.6, 0)) @ Matrix.Rotation(radians(s * 58), 4, 'Z')):
            g.loft('wool', 'z', [(79.5, 1.2, 0, 1, 5), (80.4, 1.3, 0, 1.5, 5.9), (90, .8, 0, 1.4, 5.9), (90.8, .6, 0, .9, 5.4)], n=14, power=.42)


def _tufts(verts, ring):
    """Break up smooth fur with uneven clumps."""
    out = []
    for x, y, z in verts:
        lift = .26 * sin(2.9 * x + 4.1 * z) + .22 * sin(3.7 * y - 2.3 * z)
        size = hypot(x, y) or 1
        out.append((x + lift * x / size, y + lift * y / size, z + .2 * sin(3.3 * x + 2.7 * y)))
    return out


def _cap(g):
    def rim(a):
        """Flaps reach over the ears and nape, open around the face."""
        c = cos(a)
        return 168 - 9.6 * (1 - period.rise(c, .3, .56)) + 2 * max(0, -c) ** 2

    with tailor(g, colors=FUR, shape=_tufts):
        period.shell_helmet(g, 'wool', rim, lambda a: .5, size=(11.3, 10.3, 178.6), base=170.4, lip=.75, liner='canvas')
    with tailor(g, colors=CROWN):
        # Cloth crown with a stitched seam from front to back.
        g.loft('wool', 'z', [(171, -.7, 0, 11.3, 10.3), (174.4, -.7, 0, 11.5, 10.4), (177.4, -.8, 0, 9.8, 8.7),
                             (179, -.9, 0, 6.6, 5.8), (179.6, -.9, 0, 2.6, 2.3)], n=28)
    with tailor(g, colors=FUR, shape=_tufts):
        # The front flap stands folded against the crown.
        rows = []
        for i in range(25):
            a = radians(-64 + i * 128 / 24)
            c, s = cos(a), sin(a)
            top = 174.8 - 2.2 * period.rise(abs(a), .7, 1.1)
            rows.append([(-.7 + (r + 11.2) * c, (r + 10.1) * s, 167.4 + (top - 167.4) * t)
                         for r, t in ((.1, .06), (.9, 0), (1.7, .16), (1.95, .5), (1.7, .86), (1, 1), (.2, .92))])
        arms._shell(g, 'wool', rows)
    for s in (-1, 1):
        # Side folds and the tape that ties the ear flap.
        with tailor(g, colors=FUR, shape=_tufts):
            rows = []
            for i in range(13):
                a = s * radians(59 + i * 111 / 12)
                rows.append([(-.7 + (r + 11.2) * cos(a), (r + 10.2) * sin(a), z)
                             for r, z in ((.1, 168.8), (.9, 168.3), (1.25, 170.4), (1, 172.6), (.1, 172.8))])
            arms._shell(g, 'wool', rows)
        arms._sweep(g, 'webbing', [((.6, s * 10.7, 159.4), .35, .14), ((1, s * 10.9, 156.6), .35, .14), ((1.6, s * 10.6, 153.6), .3, .14)], (1, 0, 0), 6, .6)


def _belt(g):
    g.part('Vest', period.spine)
    period.waist_belt(g, 'leather', 2.4, .9)
    g.box('steel', (14.1, 0, 100), (.7, 4.6, 5.4), .25)
    g.box('leather', (14.4, 0, 100), (.4, 2.8, 3.6), .1)
    for s in (-1, 1):
        for i in range(2):
            place = period.belt_point(s * (8 + i * 7.6), .8)
            with tailor(g, keep=period.no_piping, move=place @ Matrix.Diagonal((.62, 1, 1, 1))):
                _pouch(g, 2.6, 0, -5.2, 6.8, 9.6, False)
    # Drum pouch for the submachine gunner on the left.
    with tailor(g, move=period.belt_point(26, 3)):
        g.loft('canvas', 'x', [(-2.6, 0, -4, 6.6, 6.6), (-2, 0, -4, 7.6, 7.6), (2, 0, -4, 7.6, 7.6), (2.8, 0, -4, 6.6, 6.6)], n=20)
        g.box('canvas', (.2, 0, 1), (6, 11.4, 5), 1)
        g.box('leather', (3, 0, -1.4), (.6, 1.8, 6), .2)


def _gear(g):
    # Blanket roll worn as a loop from the left shoulder to the right hip.
    g.part('Gear', period.spine)
    loop = [(-1, 13.2, 152), (8.4, 11, 147), (14.8, 5, 136.5), (16.6, -3, 124.5), (15.2, -11, 114.4), (9, -18.6, 107.6),
            (-1, -21.6, 105.4), (-10, -17.6, 108), (-14.4, -10, 115), (-15.8, -2.4, 126), (-15.4, 5.6, 138), (-10.2, 11.4, 147.6)]
    path = period.smooth_path(loop, 4, closed=True)
    rows = []
    for i, p in enumerate(path):
        axis = arms._unit(arms._diff(path[(i + 1) % len(path)], path[i - 1]))
        out = arms._unit((p[0] + .5, p[1], 0))
        u, v = arms._frame(axis, out)
        rows.append([arms._offset(arms._offset(p, u, r * .8 * cos(a)), v, r * 1.12 * sin(a))
                     for a, r in ((tau * j / 16, 4.2 + .24 * sin(3 * tau * j / 16 + i * .35) + .16 * sin(5 * tau * j / 16 - i * .2)) for j in range(16))])
    with tailor(g, colors=BLANKET):
        period.closed_strip(g, 'wool', rows)
    # Both ends are lashed together over the right hip.
    for i in (22, 26):
        ring = []
        for k in (-.18, .18):
            p = tuple(a + (b - a) * abs(k) for a, b in zip(path[i], path[i + (1 if k > 0 else -1)]))
            axis = arms._unit(arms._diff(path[i + 1], path[i - 1]))
            u, v = arms._frame(axis, arms._unit((p[0] + .5, p[1], 0)))
            ring.append([arms._offset(arms._offset(p, u, 4.6 * .8 * cos(tau * j / 16)), v, 4.6 * 1.12 * sin(tau * j / 16)) for j in range(16)])
        arms._shell(g, 'leather', ring)
    g.part('Gear', 'pelvis')
    with tailor(g, move=period.belt_point(-37, 3)):
        g.loft('canvas', 'z', [(-17, 0, 0, 2, 4), (-16, 0, 0, 3.2, 5.6), (-7, 0, 0, 3.4, 5.8), (-2, 0, 0, 2.4, 4), (-.6, 0, 0, 1.3, 1.9)], n=16, power=.85)
        g.rod('polymer', (0, 0, -1), (0, 0, 1.4), 1.3, 12)
    with tailor(g, move=period.belt_point(39, 1.9)):
        g.loft('canvas', 'z', [(-18, 0, 0, .9, 5.4), (-16.6, 0, 0, 1.5, 7.4), (-3, 0, 0, 1.6, 7.6), (-1.6, 0, 0, 1, 6.8)], n=16, power=.5)
        g.rod('walnut', (.2, 0, -31), (.2, 0, -2), 1.35, 12)
        g.rod('walnut', (.2, 0, -32.6), (.2, 0, -30.6), 1.8, 12)


def build(g):
    g.kit, g.cloth, g.neck = 'guards', 'wool', 'wool'
    baked(g)
    g.dye = TROUSERS
    with tailor(g, colors=BOOTS):
        period.trousers(g, True, _quilt)
        period.tall_boots(g)
    g.dye = PADDED
    _jacket(g)
    period.head(g, FACE, HAIR, eyes=(78, 60, 42), seed=4, stubble=.8,
                shape=period.Shape(jaw=.45, chin=-.15, cheek=.68, nose=-.22, bridge=-.38, wing=.45, brow=.52, lips=.18))
    _cap(g)
    _belt(g)
    _gear(g)
    g.dye = SLEEVES
    period.bare_arms(g, GLOVE, 'black', shape=_quilt, gloves='leather')

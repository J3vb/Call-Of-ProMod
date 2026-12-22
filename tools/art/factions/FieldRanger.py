"""American assault infantry, 1944: tan field jacket, green trousers, web gear."""

from math import cos, radians, sin, tau

from mathutils import Matrix

import arms
from factions import period
from factions.period import tailor
from finishes import baked, dye
from operator_mesh import _pouch

SKIN = True
FACE = (184, 138, 104)
HAIR = (62, 44, 30)
JACKET = dye(wool=(128, 107, 75), webbing=(98, 88, 60), canvas=(112, 92, 62), leather=(79, 53, 39),
             tan=(76, 69, 47), polymer=(50, 50, 38))
TROUSERS = {**JACKET, **dye(wool=(104, 104, 86), canvas=(148, 125, 96), leather=(112, 76, 50))}
BLANKET = dye(wool=('blanket', 122, 108, 82))
CANTEEN = dye(canvas=(92, 92, 56), webbing=(84, 84, 52))
RUBBER = dye(canvas=('rubber', 56, 57, 53), webbing=(74, 72, 62))


def _bloused(verts, ring):
    """Gather the trouser legs into the tops of the leggings."""
    if max(v[2] for v in verts) < 40:
        return verts
    out = []
    for x, y, z in verts:
        axis = 12 if y > 0 else -12
        scale = 1 - .3 * (1 - period.rise(z, 35, 40)) + .1 * period.bump(z, 41.5, 3)
        # Stay clear of the short jacket hem.
        hips = 1 - .07 * period.rise(z, 82, 87)
        out.append(((-.5 + (x + .5) * scale) * hips, (axis + (y - axis) * scale) * hips, z))
    return out


def _leggings(g):
    for s, side in ((1, 'l'), (-1, 'r')):
        y = 12 * s
        g.part('Body', 'calf_' + side)
        g.loft('canvas', 'z', [(15.2, .1, y, 6.5, 6.4), (16, 0, y, 7.2, 6.9), (19, -.2, y, 7.1, 6.8), (24, -.4, y, 6.7, 6.4),
                               (30, -.6, y, 7.1, 6.8), (35.5, -.5, y, 7.4, 7.1), (36.6, -.5, y, 6.9, 6.6)], n=24)
        # Hooks and a zigzag lace run up the outside.
        last = None
        for i in range(7):
            z = 17.6 + i * 2.9
            width = 6.4 + max(0, i - 2) * .14
            pair = [(x, y + s * width, z) for x in (-1.6, 1.2)]
            for x, v, h in pair:
                g.rod('brass', (x, v - s * .2, h), (x, v + s * .5, h), .32, 6)
            if last:
                for a, b in ((last[0], pair[1]), (last[1], pair[0])):
                    g.rod('webbing', arms._offset(a, (0, s * .3, 0)), arms._offset(b, (0, s * .35, 0)), .16, 5)
            last = pair


def _jacket(g):
    period.coat(g, False)
    g.part('Body', period.spine)
    # Slanted hand pockets and a buttoned fly flap.
    for s in (-1, 1):
        arms._shell(g, 'wool', [[(x + dx, s * (y + dy), z) for dx, dy in ((-1.4, -1), (.55, -1), (.75, 0), (.55, 1), (-1.4, 1))]
                                for x, y, z in ((12, 13.1, 104.5), (12.4, 11.9, 108), (12.5, 10.6, 112), (12.5, 9.6, 115.4))])
    period.turned_collar(g, 'wool', open_front=27, fall=4, stand=151.6, spread=.1, lining='canvas')
    period.shoulder_strap(g, 'wool', 'black')


def _helmet(g):
    def rim(a):
        c = cos(a)
        return 163.9 + 4.7 * max(0, c) ** 1.4 - .3 * max(0, -c)

    def flare(a):
        return .75 + .95 * max(0, cos(a)) ** 3 + .25 * max(0, -cos(a))

    surface = period.shell_helmet(g, 'tan', rim, flare, size=(13.8, 12.2, 181))
    for s in (-1, 1):
        a = s * radians(82)
        g.box('tan', surface(.55, a, .1), (1.7, .7, 1.9), .2)
    # The web strap is hooked up over the rear of the shell.
    rows = []
    for i in range(19):
        a = radians(84 + i * 192 / 18)
        t = .55 + .62 * sin((i / 18) * tau / 2) ** .8
        rows.append([surface(t + dt, a, lift) for dt, lift in ((-.045, .05), (-.045, .24), (.045, .24), (.045, .05))])
    arms._shell(g, 'webbing', rows)
    g.box('brass', surface(1.12, radians(204), .3), (.7, 2, 1.7), .15)


def _belt(g):
    g.part('Vest', period.spine)
    period.waist_belt(g, 'webbing', 2.9, .55)
    period.braces(g, 'webbing')
    g.box('brass', (13.75, 0, 100), (.8, 5, 5.2), .3)
    g.box('webbing', (14.05, 0, 100), (.5, 2.2, 3.7), .1)
    # Ten rifle clip pockets, five on either side of the buckle.
    for s in (-1, 1):
        for i in range(5):
            place = period.belt_point(s * (6.4 + i * 6.35), .6)
            with tailor(g, swap={'leather': 'canvas'}, keep=period.no_piping, move=place @ Matrix.Diagonal((.62, 1, 1, 1))):
                _pouch(g, 2.4, 0, -4.6, 5.7, 9, False)
    # Aid pouch and a grenade hung from the braces.
    with tailor(g, swap={'leather': 'webbing'}, move=Matrix.Translation((13.6, -10.6, 124)) @ Matrix.Diagonal((.6, 1, 1, 1))):
        _pouch(g, 1.6, 0, 0, 8.4, 7, False)
    with tailor(g, colors=dye(tan=(66, 70, 44))):
        g.oval('tan', (15.2, 10.4, 124), (2.6, 2.6, 3.4), n=14, rings=10)
        for z in (122.4, 124, 125.6):
            g.loft('tan', 'z', [(z - .28, 15.2, 10.4, 2.62, 2.62), (z + .28, 15.2, 10.4, 2.62, 2.62)], n=12)
    g.rod('steel', (15.2, 10.4, 126.8), (15.2, 10.4, 129), .9, 10)
    arms._sweep(g, 'steel', [((15.5, 10.4, 129.2), .5, .14), ((17.4, 10.4, 128.4), .5, .14), ((18.2, 10.4, 125), .45, .14)],
                (0, 1, 0), 6, .6)


def _pack(g):
    g.part('Gear', 'spine_03')
    g.loft('canvas', 'z', [(107, -17.4, 0, 3.6, 10), (108.4, -18.4, 0, 5.6, 11.8), (118, -19.4, 0, 6.6, 12.3),
                           (129, -18.8, 0, 6, 11.9), (133, -17.6, 0, 4.6, 10.8), (134.4, -16.8, 0, 3, 9.4)], n=22, power=.55)
    g.loft('canvas', 'z', [(117, -24.6, 0, 1.6, 10.6), (118.2, -24.4, 0, 2.2, 11.7), (128, -22.8, 0, 2.9, 11.9),
                           (133.6, -19.4, 0, 3, 11), (134.8, -18, 0, 2, 9.8)], n=18, power=.5)
    for y in (-6.2, 6.2):
        g.box('webbing', (-26.7, y, 119.6), (.6, 1.9, 13), .15)
        g.box('brass', (-27.1, y, 114.6), (.5, 2.7, 2), .15)
    with tailor(g, colors=BLANKET):
        period.cloth_roll(g, 'wool', 12.4, 5, -20.4, 139.4, (-6.2, 6.2))
    # The shovel hangs slantwise from the pack with its handle clear.
    with tailor(g, move=Matrix.Translation((-27.4, 2, 118)) @ Matrix.Rotation(radians(-24), 4, 'X')):
        g.loft('webbing', 'z', [(0, 0, 0, .6, 5), (1, 0, 0, 1.1, 6.6), (11, 0, 0, 1.2, 6.8), (12, 0, 0, .7, 6)], n=14, power=.55)
        g.rod('walnut', (0, 0, -21), (0, 0, 3), 1.25, 12)
        g.rod('walnut', (0, 0, -23.4), (0, 0, -20.8), 1.9, 12)
    g.part('Gear', 'pelvis')
    # Canteen in its cover, behind the right hip.
    place = period.belt_point(-39.6, 3.4)
    with tailor(g, move=place, colors=CANTEEN):
        g.loft('canvas', 'z', [(-14, 0, 0, 2, 4), (-13, 0, 0, 3, 5.4), (-6, 0, 0, 3.3, 5.7), (-1.6, 0, 0, 3, 5.2), (0, 0, 0, 1.8, 3.6)], n=16, power=.72)
        g.box('webbing', (2.6, 0, -3.4), (1.6, 7.6, 4.8), .5)
        g.rod('brass', (3.3, 0, -4.4), (3.7, 0, -4.4), .5, 8)
        g.rod('black', (0, 0, -.4), (0, 0, 1.4), 1.5, 12)
    # Black rubberised gas mask bag on the left hip.
    with tailor(g, move=period.belt_point(29, 3.4), colors=RUBBER):
        g.loft('canvas', 'z', [(-25, 0, 0, 2, 5.6), (-23.6, 0, 0, 3.4, 7.6), (-14, .2, 0, 4, 8.6), (-5, 0, 0, 3.4, 8), (-2.6, -.4, 0, 2, 6.8)], n=22, power=.72)
        g.loft('canvas', 'z', [(-13, 3.3, 0, .9, 6.8), (-12, 3.4, 0, 1.3, 7.8), (-5, 2.4, 0, 1.6, 7.8), (-2, .2, 0, 2, 6.9)], n=16, power=.6)
        for y in (-3.6, 3.6):
            g.rod('steel', (4.6, y, -11), (5, y, -11), .6, 8)
        g.box('webbing', (0, 0, -1.4), (1.2, 3, 5.4), .3)


def build(g):
    g.kit, g.cloth, g.neck = 'ranger', 'wool', 'wool'
    baked(g)
    g.dye = TROUSERS
    period.trousers(g, False, _bloused)
    _leggings(g)
    g.dye = JACKET
    _jacket(g)
    period.head(g, FACE, HAIR, eyes=(82, 72, 54), seed=1, stubble=.6,
                shape=period.Shape(jaw=.68, chin=.52, cheek=-.15, brow=.22, wing=.18))
    _helmet(g)
    _belt(g)
    _pack(g)
    period.bare_arms(g, FACE, 'black')

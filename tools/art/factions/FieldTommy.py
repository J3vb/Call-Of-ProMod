"""British infantry, 1944: khaki wool battledress, netted flat helmet, pale web gear."""

from math import cos, radians, sin, tau

from mathutils import Matrix

import arms
from factions import period
from factions.period import tailor
from finishes import baked, dye

SKIN = True
FACE = (190, 142, 114)
HAIR = (96, 58, 34)
KHAKI = dye(wool=('felt', 104, 77, 59), webbing=(126, 113, 80), canvas=(140, 120, 78), leather=(66, 46, 36),
            tan=('net', 92, 82, 58), brass=(160, 124, 70))
NET = dye(webbing=(70, 62, 44), canvas=(104, 90, 60))
CAPE = dye(canvas=('blanket', 92, 86, 70))


def _anklets(g):
    for s, side in ((1, 'l'), (-1, 'r')):
        y = 12 * s
        g.part('Body', 'calf_' + side)
        g.loft('webbing', 'z', [(15.2, .1, y, 6.8, 6.7), (16, 0, y, 7.7, 7.4), (20, -.3, y, 8.2, 7.7),
                                (26, -.5, y, 8.9, 8.3), (27, -.5, y, 8.4, 7.8)], n=24)
        for z, r in ((18.4, 8.3), (23.8, 8.95)):
            g.loft('leather', 'z', [(z - .8, -.3, y, r, r - .5), (z + .8, -.3, y, r + .15, r - .35)], n=20)
            g.box('brass', (.6, y + s * (r - .2), z), (2.2, .6, 2), .15)


def _blouse(g):
    period.coat(g, False)
    g.part('Body', period.spine)
    # The short blouse closes in a buckled waistband over the trousers.
    g.loft('wool', 'z', [(92.2, -.6, 0, 13.2, 18.9), (92.8, -.6, 0, 14.4, 20.2), (96.8, -.5, 0, 14.1, 19.4), (97.4, -.5, 0, 13, 18)], n=28, power=.86)
    # Map pocket on the left thigh.
    g.part('Body', 'thigh_l')
    place = Matrix.Translation((7.6, 17.2, 0)) @ Matrix.Rotation(radians(52), 4, 'Z')
    with tailor(g, move=place):
        g.loft('wool', 'z', [(62, .4, 0, 1, 6), (63, .6, 0, 1.7, 7), (78, .5, 0, 1.6, 7), (79, .3, 0, 1, 6.4)], n=14, power=.42)
        g.loft('wool', 'z', [(73.6, 1.6, 0, .9, 6.4), (74.4, 1.6, 0, 1.1, 7.2), (79.6, .7, 0, 1.3, 7.1)], n=12, power=.44)
    g.part('Body', period.spine)
    period.turned_collar(g, 'wool', open_front=22, fall=4, stand=151.6, spread=.1, lining='wool')
    period.shoulder_strap(g, 'wool')


def _helmet(g):
    surface = period.shell_helmet(g, 'tan', lambda a: 168.6 + .7 * cos(2 * a), lambda a: 4.5 + .4 * cos(a) ** 2,
                                  size=(12.6, 11.2, 179.4), base=171.4, lip=.22, liner='leather')
    with tailor(g, colors=NET):
        # Strips of scrim threaded through the net.
        for i in range(9):
            a, t = i * 2.4, .3 + (i * .37) % 1.15
            path = [(surface(t + d * .1, a + d * .09, .3), w, .16) for d, w in ((-1.2, .35), (-.4, .75), (.5, .7), (1.2, .3))]
            arms._sweep(g, 'canvas', path, (0, 0, 1), 4, .6)


def _webbing(g):
    g.part('Vest', period.spine)
    period.waist_belt(g, 'webbing', 2.8, .6)
    period.braces(g, 'webbing')
    g.box('brass', (13.9, 0, 100), (.8, 4.4, 5), .3)
    for s in (-1, 1):
        # A pair of tall utility pouches for the section's magazines.
        with tailor(g, move=period.belt_point(s * 10.6, 1.6, 0)):
            g.loft('webbing', 'z', [(97.4, 0, 0, 1.4, 4), (98.2, .3, 0, 2.3, 4.9), (112, .4, 0, 2.4, 5), (114.4, .1, 0, 1.7, 4.6)], n=16, power=.42)
            g.loft('webbing', 'z', [(107.4, 2.5, 0, .5, 4.4), (108.2, 2.4, 0, .7, 5.2), (113.4, 1.5, 0, 1.3, 5.2), (115, .2, 0, 1.9, 4.9)], n=14, power=.42)
            g.box('webbing', (3, 0, 106.6), (.5, 1.8, 4.6), .15)
            g.rod('brass', (3, 0, 105.6), (3.5, 0, 105.6), .5, 8)
        g.box('brass', (11.4, s * 7.5, 119.6), (.7, 4.2, 2.2), .2, (0, 0, s * 20))


def _gear(g):
    g.part('Gear', 'spine_03')
    with tailor(g, move=Matrix.Translation((0, 0, -5))):
        # Square small pack, worn high between the braces.
        g.loft('canvas', 'z', [(110.6, -17.6, 0, 3.6, 11.4), (111.8, -18.2, 0, 5.4, 13), (124, -18.6, 0, 5.8, 13.3),
                               (136, -18.2, 0, 5.5, 13.1), (138, -17.4, 0, 4, 11.8)], n=20, power=.42)
        g.loft('canvas', 'z', [(119, -23.4, 0, .9, 11.8), (120, -23.2, 0, 1.4, 13.2), (133, -21.6, 0, 2.6, 13.4),
                               (138.2, -18.6, 0, 3.8, 12.9), (139, -17.6, 0, 2.9, 11.6)], n=18, power=.42)
        for y in (-7.4, 7.4):
            g.box('webbing', (-24.9, y, 120.6), (.5, 2.2, 15), .15)
            g.box('brass', (-25.2, y, 115.4), (.5, 3, 2.2), .15)
    # Cape rolled and strapped over the top of the pack.
    with tailor(g, colors=CAPE):
        period.cloth_roll(g, 'canvas', 16.4, 5.1, -20.4, 138.4, (-7.4, 7.4))
    g.part('Gear', 'pelvis')
    with tailor(g, move=period.belt_point(-37, 3.4)):
        g.loft('wool', 'z', [(-17, 0, 0, 2, 5), (-15.8, 0, 0, 3.2, 6.6), (-7, 0, 0, 3.3, 6.8), (-2.6, 0, 0, 2.6, 5.4), (-1.4, 0, 0, 1.3, 2.4)], n=16, power=.8)
        g.rod('black', (0, 0, -1.8), (0, 0, .8), 1.3, 12)
        for y in (-3.8, 3.8):
            g.loft('webbing', 'z', [(-16.4, 0, y, 3.4, .9), (-6, 0, y, 3.7, .9), (0, -1.4, y, 2, .9)], n=8, power=.5)
        g.loft('webbing', 'z', [(-9.6, 0, 0, 3.6, 7), (-8, 0, 0, 3.6, 7.1)], n=16, power=.8)
    # Entrenching tool head in its carrier, with the helve alongside.
    with tailor(g, move=period.belt_point(40, 1.9)):
        g.loft('canvas', 'z', [(-17, 0, 0, .9, 4), (-14, 0, 0, 1.7, 7.4), (-4, 0, 0, 1.8, 8.6), (-2.4, 0, 0, 1, 7.6)], n=16, power=.62)
        g.box('webbing', (1.8, 0, -7), (.7, 2, 9), .2)
    with tailor(g, move=period.belt_point(29.5, 1.8)):
        g.rod('webbing', (0, 0, -22), (0, 0, -2), 1.35, 12)
        g.rod('steel', (0, 0, -1.4), (0, 0, 5), 1.15, 10)


def build(g):
    g.kit, g.cloth, g.neck = 'tommy', 'wool', 'wool'
    baked(g)
    g.dye = KHAKI
    period.trousers(g, False)
    _anklets(g)
    _blouse(g)
    period.head(g, FACE, HAIR, eyes=(84, 104, 84), seed=3, stubble=.4, moustache=.95,
                shape=period.Shape(jaw=-.22, chin=-.52, cheek=-.22, nose=.68, bridge=.60, lips=-.08), chinstrap=('webbing', NET, 1.6))
    _helmet(g)
    _webbing(g)
    _gear(g)
    period.bare_arms(g, FACE, 'brass')

"""German infantry, 1944: grey-green tunic, black leather, tall boots, flared helmet.

Plain fittings only. No eagles, runes, crosses or other emblems.
"""

from math import cos, radians

from mathutils import Matrix

import arms
from factions import period
from factions.period import tailor
from finishes import baked, dye
from operator_mesh import _pouch

SKIN = True
FACE = (186, 140, 110)
HAIR = (104, 82, 52)
BLACK = (38, 35, 34)
TUNIC = dye(wool=('felt', 70, 88, 73), leather=BLACK, canvas=(92, 94, 76), webbing=(90, 90, 74),
            tan=(35, 37, 35), brass=(120, 118, 108), walnut=(112, 80, 52))
TROUSERS = {**TUNIC, **dye(wool=('felt', 88, 84, 68))}
COLLAR = {**TUNIC, **dye(wool=('felt', 36, 48, 40))}
FELT = dye(wool=('felt', 88, 70, 50))


def _flare(verts, ring):
    """Let the skirt of the tunic hang longer and wider below the belt."""
    out = []
    for x, y, z in verts:
        t = 1 - period.rise(z, 77, 95)
        out.append((x * (1 + .07 * t), y * (1 + .07 * t), z - 4.5 * t))
    return out


def _tunic(g):
    period.coat(g, True, shape=_flare)
    g.part('Body', period.spine)
    # Lower bellows pockets sit on the skirt, below the belt.
    for s in (-1, 1):
        place = Matrix.Translation((10.9, s * 11, 0)) @ Matrix.Rotation(radians(s * 24), 4, 'Z')
        with tailor(g, move=place):
            g.loft('wool', 'z', [(80, 1.1, 0, 1, 5), (81, 1.2, 0, 1.6, 6), (91, .6, 0, 1.4, 6)], n=14, power=.42)
            g.loft('wool', 'z', [(87.6, 1.9, 0, 1, 5.8), (88.6, 1.9, 0, 1.2, 6.4), (93, .9, 0, 1.2, 6.3)], n=12, power=.46)
            g.rod('brass', (2.8, 0, 89), (3.3, 0, 89), .6, 8)
    with tailor(g, colors=COLLAR):
        period.turned_collar(g, 'wool', open_front=13, fall=4, stand=151.9, spread=.1)
        period.shoulder_strap(g, 'wool', width=2.2)


def _helmet(g):
    def side(a):
        """Weight of the deep side and neck guard against the visor."""
        return 1 - period.rise(cos(a), .34, .8)

    def rim(a):
        return 168.4 - 7 * side(a) + .5 * max(0, -cos(a)) ** 3

    def flare(a):
        c = cos(a)
        return 2.3 * max(0, c) ** 1.5 + side(a) * (1.35 + 1.5 * max(0, -c) ** 1.4)

    surface = period.shell_helmet(g, 'tan', rim, flare, size=(13.5, 11.7, 180.2), base=169.6, lip=.3, liner='leather')
    for s in (-1, 1):
        for angle, t, size in ((72, 1.13, .85), (118, 1.08, .4), (24, 1.08, .4)):
            a = s * radians(angle)
            g.rod('tan', surface(t, a, -.4), surface(t, a, .3 if size > .5 else .14), size, 10)
        a = s * radians(72)
        g.rod('black', surface(1.13, a, .25), surface(1.13, a, .33), .4, 8)


def _belt(g):
    g.part('Vest', period.spine)
    period.waist_belt(g, 'leather', 2.3, .55)
    period.braces(g, 'leather')
    g.box('steel', (13.8, 0, 100), (.9, 6, 4.6), .35)
    g.box('steel', (14.2, 0, 100), (.4, 4.4, 3.1), .2)
    # Three-pocket rifle pouches on either side of the buckle.
    for s in (-1, 1):
        for i in range(3):
            place = period.belt_point(s * (7 + i * 4.75), .5)
            with tailor(g, keep=period.no_piping, move=place @ Matrix.Diagonal((.62, 1, 1, 1))):
                _pouch(g, 2.6, 0, -5.4, 4.4, 9.4, False)
        g.rod('steel', (13.4, s * 9.9, 127), (14.6, s * 9.9, 127), 1, 10)
    # A stick grenade pushed behind the belt.
    with tailor(g, move=period.belt_point(24.4, 2.2) @ Matrix.Rotation(radians(-9), 4, 'X')):
        g.rod('walnut', (0, 0, -15), (0, 0, 6), 1.15, 12)
        g.rod('steel', (0, 0, -16.2), (0, 0, -14.6), 1.35, 12)
        g.rod('tan', (0, 0, 5.4), (0, 0, 6.8), 1.5, 14, 2.9)
        g.rod('tan', (0, 0, 6.6), (0, 0, 13.6), 3, 16)


def _gear(g):
    g.part('Gear', 'spine_01')
    # Fluted respirator canister, slung across the small of the back.
    tilt = Matrix.Translation((-18.6, 1.5, 110)) @ Matrix.Rotation(radians(12), 4, 'X')
    with tailor(g, move=tilt, colors=dye(tan=(78, 84, 68))):
        flutes = [(-13, 4.1), (-12.6, 4.6)]
        for i in range(8):
            y = -11.8 + i * 2
            flutes += [(y, 4.75), (y + .5, 4.35), (y + 1.2, 4.35), (y + 1.7, 4.75)]
        flutes += [(5, 4.7)]
        g.loft('tan', 'y', [(y, 0, 0, r, r) for y, r in flutes], n=20)
        g.loft('tan', 'y', [(4.8, 0, 0, 4.7, 4.7), (5.1, 0, 0, 5.1, 5.1), (11.6, 0, 0, 5.1, 5.1), (12.4, 0, 0, 4.7, 4.7), (13, 0, 0, 3.6, 3.6)], n=20)
        for y in (-9, 2.6):
            g.loft('leather', 'y', [(y - 1, 0, 0, 5, 5), (y + 1, 0, 0, 5, 5)], n=20)
            g.box('steel', (-5, y, 0), (.6, 2.8, 2.2), .15)
    # The sling crosses the chest from the left shoulder.
    g.part('Gear', period.spine)
    period.strap(g, 'webbing', [(-14, 11, 114), (-14, 13, 128), (-11, 14, 141), (-3, 13.4, 149), (4, 12.6, 149), (11, 9.6, 141),
                                (14, 3, 131), (14, -5, 119), (12, -12, 111), (4, -17, 106.5), (-6, -16.4, 106), (-13, -9, 107)], 2.5, .5, .25)
    g.part('Gear', 'pelvis')
    # Bread bag with the felt covered bottle and its cup on the right hip.
    with tailor(g, move=period.belt_point(-34, 2)):
        g.loft('canvas', 'z', [(-20, 0, 0, 1.6, 8), (-18.8, 0, 0, 2.5, 9.4), (-9, 0, 0, 2.5, 9.4), (-1.4, 0, 0, 1.6, 8.8), (-.6, 0, 0, .9, 8.2)], n=16, power=.5)
        g.loft('canvas', 'z', [(-13.4, 1.9, 0, .9, 8.8), (-12.4, 2, 0, 1.2, 9.7), (-4, 1.6, 0, 1.4, 9.5), (-.4, .4, 0, 1.4, 8.8)], n=16, power=.5)
        for y in (-5.6, 5.6):
            g.box('leather', (2.9, y, -12), (.8, 1.7, 5), .2)
    with tailor(g, move=period.belt_point(-38, 6.6), colors=FELT):
        g.oval('wool', (0, 0, -11), (3.6, 5.8, 7.4), n=14, rings=9)
        g.rod('polymer', (0, 0, -5), (0, 0, .4), 3.1, 16, 3.5)
        g.box('leather', (3.4, 0, -10), (.7, 1.6, 11), .2)
        g.loft('leather', 'z', [(-11.8, 0, 0, 3.9, 6.1), (-10.4, 0, 0, 3.9, 6.1)], n=18)
    # Folding shovel and bayonet on the left hip.
    with tailor(g, move=period.belt_point(35, 1.7)):
        g.loft('leather', 'z', [(-19, 0, 0, .8, 5), (-17, 0, 0, 1.3, 7.6), (-3, 0, 0, 1.4, 7.8), (-1.6, 0, 0, .9, 7)], n=16, power=.55)
        g.rod('walnut', (.4, 0, -30), (.4, 0, -1), 1.35, 12)
        g.rod('walnut', (.4, 0, -32), (.4, 0, -30), 2, 12)
        g.box('leather', (1.5, 0, -7), (.8, 15.8, 1.9), .2)
        g.rod('steel', (2.4, 4.4, -24), (2.4, 4.4, -5), 1, 10)
        g.box('walnut', (2.4, 4.4, -1.4), (1.7, 2.1, 7.4), .4)


def build(g):
    g.kit, g.cloth, g.neck = 'grenadier', 'wool', 'wool'
    baked(g)
    g.dye = TROUSERS
    period.trousers(g, True)
    period.tall_boots(g)
    g.dye = TUNIC
    _tunic(g)
    period.head(g, FACE, HAIR, eyes=(92, 112, 124), seed=2, stubble=.4,
                shape=period.Shape(jaw=-.52, chin=.30, cheek=.45, nose=.38, bridge=.30, hollow=.75, lips=-.18), chinstrap=('leather', {}, 1.2))
    _helmet(g)
    _belt(g)
    _gear(g)
    period.bare_arms(g, FACE, 'brass')

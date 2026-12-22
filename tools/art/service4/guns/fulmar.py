"""Fulmar. Under-barrel 40 mm launcher for the modern rifles: ribbed sleeve, long receiver, side catch.

Space of the host rifle: X 0 is the rear mount, Z 0 the bore line of the rifle. 38 cm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import across, rivet, wire

SIGHT = 4
EYE = -30
AXIS = -5.4
BONES = dict(bolt=(18, 0, AXIS), magazine=(8, 0, AXIS), trigger=(-2.5, 0, AXIS - 2.5), muzzle=(33, 0, AXIS), support_l=(15, 0, AXIS - 2.4))


def build(g):
    centre = (0, 0, AXIS)
    tube = g.pipe([(4.5, 2.12), (32.7, 2.12), (33, 2.0)], 1.96, centre, 40, depth=16)
    g.add(tube, "graphite", "bolt", bevel=0)
    g.add(g.lathe([(17.1, 1.95), (17.2, 1.95)], centre, 28), "void", "bolt", bevel=0)
    # Ribbed hand sleeve.
    rows = [(6.2, 2.3)]
    for i in range(11):
        x = 6.5 + i * 1.18
        rows += [(x, 2.3), (x + .12, 2.56), (x + .22, 2.62), (x + .62, 2.62), (x + .72, 2.56), (x + .84, 2.3)]
    rows += [(19.6, 2.3)]
    g.add(g.lathe(rows, centre, 34), "polymer", "bolt", bevel=0)
    # Receiver rail above the barrel.
    top = AXIS + 3.85
    rail = g.meet(g.plate([(-2.6, top - .9, .3), (-2.6, top, .3), (25.5, top, .2), (25.5, top - 1.1, .2), (24.2, top - 2.1, .5), (-2.6, top - 2.1)], 6), g.extrude(across([(1.0, top + .1), (1.42, top - .4), (1.42, top - 3)]), -20, 40, "x"))
    for s in (-1, 1):
        g.cut(rail, g.box((14, 1.45 * s, top - .75), (18, .3, .22)), g.box((23.2, 1.45 * s, top - 1), (3.4, .16, 1.4)))
    g.add(rail, "graphite", bevel=.1)
    catch = g.plate([(12.2, top - 1.6, .2), (15.6, top - 1.6, .2), (15.4, top - .5, .3), (12.4, top - .5, .3)], .5, 1.6)
    g.cut(catch, *[g.box((12.8 + i * .45, 1.85, top - 1.05), (.14, .2, 2)) for i in range(6)])
    g.add(catch, "phosphate", bevel=.07)
    # Clamp bands around the rifle barrel and quick mount.
    for x in (1.2, 5.6):
        band = g.pipe([(x - .7, 1.28), (x + .7, 1.28)], .95, (0, 0, 0), 28, depth=9)
        g.add(g.join(band, g.box((x, 0, -1.4), (1.4, 1.7, .8))), "graphite", bevel=.07)
        g.add(g.lathe([(0, .75), (.5, .75), (.65, .6)], (x, .85, -1.45), 20, (0, 0, 90)), "steel", bevel=0)
        g.pin(x, -1.45, 1, 1.42, .4, "phosphate", slot=True)
        g.pin(x, -1.45, -1, .8, .35, "steel", slot=True)
    band = g.pipe([(22.6, 1.22), (24.2, 1.22)], .92, (0, 0, 0), 28, depth=9)
    g.add(g.join(band, g.box((23.4, 0, -1.35), (1.6, 1.6, .8))), "graphite", bevel=.07)
    # Rear housing with trigger, guard and safety.
    house = g.plate([(6.2, top - .8), (6.2, AXIS - 1.7, .4), (4.4, AXIS - 2.5, .6), (2.2, AXIS - 2.5, .5), (.6, AXIS - 1.7, .6), (-3.4, AXIS - 1.5, .5), (-5.0, AXIS - .4, .5), (-5.0, AXIS + 1.9, .5), (-3.6, top - .8, .5)], 4.3)
    round_ = g.lathe([(-6, 2.5), (8, 2.5)], (0, 0, AXIS + .3), 36)
    g.join(round_, g.box((1, 0, AXIS + 2), (14, 2.9, 4)))
    g.meet(house, round_)
    g.add(house, "graphite", bevel=.12)
    for s in (-1, 1):
        for x, z in ((4.6, 1.0), (.2, 1.6), (-3.6, -.2)):
            rivet(g, x, AXIS + z, s, 2.25 if abs(z) < 1.2 else 1.95, .22, "steel")
    g.add(g.bar([(-1.4, AXIS - 1.4), (-1.7, AXIS - 2.6, .7), (-2.4, AXIS - 3.6, .8), (-3.5, AXIS - 4.2)], .85, .42), "steel", "trigger", bevel=.1)
    g.add(g.bar([(4.1, AXIS - 1.9), (3.3, AXIS - 3.9, .8), (1.8, AXIS - 4.9, .8), (-3.8, AXIS - 5.2, .8), (-4.8, AXIS - 4.6, .5), (-4.7, AXIS + .1)], 1.2, .24), "phosphate", bevel=.06)
    g.add(g.plate([(1.4, AXIS - 2.3), (2.4, AXIS - 2.3), (2.2, AXIS - 3.4, .2), (1.6, AXIS - 3.4, .2)], .5), "steel", bevel=.07)
    # Loaded round, visible when the barrel slides forward.
    g.add(g.lathe([(6.4, 2.0), (6.6, 2.0), (6.7, 1.86), (11, 1.86), (11.1, 1.78), (13.2, 1.7), (14.6, 1.1), (15, .3)], centre, 26), "brass", "magazine", bevel=0)

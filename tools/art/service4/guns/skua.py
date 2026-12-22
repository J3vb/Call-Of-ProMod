"""Skua. Short under-barrel launcher for the eastern rifles: banded barrel, ring trigger, rubber grip.

Space of the host rifle: X 0 is the grip, Z 0 the bore line of the rifle. 28 cm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import across, rivet

SIGHT = 4
EYE = -30
AXIS = -5.0
BONES = dict(magazine=(20, 0, AXIS), trigger=(7.5, 0, AXIS), muzzle=(25.8, 0, AXIS), support_l=(1, 0, AXIS - 3))


def build(g):
    centre = (0, 0, AXIS)
    rows = [(12.6, 2.05), (12.8, 2.2)]
    for a in (14.6, 18.3, 22.0):
        rows += [(a - .5, 2.2), (a - .4, 2.34), (a + .4, 2.34), (a + .5, 2.2)]
    rows += [(25.2, 2.2), (25.3, 2.3), (25.8, 2.3), (25.95, 2.2)]
    g.add(g.pipe(rows, 1.96, centre, 40, depth=11), "graphite", bevel=0)
    g.add(g.lathe([(15.0, 1.95), (15.1, 1.95)], centre, 28), "void", bevel=0)
    # Breech block and trigger frame.
    frame = g.plate([(-2.2, AXIS + 2.1, .4), (12.9, AXIS + 2.1, .2), (12.9, AXIS - 2.1, .4), (10.4, AXIS - 2.3, .4), (4.6, AXIS - 2.2, .5), (3.4, AXIS - .4, .6), (-2.2, AXIS + .6, .4)], 2.6)
    g.cut(frame, g.plate([(4.9, AXIS + .9, .8), (9.4, AXIS + .9, .8), (9.4, AXIS - 1.5, .8), (4.9, AXIS - 1.5, .8)], 6))
    g.add(frame, "graphite", bevel=.14)
    drum = g.lathe([(10.2, 1.7), (10.5, 2.1), (13, 2.1)], centre, 32)
    g.add(drum, "phosphate", bevel=0)
    for s in (-1, 1):
        g.add(g.plate([(10.6, AXIS - 1.2, .3), (12.7, AXIS - 1.2, .3), (12.7, AXIS + 1.5, .3), (10.6, AXIS + 1.5, .3)], .6, 1.95 * s), "graphite", bevel=.12)
        g.pin(11.6, AXIS + .2, s, 2.24, .42, "steel", slot=True)
        for x, z in ((-1.2, 1.4), (3.6, 1.4), (9.9, 1.5)):
            rivet(g, x, AXIS + z, s, 1.3, .24, "steel")
    g.add(g.bar([(8.3, AXIS + 1.0), (8.0, AXIS + .2, .5), (7.3, AXIS - .5, .5), (6.4, AXIS - 1.0)], .9, .42), "steel", "trigger", bevel=.1)
    lever = g.plate([(5.6, AXIS + 1.9, .2), (8.2, AXIS + 1.9, .2), (8.0, AXIS + 2.7, .3), (6.0, AXIS + 2.7, .3)], .5, 1.35)
    g.add(lever, "steel", bevel=.1)
    # Rubber grip, swept back.
    rows = [(AXIS + 1.7, 1.1, 2.9, 1.5), (AXIS + .6, .9, 2.9, 1.55), (AXIS - 1, .5, 2.4, 1.6), (AXIS - 3, -.2, 2.2, 1.62), (AXIS - 5, -.9, 2.2, 1.66), (AXIS - 6.6, -1.4, 2.35, 1.7), (AXIS - 7.2, -1.5, 2.2, 1.6)]
    grip = lambda k=0: g.loft([g.pill(z, x, 0, a + k / 3, w + k, 2.9, 32) for z, x, a, w in rows], "z")
    g.add(grip(), "rubber", bevel=.12)
    for s in (-1, 1):
        for i in range(8):
            z = AXIS - 1.4 - i * .66
            rib = g.box((.2 + (z - AXIS) * .3, 1.6 * s, z), (2.8, 1, .24))
            g.add(g.meet(rib, grip(.09)), "rubber", bevel=0)
    # Saddle that hooks over the rifle barrel, lug and stop.
    saddle = g.plate([(9.5, AXIS + 1.8), (24.6, AXIS + 1.8), (24.6, AXIS + 2.7, .3), (22.4, AXIS + 3.4, .3), (15, AXIS + 3.4, .3), (11, AXIS + 2.8, .4), (9.5, AXIS + 2.7, .3)], 2.0)
    g.add(saddle, "graphite", bevel=.12)
    for x, w in ((12.4, 1.8), (23.2, 1.4)):
        band = g.pipe([(x - w / 2, 1.25), (x + w / 2, 1.25)], .9, (0, 0, 0), 28, depth=9)
        g.add(g.join(band, g.box((x, 0, -1.6), (w, 1.6, 1.2))), "graphite", bevel=.08)
    g.add(g.rod((17, -1.5, AXIS + 2.9), (17, 1.5, AXIS + 2.9), .42, 16), "steel", bevel=.06)
    g.add(g.plate([(18.6, -1.65, .2), (22, -1.65, .2), (22, -1.0, .3), (18.9, -1.0, .3)], 1.3), "phosphate", bevel=.1)
    # Leaf sight on the left.
    g.add(g.box((15.2, 1.55, AXIS + 2.7), (2.6, 1.0, .9)), "phosphate", bevel=.1)
    leaf = g.plate([(14.2, AXIS + 2.6), (15.9, AXIS + 2.6), (15.7, AXIS + 6.2, .3), (14.6, AXIS + 6.2, .3)], .3, 2.15)
    g.cut(leaf, g.plate([(14.75, AXIS + 3.6, .2), (15.45, AXIS + 3.6, .2), (15.35, AXIS + 5.6, .2), (14.85, AXIS + 5.6, .2)], 2, 2.15))
    g.add(leaf, "steel", bevel=.05)

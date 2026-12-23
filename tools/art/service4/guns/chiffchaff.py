"""Chiffchaff. Hand-held firing device for the satchel charge: squeeze lever, stub aerial, cap on a cord.

Stands in the fist: centre at the origin, aerial up, lever forward. 9 cm body. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import smooth, wire

SIGHT = 8
EYE = -16
BONES = dict(trigger=(2, 0, 3), muzzle=(0, 0, 12))


def build(g):
    body = g.plate([(-2.4, -4.6, .5), (1.3, -4.6, .4), (1.3, -2.2, .2), (.9, -1.8, .3), (.9, 2.2, .3), (1.5, 2.8, .3), (1.5, 4.7, .4), (-2.0, 4.7, .7), (-2.6, 3.8, .7)], 3.1)
    for s in (-1, 1):
        g.cut(body, g.plate([(-2.0, -3.9, .3), (.7, -3.9, .3), (.5, 3.4, .3), (-2.0, 3.4, .4)], .22, 1.55 * s))
    g.add(body, "putty", bevel=.2)
    for s in (-1, 1):
        for x, z in ((-1.4, 4.0), (-1.4, -4.15), (.8, 4.0)):
            g.pin(x, z, s, 1.52, .36, "phosphate", slot=True)
        for i in range(5):
            g.add(g.box((-.7, 1.46 * s, -2.6 + i * 1.2), (2.0, .16, .3)), "putty", bevel=.06, segments=1)
    lever = g.bar([(1.1, 3.6), (2.0, 3.2, .6), (2.9, .6, 1.5), (2.7, -3.9, .5), (2.2, -4.5)], 2.3, .42)
    g.add(lever, "putty", "trigger", bevel=.14)
    g.add(g.rod((1.2, -1.3, 3.5), (1.2, 1.3, 3.5), .32, 14), "steel", bevel=.04)
    # Wire safety across the lever.
    g.add(wire(g, smooth([(-.6, 1.6, -3.4), (1.4, 1.75, -3.5), (3.0, 1.2, -3.6), (3.15, 0, -3.6), (3.0, -1.2, -3.6), (1.4, -1.75, -3.5), (-.6, -1.6, -3.4)], 4), .12, 8), "steel", bevel=0)
    g.add(g.lathe([(0, .85), (.3, .85), (.4, .62), (.9, .62), (1.0, .5), (4.9, .5), (5.2, .4), (5.3, .2)], (-1.3, 0, 4.6), 22, (0, -90, 0)), "rubber", bevel=0)
    g.add(g.lathe([(0, .5), (.7, .5), (.75, .42)], (.55, 0, 4.6), 18, (0, -90, 0)), "steel", bevel=0)
    cap = g.lathe([(0, .55), (.1, .72), (1.0, .72), (1.15, .58)], (1.9, 0, 6.6), 20, (0, -50, 0))
    g.add(cap, "rubber", bevel=0)
    g.add(wire(g, smooth([(.7, 0, 5.1), (.8, .5, 5.7), (1.2, .6, 6.2), (1.7, .2, 6.6), (2.0, 0, 6.75)], 4), .17, 8), "rubber", bevel=0)

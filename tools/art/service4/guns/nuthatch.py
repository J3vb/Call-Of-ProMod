"""Nuthatch. Combat knife: clip point blade with a fuller and a saw back, steel guard, grooved grip.

Grip at the origin, blade along +X, edge down. 30 cm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import smooth

STATIC = True
SIGHT = 6
EYE = -22
BONES = dict(muzzle=(24, 0, .5))


def build(g):
    blade(g)
    handle(g)


def blade(g):
    outline = smooth([(6.0, -1.5), (14.0, -1.55), (18.5, -1.35), (21.5, -.7), (23.8, .75)], 5) + smooth([(23.8, .75), (21.4, 1.0), (18.6, 1.42), (17.6, 1.62)], 3)[1:] + [(6.0, 1.62)]
    side = g.plate(outline, 2)
    # Ground cross-section: flat spine, long bevel, thin edge.
    wedge = g.extrude([(-.22, 1.8), (.22, 1.8), (.22, .1), (.03, -1.62), (-.03, -1.62), (-.22, .1)], 5, 25, "x")
    body = g.meet(side, wedge)
    for s in (-1, 1):
        groove = g.loft([g.pill(x, .27 * s, .78, w, h, 2, 14) for x, w, h in ((7.0, .02, .05), (7.6, .13, .3), (15.4, .13, .3), (16.2, .02, .05))])
        g.cut(body, groove)
    g.cut(body, *[g.plate([(7.4 + i * .62, 1.9), (7.55 + i * .62, 1.36), (7.95 + i * .62, 1.9)], 2) for i in range(11)])
    g.add(body, "graphite", bevel=.02, segments=1)
    # Bright strip where the edge has been sharpened.
    edge = g.meet(g.plate(outline, 2), g.extrude([(-.112, -1.05), (.112, -1.05), (.04, -1.64), (-.04, -1.64)], 6.6, 21.2, "x"))
    g.add(g.move(edge, (0, 0, -.03)), "satin", bevel=0)


def handle(g):
    guard = g.extrude([(-.85, 2.9, .5), (.85, 2.9, .5), (.95, 1.4, .5), (.95, -1.6, .5), (.85, -2.9, .5), (-.85, -2.9, .5), (-.95, -1.6, .5), (-.95, 1.4, .5)], 5.55, 6.05, "x")
    g.add(guard, "phosphate", bevel=.1)
    rows = [(5.6, 1.0, 1.42), (5.2, 1.02, 1.45), (4.2, .98, 1.36), (1.8, 1.1, 1.58), (-.8, 1.14, 1.66), (-3.4, 1.06, 1.52), (-4.6, 1.0, 1.42)]
    def at(x):
        for (a, p, q), (b, r, t) in zip(rows, rows[1:]):
            if x >= b:
                k = (a - x) / (a - b)
                return p + (r - p) * k, q + (t - q) * k
        return rows[-1][1:]
    stations = [(5.6, 0)]
    for i in range(12):
        x = 4.75 - i * .75
        stations += [(x, 0), (x - .06, .09), (x - .24, .09), (x - .3, 0)]
    stations += [(-4.6, 0)]
    core = g.loft([g.pill(x, 0, -.06, at(x)[0] - d, at(x)[1] - d, 2.3, 32) for x, d in stations])
    g.add(core, "rubber", bevel=0)
    pommel = g.loft([g.pill(x, 0, 0, w, h, 2.8, 30) for x, w, h in ((-4.5, 1.05, 1.5), (-4.8, 1.12, 1.62), (-5.7, 1.12, 1.62), (-6.0, .95, 1.45))])
    g.cut(pommel, g.rod((-5.3, -3, -.6), (-5.3, 3, -.6), .28, 14))
    g.add(pommel, "phosphate", bevel=.06)
    g.add(g.rod((-6.05, 0, .3), (-5.9, 0, .3), .42, 16), "steel", bevel=.04)

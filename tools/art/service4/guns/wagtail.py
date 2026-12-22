"""Wagtail. Satchel charge: three wrapped blocks under cloth tape with wires and a small receiver.

Lies flat: centre at the origin, underside at Z 0, top up. 19 x 17 x 6 cm. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import smooth, wire

STATIC = True
SIGHT = 12
EYE = -20
BONES = dict(muzzle=(0, 0, 6))


def build(g):
    for i, x in enumerate((-5.6, 0, 5.6)):
        rows = [(-9.35, 2.1, 1.85), (-9.25, 2.4, 2.15), (-9.0, 2.6, 2.35), (-8.2, 2.75, 2.55), (-3, 2.85, 2.7), (3, 2.8, 2.65), (8.2, 2.75, 2.5), (9.0, 2.6, 2.3), (9.25, 2.4, 2.15), (9.35, 2.1, 1.85)]
        g.add(g.loft([g.pill(y, x, 2.7 + (.08 if i == 1 else 0), a, b, 4, 44) for y, a, b in rows], "y"), "putty", bevel=0)
    # Tape between the blocks, then one wide wrap over everything.
    for x, lean in ((-2.8, .25), (2.8, -.3)):
        band = [g.pill(y, x + lean * y / 9, 2.72, w, h, 4, 32) for y, w, h in ((-9.55, 1.0, 2.0), (-9.3, 1.25, 2.6), (-5, 1.35, 2.9), (0, 1.3, 2.86), (5, 1.4, 2.92), (9.3, 1.25, 2.6), (9.55, 1.0, 2.0))]
        g.add(g.loft(band, "y"), "cloth", bevel=0)
    wrap = [g.pill(x, .6 + d, 2.74, w, h, 5, 40) for x, d, w, h in ((-8.75, 0, 1.6, 2.1), (-8.5, 0, 1.85, 2.7), (-4, .15, 1.95, 3.1), (0, -.1, 2.05, 3.12), (4, .1, 1.95, 3.08), (8.5, 0, 1.9, 2.7), (8.75, 0, 1.6, 2.1))]
    g.add(g.loft(wrap, "x"), "cloth", bevel=0)
    loose = g.extrude([(-3.5, 2.5, .3), (3.4, 2.1, .4), (3.2, -1.1, .4), (-3.3, -.8, .3)], 5.72, 5.98, "z")
    g.add(g.move(loose, (0, 0, 0), (0, 0, 7)), "cloth", bevel=.08)
    flap = g.extrude([(-5.0, 2.0, .3), (-6.8, 8.2, .2), (-8.0, 8.0, .2), (-7.6, 1.6, .3)], 5.28, 5.5, "z")
    g.add(flap, "cloth", bevel=.07)
    # Receiver held down by the wrap.
    case = g.box((1.2, -3.5, 5.9), (4.6, 3.4, 1.5))
    g.add(case, "polymer", bevel=.2)
    g.add(g.box((1.2, -3.5, 6.68), (3.4, 2.3, .12)), "phosphate", bevel=.05)
    g.add(g.rod((2.2, -4.0, 6.7), (2.2, -4.0, 6.95), .3, 18), "steel", bevel=.03)
    g.add(g.lathe([(0, .24), (.14, .22), (.24, .1), (.26, 0)], (2.2, -4.0, 6.92), 16, (0, -90, 0)), "signal", bevel=0)
    for y in (-2.7, -4.5):
        g.add(g.rod((-.3, y, 6.7), (-.3, y, 6.85), .22, 12), "steel", bevel=.03)
    strap = g.box((.2, -3.5, 6.1), (1.1, 4.2, 1.45))
    g.add(strap, "cloth", bevel=.2)
    g.add(wire(g, [(3.3, -2.5, 6.2), (5.4, -2.5, 6.2)], .13, 8), "polymer", bevel=0)
    leads = (("cord", .1, [(-1, -2.6, 6.7), (-3.4, -2.0, 6.4), (-6.2, -3.6, 5.8), (-8.6, -4.6, 4.4), (-8.7, -5.5, 2.6), (-6.4, -6.2, 5.5), (-4.4, -7.8, 5.6), (-3.2, -9.4, 4.6)]),
             ("padauk", .1, [(-1, -4.4, 6.7), (-2.4, -5.4, 6.2), (-3.0, -7.6, 5.9), (-1.6, -9.6, 4.6), (1.2, -9.75, 3.4), (2.6, -9.0, 5.4), (4.4, -6.2, 5.7), (5.6, -2.0, 5.62)]),
             ("cord", .1, [(5.4, -2.5, 6.2), (6.2, -1.4, 5.7), (5.9, 1.0, 5.9), (6.3, 5.2, 5.55), (5.8, 9.2, 5.2), (4.6, 9.75, 3.6)]))
    for finish, r, path in leads:
        g.add(wire(g, smooth(path, 5), r, 8), finish, bevel=0)

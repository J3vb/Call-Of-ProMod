"""Fulmar. Under-barrel 40 mm launcher for the long rifle: ribbed sleeve, trapezoid housing, wide trigger guard.

A separate part that hangs under a rifle. Space of the host rifle: Z 0 is its bore line, HOSTS says where the origin sits on each host.
38 cm long, after side views of the real M203. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import across, rivet

HOSTS = dict(heron=(21.2, 0, 8.9))
SIGHT = 4
EYE = -30
AXIS = -6.1
BONES = dict(bolt=(18, 0, AXIS), magazine=(8, 0, AXIS), trigger=(-1.6, 0, AXIS - 2), muzzle=(33, 0, AXIS), support_l=(12, 0, AXIS - 2.4))


def build(g, ribs=10, end=33):
    centre = (0, 0, AXIS)
    sleeve = 2.9 + ribs * 1.62
    g.add(g.pipe([(4, 2.02), (end - .3, 2.02), (end, 1.92)], 1.82, centre, 40, depth=end - 17 if end > 30 else 8), "graphite", "bolt", bevel=0)
    g.add(g.lathe([(end - 9, 1.81), (end - 8.9, 1.81)], centre, 28), "void", "bolt", bevel=0)
    # Hand sleeve with round ribs and a plain collar at both ends.
    rows = [(2.95, 2.02), (3.0, 2.22)]
    for i in range(ribs):
        x = 3.3 + i * 1.62
        rows += [(x, 2.22), (x + .12, 2.4), (x + .3, 2.52), (x + .75, 2.52), (x + .93, 2.4), (x + 1.05, 2.22)]
    rows += [(sleeve + .3, 2.22), (sleeve + .4, 2.02)]
    g.add(g.lathe(rows, centre, 36), "polymer", "bolt", bevel=0)
    # Slide rail between barrel and rifle, with the grooves the barrel runs in.
    front = end - 9.5
    rail = g.meet(g.plate([(-2, -4.6), (-2, -3.2, .2), (front, -3.2, .2), (front + 1, -3.7, .2), (front + 1, -4.6, .2)], 6),
                  g.extrude(across([(1.0, -3.15), (1.25, -3.4), (1.25, -4.7)]), -20, 40, "x"))
    for s in (-1, 1):
        g.cut(rail, g.box((front / 2 + 1, 1.25 * s, -3.85), (front - 3, .24, .2)))
    g.add(rail, "phosphate", bevel=.08)
    # Two clamps that grip the lower rail of the host.
    for x in (3.4, front - 2.2):
        for s in (-1, 1):
            jaw = g.extrude([(.9 * s, -3.6), (1.55 * s, -3.6, .15), (1.55 * s, -2.75, .12), (1.3 * s, -2.45, .1), (.98 * s, -2.75)][::s], x - 1.1, x + 1.1, "x")
            g.add(jaw, "graphite", bevel=.06)
        for u in (x - .55, x + .55):
            g.pin(u, -3.2, 1, 1.52, .3, "steel", slot=True)
            g.pin(u, -3.2, -1, 1.52, .24, "steel")
    # Barrel catch on the left.
    catch = g.plate([(4.3, -4.35, .15), (7.0, -4.35, .15), (6.9, -3.55, .2), (4.5, -3.55, .2)], .5, 1.35)
    g.add(catch, "phosphate", bevel=.07)
    for i in range(5):
        g.add(g.box((4.75 + i * .45, 1.62, -3.95), (.18, .16, .56)), "phosphate", bevel=0)
    # Housing: high in front, cut away towards the rear.
    side = g.plate([(-5.0, -3.25, .3), (2.95, -3.25, .15), (2.95, AXIS - 2.35, .3), (.7, AXIS - 3.0, .5), (-1.2, AXIS - 2.5, .6), (-4.5, AXIS - .3, .7), (-5.0, AXIS + 1.0, .4)], 6)
    core = g.loft([g.pill(x, 0, AXIS + .1, w, 3.1, 3.6, 40) for x, w in ((-5.4, 1.5), (-3.5, 1.85), (-1.5, 2.2), (3.2, 2.32))])
    g.add(g.meet(side, core), "graphite", bevel=.14)
    for s in (-1, 1):
        for x, z, y in ((1.9, 1.3, 2.26), (1.9, -1.5, 2.24), (-2.2, 1.3, 2.04), (-3.9, 1.0, 1.75)):
            rivet(g, x, AXIS + z, s, y, .24, "steel")
    # Safety, trigger and the wide squared guard.
    g.add(g.plate([(-.1, AXIS - 2.4), (.8, AXIS - 2.6), (.6, AXIS - 3.6, .2), (.05, AXIS - 3.6, .2)], .5), "steel", bevel=.08)
    g.add(g.bar([(-2.0, AXIS - 1.4), (-1.9, AXIS - 2.2, .5), (-2.3, AXIS - 3.0, .5), (-3.0, AXIS - 3.5)], .85, .4), "steel", "trigger", bevel=.1)
    g.add(g.bar([(1.4, AXIS - 2.4), (1.1, AXIS - 3.7, .6), (.2, AXIS - 4.3, .6), (-4.6, AXIS - 4.3, .8), (-5.2, AXIS - 3.6, .6), (-4.7, AXIS + .1)], 1.2, .24), "phosphate", bevel=.06)
    # Loaded round, visible when the barrel slides forward.
    g.add(g.lathe([(3.2, 1.78), (3.4, 1.78), (3.5, 1.7), (7.8, 1.7), (7.9, 1.62), (10, 1.54), (11.4, 1.0), (11.8, .3)], centre, 26), "brass", "magazine", bevel=0)

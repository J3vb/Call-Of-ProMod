"""Dotterel. Directional mine: curved olive case on four spikes with a peep sight and two capped wells.

Stands on the ground: Z 0 is ground level, the convex side faces +X. 21.6 cm wide. No text on the case.
"""

from math import cos, radians, sin
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import smooth, wire

STATIC = True
SIGHT = 15.3
EYE = -20
BONES = dict(muzzle=(3, 0, 8.5))
R = 21


def arc(r, a, b, n):
    return [(r * cos(radians(a + (b - a) * i / n)) - R, r * sin(radians(a + (b - a) * i / n))) for i in range(n + 1)]


def shell(g, back, front, half, z0, z1, grow=0):
    return g.extrude(arc(R + front, -half, half, 16) + arc(R + back, half, -half, 16), z0, z1, "z")


def build(g):
    # Sides lean in towards the bottom, like the moulded case.
    case = shell(g, -1.8, 1.8, 29.5, 4.4, 12.7)
    lean = g.extrude([(-12, 13, 0), (12, 13, 0), (10.3, 4.2, 1.0), (-10.3, 4.2, 1.0)], -9, 4, "x")
    g.add(g.meet(case, lean), "olive", bevel=.42)
    rim = shell(g, -2.0, 1.95, 29.9, 11.7, 12.5)
    g.add(rim, "olive", bevel=.22)
    # Plain raised frame and two chevrons pointing outwards instead of lettering.
    frame = g.meet(shell(g, 1.6, 1.96, 24, 5.6, 11.1), g.extrude([(-9, 11.1, .6), (9, 11.1, .6), (8.4, 5.6, .6), (-8.4, 5.6, .6)], -9, 9, "x"))
    g.cut(frame, g.extrude([(-8.6, 10.7, .4), (8.6, 10.7, .4), (8.0, 6.0, .4), (-8.0, 6.0, .4)], -9, 9, "x"))
    g.add(frame, "olive", bevel=.08)
    for side in (-1, 1):
        marks = g.extrude([(side * y, z) for y, z in ((2.4, 10.0), (3.6, 10.0), (5.4, 8.35), (3.6, 6.7), (2.4, 6.7), (4.2, 8.35))][::side], 0, 9, "x")
        g.add(g.meet(shell(g, 1.5, 2.04, 23, 5.8, 10.9), marks), "olive", bevel=.06)
    # Two folding leg pairs.
    for side in (-1, 1):
        a = radians(21 * side)
        x, y = R * cos(a) - R, R * sin(a)
        g.add(g.move(g.box((0, 0, 0), (2.6, 1.7, .9)), (x, y, 4.4), (0, 0, 21 * side)), "olive", bevel=.16)
        for d in (-1, 1):
            leg = g.loft([(4.6, [(-.1, -.42), (.1, -.42), (.1, .42), (-.1, .42)]), (0, [(-.1, -.36), (.1, -.36), (.1, .36), (-.1, .36)]), (-2.6, [(-.08, -.08), (.08, -.08), (.08, .08), (-.08, .08)])], "z")
            g.move(leg, (0, 0, -4.4), (0, 0, 21 * side))
            g.add(g.move(leg, (x + d * .75, y, 4.4), (0, 14 * -d, 0)), "steel", bevel=.03, segments=1)
        g.add(g.move(g.rod((-1.45, 0, 0), (1.45, 0, 0), .2, 12), (x, y, 4.4), (0, 0, 21 * side)), "steel", bevel=.03)
    # Peep sight between the wells.
    sight = g.extrude([(-1.3, 12.5), (1.3, 12.5), (1.3, 14.9, .2), (-1.3, 14.9, .2)], -1.3, 1.1, "x")
    g.cut(sight, g.extrude([(-.9, 13.3, .1), (.9, 13.3, .1), (.9, 14.55, .1), (-.9, 14.55, .1)], -5, 5, "x"), g.box((-.1, 0, 14.6), (1.5, 1.8, 2)))
    g.add(sight, "olive", bevel=.08)
    for side in (-1, 1):
        a = radians(11.5 * side)
        x, y = R * cos(a) - R, R * sin(a)
        tilt = (0, -90, 0)
        g.add(g.lathe([(0, .85), (.7, .85), (.8, .7)], (x, y, 12.4), 20, tilt), "olive", bevel=0)
        plug = g.lathe([(0, .52), (.5, .52), (.55, .74), (1.35, .74), (1.45, .6), (2.0, .56), (2.1, .4)], (0, 0, 0), 18)
        g.move(plug, (0, 0, 0), tilt)
        g.add(g.move(plug, (x, y, 13.1), (-24 * side, 0, 0)), "olive", bevel=0)
        g.add(g.move(g.box((0, 0, 1.0), (1.9, .34, .5)), (x, y, 13.1), (-24 * side, 0, 0)), "olive", bevel=.1)
    lead = smooth([(R * cos(radians(11.5)) - R, 5.1, 15.0), (-1.0, 5.9, 15.7), (-2.6, 5.6, 14.6), (-3.3, 4.6, 11.0), (-3.6, 4.2, 6.0), (-4.6, 4.8, 1.2), (-7.2, 5.6, .3)], 5)
    g.add(wire(g, lead, .14, 8), "rubber", bevel=0)

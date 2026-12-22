"""Siskin. Marksman version of Jay: scope on the side mount, short magazine, folded bipod."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
import marksman
from kit import knob, scope

X, Z = marksman.X, marksman.Z
AXIS = 12.7
SIGHT = AXIS
EYE = -14
BONES = dict(marksman.BONES, sight=(0, 0, AXIS))


def build(g):
    marksman.build(g, 540)
    body = [(-6, 2.1), (-5.6, 2.2), (-2.2, 2.2), (-2.0, 2.05), (.2, 2.05), (.4, 2.15), (1.8, 2.15), (2.6, 1.55), (20.5, 1.55), (26, 2.75), (29.6, 2.85), (30, 2.8)]
    scope(g, AXIS, body, 12.8, (15.9, 22.4), Z(46))
    # Eyepiece grip ring.
    g.add(knob(g, (.5, 0, AXIS), 2.22, 1.2, (0, 90, 0), 30), "phosphate", bevel=0)
    bipod(g)


def bipod(g):
    z = Z(352)
    g.add(g.box((X(3330), 0, z), (3.4, 2.7, .9)), "phosphate", bevel=.18)
    g.add(g.lathe([(0, .7), (.3, .85), (.9, .85), (1.1, .6)], (X(3240), 0, z - .3), 18, (0, 90, 0)), "worn", bevel=.05)
    for s in (-1, 1):
        a, b = (X(3380), 1.25 * s, z - .2), (X(4180), 1.45 * s, Z(330))
        at = lambda t: tuple(p + (q - p) * t for p, q in zip(a, b))
        g.add(g.rod(at(0), at(.6), .5, 16), "phosphate", bevel=.04)
        g.add(g.rod(at(.57), at(.65), .64, 16), "phosphate", bevel=.05)
        g.add(g.rod(at(.6), at(.95), .34, 14), "pewter", bevel=0)
        g.add(g.rod(at(.93), at(1.03), .56, 14, .64), "rubber", bevel=.07)

"""Linnet. Slim bolt-action rifle: grey moulded stock, heavy plain barrel, large scope on a stepped rail.

Proportions follow public side views of the real 700 series: 1.06 m long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, cartridge, comb, knob, limb, scope

D = Plan(343, 100, 10)
X, Z, P, L = D.x, D.z, D.p, D.path
AXIS = Z(56)
SIGHT = AXIS
EYE = -16
BONES = dict(bolt=(0, 0, 7), magazine=(11, 0, 2), trigger=(5, 0, 1), sight=(0, 0, AXIS), support_l=(32, 0, 4), muzzle=(73.8, 0, 7),
             round=(16.3, 0, 5.35))
RIGHT = -1


def well(g):
    """Room for the loose round below the bolt."""
    return g.box((16.4, 0, 5.6), (7.7, 1.5, 2.9))


def build(g):
    body = limb(g, D, [(28, 114, 230, 1.95, 3), (60, 113, 223, 2.05, 3), (150, 113, 206, 2.1, 2.8), (240, 113, 188, 2.1, 2.6), (262, 113, 184, 2.05, 2.5), (274, 113, 195, 2.0, 2.4),
                       (292, 117, 204, 1.95, 2.4), (304, 122, 203, 1.85, 2.4), (314, 124, 188, 1.75, 2.4), (330, 121, 172, 1.75, 2.4), (350, 114, 160, 1.85, 2.6), (380, 105, 155, 2.05, 3),
                       (420, 101, 154, 2.35, 3.6), (520, 102, 149, 2.5, 4), (640, 103, 142, 2.45, 4), (755, 104, 135, 2.25, 4), (768, 106, 132, 2.1, 3.6), (776, 112, 126, 1.7, 3)])
    g.cut(body, g.lathe([(X(420), 1.62), (X(560), 1.62), (X(600), 1.5), (X(800), 1.35)], (0, 0, 7), 28))
    g.cut(body, g.plate(L((388, 90), (412, 90), (412, 118, .4), (392, 118, .4)), 1.4, -1.9), well(g))
    g.add(body, "char", bevel=.05, segments=1)
    pad = limb(g, D, [(16, 115, 230, 1.95, 3), (31, 114, 230, 2.0, 3)])
    g.add(pad, "rubber", bevel=.18)
    for u, v in ((86, 219), (708, 141)):
        g.add(g.lathe([(0, .3), (.5, .3), (.7, .2)], (X(u), 0, Z(v) + .1), 12, (0, 90, 0)), "worn", bevel=0)
    action(g)
    optic(g)


def action(g):
    tube = g.lathe([(X(428), 1.2), (X(430), 1.5), (X(556), 1.5), (X(562), 1.55), (X(590), 1.45), (X(640), 1.12), (X(1072), 1.02), (X(1080), .95), (X(1081), .8)], (0, 0, 7), 34)
    g.cut(tube, g.box((X(505), RIGHT * 1.35, 7.4), (6.6, 1.6, 1.6)), g.lathe([(X(1060), .4), (X(1079), .4), (X(1082), .62)], (0, 0, 7), 18),
          g.lathe([(X(420), .94), (X(560), .94)], (0, 0, 7), 24), well(g))
    g.add(tube, "phosphate", bevel=.03)
    g.add(g.lathe([(X(1060), .39), (X(1061), .39)], (0, 0, 7), 14), "void", bevel=0)
    g.add(g.lathe([(X(557), .93), (X(558), .93)], (0, 0, 7), 24), "void", bevel=0)
    # Spring plate in the magazine with the loose round on it. The closed bolt hides both.
    g.add(g.plate([(12.65, 4.2), (20.15, 4.2), (20.15, 4.7, .1), (12.65, 4.7, .1)], 1.44), "steel", bevel=.04, segments=1)
    cartridge(g, (16.3 + 3.55, 0, 5.35), 7.1, .6, "round", link=False)
    # Bolt: shroud with a bright cocking piece, swept handle on the right.
    g.add(g.lathe([(X(388), .8), (X(391), .98), (X(404), 1.02), (X(420), 1.18), (X(430), 1.18)], (0, 0, 7), 26), "phosphate", "bolt", bevel=.05)
    g.add(g.lathe([(X(383), .3), (X(385), .5), (X(389), .5)], (0, 0, 7), 18), "chrome", "bolt", bevel=0)
    g.add(g.lathe([(X(428), .9), (X(545), .9)], (0, 0, 7), 22), "satin", "bolt", bevel=0)
    arm = g.rod((X(422), RIGHT * .9, 7.1), (X(424), RIGHT * 2.7, 5.9), .48, 16, .4)
    g.join(arm, g.rod((X(424), RIGHT * 2.62, 5.98), (X(420), RIGHT * 3.7, 3.0), .4, 16, .4))
    g.add(arm, "phosphate", "bolt", bevel=0)
    g.add(g.lathe([(-.95, .3), (-.75, .66), (-.25, .92), (.3, .92), (.75, .68), (.95, .3)], (X(420), RIGHT * 3.95, 2.3), 22, (0, 60, -90)), "phosphate", "bolt", bevel=0)
    g.add(g.plate(L((396, 96, .2), (414, 90, .2), (416, 94, .2), (400, 103, .2)), .3, -1.3), "worn", bevel=.05)
    # Bottom metal and trigger.
    g.add(g.plate(L((376, 151), (580, 144), (580, 149, .3), (380, 157, .2)), 1.9), "phosphate", bevel=.1)
    g.add(g.bar(L((380, 154), (384, 168, .7), (396, 177, .8), (416, 177, .8), (428, 168, .7), (431, 153)), 1.3, .24), "phosphate", bevel=.07)
    g.add(g.bar(L((398, 152), (391, 160, .5), (391, 167, .4), (396, 173)), .75, .32), "worn", "trigger", bevel=.07)


def optic(g):
    # Stepped base on top of the action with cross slots, as seen from the shooter's side.
    base = g.plate(comb(X(432), X(590), Z(84), Z(81), Z(77), 1.35, .4), 1.9)
    g.add(base, "phosphate", bevel=.05, segments=1)
    for s in (-1, 1):
        g.add(g.plate(L((446, 80, .1), (500, 80, .1), (500, 92, .3), (446, 92, .3)), .36, 1.18 * s), "pewter", bevel=.05)
        for u in (456, 473, 490):
            g.pin(X(u), Z(86), s, 1.36, .2, "phosphate")
    x = lambda u: X(u)
    body = [(x(346), 2.15), (x(349), 2.25), (x(412), 2.25), (x(414), 2.1), (x(422), 2.1), (x(424), 2.22), (x(452), 2.2), (x(462), 1.5), (x(618), 1.5), (x(690), 2.75), (x(724), 2.85), (x(726), 2.95), (x(738), 2.95), (x(740), 2.85)]
    scope(g, AXIS, body, x(537), (x(482), x(574)), Z(77), "phosphate", ring=1.5, drum=1.1)
    g.add(knob(g, (x(426), 0, AXIS), 2.32, 1.5, (0, 90, 0), 32), "phosphate", bevel=0)
    g.add(knob(g, (x(414.5), 0, AXIS), 2.24, .6, (0, 90, 0), 32), "phosphate", bevel=0)

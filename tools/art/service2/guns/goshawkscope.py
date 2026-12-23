"""Rifle scope for Goshawk: short dark green scope on a tall side mount. A separate static mesh."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

NAME = "GoshawkScope"
STATIC = True
AXIS = -14
SIGHT = 13.05


def build(g):
    d, v = Draft(g, 295, 46.5), AXIS
    tube = d.turn([(296, 14.4), (450, 14.4), (451, 13.6)], v, 44)
    g.cut(tube, d.turn([(436, 12.4), (460, 13)], v, 36))
    g.add(tube, "greened", bevel=.04)
    g.add(d.turn([(430, 12.6), (437, 12.6), (439, 7), (439.6, 0)], v, 36), "glass", bevel=0)
    # Deep rubber eyecup.
    cup = d.turn([(262, 23.2), (264, 24.4), (270, 24.4), (284, 22.6), (294, 20), (300, 17.6), (306, 16.6), (314, 16.6)], v, 52)
    g.cut(cup, d.turn([(250, 21), (268, 20.4), (288, 17), (298, 12.6), (330, 12.6)], v, 44))
    g.add(cup, "greened", bevel=.06, segments=3)
    g.add(d.turn([(288, 0), (288.8, 9), (292, 16.8), (297, 16.8)], v, 36), "glass", bevel=0)
    for u in (276, 281, 286):
        rib = d.turn([(u, 21.6), (u + .5, 24.8 - (u - 276) * .16), (u + 2.2, 24.6 - (u - 276) * .16), (u + 2.8, 21.6)], v, 44)
        g.add(g.cut(rib, d.turn([(u - 2, 20.8), (u + 5, 20.8)], v, 36)), "greened", bevel=0)
    # Drums: knurled range cap on top, flat windage cap on the right.
    block = d.turn([(350, 15.2), (352, 16.4), (390, 16.4), (392, 15.2)], v, 44)
    g.add(block, "greened", bevel=.05)
    home = (-d.X(0), 0, -d.Z(0))
    for place, turn, r in (((d.X(371), 0, d.Z(v - 14)), (90, 0, 0), 14.4), ((d.X(371), -1.4, d.Z(v)), (180, 0, 0), 15.4)):
        g.add(g.move(g.rod((0, 0, 0), (0, .5, 0), r / 10 + .12, 36), place, turn), "greened", bevel=.05)
        g.add(g.move(g.move(d.gear(0, 0, 4.6, 11, r, 40, .7), home), place, turn), "worn", bevel=0)
        g.add(g.move(g.rod((0, 1.0, 0), (0, 1.2, 0), r / 10 - .28, 32), place, turn), "greened", bevel=.06)
        for x in (-.55, .55):
            g.add(g.move(g.rod((x, 1.1, 0), (x, 1.24, 0), .16, 14), place, turn), "worn", bevel=.02)
    # Tall frame on the right with a throw lever.
    for u0, u1 in ((314, 333), (407, 426)):
        d.split_ring(u0, u1, v, 14.2, 17, "greened", [d.box(u0, u1, v + 6, 6, -24, -4)])
    frame = d.plate([(308, 1, 3), (432, 1, 3), (432, 14, 6), (424, 26, 8), (430, 42, 5), (430, 56, 3), (302, 56, 3), (302, 42, 5), (316, 26, 8), (308, 14, 6)], 7, -23.4)
    g.cut(frame, d.plate([(334, 10, 5), (408, 10, 5), (408, 28, 5), (334, 28, 5)], 30, -23.4), d.slot(338, 402, 46.5, 51, -40, -25))
    g.add(frame, "greened", bevel=.14, segments=3)
    g.add(d.box(306, 428, 38, 54, -21, -19), "greened", bevel=.05)
    lever = d.plate([(372, 37, 4), (386, 29, 4), (400, 27, 4), (426, 27, 4), (428, 35, 4), (402, 37, 4), (388, 42, 4), (376, 44, 4)], 4, -28.4)
    g.add(lever, "greened", bevel=.13, segments=3)
    g.add(d.cross(380, 39, -25, -31.6, 5, 28), "worn", bevel=.08)

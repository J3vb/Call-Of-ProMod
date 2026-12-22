"""Dove. Classic steel .45 pistol: long slide, skeleton trigger, ring hammer, tan checkered grips.

Proportions follow public side views of the real M1911A1: 21.9 cm with the tang. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, rivet, smooth

SIGHT = 9
EYE = -38
D = Plan(206, 72, 34.8, bore=7.33)
X, Z, P, L = D.x, D.z, D.p, D.path
BONES = dict(bolt=(0, 0, 7.33), magazine=(-2, 0, 0), trigger=(3.9, 0, 4), sight=(0, 0, 9), support_l=(3, 0, 0),
             muzzle=(16.1, 0, 7.33))
FAR = 30


def build(g):
    slide(g)
    frame(g)
    controls(g)
    grip(g)


def slide(g):
    side = g.plate(L((116, 40, .4), (134, 31, .3), (750, 31, .1), (756, 38, .1), (756, 122, .1), (96, 122)), 5)
    body = g.meet(side, g.extrude(across([(.5, Z(30.5)), (.86, Z(35)), (1.08, Z(43)), (1.16, Z(54)), (1.16, Z(123))]), -FAR, FAR, "x"))
    # Front scallop leaves the round spring housing.
    for s in (-1, 1):
        g.cut(body, g.plate(L((620, 126), (652, 118, .5), (676, 104, .5), (780, 104), (780, 126)), .5, 1.3 * s))
        for i in range(9):
            u = 172 + i * 12.4
            g.cut(body, g.plate(L((u + 11, 56), (u + 16, 56), (u + 5, 120), (u, 120)), .16, 1.16 * s))
        for i in range(8):
            u = 632 + i * 12
            g.cut(body, g.plate(L((u + 9, 57), (u + 14, 57), (u + 4, 114 - i), (u - 1, 114 - i)), .16, 1.16 * s))
    g.cut(body, g.plate(L((330, 26), (437, 26), (437, 84, .15), (350, 84, .3), (338, 60, .2)), 2.1, -.85))
    g.cut(body, g.lathe([(X(440), .74), (FAR, .74)], (0, 0, 7.33), 28))
    g.cut(body, g.box((X(112), 0, Z(70)), (1.2, .7, 3)))
    g.add(body, "slate", "bolt", bevel=.045)
    g.add(g.meet(g.box((X(390), 0, Z(62)), (3.0, 1.7, 1.75)), g.lathe([(-5, .9), (20, .9)], (0, 0, 7.33), 28)), "chrome", bevel=.05)
    tube = g.pipe([(X(400), .66), (X(764), .66), (X(767), .6)], .44, (0, 0, 7.33), 28, depth=3)
    g.add(tube, "chrome", bevel=.02)
    g.add(g.lathe([(X(690), .43), (X(692), .43)], (0, 0, 7.33), 16), "void", bevel=0)
    bush = g.meet(g.plate(L((752, 40, .1), (761, 40, .1), (761, 124, .1), (752, 124, .1)), 4),
                  g.join(g.lathe([(0, 1.02), (30, 1.02)], (0, 0, 7.33), 28), g.lathe([(0, .62), (30, .62)], (0, 0, Z(116)), 20)))
    g.cut(bush, g.lathe([(0, .68), (30, .68)], (0, 0, 7.33), 24))
    g.add(bush, "worn", "bolt", bevel=.04)
    plug = g.lathe([(X(608), .78), (X(748), .78), (X(753), .7)], (0, 0, Z(131)), 28)
    g.add(plug, "slate", "bolt", bevel=0)
    g.add(g.lathe([(X(752), .4), (X(758), .4), (X(760), .3)], (0, 0, Z(131)), 16), "worn", "bolt", bevel=0)
    g.add(g.plate(L((706, 35), (714, 16, .05), (722, 14, .04), (742, 16, .1), (752, 34)), .34), "black", "bolt", bevel=.03)
    rear = g.plate(L((108, 46), (124, 16, .05), (132, 14, .05), (196, 32, .2), (202, 46)), 1.7)
    g.cut(rear, g.box((X(140), 0, SIGHT), (4, .4, .62)))
    g.add(rear, "black", "bolt", bevel=.035)


def frame(g):
    back = smooth([(5, 130), (14, 150), (40, 165), (66, 178), (86, 200), (94, 228), (88, 254), (78, 276)], 3)
    bow = smooth([(262, 274), (300, 262), (350, 266), (390, 263), (418, 246), (431, 214), (435, 188), (446, 172), (468, 165)], 3)
    contour = L((94, 122), (613, 122), (613, 164, .1), *bow[::-1], (248, 303, .5), *back[::-1], (20, 142), (36, 154, .5), (66, 154, .5), (88, 134, .4))
    body = g.plate(contour, 2.1)
    window = smooth([(352, 174), (394, 175), (418, 194), (422, 220), (407, 244), (381, 255), (323, 254), (304, 238), (300, 206), (313, 181), (332, 174), (352, 174)], 3)[:-1]
    g.cut(body, g.plate(L(*window), 5))
    for s in (-1, 1):
        g.cut(body, g.plate(L((290, 170), (470, 168), (470, 280), (290, 280)), .5, 1.1 * s))
    # Grip frame: rounded straps with a magazine well.
    edges = [(236, 94, 262), (262, 84, 262), (300, 72, 250), (350, 53, 236), (400, 34, 221), (450, 15, 207), (478, 12, 199), (490, 14, 196)]
    core = g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2, 1.06, max(4.5, 14 - (v - 236) * .06), 32) for v, a, b in edges], "z")
    g.meet(core, g.plate(L((0, 230), (300, 230), (300, 300), (197, 486, .1), (187, 489), (19, 468, .1), (12, 455, .2), (0, 430)), 5))
    g.cut(core, g.box((X(118), 0, Z(460)), (3.6, 1.5, 5), (0, 20, 0)))
    g.add(g.join(body, core), "slate", bevel=.09)
    # Grip safety bump on the backstrap and lanyard-free mainspring housing.
    safety = g.plate(L((62, 184), (88, 206, .5), (92, 234, .5), (80, 262, .4), (62, 272, .3), (60, 296, .2), (84, 298), (120, 230), (90, 180)), 1.2)
    g.add(safety, "slate", bevel=.12)
    g.add(g.box((X(117), 0, Z(376)), (3.2, 1.35, 5.4), (0, 17, 0)), "worn", "magazine", bevel=.14)
    g.add(g.plate(L((24, 470, .1), (186, 491, .1), (206, 488, .1), (204, 495, .1), (22, 477, .1)), 1.75), "black", "magazine", bevel=.05)


def controls(g):
    blade = g.plate(L((303, 188, .2), (322, 176, .2), (352, 176, .1), (341, 200, 1), (340, 226, 1), (352, 254, .1), (320, 252, .3), (303, 232, .3)), .8)
    g.cut(blade, *[g.rod((X(327), -2, Z(v)), (X(327), 2, Z(v)), .22, 14) for v in (194, 214, 235)])
    g.add(blade, "satin", "trigger", bevel=.05)
    hammer = g.join(g.rod((X(80), -.37, Z(76)), (X(80), .37, Z(76)), .72, 24), g.plate(L((84, 60), (112, 58), (112, 120), (92, 120), (86, 96)), .74))
    g.cut(hammer, g.rod((X(79), -2, Z(76)), (X(79), 2, Z(76)), .42, 20))
    g.add(hammer, "slate", bevel=.05)
    for s in (-1, 1):
        lever = g.plate(L((66, 172, .2), (72, 158, .3), (112, 140, .3), (178, 129, .3), (196, 134, .2), (176, 142, .4), (136, 154, .3), (108, 168, .3), (78, 176, .2)), .3, 1.2 * s)
        g.add(lever, "slate", bevel=.07)
        g.pin(X(82), Z(165), s, 1.33, .2, "worn")
        rivet(g, X(146), Z(168), s, 1.05, .16, "worn")
        g.add(g.lathe([(0, .36), (.22, .36), (.28, .28)], (X(274), 1.04 * s, Z(242)), 18, (0, 0, 90 * s)), "worn", bevel=0)
    stop = g.plate(L((232, 130, .2), (262, 126, .2), (380, 130, .3), (390, 142, .3), (378, 152, .3), (300, 144, .4), (236, 146, .2)), .24, 1.13)
    g.cut(stop, *[g.box((X(236 + i * 7), 1.26, Z(137)), (.08, .1, .5)) for i in range(5)])
    g.add(stop, "slate", bevel=.05)
    g.pin(X(375), Z(142), 1, 1.23, .26, "worn")
    g.pin(X(375), Z(142), -1, 1.05, .28, "worn")


def checks(g, s):
    """Diagonal checkering: two crossed sets of ridges leave a field of small pyramids."""
    pitch, count = .3, 30
    ridges = []
    for turn in (38, -38):
        points = [(-count * pitch / 2, -.3)]
        for i in range(count):
            points += [((i - count / 2) * pitch, 0), ((i + .5 - count / 2) * pitch, .085)]
        points += [(count * pitch / 2, 0), (count * pitch / 2, -.3)]
        obj = g.extrude([(x, y * s) for x, y in points], -7, 7, "z", step=9)
        ridges.append(g.move(obj, (X(155), 1.62 * s, Z(315)), (0, turn, 0)))
    return g.meet(*ridges)


def grip(g):
    for s in (-1, 1):
        panel = L((162, 148, .4), (264, 160, .3), (257, 190, .5), (170, 482, .3), (64, 470, .4), (46, 446, .3))
        inset = L((169, 156, .3), (256, 167, .3), (250, 190, .4), (165, 474, .2), (68, 463, .3), (53, 445, .2))
        scale = g.plate(panel, .62, 1.3 * s)
        g.add(scale, "tan", bevel=.2, segments=3)
        g.add(g.meet(checks(g, s), g.plate(inset, 1, 1.75 * s)), "tan", bevel=0)
        for u, v in ((202, 186), (110, 440)):
            g.add(g.lathe([(0, .46), (.13, .46), (.16, .4)], (X(u), 1.6 * s, Z(v)), 20, (0, 0, 90 * s)), "tan", bevel=0)
            g.pin(X(u), Z(v), s, 1.72, .3, "slate", slot=True)

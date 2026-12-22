"""Buzzard. Long slim marksman rifle: skeleton wood stock, vented wood hand guard, scope with a wide eyecup.

Proportions follow public side views of the real SVD: 1.22 m long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, knob, limb, rivet, scope, smooth

D = Plan(206, 79, 7.43, bore=9)
X, Z, P, L = D.x, D.z, D.p, D.path
AXIS = Z(24)
SIGHT = AXIS
EYE = -16
BONES = dict(bolt=(0, 0, 9), magazine=(19, 0, 4), trigger=(5, 0, 4), sight=(0, 0, AXIS), support_l=(38, 0, 7), muzzle=(95, 0, 9))
FAR = 120


def build(g):
    stock(g)
    receiver(g)
    magazine(g)
    front(g)
    optic(g)


def stock(g):
    contour = L((6, 85, .2), (150, 83), (186, 84, .4), (189, 98, .4), (226, 98, .4), (230, 126, .5), (214, 130, 1), (207, 144, 1), (203, 167, .8),
                (186, 170, .8), (166, 164, .8), (155, 151, 1), (138, 150, 2), (9, 170, .3))
    side = g.plate(contour, 7)
    g.cut(side, g.plate(L((93, 101, .6), (172, 100, 1.4), (181, 112, 1), (178, 126, 1), (166, 140, 1), (146, 142, 1), (97, 145, .6)), 9),
          g.plate(L((21, 101, .7), (52, 101, .7), (52, 134, .7), (21, 134, .7)), 9))
    body = g.meet(side, g.extrude([(X(0), -1.75), (X(150), -1.6, 3), (X(175), -1.9, 3), (X(206), -1.75, 2), (X(232), -1.5), (X(232), 1.5), (X(206), 1.75, 2),
                                   (X(175), 1.9, 3), (X(150), 1.6, 3), (X(0), 1.75)], -20, 30, "z"))
    g.add(body, "cherry", bevel=.42, segments=3)
    g.add(g.plate(L((0, 86, .2), (8, 85), (12, 170), (4, 170, .2)), 3.3), "rubber", bevel=.14)
    for s in (-1, 1):
        g.pin(X(206), Z(110), s, 1.62, .32, "steel", slot=True)
        rivet(g, X(73), Z(92), s, 1.62, .3, "steel")


def receiver(g):
    curve = [(.2, 0), (.45, .07), (.66, .22), (.83, .46), (.94, .8), (1, 1.3)]
    lower = g.plate(L((188, 80, .2), (415, 78, .1), (415, 101, .3), (380, 103, .3), (372, 101), (318, 101), (314, 109, .3), (226, 109, .3), (222, 98, .3), (190, 96, .3)), 3.3)
    for s in (-1, 1):
        g.cut(lower, g.plate(L((216, 79, .2), (408, 79, .2), (408, 82.5, .2), (216, 82.5, .2)), .24, 1.65 * s))
        g.cut(lower, g.plate(L((322, 86, .4), (404, 86, .4), (404, 98, .4), (322, 98, .4)), .16, 1.65 * s))
    g.add(lower, "gunmetal", bevel=.09)
    # Pressed top cover with a step and a stiffening ridge.
    top = g.meet(g.plate(L((186, 84), (186, 78, .4), (196, 65, .9), (208, 60, .6), (312, 60), (312, 84)), 6),
                 g.extrude(across([(1.62 * w, Z(60) - d * 1.1) for w, d in curve] + [(1.62, 5)]), -FAR, FAR, "x"),
                 g.extrude([(X(186), -1.6, .8), (X(330), -2), (X(330), 2), (X(186), 1.6, .8)], 0, 30, "z"))
    g.cut(top, g.plate(L((250, 66, .2), (316, 66), (316, 76), (250, 76, .2)), 1.2, -1.8))
    g.add(top, "gunmetal", bevel=.08)
    for u0, u1 in ((212, 224), (236, 240)):
        band = g.meet(g.plate(L((u0, 84), (u0, 58.6), (u1, 58.6), (u1, 84)), 6), g.extrude(across([(1.7 * w, Z(59) - d * 1.1) for w, d in curve] + [(1.7, 5)]), -FAR, FAR, "x"))
        g.add(band, "gunmetal", bevel=.06)
    for s in (-1, 1):
        g.add(g.lathe([(X(246), .04), (X(249), .2), (X(303), .2), (X(306), .04)], (0, 1.52 * s, Z(80 if s < 0 else 71)), 10), "gunmetal", bevel=0)
    g.add(g.lathe([(X(250), .95), (X(312), .95)], (0, -.3, Z(70)), 20), "steel", "bolt", bevel=0)
    # Front trunnion with the sloped top.
    nose = g.meet(g.plate(L((308, 60, .2), (404, 60, .2), (414, 64, .3), (418, 80), (308, 80)), 6),
                  g.extrude(across([(1.66 * w, Z(60) - d * 1.1) for w, d in curve] + [(1.66, 5)]), -FAR, FAR, "x"))
    for s in (-1, 1):
        g.cut(nose, g.plate(L((318, 69, .2), (380, 69, .2), (394, 76, .2), (318, 77, .2)), .3, 1.7 * s))
    g.add(nose, "gunmetal", bevel=.08)
    # Cocking handle, safety lever, pins.
    g.add(g.loft([g.pill(-1.5, X(306), Z(75), .5, .36, 2.5, 16), g.pill(-2.8, X(302), Z(76), .55, .4, 2.5, 16), g.pill(-3.3, X(301), Z(76), .4, .3, 2.5, 16)], "y"), "steel", "bolt", bevel=.05)
    lever = g.plate(L((246, 94, .4), (258, 92, .4), (276, 97, .3), (298, 87, .3), (318, 90, .1), (318, 94, .1), (300, 92, .3), (280, 102, .3), (256, 103, .5), (246, 101, .4)), .18, -1.74)
    g.add(lever, "steel", bevel=.05)
    for s in (-1, 1):
        for u, v, r in ((253, 97, .4), (228, 92, .24), (300, 104, .24), (326, 92, .22), (398, 92, .3)):
            rivet(g, X(u), Z(v), s, 1.65, r, "steel")
    # Side plate on the left that carries the scope.
    g.add(g.plate(L((264, 78, .2), (336, 78, .2), (336, 92, .3), (264, 92, .3)), .4, 1.8), "gunmetal", bevel=.07)
    g.add(g.bar(L((229, 106), (229, 122, 1), (240, 135, 1), (260, 136, 1), (272, 128, .8), (277, 106)), 1.2, .24), "gunmetal", bevel=.07)
    g.add(g.bar(L((250, 106), (243, 116, .8), (243, 124, .6), (247, 131)), .8, .36), "steel", "trigger", bevel=.08)
    g.add(g.plate(L((300, 107), (314, 107), (313, 118, .3), (307, 126, .3), (304, 124, .2), (305, 117, .2)), 1.3), "gunmetal", bevel=.08)


def magazine(g):
    outline = lambda k=0: L((316 - k, 98), (378 + k, 98), (381 + k, 158, .2), (322 - k, 173, .2))
    g.add(g.plate(outline(), 2.35), "gunmetal", "magazine", bevel=.2)
    for s in (-1, 1):
        ribs = [((326, 111), (333, 111), (336, 162), (329, 164)), ((343, 111), (349, 111), (351, 137), (345, 137)), ((345, 144), (351, 144), (353, 158), (347, 160)),
                ((360, 111), (366, 111), (369, 153), (363, 155)), ((333, 129), (345, 129), (345, 134), (333, 134)), ((366, 119), (376, 119), (376, 124), (366, 124))]
        for rib in ribs:
            g.add(g.plate(L(*[(u, v, .15) for u, v in rib]), .22, 1.16 * s), "gunmetal", "magazine", bevel=.07)
    g.add(g.plate(L((320, 167, .1), (382, 151.5, .1), (384, 157, .2), (322, 174, .2)), 2.6), "gunmetal", "magazine", bevel=.08)


def front(g):
    wood = limb(g, D, [(418, 57, 101, 1.75, 3.4), (424, 56, 101, 1.85, 3.2), (470, 56, 99, 1.95, 3.2), (520, 56.5, 93, 1.9, 3.2), (570, 57, 91, 1.86, 3.2), (614, 57, 90.5, 1.8, 3.2), (618, 58, 90, 1.72, 3.2)], step=1)
    for s in (-1, 1):
        for v, row in ((70, (518, 558, 598)), (81, (498, 538, 578))):
            for u in row:
                g.cut(wood, g.plate(L((u - 9, v - 2.4, .3), (u + 9, v - 2.4, .3), (u + 9, v + 2.4, .3), (u - 9, v + 2.4, .3)), 1.3, 1.85 * s))
        g.cut(wood, g.plate(L((428, 75.2), (616, 75.2), (616, 76), (428, 76)), .1, 1.9 * s))
    g.add(wood, "cherry", bevel=.06, segments=1)
    g.add(limb(g, D, [(414, 56, 101, 1.8, 3.4), (420, 55.4, 102, 1.92, 3.4)]), "gunmetal", bevel=.12)
    g.add(limb(g, D, [(617, 55.6, 92, 1.86, 3.4), (629, 56.4, 91, 1.8, 3.4)]), "gunmetal", bevel=.12)
    g.add(g.bar(L((632, 64), (636, 88, .4), (626, 93)), .8, .3), "steel", bevel=.06)
    # Folded leaf sight.
    g.add(g.plate(L((420, 58), (424, 53, .1), (470, 53, .3), (476, 58)), 1.7), "gunmetal", bevel=.07)
    g.add(g.box((X(432), 0, Z(50.5)), (6.4, 1.1, .26), (0, 2, 0)), "steel", bevel=.05)
    g.add(g.box((X(410), 0, Z(48.5)), (.5, 1.5, .7)), "gunmetal", bevel=.05)
    g.add(g.lathe([(0, .4), (2.2, .4)], (X(446), -1.1, Z(51)), 14, (0, 0, 90)), "steel", bevel=.05)
    # Barrel, gas tube and block.
    g.add(g.lathe([(X(620), .72), (X(676), .68), (X(832), .62)], (0, 0, 9), 26), "steel", bevel=0)
    g.add(g.lathe([(X(626), .46), (X(652), .46), (X(653), .62), (X(664), .62)], (0, 0, Z(63)), 20), "steel", bevel=0)
    block = g.plate(L((646, 56.5, .2), (683, 56.5, .4), (698, 73, .3), (700, 86, .2), (680, 87, .2), (676, 74, .3), (670, 70, .3), (646, 70, .2)), 1.5)
    g.join(block, g.lathe([(X(676), .92), (X(700), .92)], (0, 0, 9), 24))
    g.add(block, "gunmetal", bevel=.1)
    g.add(g.lathe([(0, .3), (.3, .3)], (X(656), .75, Z(63)), 14, (0, 0, 90)), "steel", bevel=.05)
    # Front sight tower with a hood, bayonet lug, slotted flash hider.
    tower = g.plate(L((826, 88), (828, 74, .2), (833, 64), (831, 50), (844, 50), (842, 64), (848, 74, .2), (850, 88)), 1.0)
    g.join(tower, g.lathe([(X(824), .88), (X(854), .88)], (0, 0, 9), 22))
    g.cut(tower, g.rod((X(838), -2, Z(67)), (X(838), 2, Z(67)), .42, 14))
    g.add(tower, "gunmetal", bevel=.06)
    g.add(g.plate(L((825, 86), (833, 86), (833, 93, .2), (825, 93, .2)), .7), "gunmetal", bevel=.06)
    g.add(g.pipe([(X(830), .84), (X(845), .84)], .62, (0, 0, Z(46)), 24, depth=4), "gunmetal", bevel=.04, segments=1)
    g.add(g.lathe([(0, .17), (Z(45) - Z(54), .11)], (X(838), 0, Z(54)), 10, (0, -90, 0)), "steel", bevel=0)
    cage = g.pipe([(X(854), .72), (X(858), .82), (X(864), .82), (X(866), .68), (X(906), .68), (X(909), .6)], .42, (0, 0, 9), 26, depth=6)
    for a in range(18, 378, 72):
        g.cut(cage, g.move(g.box((X(884), 0, .7), (4.4, .24, .8)), (0, 0, 9), (a, 0, 0)))
    g.add(cage, "steel", bevel=.03, segments=1)
    g.add(g.lathe([(X(865), .41), (X(866), .41)], (0, 0, 9), 12), "void", bevel=0)


def optic(g):
    x = lambda u: X(u)
    body = [(x(150), 1.75), (x(158), 1.95), (x(162), 2.05), (x(206), 2.05), (x(210), 1.85), (x(216), 1.6), (x(236), 1.2), (x(256), 1.25), (x(260), 1.7), (x(310), 1.7),
            (x(314), 1.5), (x(342), 1.5), (x(346), 1.62), (x(388), 1.62), (x(391), 1.55)]
    scope(g, AXIS, body, x(284), (), 0, "gunmetal", ring=1.62, drum=1.05)
    # Flared rubber eyecup and ribbed eyepiece.
    cup = g.pipe([(x(139), 2.62), (x(140), 2.72), (x(144), 2.2), (x(149), 1.85), (x(156), 1.85)], 1.45, (0, 0, AXIS), 32, depth=20)
    g.cut(cup, g.lathe([(x(138), 2.5), (x(145), 1.8), (x(150), 1.45)], (0, 0, AXIS), 28))
    g.add(cup, "rubber", bevel=0)
    g.add(knob(g, (x(166), 0, AXIS), 2.16, 2.0, (0, 90, 0), 26), "gunmetal", bevel=0)
    for i in range(8):
        g.add(g.move(g.box((x(196), 0, 2.02), (2.3, .5, .28)), (0, 0, AXIS), (i * 45, 0, 0)), "gunmetal", bevel=.06, segments=1)
    # Two legs down to the plate on the left side.
    for u, w in ((273, 7), (326, 6)):
        leg = g.extrude([(-1.0, AXIS - 1.3), (1.0, AXIS - 1.3), (2.35, Z(56), .4), (2.35, Z(80), .2), (1.75, Z(80), .1), (1.75, Z(59), .3), (.6, Z(47), .3), (-.6, Z(47), .3)], X(u - w), X(u + w), "x")
        g.add(leg, "gunmetal", bevel=.09)
    foot = g.plate(L((262, 72, .3), (338, 72, .3), (338, 90, .3), (262, 90, .3)), .5, 2.16)
    g.add(foot, "gunmetal", bevel=.09)
    g.add(knob(g, (X(300), 2.36, Z(81)), .85, .7, (-90, 0, 0), 18), "gunmetal", bevel=0)

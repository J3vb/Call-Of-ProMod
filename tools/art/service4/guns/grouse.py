"""Grouse. Light belt-fed machine gun: vented heat shield, ribbed fore end, round rear sight ears, green belt box.

Proportions follow public side views of the real M249: 1.035 m long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, cartridge, knob, lever, rivet, smooth, wire

D = Plan(408, 21, 5.78, bore=11.5, muzzle=-1)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(-8)
EYE = -12
BONES = dict(bolt=(0, 0, 11.5), magazine=(12.5, 1.2, 3), trigger=(4, 0, 4), sight=(0, 0, SIGHT), support_l=(27, 0, 5), muzzle=(68.5, 0, 11.5),
             cover=(18.7, 0, 14.6), handle=(15.4, -3.6, 9.08))
FAR = 90


def build(g):
    stock(g)
    receiver(g)
    lower(g)
    sights(g)
    fore(g)
    barrel(g)
    handle(g)
    bipod(g)
    belt(g)


def stock(g):
    side = g.plate(L((454, 8), (466, 9, .6), (478, 16, 2), (492, 21, 2), (516, 26, 3), (530, 27, 2), (540, 22, 1.5), (552, 15.5, 1.5), (598, 10.5, .3),
                     (603, 14, .2), (603, 77, .5), (594, 81, .5), (533, 79, .7), (526, 74, .5), (530, 67, .6), (533, 63, .5), (528, 56, 1), (508, 53, 3), (482, 50, 2), (454, 51)), 8)
    shape = g.loft([g.pill(X(u), 0, (Z(a) + Z(b)) / 2, w, (Z(a) - Z(b)) / 2, k, 36) for u, a, b, w, k in
                    ((452, 4, 54, 1.75, 4), (470, 8, 54, 1.7, 3.4), (492, 18, 55, 1.62, 3), (525, 23, 62, 1.7, 3), (548, 13, 82, 1.9, 4), (605, 7, 84, 2.0, 5))])
    body = g.meet(side, shape)
    for s in (-1, 1):
        g.cut(body, g.plate(L((534, 37, .2), (560, 27, 1), (590, 27, .3), (590, 28.4, .2), (560, 28.6, 1), (536, 39, .2)), .3, 1.98 * s))
    g.add(body, "polymer", bevel=.14)
    g.add(g.plate(L((602, 10, .2), (606, 11, .3), (607, 78, .4), (602, 81, .2)), 3.7), "rubber", bevel=.18)
    g.add(g.bar(L((590, 11), (589, 3, .5), (593, 0, .5), (598, 3, .5), (599, 11)), .35, .3), "steel", bevel=.08)
    g.add(g.plate(L((599, 9), (601, 5, .2), (608, 6, .2), (609, 11, .3), (605, 18, .2), (602, 18)), 1.7), "phosphate", bevel=.1)


def receiver(g):
    # Stamped sides stand proud above and below a long recessed track.
    shape = across([(1.55, Z(9)), (1.95, Z(12)), (1.95, Z(29.4)), (1.72, Z(30.6)), (1.72, Z(38)), (1.86, Z(39.5)), (1.86, Z(51))])
    body = g.meet(g.plate(L((276, 9), (446, 9), (446, 51), (355, 51), (353, 47), (276, 47)), 7), g.extrude(shape, -FAR, FAR, "x"))
    g.cut(body, g.plate(L((306, 5), (351, 5), (351, 32, .3), (306, 32, .3)), 1.3, 1.75))
    g.cut(body, g.plate(L((308, 22, .2), (348, 22, .2), (348, 38, .3), (308, 38, .3)), 1.0, -1.85))
    # Open top under the lid: feed tray in front, bolt track behind it.
    g.cut(body, g.plate(L((302, 5), (352, 5), (352, 14), (302, 14)), 6), g.plate(L((350, 5), (440, 5), (440, 22), (350, 22)), 2.1))
    for s in (-1, 1):
        g.cut(body, g.plate(L((358, 15, .1), (446, 15, .1), (446, 16, .1), (358, 16, .1)), .12, 1.95 * s))
    g.add(body, "graphite", bevel=.08)
    g.add(g.box(((X(310) + X(346)) / 2, -1.25, Z(30)), (6.2, .5, 2.4)), "steel", "bolt", bevel=.06)
    # Feed tray and lid with raised pressings.
    tray = g.plate(L((302, 12), (352, 12), (352, 15, .1), (302, 15, .1)), 4.6, .3)
    g.cut(tray, g.plate(L((316, 10), (360, 10), (360, 13.6), (316, 13.6)), .8))
    g.add(tray, "steel", bevel=.06)
    g.add(g.rod((X(432), 0, 11.2), (X(353), 0, 11.2), .82, 20), "steel", bevel=.08)
    g.add(g.box((X(420), 0, 12.0), (3.4, 1.0, .7)), "worn", bevel=.1)
    lid = g.meet(g.plate(L((300, 4, .3), (306, 1, .2), (374, 0, .1), (392, 1, .2), (442, 2, .4), (447, 12, .1), (300, 12, .1)), 8),
                 g.extrude(across([(1.7, Z(0)), (2.12, Z(3)), (2.16, Z(12))]), -FAR, FAR, "x"))
    g.cut(lid, g.plate(L((306, 4.4), (440, 5), (440, 20), (306, 20)), 3.3), g.plate(L((309, 5.2), (351, 5.2), (351, 20), (309, 20)), 1.6, 1.9))
    lever(g, X(432), X(322), Z(5.6))
    g.add(lid, "graphite", "cover", bevel=.1)
    g.add(g.box((X(338), 0, Z(.4)), (13, 2.7, .5)), "graphite", "cover", bevel=.12)
    for u in (316, 326, 350, 360):
        for s in (-1, 1):
            g.add(g.lathe([(0, .26), (.1, .26), (.14, .18)], (X(u), .8 * s, Z(-1)), 14, (0, -90, 0)), "worn", "cover", bevel=0)
    g.add(g.plate(L((330, 0), (332, -3, .1), (342, -3, .1), (345, 0)), 1.2), "phosphate", "cover", bevel=.07)
    for s in (-1, 1):
        g.add(g.plate(L((352, 1), (377, 1), (377, 14, .2), (352, 14, .2)), .22, 2.17 * s), "phosphate", "cover", bevel=.05)
        for u, v in ((362, 23), (432, 23), (419, 42), (372, 44), (440, 44)):
            rivet(g, X(u), Z(v), s, 1.9 if v < 38 else 1.8, .17, "steel")
    # End block that takes the stock.
    block = g.meet(g.plate(L((443, 1, .3), (456, 4, .5), (471, 9, .3), (469, 20, .1), (464, 36, .1), (456, 53, .3), (443, 53, .1)), 8),
                   g.extrude(across([(1.7, Z(1)), (2.1, Z(7)), (2.1, Z(48)), (1.8, Z(54))]), -FAR, FAR, "x"))
    for s in (-1, 1):
        for v in (19, 31):
            g.cut(block, g.plate(L((444, v, .1), (473, v, .1), (473, v + 1.6, .1), (444, v + 1.6, .1)), .3, 2.12 * s))
    g.add(block, "graphite", bevel=.12)
    for s in (-1, 1):
        for u, v, r in ((451, 6.5, .4), (460, 23, .48), (453, 50, .42)):
            g.pin(X(u), Z(v), s, 2.0, r, "steel", slot=True)
    # Pull handle on the right.
    g.add(g.rod((X(316), -1.9, Z(33)), (X(352), -1.9, Z(33)), .28, 14), "steel", bevel=0)
    g.add(g.loft([g.pill(-1.7, X(320), Z(33), .8, .6, 3, 20), g.pill(-2.7, X(320), Z(34), .7, .5, 3, 20), g.pill(-4.4, X(318), Z(36), .62, .62, 2.4, 20), g.pill(-4.7, X(318), Z(36), .45, .45, 2.2, 20)], "y"), "polymer", "handle", bevel=.05)


def lower(g):
    housing = g.plate(L((359, 47, .1), (447, 47, .1), (452, 53, .2), (447, 56, .2), (432, 57, .2), (424, 60, .3), (394, 60), (392, 58), (362, 58, .2)), 3.1)
    g.add(housing, "phosphate", bevel=.1)
    for s in (-1, 1):
        g.pin(X(365), Z(53), s, 1.5, .34, "steel", slot=True)
        g.pin(X(407), Z(53.5), s, 1.5, .5, "steel")
    rows = [(56, 397, 424, 1.42, 4), (62, 395, 421, 1.45, 3.4), (69, 396, 420, 1.5, 3), (78, 400, 424, 1.55, 2.8), (90, 405, 432, 1.6, 2.8), (102, 409, 439, 1.62, 2.8), (112, 413, 444, 1.5, 2.8)]
    grip = lambda k=0: g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(a) - X(b)) / 2 + k / 3, w + k, p, 30) for v, a, b, w, p in rows], "z")
    body = g.meet(grip(), g.plate(L((380, 50), (450, 50), (450, 100), (443.5, 104, .3), (412, 114, .5), (407, 109, .3)), 6))
    g.add(body, "polymer", bevel=.12)
    for s in (-1, 1):
        ribs = []
        for i in range(10):
            v = 72 + i * 3.6
            a = 402 + i * 1.3
            ribs.append(g.plate(L((a, v), (a + 22 + i * .5, v - 2.4), (a + 22 + i * .5, v - 1.0), (a, v + 1.4)), 1.4, 1.5 * s))
        for rib in ribs:
            g.add(g.meet(rib, grip(.09)), "polymer", bevel=0)
    g.add(g.lathe([(-.5, .3), (.5, .3)], (X(411), 0, Z(111)), 12, (0, 0, 90)), "steel", bevel=.05)
    g.add(g.bar(L((361, 57), (361.5, 74, 1), (366, 77.5, .6), (386, 78, .4), (392, 75, .4), (392, 60)), 1.1, .22), "steel", bevel=.05)
    g.add(g.bar(L((377, 57), (383, 63, .6), (385, 69, .6), (381, 76)), .8, .42), "steel", "trigger", bevel=.1)


def sights(g):
    base = g.plate(L((392, 2), (393, -1, .1), (430, -1, .1), (431, 3)), 3.3)
    g.add(base, "phosphate", "cover", bevel=.08)
    for s in (-1, 1):
        g.add(g.rod((X(423), .95 * s, Z(-7)), (X(423), 1.6 * s, Z(-7)), .34, 16), "steel", "cover", bevel=0)
        ear = g.plate(L((393, 1), (392.5, -7, .3), (402, -11.5, 1), (419, -16, 1), (427, -11, 1.4), (429, 1)), .3, 1.55 * s)
        g.cut(ear, g.rod((X(410), -4, Z(-7.5)), (X(410), 4, Z(-7.5)), .66, 22))
        g.add(ear, "graphite", "cover", bevel=.07)
        g.add(knob(g, (X(423), 1.7 * s, Z(-7)), .82, .62, (-90 * s, 0, 0), 18), "phosphate", "cover", bevel=0)
        g.add(g.lathe([(0, .62), (.16, .5)], (X(423), 2.32 * s, Z(-7)), 18, (0, 0, 90 * s)), "steel", "cover", bevel=0)
        g.add(knob(g, (X(400), 1.7 * s, Z(-4.5)), .58, .4, (-90 * s, 0, 0), 14), "phosphate", "cover", bevel=0)
    g.add(g.box((X(412), 0, Z(-2.6)), (1.4, 1.5, .8)), "graphite", "cover", bevel=.08)
    drum = g.lathe([(X(415), .78), (X(409), .78)][::1], (0, 0, SIGHT), 24)
    g.cut(drum, g.lathe([(X(420), .26), (X(400), .26)], (0, 0, SIGHT), 20), g.lathe([(X(420), .62), (X(412.6), .34)], (0, 0, SIGHT), 20), g.lathe([(X(411), .34), (X(405), .62)], (0, 0, SIGHT), 20))
    g.add(drum, "steel", "cover", bevel=0)
    # Front sight: pierced tower with a ring guard.
    tower = g.plate(L((126, 15), (127, 4, .4), (130, -2, .4), (138, -2, .4), (142, 6, .4), (143, 15)), .9)
    g.cut(tower, g.rod((X(134.5), -2, Z(5)), (X(134.5), 2, Z(5)), .42, 16))
    g.add(tower, "phosphate", bevel=.1)
    hood = g.pipe([(X(138), .98), (X(129), .98)], .78, (0, 0, SIGHT), 30, depth=9)
    g.add(hood, "phosphate", bevel=.03, segments=1)
    g.add(g.lathe([(0, .2), (.3, .12), (SIGHT - Z(-2), .09)], (X(133), 0, Z(-2)), 12, (0, -90, 0)), "steel", "sight", bevel=0)


def fore(g):
    # Moulded guard with a sloped front lip and long ribs.
    shape = across([(1.35, Z(19)), (2.05, Z(22)), (2.45, Z(30)), (2.5, Z(52)), (2.1, Z(64)), (1.6, Z(66))])
    guard = g.meet(g.plate(L((179, 20, .3), (298, 20, .2), (298, 47, .1), (295, 63, .5), (291, 65.5, .3), (218, 63, .3), (215, 65.5, .3), (212, 62, .4), (212, 50, 1.4), (205, 43, 1.6), (194, 41, .5), (179, 41, .2)), 8),
                   g.extrude(shape, -FAR, FAR, "x"))
    for s in (-1, 1):
        for a, b, v in ((220, 290, 34), (220, 290, 43.5), (222, 290, 54)):
            g.cut(guard, g.plate(L((a, v, .15), (b, v, .15), (b, v + 1.8, .15), (a, v + 1.8, .15)), .5, 2.5 * s))
    g.add(guard, "polymer", bevel=.1, segments=1)
    for s in (-1, 1):
        lip = g.bar(L((180, 34), (200, 34, 1.5), (212, 41, 1.5), (217, 50, 1), (217, 64)), .3, .55, 2.36 * s)
        g.add(lip, "polymer", bevel=.12)
        for a, b, v in ((222, 288, 38.8), (222, 288, 49), (222, 288, 59.5)):
            g.add(g.box(((X(a) + X(b)) / 2, 2.4 * s, Z(v)), (X(a) - X(b), .28, .55)), "polymer", bevel=.1)
    # Pressed shield with two rows of round slots.
    shield = g.extrude([(2.1 * w, Z(20) + h) for w, h in ((1, 0), (1, 1.0), (.94, 1.7), (.8, 2.25), (.55, 2.6), (.2, 2.75), (-.2, 2.75), (-.55, 2.6), (-.8, 2.25), (-.94, 1.7), (-1, 1.0), (-1, 0))], X(278), X(180), "x")
    slots = []
    for u in (188, 197, 206, 215, 230, 239, 248, 257, 266):
        for s in (-1, 1):
            slots.append(g.move(g.extrude([(.62, -.36, .34), (.62, .36, .34), (-.62, .36, .34), (-.62, -.36, .34)], -.6, 1.4, "z", step=1.2), (X(u), 1.35 * s, Z(7.6)), (38 * -s, 0, 0)))
    g.cut(shield, *slots)
    g.add(shield, "graphite", bevel=.05, segments=1)
    g.add(g.rod((X(276), 0, Z(14)), (X(182), 0, Z(14)), 1.35, 16), "void", bevel=0)


def barrel(g):
    tube = g.lathe([(X(300), 1.3), (X(276), 1.3), (X(274), .95), (X(150), .92), (X(54), .84), (X(52), .78), (X(38), .78)], (0, 0, 11.5), 28)
    g.add(tube, "graphite", bevel=0)
    g.add(g.lathe([(X(40.5), .8), (X(40), 1.0), (X(36.5), 1.0), (X(36), .86), (X(34.5), .86), (X(34), 1.0), (X(31), 1.0), (X(30.5), .88), (X(29), .88)], (0, 0, 11.5), 24), "phosphate", bevel=0)
    cage = g.pipe([(X(30), .94), (X(29), .99), (X(13), .97), (X(12), .88)], .6, (0, 0, 11.5), 26, depth=2.6)
    for a in range(0, 360, 60):
        g.cut(cage, g.move(g.box((X(20.5), 0, .9), (1.75, .34, .9)), (0, 0, 11.5), (a, 0, 0)))
    g.add(cage, "phosphate", bevel=.03, segments=1)
    g.add(g.lathe([(X(28.4), .58), (X(28), .58)], (0, 0, 11.5), 14), "void", bevel=0)
    # Pale gas block, regulator and cylinder below the barrel.
    block = g.join(g.rod((X(147), 0, 11.5), (X(128), 0, 11.5), 1.25, 26), g.box(((X(147) + X(128)) / 2, 0, Z(29)), (3.29, 1.7, 2.4)), g.rod((X(147), 0, Z(37)), (X(128), 0, Z(37)), 1.2, 26))
    g.add(block, "bare", bevel=.09)
    g.add(g.lathe([(X(130), .72), (X(121), .72), (X(120), 1.15), (X(116.5), 1.15), (X(115.5), 1.0)], (0, 0, Z(37)), 24), "phosphate", bevel=0)
    g.add(g.plate(L((116, 40), (120, 40), (120, 47, .2), (117, 47, .2)), .6), "phosphate", bevel=.07)
    g.add(g.lathe([(X(300), .95), (X(164), .95), (X(163), 1.5), (X(149), 1.5), (X(147), 1.36), (X(146), 1.36)], (0, 0, Z(38)), 26), "graphite", bevel=0)
    for u in (151, 155, 159):
        g.add(g.lathe([(X(u + .7), 1.5), (X(u + .5), 1.58), (X(u - .5), 1.58), (X(u - .7), 1.5)], (0, 0, Z(38)), 22), "phosphate", bevel=0)
    # Arms from the block back to the shield, and the lock drum.
    for s in (-1, 1):
        g.add(g.plate(L((130, 14, .3), (150, 12.5, .3), (180, 7, .1), (180, 19, .1), (134, 21, .4)), .32, 1.32 * s), "graphite", bevel=.08)
        g.pin(X(134), Z(17.5), s, 1.45, .4, "steel", slot=True)
        g.add(g.plate(L((164, 20, .3), (181, 20, .1), (181, 47, .2), (172, 50, .3), (166, 44, .3)), .5, 1.55 * s), "phosphate", bevel=.1)
        g.pin(X(173), Z(25), s, 1.76, .45, "void")
        g.pin(X(169), Z(36), s, 1.76, .36, "steel", slot=True)
        ring = g.lathe([(0, 1.35), (.35, 1.35), (.5, 1.2), (.5, .62), (.3, .55)], (X(198), .75 * s, Z(51)), 26, (0, 0, 90 * s))
        g.add(ring, "phosphate", bevel=0)
    g.add(g.rod((X(198), -.9, Z(51)), (X(198), .9, Z(51)), .8, 20), "steel", bevel=0)
    g.add(g.box((X(198), 0, Z(44)), (1.4, 1.5, 1.9)), "phosphate", bevel=.1)


def handle(g):
    # Carry handle folded up to the right of the barrel.
    g.add(g.box((X(283), 0, Z(10)), (2.3, 2.3, 3.2)), "bare", bevel=.15)
    g.add(g.plate(L((290, 2), (291, -2, .2), (298, -2, .2), (299, 14, .2), (290, 14, .2)), 2.6), "graphite", bevel=.12)
    g.add(g.rod((X(289), -.6, Z(-.6)), (X(271), -.6, Z(-.6)), .52, 18), "steel", bevel=.06)
    path = smooth([(X(272), -.6, Z(-.6)), (X(246), -1.2, Z(.4)), (X(240), -1.5, Z(-1)), (X(237.5), -2.0, Z(-5)), (X(237), -4.2, Z(-24))], 4)
    g.add(wire(g, path, .27), "steel", bevel=0)
    profile = [(-.2, .7), (0, .95)]
    for i in range(4):
        profile += [(.6 + i * 2.1, 1.02), (1.35 + i * 2.1, .82), (2.0 + i * 2.1, .98)]
    profile += [(8.7, 1.12), (9.1, 1.12), (9.25, .95)]
    a, b = (X(234), -4.4, Z(-25)), (X(284), -4.4, Z(-42.5))
    span = ((a[0] - b[0]) ** 2 + (a[2] - b[2]) ** 2) ** .5
    from math import atan2, degrees
    grip = g.lathe([(d * span / 9.25, r) for d, r in profile], a, 22, (0, -degrees(atan2(b[2] - a[2], b[0] - a[0])), 0))
    g.add(grip, "polymer", bevel=0)


def bipod(g):
    yoke = g.plate(L((151, 46), (165, 46), (166, 58, .2), (164, 66, .5), (154, 66, .5), (150, 58, .2)), 2.5)
    g.add(yoke, "phosphate", bevel=.12)
    g.add(g.rod((X(158), -2.1, Z(62)), (X(158), 2.1, Z(62)), .55, 18), "steel", bevel=.07)
    for s in (-1, 1):
        # Legs folded back under the fore end.
        leg = g.plate(L((155, 60.5, .4), (166, 60.5, .3), (292, 69, .2), (292, 73.5, .2), (160, 66.5, .4)), .85, 1.45 * s)
        g.add(leg, "graphite", bevel=.12)
        for u in (190, 225, 260):
            v = 64.5 + (u - 166) * .068
            g.cut(g.parts[-1][0], g.plate(L((u - 3, v, .15), (u + 3, v + .4, .15), (u + 3, v + 2, .15), (u - 3, v + 1.6, .15)), .3, 1.88 * s))
        g.add(g.plate(L((290, 69.5, .2), (301, 70.3, .2), (301, 74, .2), (290, 73.2, .2)), .55, 1.45 * s), "steel", bevel=.08)
        g.add(g.plate(L((299, 64, .3), (304, 65, .3), (304, 79, .4), (299, 78, .3)), 1.7, 1.75 * s), "phosphate", bevel=.14)


def belt(g):
    # Rounds climb out of the box on the left and turn into the feed tray.
    path = [(0, 7.6), (1.0, 7.6), (2.0, 8.6), (2.75, 13), (3.0, 18.4), (3.05, 24), (3.05, 29.6), (3.05, 35.2), (3.05, 40.8), (3.05, 46.4), (3.05, 52), (3.05, 57.6)]
    for y, v in path:
        cartridge(g, (X(314.5), y, Z(v)), 5.9, .47, "magazine")
    g.add(g.plate(L((345, 6, .2), (354, 6, .2), (354, 26, .3), (346, 26, .3)), .3, 2.2), "steel", bevel=.07)
    # Moulded box, wider to the left, with a lid lip and pressed panels.
    x, z = (X(308) + X(358)) / 2, Z(107)
    box = g.meet(g.plate(L((310, 57, 1.2), (356, 57, 1.2), (358, 74, 1), (357, 150, 1.4), (351, 158, 1), (315, 158, 1.2), (308, 150, 1.2), (308, 74, 1)), 30),
                 g.extrude([(-4.6, Z(57), .9), (7.2, Z(57), .9), (7.4, Z(158), 1.1), (-4.8, Z(158), 1.1)], -FAR, FAR, "x"))
    for s, y in ((1, 7.35), (-1, -4.75)):
        g.cut(box, g.plate(L((316, 76, .5), (350, 76, .5), (350, 146, .5), (316, 146, .5)), .3, y), g.plate(L((300, 69.5), (366, 69.5), (366, 70.7), (300, 70.7)), .24, y))
    g.cut(box, g.box((X(308), 1.3, z - .8), (.3, 8.6, 11)), g.box((X(358), 1.3, z - .8), (.3, 8.6, 11)))
    g.add(box, "fern", "magazine", bevel=.14)
    for u, v in ((336, 64), (330, 152)):
        g.add(g.lathe([(-.1, .24), (.06, .24), (.1, .16)], (X(u), 7.3, Z(v)), 12, (0, 0, 90)), "phosphate", "magazine", bevel=0)
    for u in (322, 333, 344):
        g.add(g.plate(L((u - 1.2, 82, .1), (u + 1.2, 82, .1), (u + 1.2, 140, .1), (u - 1.2, 140, .1)), .26, 7.24), "fern", "magazine", bevel=.09)
    g.add(g.box((X(333), 1.4, Z(56)), (6.6, 3.2, 1.6)), "phosphate", "magazine", bevel=.15)

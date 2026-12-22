"""Petrel. Bullpup submachine gun: thumbhole body, magazine flat on top, worn sight bridge.

Proportions follow public side views of the real P90: 50 cm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, rivet, smooth

D = Plan(1044, 295, 34.2)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = 15.7
EYE = -14
BONES = dict(magazine=(-2, 0, 9.7), sight=(0, 0, SIGHT), support_l=(12, 0, 2), muzzle=(21, 0, 7), handle=(11.99, 0, 6.8))
FAR = 40


def build(g):
    shell(g)
    bridge(g)
    details(g)
    magazine(g)


def shell(g):
    belly = [(724, 645, .4), (864, 645, 1.5), (975, 613, 1.5), (1050, 548, 1), (1086, 526, .8), (1167, 524, .5), (1196, 554, .3), (1184, 645, .3),
             (1300, 645, 1.2), (1388, 613, 1.2), (1440, 547, 1.2), (1455, 462, .6), (1477, 439, .5), (1544, 439, .4), (1566, 458, .3),
             (1569, 512, .2), (1607, 512, .3), (1618, 340)]
    contour = L((44, 162, .2), (428, 162), (561, 174, .1), (590, 242, .2), (1618, 242, .1), *belly[::-1], (709, 628, .3), (487, 547, .4),
                (465, 566, .2), (44, 566, .2))
    shape = across([(1.3, Z(158)), (1.95, Z(164)), (2.45, Z(182)), (2.74, Z(214)), (2.85, Z(262)), (2.85, Z(300)), (2.85, Z(560)), (2.2, Z(630)), (1.7, Z(655))])
    body = g.meet(g.plate(contour, 8), g.extrude(shape, -FAR, FAR, "x"))
    # Slim the grips: the lower front half narrows towards the muzzle.
    for s in (-1, 1):
        g.cut(body, g.extrude([(X(690), 3.4 * s), (X(1700), 3.4 * s), (X(1700), 1.95 * s), (X(1060), 1.95 * s), (X(960), 2.15 * s),
                               (X(760), 2.8 * s)], Z(700), Z(352), "z") if s > 0 else
              g.extrude([(X(690), -3.4), (X(760), -2.8), (X(960), -2.15), (X(1060), -1.95), (X(1700), -1.95), (X(1700), -3.4)], Z(700), Z(352), "z"))
    thumb = smooth([(719, 443), (735, 392), (798, 360), (860, 356), (916, 360), (955, 392), (967, 430), (945, 480), (871, 505), (805, 522), (750, 506), (719, 443)], 3)[:-1]
    finger = smooth([(1190, 440), (1200, 390), (1240, 368), (1290, 368), (1338, 395), (1356, 440), (1338, 488), (1290, 512), (1240, 505), (1202, 482), (1190, 440)], 3)[:-1]
    g.cut(body, g.plate(L(*thumb), 9), g.plate(L(*finger), 9))
    # Magazine channel along the top.
    g.cut(body, g.box(((X(600) + X(1484)) / 2, 0, Z(215)), (X(1484) - X(600), 3.5, 2.2)))
    for s in (-1, 1):
        # Panel lines: the lower half sits a little deeper, with a vertical joint.
        g.cut(body, g.plate(L((60, 342), (1100, 342), (1100, 350), (60, 350)), .2, 2.85 * s))
        g.cut(body, g.plate(L((484, 350), (491, 350), (491, 550), (484, 550)), .16, 2.85 * s))
        g.cut(body, g.plate(L((98, 540, .2), (190, 540, .2), (190, 552, .2), (98, 552, .2)), .4, 2.85 * s))
    g.add(body, "spruce", bevel=.17, segments=3)
    g.add(g.plate(L((28, 166, .2), (46, 174), (46, 560), (28, 560, .2), (34, 360, 3)), 4.7), "rubber", bevel=.12)
    for s in (-1, 1):
        for u, v in ((90, 252), (300, 236), (205, 526), (456, 500), (745, 573), (955, 556)):
            g.pin(X(u), Z(v), s, 2.8 if u < 700 else 2.45 if u < 800 else 2.1, .24, "worn")
        for u, v in ((1286, 578), (1600, 398), (1430, 394), (1030, 396)):
            g.pin(X(u), Z(v), s, 1.93, .24, "worn")
    # Trigger with the ribbed selector disc below it.
    g.add(g.bar(L((1204, 350), (1232, 400, 1), (1226, 446, .8), (1240, 488)), 1.1, .8), "phosphate", "trigger", bevel=.12)
    disc = g.lathe([(-.28, .95), (.28, .95)], (X(1205), 0, Z(492)), 20, (0, 90, 0))
    g.cut(disc, *[g.box((X(1205) + .95, y * .22, Z(492)), (.3, .08, 1)) for y in range(-3, 4)])
    g.add(disc, "worn", bevel=.04)


def bridge(g):
    # Front block, slanted strap and top beam in worn bare metal.
    block = g.plate(L((1490, 160, .2), (1500, 112, .3), (1600, 112, .3), (1618, 170, .3), (1621, 340, .1), (1480, 340, .1), (1480, 248)), 4.0)
    for s in (-1, 1):
        g.cut(block, g.plate(L((1506, 178, .2), (1600, 178, .2), (1600, 240, .2), (1506, 240, .2)), .3, 2.0 * s))
    g.add(block, "phosphate", bevel=.12)
    beam = g.meet(g.plate(L((1084, 60, .2), (1100, 44), (1566, 44, .2), (1590, 100, .3), (1600, 150, .2), (1480, 158, .4), (1440, 146, .4), (1180, 108, .3), (1080, 108, .2)), 5),
                  g.extrude(across([(.9, Z(44)), (1.35, Z(60)), (1.5, Z(90)), (1.5, Z(160))]), -FAR, FAR, "x"))
    g.cut(beam, g.plate(L((1096, 60, .2), (1190, 60, .2), (1190, 88, .2), (1096, 88, .2)), 5))
    g.add(beam, "bare", bevel=.1)
    for s in (-1, 1):
        # The strap curves back and leans out from the beam to the body.
        rows = smooth([(62, 1088, 1150, 1.36), (100, 1056, 1172, 1.62), (140, 1040, 1158, 2.1), (180, 1026, 1142, 2.62), (222, 1016, 1130, 2.92),
                       (256, 1012, 1125, 2.98), (286, 1012, 1124, 2.98)], 3)
        strap = g.loft([(Z(v), [(X(a), y * s), (X(b), y * s), (X(b), (y - .3) * s), (X(a), (y - .3) * s)]) for v, a, b, y in rows], "z")
        g.add(strap, "bare", bevel=.06)
        g.pin(X(1100), Z(262), s, 3.06, .2, "worn")
    g.add(g.rail(X(1090), X(1566), Z(30) - 7, axis=7, height=.5), "phosphate", bevel=.03, segments=1)
    # Folded-up iron sights on the rail.
    g.add(g.plate(L((1078, 38), (1080, 28, .1), (1176, 28, .1), (1178, 38)), 2.9), "phosphate", bevel=.06)
    rear = g.plate(L((1092, 34), (1094, 0, .3), (1136, -4, .4), (1158, 12, .3), (1164, 34)), 2.0)
    g.cut(rear, g.box((X(1130), 0, SIGHT + .3), (5, .9, 1.0)))
    g.add(rear, "phosphate", bevel=.07)
    leaf = g.extrude([(-.5, SIGHT - .55), (.5, SIGHT - .55), (.5, SIGHT + .2, .2), (.25, SIGHT + .45, .2), (-.25, SIGHT + .45, .2), (-.5, SIGHT + .2, .2)],
                     X(1116), X(1124), "x")
    g.cut(leaf, g.lathe([(-9, .18), (9, .18)], (X(1120), 0, SIGHT), 14))
    g.add(leaf, "worn", bevel=.03)
    front = g.plate(L((1496, 40), (1506, 24, .1), (1550, 24, .1), (1560, 40)), 1.9)
    g.add(front, "phosphate", bevel=.07)
    ring = g.pipe([(X(1514), .98), (X(1540), .98)], .74, (0, 0, SIGHT), 32, depth=8)
    g.add(ring, "phosphate", bevel=.04)
    g.add(g.lathe([(0, .2), (.3, .13), (SIGHT - Z(26), .09)], (X(1526), 0, Z(26)), 12, (0, -90, 0)), "black", "sight", bevel=0)


def details(g):
    # Cocking loop on both sides.
    for s in (-1, 1):
        g.add(g.plate(L((1128, 272, .1), (1482, 272, .1), (1482, 318, .1), (1128, 318, .1)), .16, 2.86 * s), "bare", bevel=.05)
        loop = g.plate(L((1396, 280, .3), (1450, 276, .5), (1500, 284, .7), (1512, 302, .6), (1500, 324, .7), (1450, 332, .5), (1396, 322, .3)), .5, 3.08 * s)
        g.cut(loop, g.plate(L((1440, 292, .3), (1484, 294, .4), (1488, 308, .3), (1480, 316, .3), (1440, 316, .3)), 1, 3.4 * s))
        g.add(loop, "bare", "handle", bevel=.09)
        g.pin(X(1420), Z(302), s, 3.3, .2, "phosphate")
    # Barrel, muzzle device with round ports.
    g.add(g.lathe([(X(1600), .72), (X(1660), .72)], (0, 0, 7), 24), "gunmetal", bevel=0)
    can = g.pipe([(X(1626), .86), (X(1630), .92), (X(1644), .92), (X(1648), .8), (X(1658), .8), (X(1664), 1.02), (X(1756), 1.05), (X(1762), .98)],
                 .52, (0, 0, 7), 28, depth=3)
    for a in range(0, 360, 60):
        for u in (1690, 1730):
            g.cut(can, g.move(g.lathe([(0, .26), (2, .26)], (X(u), 0, 0), 12, (0, -90, 0)), (0, 0, 7), (a, 0, 0)))
    g.add(can, "bare", bevel=.04, segments=1)
    g.add(g.lathe([(X(1664), .5), (X(1668), .5)], (0, 0, 7), 14), "void", bevel=0)
    # Small light on the left of the bridge.
    y = 2.25
    lamp = g.lathe([(X(1400), .5), (X(1404), .62), (X(1500), .62), (X(1512), .85), (X(1600), .85), (X(1606), .78)], (0, y, Z(78)), 24)
    g.add(lamp, "phosphate", bevel=.03)
    g.add(g.lathe([(X(1604), .66), (X(1609), .66)], (0, y, Z(78)), 20), "glass", bevel=0)
    g.add(g.box((X(1450), 1.65, Z(78)), (1.6, .7, .8)), "phosphate", bevel=.07)


def magazine(g):
    # Clear box on top with a row of cartridges under it.
    body = g.meet(g.plate(L((566, 180, .3), (600, 170, .2), (1480, 170, .3), (1484, 238, .2), (600, 238, .3)), 6),
                  g.extrude(across([(1.2, Z(169)), (1.62, Z(180)), (1.66, Z(238))]), -FAR, FAR, "x"))
    # Rounded feed end and two long grooves on top.
    g.meet(body, g.extrude([(X(560), -.5, 1.2), (X(560), .5, 1.2), (X(640), 1.72, 1.2), (X(1500), 1.72), (X(1500), -1.72), (X(640), -1.72, 1.2)], 0, 20, "z"))
    for s in (-1, 1):
        g.cut(body, g.plate(L((700, 160), (1474, 160), (1474, 176), (700, 176)), .16, .62 * s))
    for s in (-1, 1):
        g.cut(body, g.plate(L((720, 180, .2), (1470, 180, .2), (1470, 230, .2), (720, 230, .2)), .3, 1.66 * s))
    g.add(body, "amber", "magazine", bevel=.09)
    for s in (-1, 1):
        for u in range(748, 1466, 66):
            g.add(g.plate(L((u, 183), (u + 7, 183), (u + 11, 206), (u + 7, 227), (u, 227), (u + 4, 206)), .1, 1.53 * s), "umber", "magazine", bevel=0)
    # Feed drum end and the catch.
    end = g.plate(L((552, 178, .2), (716, 176, .1), (716, 240, .1), (552, 240, .2)), 8)
    g.meet(end, g.extrude([(X(544), -.6, 1.2), (X(544), .6, 1.2), (X(632), 1.8, 1.2), (X(720), 1.8), (X(720), -1.8), (X(632), -1.8, 1.2)], 0, 20, "z"))
    g.add(end, "polymer", "magazine", bevel=.1)
    for s in (-1, 1):
        g.add(g.plate(L((700, 174), (1484, 174), (1484, 184), (700, 184)), .12, 1.64 * s), "polymer", "magazine", bevel=.03, segments=1)
        g.add(g.lathe([(0, .2), (.1, .2), (.16, .12)], (X(640), .8 * s, Z(177)), 12, (0, -90, 0)), "phosphate", "magazine", bevel=0)
    for s in (-1, 1):
        g.add(g.plate(L((570, 244, .2), (664, 244, .2), (650, 284, .4), (580, 284, .4)), .22, 2.86 * s), "polymer", bevel=.06)

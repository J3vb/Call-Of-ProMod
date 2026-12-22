"""Ibis. Compact rifle with a skeleton side-folding stock, a long top rail and a clear magazine.

Proportions follow public side views of the real G36C: 72 cm with the stock open. No marks or logos.
The bore sits at Z 9 so the trigger meets the shared hand pose. Sight line at Z 16.4.
"""

from math import atan2, degrees
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, between, rivet, smooth

D = Plan(767, 238, 25.6, bore=9)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(48)
EYE = -14
BONES = dict(bolt=(0, 0, 9), magazine=(16, 0, 4), trigger=(5, 0, 4), sight=(0, 0, SIGHT), support_l=(27, 0, 6),
             muzzle=(46, 0, 9))
FAR = 60


def build(g):
    stock(g)
    receiver(g)
    top(g)
    front(g)
    magazine(g)


def stock(g):
    frame = g.plate(L((78, 200, .3), (125, 194, .4), (300, 200), (441, 203, 1), (550, 180, 2), (640, 146, .8), (668, 141), (668, 328),
                      (458, 333, 1), (330, 362, 2), (250, 400, 2), (196, 455, 2), (170, 520, 1), (161, 552, .3), (83, 556, .4)), 2.3)
    g.cut(frame, g.plate(L((144, 216, .3), (433, 214, .4), (441, 240), (438, 306, .5), (300, 345), (188, 396, .5), (144, 396, .3)), 5))
    g.cut(frame, g.plate(L((463, 241, .5), (594, 241, .5), (594, 316, .5), (463, 316, .5)), 5))
    for s in (-1, 1):
        g.cut(frame, g.plate(L((94, 230, .3), (126, 230, .3), (126, 420, .3), (112, 530, .3), (94, 530, .3)), .2, 1.15 * s))
    g.add(frame, "polymer", bevel=.16)
    # Butt pad and the hinge block with its knuckles.
    g.add(g.plate(L((70, 206, .2), (82, 204), (88, 548), (76, 548, .2)), 2.2), "rubber", bevel=.1)
    web = g.plate(L((146, 300), (176, 330, .4), (200, 340, .3), (204, 372, .4), (146, 390)), .8)
    g.cut(web, g.rod((X(182), -2, Z(358)), (X(182), 2, Z(358)), .28, 14))
    g.add(web, "polymer", bevel=.06)
    g.add(g.plate(L((664, 138, .2), (704, 134, .2), (704, 330, .2), (664, 330, .2)), 2.7), "polymer", bevel=.12)
    for a, b in ((160, 215), (245, 290)):
        g.add(g.rod((X(712), -1.35, Z(a)), (X(712), -1.35, Z(b)), .5, 18), "phosphate", bevel=.05)
        g.add(g.plate(L((690, a + 4), (745, a + 4), (745, b - 4), (690, b - 4)), .3, -1.55), "phosphate", bevel=.05)


def receiver(g):
    shape = across([(.9, Z(150)), (1.35, Z(158)), (1.62, Z(178)), (1.66, Z(240)), (1.66, Z(320)), (1.5, Z(340)), (1.5, -5)])
    body = g.meet(g.plate(L((704, 150, .3), (1330, 150, .2), (1372, 186), (1318, 318, .3), (1276, 346, .5), (1242, 402, .2), (1018, 438, .2),
                            (1010, 368, .2), (880, 366, .3), (820, 345, .5), (740, 332, .4), (704, 326, .3)), 6),
                  g.extrude(shape, -FAR, FAR, "x"))
    g.cut(body, g.plate(L((1024, 216, .2), (1240, 216, .2), (1240, 250, .2), (1024, 250, .2)), 1.4, -1.6))
    g.cut(body, g.box((X(1160), 0, Z(430)), (6.6, 2.05, 5), (0, 11, 0)))
    for s in (-1, 1):
        # Raised magazine well edge and moulded lines.
        g.cut(body, g.plate(L((1016, 296, .2), (1262, 296, .3), (1262, 302, .1), (1024, 302), (1024, 420), (1016, 420)), .14, 1.66 * s))
        g.cut(body, g.plate(L((720, 196), (1000, 196), (1000, 201), (720, 201)), .1, 1.66 * s))
        g.add(g.plate(L((752, 290, .5), (800, 268, .5), (882, 268, .4), (882, 340, .3), (838, 340, .4), (756, 316, .4)), .16, 1.68 * s),
              "polymer", bevel=.05)
        lever = g.plate(L((838, 276, .4), (868, 270, .5), (884, 292, .4), (880, 338, .2), (866, 338, .2), (858, 306, .3), (836, 304, .3)),
                        .3, 1.86 * s)
        g.add(lever, "phosphate", bevel=.07)
        for u, v, c in ((800, 292, "signal"), (790, 306, "signal"), (812, 280, "white")):
            rivet(g, X(u), Z(v), s, 1.75, .14, c)
        for u, v, r in ((728, 284, .3), (1028, 344, .34), (1262, 330, .26)):
            g.pin(X(u), Z(v), s, 1.62, r, "worn", slot=r > .3)
    g.add(body, "polymer", bevel=.1)
    g.add(g.lathe([(X(1010), .85), (X(1130), .85), (X(1132), .74), (X(1250), .74)], (0, -.45, Z(233)), 24), "worn", "bolt", bevel=0)
    # Grip, trigger, guard and magazine catch.
    edges = [(330, 748, 872, 1.35), (370, 730, 866, 1.36), (420, 712, 848, 1.42), (480, 690, 826, 1.52), (540, 667, 802, 1.55),
             (585, 660, 784, 1.5), (612, 676, 776, 1.4)]
    grip = g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2, w, 2.8, 28) for v, a, b, w in edges], "z")
    g.meet(grip, g.plate(L((600, 320), (900, 320), (900, 420), (778, 622, .2), (655, 556, .3)), 6))
    g.add(grip, "polymer", bevel=.1)
    g.add(g.bar(L((848, 414), (868, 444, .8), (900, 452, .4), (1000, 446, .3), (1012, 400)), 1.5, .26), "polymer", bevel=.07)
    g.add(g.bar(L((893, 360), (908, 396, .9), (904, 424, .5), (922, 444)), .8, .4), "polymer", "trigger", bevel=.1)
    g.add(g.plate(L((1020, 432), (1042, 430), (1038, 474, .2), (1026, 474, .2)), 1.2), "phosphate", bevel=.07)


def top(g):
    # Carry rail: a truss with a window, rail teeth and both sights.
    truss = g.plate(L((752, 152), (752, 62, .2), (790, 72), (1512, 72), (1562, 72, .3), (1622, 140, .2), (1610, 160), (1560, 160), (1520, 98, .6),
                      (1400, 98, .5), (1358, 120, .4), (1330, 120, .4), (1292, 98, .5), (1190, 98, .5), (1118, 132, .5), (1020, 134, .1), (1020, 152)), 1.9)
    g.add(truss, "polymer", bevel=.1)
    g.add(g.rail(X(868), X(1512), Z(66) - 9, axis=9, height=.55, pitch=1.02), "phosphate", bevel=.03, segments=1)
    for s in (-1, 1):
        for u, v in ((800, 112), (992, 112), (1550, 112), (1598, 158)):
            g.pin(X(u), Z(v), s, .95, .3, "worn", slot=True)
    rear = g.plate(L((740, 78), (742, 64, .3), (800, 36, .5), (850, 33, .5), (872, 48, .3), (872, 78)), 2.7)
    g.cut(rear, g.box((X(800), 0, SIGHT + .3), (8, 1.35, 1.3)))
    for s in (-1, 1):
        g.cut(rear, g.plate(L((760, 66, .2), (800, 50, .3), (846, 48, .2), (856, 66, .2)), .16, 1.36 * s))
    g.add(rear, "polymer", bevel=.12)
    leaf = g.extrude([(-.72, SIGHT - .6), (.72, SIGHT - .6), (.72, SIGHT + .35, .2), (.4, SIGHT + .6, .2), (-.4, SIGHT + .6, .2),
                      (-.72, SIGHT + .35, .2)], X(800), X(808), "x")
    g.cut(leaf, g.lathe([(-9, .2), (9, .2)], (X(804), 0, SIGHT), 16))
    g.add(leaf, "phosphate", bevel=.03)
    g.pin(X(836), Z(56), -1, 1.3, .34, "worn", slot=True)
    # Front sight: a ring with a post, standing on a clamp.
    base = g.plate(L((1498, 78), (1512, 60, .2), (1524, 54, .1), (1556, 54, .1), (1572, 78)), 1.9)
    g.add(base, "polymer", bevel=.08)
    ring = g.pipe([(X(1526), .98), (X(1552), .98)], .76, (0, 0, SIGHT), 32, depth=8)
    g.add(ring, "phosphate", bevel=.04)
    g.add(g.lathe([(0, .2), (.3, .13), (SIGHT - Z(62), .08)], (X(1540), 0, Z(62)), 12, (0, -90, 0)), "black", "sight", bevel=0)
    # Cocking handle under the rail.
    g.add(g.rod((X(1290), 0, Z(152)), (X(1330), 0, Z(152)), .3, 16), "worn", "bolt", bevel=0)
    g.add(D.skin(g, [(1318, 144, 166, .5), (1330, 142, 168, .62), (1460, 142, 166, .6), (1470, 145, 164, .5)], 2.6, 20), "polymer", "bolt", bevel=.05)
    # Low ridge on the receiver between the legs.
    g.add(g.box(((X(1030) + X(1300)) / 2, 0, Z(151)), (X(1300) - X(1030), 1.0, .3)), "polymer", bevel=.08)


def front(g):
    shape = across([(1.2, Z(146)), (1.75, Z(156)), (2.2, Z(188)), (2.35, Z(230)), (2.3, Z(285)), (1.9, Z(312)), (1.5, Z(318))])
    guard = g.meet(g.plate(L((1366, 186, .1), (1400, 178), (1556, 178, .5), (1600, 144, .5), (1808, 146, .4), (1826, 180), (1834, 214, .2),
                             (1834, 300, .3), (1826, 318, .2), (1400, 316), (1310, 322, .4)), 7), g.extrude(shape, -FAR, FAR, "x"))
    slots = []
    for s in (-1, 1):
        for u in (1660, 1740):
            slots.append(g.plate(L((u - 28, 172, .25), (u + 28, 172, .25), (u + 28, 188, .25), (u - 28, 188, .25)), 1.2, 2.2 * s))
    g.cut(guard, *slots)
    g.add(guard, "polymer", bevel=.13)
    g.add(g.box((X(1700), 0, Z(180)), (6, 2.2, 1)), "void", bevel=0)
    # Short side and lower rails.
    for turn in (90, 270):
        g.add(g.rail(X(1600), X(1820), 2.72, axis=9, turn=turn, height=.5), "phosphate", bevel=.03, segments=1)
    g.add(g.rail(X(1580), X(1826), Z(340) * -1 + 9, axis=9, turn=180, height=.6), "phosphate", bevel=.03, segments=1)
    for s in (-1, 1):
        g.pin(X(1545), Z(240), s, 2.3, .4, "worn")
    g.add(g.plate(L((1780, 318), (1826, 318), (1822, 372, .3), (1800, 380, .3), (1792, 350, .3)), .8, .9), "phosphate", bevel=.07)
    # Barrel stub, gas plug and four-prong flash hider.
    g.add(g.lathe([(X(1800), .72), (X(1862), .72)], (0, 0, 9), 24), "gunmetal", bevel=0)
    g.add(g.lathe([(X(1800), .5), (X(1862), .5), (X(1866), .42)], (0, 0, Z(182)), 16), "gunmetal", bevel=0)
    cage = g.pipe([(X(1846), .92), (X(1850), 1.0), (X(1862), 1.0), (X(1865), .88), (X(1880), .88), (X(1884), .98), (X(1940), .98), (X(1945), .9)],
                  .56, (0, 0, 9), 28, depth=2.6)
    for a in (45, 135, 225, 315):
        g.cut(cage, g.move(g.box((X(1912), 0, .9), (1.5, .3, .8)), (0, 0, 9), (a, 0, 0)))
    g.add(cage, "gunmetal", bevel=.035, segments=1)
    g.add(g.lathe([(X(1878), .54), (X(1882), .54)], (0, 0, 9), 16), "void", bevel=0)


def magazine(g):
    rear = smooth([(1074, 380), (1076, 440), (1086, 540), (1106, 640), (1134, 726)], 3)
    face = smooth([(1240, 350), (1242, 405), (1254, 500), (1274, 590), (1302, 672)], 3)
    line = lambda a, b, i=0, j=None: L(*between(rear[i:j], face[i:j], a, b))
    body = g.plate(line(0, 1), 1.85)
    for s in (-1, 1):
        g.cut(body, g.plate(line(.13, .87, 2, 10), .5, .93 * s))
    g.add(body, "polymer", "magazine", bevel=.12)
    # Cartridges behind the window.
    for i in range(8):
        at = 2.75 + i * .9
        k = int(at)
        (ax, az), (bx, bz) = (tuple(p + (q - p) * (at - k) for p, q in zip(curve[k], curve[k + 1])) for curve in (rear, face))
        x0, z0, x1, z1 = X(ax), Z(az), X(bx), Z(bz)
        tilt = degrees(atan2(z1 - z0, x1 - x0))
        for s in (-1, 1):
            shell = g.lathe([(0, .27), (.1, .31), (3.0, .31), (3.35, .18), (3.8, .18), (4.35, .04)],
                            (x0 + (x1 - x0) * .165, .7 * s, z0 + (z1 - z0) * .165), 10, (0, -tilt, 0))
            g.add(shell, "brass", "magazine", bevel=0)
    for a, b in ((0, .09), (.91, 1)):
        g.add(g.plate(line(a, b, 3, -1), 2.05), "polymer", "magazine", bevel=.07)
    g.add(g.plate(L((1118, 716, .1), (1304, 660, .1), (1312, 676, .2), (1130, 734, .3)), 2.4), "polymer", "magazine", bevel=.09)

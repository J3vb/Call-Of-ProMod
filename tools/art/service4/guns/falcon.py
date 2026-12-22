"""Falcon. Stamped-receiver assault rifle with cherry wood furniture and a curved ribbed magazine.

Proportions follow public side views of the real AK-47: 87 cm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, between, rivet, smooth

SIGHT = 12
EYE = -14
BONES = dict(bolt=(0, 0, 7), magazine=(13, 0, 3), trigger=(5, 0, 3), sight=(0, 0, 12), support_l=(28, 0, 3),
             muzzle=(59.7, 0, 7))
D = Plan(790, 148, 28.7)
X, Z, P, L = D.x, D.z, D.p, D.path
FAR = 60


def build(g):
    stock(g)
    receiver(g)
    action(g)
    front(g)
    sights(g)
    magazine(g)


def stock(g):
    rows = [(-20, 160, 470, 1.75), (50, 158, 452, 1.95), (180, 146, 420, 1.98), (300, 134, 380, 1.9), (390, 128, 350, 1.72),
            (440, 134, 333, 1.55), (490, 146, 316, 1.45), (560, 139, 293, 1.45), (640, 130, 268, 1.5), (690, 128, 258, 1.5)]
    slant = lambda a, b: L((a, 90), (b, 90), (b + 52, 520), (a + 52, 520))
    body = g.meet(D.skin(g, rows, 2.9, 28), g.plate(L((12, 90), (671, 90), (671, 520), (64, 520)), 9))
    g.add(body, "cherry", bevel=.05)
    grown = [(u, a - 3, b + 3, w + .06) for u, a, b, w in rows]
    plate = g.meet(D.skin(g, grown, 2.9, 28), g.plate(slant(-6, 11), 9))
    g.add(plate, "gunmetal", bevel=.09)
    for u, v in ((20, 205), (45, 405)):
        g.add(g.lathe([(X(u) - .72, .34), (X(u) - .5, .4), (X(u), .4)], (0, 0, Z(v)), 18), "worn", bevel=0)
    # Sling loop under the stock.
    base = g.box((X(255), 0, Z(394) + .05), (2.6, 1.3, .3), (0, 21, 0))
    g.add(base, "gunmetal", bevel=.06)
    loop = g.plate(L((222, 388), (290, 372), (292, 432, .4), (232, 450, .4)), .42)
    g.cut(loop, g.plate(L((234, 396), (280, 385), (281, 424, .3), (240, 437, .3)), 2))
    g.add(loop, "gunmetal", bevel=.07)
    # Rear tang that holds the stock.
    g.add(g.plate(L((600, 124), (690, 122), (690, 136), (600, 136, .1)), 1.5), "gunmetal", bevel=.05)
    for u in (618, 648):
        g.add(g.rod((X(u), 0, Z(130)), (X(u), 0, Z(120)), .26, 18), "worn", bevel=.03)


def receiver(g):
    body = g.plate(L((671, 128), (1356, 128), (1412, 128), (1412, 226), (1290, 232), (1236, 250), (690, 258, .3),
                     (671, 250, .2)), 3.1)
    # Magazine well: the magazine fills it, the opening shows when it leaves.
    g.cut(body, g.box((X(1184), 0, Z(230)), (6.3, 2.5, 4)))
    for s in (-1, 1):
        # Shallow stamped panel above the magazine and a long rail groove.
        g.cut(body, g.plate(L((1228, 150, .3), (1330, 150, .3), (1330, 178, .3), (1228, 178, .3)), .16, 1.55 * s))
        g.cut(body, g.plate(L((700, 136), (1220, 136), (1220, 140), (700, 140)), .1, 1.55 * s))
    g.add(body, "gunmetal", bevel=.09)
    for s in (-1, 1):
        for u, v, r in ((1155, 180, .2), (1207, 180, .2), (1030, 205, .22), (1070, 215, .22), (920, 227, .2), (972, 222, .24),
                        (716, 160, .24), (716, 218, .24), (1378, 156, .22), (1378, 206, .22), (800, 190, .2)):
            rivet(g, X(u), Z(v), s, 1.55, r, "gunmetal" if r < .24 else "worn")
    # Top cover, round on top, with two raised ribs.
    dome = lambda r, top: across([(r * .34, top), (r * .62, top - .16), (r * .84, top - .5), (r * .96, top - .95),
                                  (r, top - 1.5), (r, 7.4)])
    outline = L((688, 140), (688, 118, .3), (730, 66, 1), (768, 47, .6), (1357, 47), (1357, 134), (690, 134))
    cover = g.meet(g.plate(outline, 8), g.extrude(dome(1.5, Z(47)), -FAR, FAR, "x"))
    g.cut(cover, g.plate(L((1122, 72, .3), (1400, 72), (1400, 150), (1122, 150)), 2.2, -1.7))
    g.cut(cover, g.lathe([(X(1124), 1.12), (X(1400), 1.12)], (0, 0, Z(96)), 28))
    g.add(cover, "gunmetal", bevel=.06)
    ribbed = L((688, 140), (688, 118, .3), (727, 63, 1), (766, 43, .6), (1357, 43), (1357, 134), (690, 134))
    for a, b in ((830, 846), (946, 962), (1062, 1078), (1335, 1357)):
        rib = g.meet(g.plate(ribbed, 8), g.extrude(dome(1.58, Z(43.6)), X(a), X(b), "x"))
        g.cut(rib, g.box((X(a), 0, 6.6), (4, 5, 2.4)))
        if a > 1100:
            g.cut(rib, g.plate(L((1122, 64), (1400, 64), (1400, 150), (1122, 150)), 2.4, -1.7))
            g.cut(rib, g.lathe([(X(1124), 1.12), (X(1400), 1.12)], (0, 0, Z(96)), 28))
        g.add(rib, "gunmetal", bevel=.07)
    g.add(g.box((X(700), 0, Z(98)), (.5, .9, .7)), "worn", bevel=.1)
    # Selector: a long stamped lever on the right.
    lever = g.plate(L((836, 158, .3), (872, 146, .3), (1085, 112, .1), (1122, 108, .1), (1124, 128, .1), (1096, 140, .3),
                      (880, 188, .4), (848, 190, .4)), .16, -1.66)
    g.add(lever, "worn", bevel=.05)
    g.add(g.box((X(1106), -1.85, Z(124)), (1, .42, .34), (0, -8, 0)), "worn", bevel=.08)
    g.pin(X(855), Z(170), -1, 1.72, .5, "worn")
    g.pin(X(855), Z(170), 1, 1.55, .32, "worn")
    # Trigger guard, trigger and magazine catch.
    g.add(g.bar(L((872, 256), (884, 336, .7), (1040, 344, .5), (1056, 250)), 1.5, .2), "gunmetal", bevel=.05)
    g.add(g.plate(L((1036, 246), (1090, 246), (1090, 258), (1036, 258)), 2.2), "gunmetal", bevel=.05)
    g.add(g.bar(L((925, 240), (946, 280, .9), (936, 306, .6), (912, 318)), .85, .32), "worn", "trigger", bevel=.09)
    g.add(g.plate(L((1054, 262), (1084, 258), (1090, 300, .2), (1078, 352, .2), (1062, 350, .2), (1064, 300, .4)), 1.5),
          "worn", bevel=.08)
    # Pistol grip.
    rows = [(248, 802, 80, 1.42), (290, 790, 74, 1.4), (340, 768, 66, 1.42), (400, 737, 62, 1.5), (455, 711, 64, 1.58),
            (500, 700, 62, 1.55), (516, 700, 56, 1.4)]
    grip = g.loft([g.pill(Z(v), X(u), 0, w / 28.7, y, 2.7, 32) for v, u, w, y in rows], "z")
    g.add(grip, "cherry", bevel=.12)
    for u, v in ((770, 306), (722, 440)):
        for s in (-1, 1):
            g.pin(X(u), Z(v), s, 1.38 if v < 400 else 1.55, .3, "worn", slot=True)


def action(g):
    carrier = g.lathe([(X(1130), .98), (X(1346), .98)], (0, 0, Z(96)), 28)
    g.join(carrier, g.box((X(1238), -.72, Z(116)), (7.4, 1.35, 1.3)))
    g.cut(carrier, g.plate(L((1210, 100, .2), (1300, 100, .2), (1300, 118, .2), (1210, 118, .2)), .3, -1.4))
    g.add(carrier, "worn", "bolt", bevel=.07)
    handle = g.loft([g.pill(-y, X(u), Z(v), a, b, 2.4, 20) for y, u, v, a, b in
                     ((1.0, 1318, 114, .62, .42), (1.7, 1322, 113, .5, .36), (2.4, 1330, 110, .42, .36),
                      (3.1, 1338, 107, .5, .46), (3.5, 1340, 106, .42, .4))], "y")
    g.add(handle, "worn", "bolt", bevel=.1)


def front(g):
    # Rear sight block and the two ferrules.
    block = g.meet(g.plate(L((1350, 60), (1356, 36, .2), (1420, 32, .3), (1535, 32), (1535, 214), (1412, 226), (1350, 226)), 8),
                   g.extrude(across([(.9, 12), (1.2, Z(40)), (1.5, Z(70)), (1.5, 4)]), -FAR, FAR, "x"))
    g.cut(block, g.plate(L((1340, 60), (1352, 60), (1352, 140), (1340, 140)), 4))
    g.cut(block, g.plate(L((1392, 24), (1500, 24), (1500, 56), (1392, 48)), 1.5))
    g.add(block, "gunmetal", bevel=.09)
    # Lower handguard with a palm swell, upper handguard round.
    low = D.skin(g, [(1430, 120, 236, 1.72), (1450, 116, 244, 2.0), (1480, 114, 246, 2.12), (1540, 113, 240, 2.14),
                     (1640, 112, 228, 2.02), (1760, 112, 218, 1.88), (1852, 112, 212, 1.8)], 3, 28)
    g.cut(low, g.box((X(1640), 0, Z(98)), (30, 6, Z(98) - Z(116))))
    g.add(low, "cherry", bevel=.08)
    top = D.skin(g, [(1566, 32, 140, 1.5), (1700, 30, 140, 1.56), (1852, 34, 140, 1.46)], 2.3, 28)
    g.cut(top, g.box((X(1700), 0, Z(104) - 2), (20, 6, 4)))
    # Finger scallops leave the dark vents between both halves.
    for u in (1625, 1705, 1785):
        for s in (-1, 1):
            g.cut(top, g.rod((X(u), s * 1.1, Z(107)), (X(u), s * 2.4, Z(107)), .55, 14))
    g.add(top, "cherry", bevel=.06)
    g.add(g.box((X(1700), 0, Z(109)), (9.6, 2.6, 1.2)), "void", bevel=0)
    for a, b, u0, u1 in ((26, 146, 1534, 1567), (28, 140, 1851, 1872)):
        g.add(D.skin(g, [(u0, a, b, 1.62), (u1, a, b, 1.62)], 2.4, 28), "gunmetal", bevel=.08)
    g.add(D.skin(g, [(1408, 126, 238, 1.78), (1432, 118, 244, 1.84)], 3.2, 28), "gunmetal", bevel=.08)
    g.add(D.skin(g, [(1850, 108, 217, 1.86), (1878, 110, 214, 1.8)], 3, 28), "gunmetal", bevel=.1)
    g.add(g.plate(L((1838, 196, .2), (1866, 196, .2), (1866, 226, .2), (1838, 226, .2)), 1.1, 1.3), "worn", bevel=.05)
    # Gas tube with vent holes, gas block, barrel, cleaning rod.
    tube = g.lathe([(X(1868), .86), (X(1890), .86), (X(1892), .78), (X(2000), .78), (X(2002), .86), (X(2020), .86)],
                   (0, 0, Z(78)), 28)
    g.add(tube, "gunmetal", bevel=.04)
    for u in (1908, 1934, 1960, 1986):
        for s in (-1, 1):
            g.add(g.rod((X(u), s * .7, Z(76)), (X(u), s * .785, Z(76)), .24, 14), "void", bevel=0)
    gas = g.meet(g.plate(L((2014, 50, .3), (2092, 48, .3), (2168, 122, .2), (2176, 126), (2176, 178, .2), (2100, 178, .2),
                           (2092, 204, .2), (2064, 204, .2), (2052, 178, .2), (2034, 170), (2030, 110, .3), (2014, 104, .2)), 6),
                 g.extrude(across([(.55, 11), (.95, Z(58)), (.95, Z(120)), (1.02, Z(130)), (1.02, Z(168)), (.6, Z(182)),
                                   (.45, 4)]), -FAR, FAR, "x"))
    g.add(gas, "gunmetal", bevel=.12)
    g.pin(X(2060), Z(90), -1, .95, .16, "worn")
    g.add(g.lathe([(X(1400), .9), (X(2040), .82), (X(2170), .78), (X(2180), .73), (X(2460), .73)], (0, 0, 7), 32),
          "gunmetal", bevel=0)
    g.add(g.rod((X(1850), 0, Z(187)), (X(2470), 0, Z(187)), .2, 14), "worn", bevel=0)
    g.add(g.lathe([(X(2462), .2), (X(2466), .3), (X(2486), .3), (X(2490), .22)], (0, 0, Z(187)), 14), "worn", bevel=0)
    # Muzzle nut, slanted like the original.
    nut = g.pipe([(X(2448), .84), (X(2452), .92), (X(2496), .92), (X(2502), .84)], .42, (0, 0, 7), 24, depth=1.6)
    for a in range(0, 360, 60):
        g.cut(nut, g.move(g.box((X(2476), 0, .95), (1.1, .16, .14)), (0, 0, 7), (a, 0, 0)))
    g.add(nut, "gunmetal", bevel=.04, segments=1)
    g.add(g.lathe([(X(2440), .4), (X(2449), .4)], (0, 0, 7), 16), "void", bevel=0)


def sights(g):
    # Front tower: clamps the barrel, narrows upward, ring around the post.
    tower = g.plate(L((2338, 126, .2), (2372, 118, .3), (2392, 34), (2436, 34), (2448, 118, .2), (2452, 128), (2452, 170, .3),
                      (2438, 200, .2), (2352, 200, .2), (2338, 170, .3)), 5)
    g.meet(tower, g.extrude(across([(.52, 12), (.55, Z(60)), (.72, Z(110)), (.98, Z(126)), (1.0, Z(166)), (.5, Z(188)),
                                    (.45, 5)]), -FAR, FAR, "x"))
    g.cut(tower, g.plate(L((2384, 110, .2), (2398, 72, .2), (2428, 72, .2), (2436, 110, .2)), 4))
    g.add(tower, "gunmetal", bevel=.09)
    ring = g.lathe([(X(2392), .86), (X(2436), .86)], (0, 0, 11.78), 36)
    g.cut(ring, g.lathe([(X(2380), .66), (X(2450), .66)], (0, 0, 11.78), 36))
    g.cut(ring, g.box((X(2414), 0, 12.8), (3, .55, .8)))
    g.add(ring, "gunmetal", bevel=.04)
    g.add(g.lathe([(0, .2), (.35, .2), (.4, .11), (12 - 10.95, .09)], (X(2414), 0, 10.95), 12, (0, -90, 0)), "black",
          "sight", bevel=0)
    # Rear leaf with its sliding range piece and notch.
    leaf = g.plate(L((1348, 22), (1352, 6, .05), (1372, 6, .1), (1380, 16, .2), (1500, 26, .3), (1514, 40, .2), (1490, 44),
                     (1376, 34, .2)), 1.36)
    g.cut(leaf, g.box((X(1360), 0, 12.0), (3, .2, .56)))
    g.cut(leaf, g.box((X(1440), 0, 11.4), (2.6, .5, 2)))
    g.add(leaf, "gunmetal", bevel=.035)
    slider = g.box((X(1412), 0, Z(24)), (.8, 2.05, .62), (0, 5, 0))
    g.add(slider, "worn", bevel=.1)
    g.add(g.rod((X(1502), -1.12, Z(36)), (X(1502), 1.12, Z(36)), .2, 16), "worn", bevel=.03)


def magazine(g):
    rear = smooth([(1094, 196), (1095, 240), (1102, 300), (1126, 400), (1174, 500), (1248, 604), (1352, 716)], 3)
    face = smooth([(1272, 196), (1275, 240), (1284, 290), (1306, 354), (1346, 440), (1412, 520), (1494, 602)], 3)
    line = lambda a, b, i=0, j=None: L(*between(rear[i:j], face[i:j], a, b))
    g.add(g.plate(line(0, 1), 2.3), "gunmetal", "magazine", bevel=.14)
    # Front and rear spines and the pressed ribs along both sides.
    for a, b in ((-.035, .10), (.92, 1.035)):
        g.add(g.plate(line(a, b, 4), 2.62 if a > 0 else 2.5), "gunmetal", "magazine", bevel=.1)
    for t in (.2, .34, .48, .62, .76):
        g.add(g.plate(line(t, t + .07, 5, -1), 2.62), "gunmetal", "magazine", bevel=.12, segments=1)
    # Floor plate with a stepped lip, and the front lug.
    g.add(g.plate(line(-.05, 1.05, -2), 2.7), "gunmetal", "magazine", bevel=.08)
    g.add(g.plate(L((1352, 700), (1494, 586), (1512, 606, .1), (1366, 726, .1)), 2.84), "gunmetal", "magazine", bevel=.07)

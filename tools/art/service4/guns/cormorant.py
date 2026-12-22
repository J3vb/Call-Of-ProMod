"""Cormorant. Heavy belt-fed machine gun: long top cover, tall ladder sight, soft belt box on the left.

Proportions follow public side views of the real M60E3 and M60E4: 1.12 m long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, cartridge, lever, rivet, smooth, wire

D = Plan(1433, 453, 43.35, bore=11.9)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(110)
EYE = -14
BONES = dict(bolt=(0, 0, 11.9), magazine=(4, 8, 6), trigger=(5, 0, 4), sight=(0, 0, SIGHT), support_l=(24, 0, 7), muzzle=(79.8, 0, 11.9),
             cover=(X(1829), 0, Z(301)))
FAR = 100


def build(g):
    stock(g)
    receiver(g)
    cover(g)
    lower(g)
    sights(g)
    fore(g)
    barrel(g)
    handle(g)
    box(g)


def stock(g):
    side = g.plate(L((2, 400, .4), (14, 335, 1), (70, 306, 1), (430, 302, .5), (430, 420), (640, 432), (640, 668, .3), (560, 676, 1), (470, 735, 3), (330, 850, 3), (225, 903, 1.5), (110, 903, 1), (85, 860, 1), (45, 610, 2)), 8)
    core = g.loft([g.pill(X(u), 0, (Z(a) + Z(b)) / 2, w, (Z(a) - Z(b)) / 2, k, 44) for u, a, b, w, k in
                   ((-5, 295, 925, 2.0, 5), (90, 297, 925, 2.2, 5), (330, 296, 880, 2.25, 4.4), (470, 296, 760, 2.25, 4.2), (650, 296, 690, 2.25, 4.4))])
    body = g.meet(side, core)
    lines = []
    for s in (-1, 1):
        for i in range(5):
            v = 415 + i * 38
            lines.append(g.plate(L((105, v, .05), (365 + i * 18, v, .05), (365 + i * 18, v + 13, .05), (105, v + 13, .05)), .2, 2.24 * s))
    g.cut(g.add(body, "earth", bevel=.16), *lines)
    g.add(g.plate(L((-2, 405, .3), (3, 405), (47, 612), (88, 865), (80, 865, .3), (38, 612, 1)), 3.9), "rubber", bevel=.14)
    for s in (-1, 1):
        for u in (512, 602):
            g.pin(X(u), Z(484), s, 2.2, .42, "steel")
    g.add(wire(g, smooth([(X(105), 0, Z(895)), (X(95), 0, Z(960)), (X(110), 0, Z(976)), (X(200), 0, Z(945)), (X(232), 0, Z(920)), (X(215), 0, Z(895))], 3), .2, 10), "steel", bevel=0)
    lever = g.plate(L((445, 352, .2), (490, 352, .2), (445, 490, .2), (415, 490, .1)), .3, 2.35)
    g.cut(lever, *[g.rod((X(u), 1.5, Z(v)), (X(u), 3.2, Z(v)), .16, 10) for u, v in ((462, 385), (450, 430))])
    g.add(lever, "steel", bevel=.06)


def receiver(g):
    # Channel with two long tracks on both sides.
    shape = across([(2.05, Z(424)), (2.2, Z(432)), (2.2, Z(495)), (2.05, Z(500)), (2.05, Z(552)), (2.3, Z(557)), (2.3, Z(612)), (2.05, Z(618)), (2.05, Z(658))])
    body = g.meet(g.plate(L((632, 424), (1995, 424), (1995, 658), (632, 658)), 7), g.extrude(shape, -FAR, FAR, "x"))
    g.cut(body, g.plate(L((1405, 442, .6), (1830, 442, .1), (1830, 490, .1), (1405, 490, .6)), 1.1, -2.2))
    for s in (-1, 1):
        g.cut(body, g.plate(L((940, 556, .3), (952, 556, .3), (952, 614, .3), (940, 614, .3)), .2, 2.3 * s))
        g.cut(body, *[g.rod((X(u), 1.6 * s, Z(463)), (X(u), 3 * s, Z(463)), .17, 10) for u in (1303, 1345)])
    # Bolt track, open when the cover is up.
    g.cut(body, g.plate(L((1000, 400), (1800, 400), (1800, 478), (1000, 478)), 2.0))
    g.add(body, "earth", bevel=.07, segments=1)
    g.add(g.rod((X(1010), 0, 11.5), (X(1440), 0, 11.5), .85, 20), "steel", bevel=.08)
    g.add(g.box((X(1130), 0, 12.3), (3.2, .95, .8)), "worn", bevel=.1)
    g.add(g.rod((X(1425), -1.55, Z(466)), (X(1800), -1.55, Z(466)), .55, 18), "steel", "bolt", bevel=0)
    for s in (-1, 1):
        for u in (915, 1265, 1625):
            rivet(g, X(u), Z(525), s, 2.05, .22, "steel")
        plate = g.plate(L((710, 505, .2), (822, 505, .2), (822, 550, .1), (710, 550, .1)), .26, 2.1 * s)
        g.add(plate, "earth", bevel=.05)
        g.pin(X(760), Z(524), s, 2.24, .45, "steel", slot=True)
        # Trunnion block and its pins.
        block = g.plate(L((1802, 330, .2), (1990, 330, .2), (1990, 640, .4), (1960, 720, .4), (1870, 720, .3), (1802, 670, .2)), .5, 2.2 * s)
        g.add(block, "earth", bevel=.09)
        for u, v, r in ((1866, 462, .36), (1840, 538, .26), (1895, 536, .26), (1836, 697, .4), (1908, 697, .42)):
            g.pin(X(u), Z(v), s, 2.42, r, "steel", slot=r > .38)
        g.pin(X(1829), Z(301), s, 2.35, .62, "steel")
    g.add(g.box((X(1896), 0, Z(560)), (4.3, 4.0, 7)), "earth", bevel=.1)
    g.add(g.rod((X(1800), -2.3, Z(594)), (X(1800), -4.6, Z(594)), .52, 20), "steel", "bolt", bevel=.08)
    g.add(g.lathe([(0, .74), (.9, .74), (1.0, .62)], (X(1800), -4.4, Z(594)), 20, (0, 0, -90)), "steel", "bolt", bevel=0)


def cover(g):
    side = lambda: g.plate(L((424, 308, .6), (930, 298, .3), (960, 300, .3), (1130, 276, 3), (1220, 260, 2), (1400, 252, .8), (1500, 240, .6), (1630, 240, .6), (1680, 256, .6), (1868, 268, .3), (1868, 426), (424, 426)), 8)
    shape = lambda: g.loft([(X(u), across([(w * .72, Z(t)), (w * .9, Z(t + 14)), (w, Z(t + 42)), (w, Z(430))])) for u, t, w in ((420, 296, 2.1), (900, 294, 2.15), (1000, 292, 2.25), (1230, 250, 2.65), (1640, 236, 2.7), (1875, 262, 2.5))])
    # The rear third is fixed. The rest swings up around the pin in the trunnion.
    fixed = g.meet(side(), shape(), g.plate(L((400, 200), (955, 200), (955, 440), (400, 440)), 8))
    g.add(fixed, "earth", bevel=.12)
    lid = g.meet(side(), shape(), g.plate(L((958, 200), (1900, 200), (1900, 440), (958, 440)), 8))
    g.cut(lid, g.plate(L((985, 335), (1130, 318), (1240, 300), (1250, 445), (985, 445)), 3.5), g.plate(L((1238, 296), (1480, 277), (1700, 277), (1850, 305), (1850, 445), (1238, 445)), 4.5),
          g.plate(L((1478, 288), (1816, 288), (1816, 445), (1478, 445)), 1.6, 2.7))
    lever(g, X(1060), X(1640), Z(318))
    for s in (-1, 1):
        g.cut(lid, g.plate(L((1280, 345, .3), (1395, 345, .3), (1405, 418, .1), (1272, 418, .1)), .22, 2.62 * s))
    g.add(lid, "earth", "cover", bevel=.12)
    # Raised pads on top, worn bright at the edges.
    for a, b, v in ((1020, 1230, 281), (1470, 1690, 240)):
        pad = g.plate(L((a, v + 12, .3), (a + 40, v - 6 if a > 1300 else v + 8, .4), (b - 40, v - 6 if a > 1300 else v - 22, .4), (b, v + 14 if a > 1300 else v - 14, .3), (b, v + 40), (a, v + 40)), 2.5)
        g.add(pad, "bare", "cover", bevel=.14)
    for s in (-1, 1):
        g.add(g.plate(L((935, 298, .2), (985, 300, .2), (985, 415, .2), (935, 415, .2)), .3, 2.2 * s), "earth", "cover", bevel=.08)
        for u, v in ((625, 392), (905, 385), (975, 392)):
            rivet(g, X(u), Z(v), s, 2.16 if u < 930 else 2.32, .22, "steel", "root" if u < 930 else "cover")
        rivet(g, X(1457), Z(402), s, 2.5, .2, "steel", "cover")
    # Raised tray that carries the belt under the lid.
    tray = g.plate(L((1474, 342, .1), (1812, 342, .1), (1812, 424), (1474, 424)), 4.4, .1)
    g.cut(tray, g.plate(L((1560, 330), (1830, 330), (1830, 356), (1560, 356)), .9), g.plate(L((1460, 372), (1830, 372), (1830, 430), (1460, 430)), 1.8))
    g.add(tray, "steel", bevel=.06)
    g.add(g.plate(L((1470, 405, .1), (1810, 405, .1), (1810, 424, .1), (1470, 424, .1)), 5.8, .2), "steel", bevel=.06)


def lower(g):
    pack = g.plate(L((1228, 656), (1830, 656), (1830, 740, .2), (1700, 742, .1), (1540, 742, .2), (1235, 736, .3)), 3.0)
    g.add(pack, "earth", bevel=.1)
    for s in (-1, 1):
        g.pin(X(1458), Z(683), s, 1.48, .42, "steel")
        g.add(g.plate(L((1310, 664, .2), (1335, 662, .2), (1395, 684, .2), (1390, 696, .2), (1325, 690, .2)), .34, 1.6 * s), "steel", bevel=.08)
    rows = [(722, 1212, 1535, 1.32, 5), (765, 1235, 1530, 1.38, 4), (805, 1300, 1508, 1.45, 3.2), (870, 1300, 1482, 1.5, 3), (950, 1262, 1448, 1.52, 3), (1030, 1224, 1412, 1.55, 3), (1090, 1202, 1406, 1.6, 3), (1175, 1194, 1432, 1.62, 3.2)]
    shape = lambda k=0: g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2 + k / 3 + .1, w + k, p, 34) for v, a, b, w, p in rows], "z")
    side = lambda: g.plate(L((1212, 725, .2), (1530, 735), (1528, 800, 1), (1428, 1000, 1.5), (1412, 1060, 1), (1428, 1130, .5), (1375, 1168, .5), (1205, 1125, .5), (1196, 1085, .4), (1300, 890, 2), (1312, 830, 1.2), (1285, 768, .3), (1215, 765, .2)), 6)
    g.add(g.meet(shape(), side()), "polymer", bevel=.12)
    for s in (-1, 1):
        panel = g.plate(L((1355, 860, .3), (1440, 885, .3), (1325, 1115, .3), (1235, 1090, .3)), 1.6, 1.6 * s)
        g.add(g.meet(panel, shape(.05)), "pebble", bevel=0)
    g.add(g.bar(L((1538, 742), (1548, 800, 1.2), (1610, 858, .8), (1850, 852, .3), (1866, 840, .2), (1868, 730)), 1.4, .28), "earth", bevel=.07)
    g.add(g.plate(L((1755, 740), (1820, 740), (1795, 858, .2), (1765, 858, .2)), 1.1), "earth", bevel=.09)
    g.add(g.bar(L((1630, 738), (1618, 775, .7), (1628, 810, .6), (1662, 838)), .85, .42), "steel", "trigger", bevel=.1)


def sights(g):
    # Ladder rear sight standing on the trunnion.
    g.add(g.plate(L((1885, 330), (1890, 262, .3), (1975, 262, .3), (1985, 330)), 3.2), "earth", bevel=.1)
    x = X(1932)
    ladder = g.extrude([(-.95, Z(300)), (.95, Z(300)), (.95, Z(6), .2), (-.95, Z(6), .2)], x - .22, x + .22, "x")
    g.cut(ladder, g.extrude([(-.55, Z(150)), (.55, Z(150)), (.55, Z(30), .12), (-.55, Z(30), .12)], x - 1, x + 1, "x"))
    g.add(ladder, "bare", bevel=.05)
    slide = g.extrude([(-.55, Z(165)), (.55, Z(165)), (.55, Z(96), .3), (-.55, Z(96), .3)], x - .18, x + .18, "x")
    g.cut(slide, g.lathe([(-4, .24), (4, .24)], (x, 0, SIGHT), 16))
    g.add(slide, "steel", bevel=.03)
    g.add(g.box((x, 0, Z(168)), (.95, 2.6, 1.0)), "bare", bevel=.12)
    for s in (-1, 1):
        g.add(g.lathe([(0, .42), (.45, .42), (.52, .34)], (x, 1.2 * s, Z(168)), 16, (0, 0, 90 * s)), "steel", bevel=0)
        g.add(g.plate(L((1905, 330), (1908, 250, .4), (1932, 232, .5), (1956, 250, .4), (1960, 330)), .32, 1.25 * s), "earth", bevel=.07)
        g.pin(x, Z(262), s, 1.42, .34, "steel", slot=True)
        g.add(g.lathe([(0, .5), (.2, .55), (.9, .55), (1.0, .44)], (X(1985), 1.4 * s, Z(300)), 18, (0, 0, 90 * s)), "bare", bevel=0)
    # Front sight on a pierced tower.
    tower = g.plate(L((4325, 415), (4395, 150, .3), (4392, 110, .2), (4510, 102, .2), (4508, 415)), 1.35)
    g.cut(tower, g.plate(L((4398, 385, .3), (4478, 385, .3), (4478, 215, .3), (4442, 215, .3)), 4))
    g.add(tower, "bare", bevel=.1)
    g.add(g.lathe([(X(4310), 1.0), (X(4316), 1.1), (X(4515), 1.1), (X(4521), 1.0)], (0, 0, 11.9), 26), "bare", bevel=0)
    for s in (-1, 1):
        g.add(g.plate(L((4425, 112), (4430, 74, .2), (4490, 74, .2), (4500, 112)), .28, .55 * s), "bare", bevel=.06)
        for u in (4375, 4470):
            rivet(g, X(u), Z(410), s, .68, .2, "steel")
    g.add(g.lathe([(0, .16), (SIGHT - Z(112) + .25, .1)], (X(4455), 0, Z(112) - .2), 12, (0, -90, 0)), "steel", "sight", bevel=0)
    g.add(g.box((X(4455), 0, Z(104)), (.9, .95, .4)), "bare", "sight", bevel=.06)


def fore(g):
    # Lower guard ends in a wedge under the gas cylinder.
    side = g.plate(L((1990, 592), (3085, 588, .3), (3110, 640, .3), (3110, 800, .5), (3040, 818, .5), (2905, 790, 2), (2700, 712, 3), (2560, 722, 2), (2005, 724, .3)), 8)
    core = g.loft([g.pill(X(u), 0, (Z(a) + Z(b)) / 2, w, (Z(a) - Z(b)) / 2, 3.6, 40) for u, a, b, w in ((1985, 560, 735, 2.25), (2500, 560, 735, 2.3), (2750, 555, 755, 2.25), (3120, 545, 840, 1.95))])
    guard = g.meet(side, core)
    g.add(guard, "polymer", bevel=.12)
    g.cut(guard, *[g.plate(L((2060, v), (2560, v), (2560, v + 6), (2060, v + 6)), .16, 2.28 * s) for s in (-1, 1) for v in (628, 654, 680)])
    for s in (-1, 1):
        rail = g.plate(L((1985, 508, .2), (2945, 508, .3), (2945, 588, .3), (1985, 588, .2)), .34, 2.0 * s)
        g.cut(rail, g.plate(L((2270, 536, .1), (2730, 536, .1), (2730, 552, .1), (2270, 552, .1)), 1, 2.0 * s))
        g.add(rail, "earth", bevel=.07)
        for u, v in ((2094, 545), (2196, 545), (2835, 540)):
            g.pin(X(u), Z(v), s, 2.12, .4, "steel", slot=u < 2150)
    g.add(g.box(((X(2000) + X(2930)) / 2, 0, Z(552)), (X(2930) - X(2000), 3.5, 1.3)), "phosphate", bevel=.08)
    # Folded bipod: joint in front, slim legs back along the guard.
    g.add(g.box((X(3170), 0, Z(600)), (2.6, 2.5, 3.0)), "earth", bevel=.2)
    for s in (-1, 1):
        g.add(g.lathe([(0, .8), (.5, .8), (.65, .65)], (X(3160), 1.2 * s, Z(540)), 22, (0, 0, 90 * s)), "steel", bevel=0)
        g.add(g.plate(L((3080, 560, .4), (3230, 560, .4), (3235, 640, .5), (3190, 670, .5), (3090, 640, .5)), .42, 1.7 * s), "bare", bevel=.1)
        g.add(g.rod((X(2330), 2.65 * s, Z(655)), (X(3150), 1.95 * s, Z(612)), .42, 16), "earth", bevel=0)
        g.add(g.lathe([(X(2330), .5), (X(2336), .62), (X(2520), .62), (X(2530), .5)], (0, 2.62 * s, Z(650)), 18), "earth", bevel=0)
        g.add(g.plate(L((2290, 610, .4), (2335, 620, .4), (2335, 700, .5), (2300, 710, .5)), 1.0, 2.75 * s), "phosphate", bevel=.16)


def barrel(g):
    g.add(g.lathe([(X(1980), 1.95), (X(2300), 1.75), (X(2310), 1.18), (X(2850), 1.0), (X(2856), 1.14), (X(2950), 1.14), (X(2956), .95), (X(4320), .82), (X(4515), .82), (X(4520), 1.08), (X(4585), 1.08), (X(4590), .98)], (0, 0, 11.9), 32), "bare", bevel=0)
    # Slotted flash hider.
    cage = g.pipe([(X(4580), 1.12), (X(4590), 1.26), (X(4870), 1.26), (X(4892), 1.12)], .72, (0, 0, 11.9), 30, depth=6)
    for a in range(0, 360, 72):
        g.cut(cage, g.move(g.extrude([(X(4640), -.2, .19), (X(4850), -.2, .19), (X(4850), .2, .19), (X(4640), .2, .19)], .4, 2, "z", step=1.4), (0, 0, 11.9), (a, 0, 0)))
    g.add(cage, "graphite", bevel=.03, segments=1)
    g.add(g.lathe([(X(4625), .7), (X(4630), .7)], (0, 0, 11.9), 16), "void", bevel=0)
    # Gas cylinder hung from two clamps.
    z = Z(597)
    g.add(g.lathe([(X(3180), .85), (X(3238), .85), (X(3244), 1.4), (X(3730), 1.4), (X(3736), 1.7), (X(3748), 1.78), (X(3812), 1.78), (X(3826), 1.55), (X(3838), 1.55), (X(3842), 1.08), (X(4002), 1.08), (X(4010), .9)], (0, 0, z), 30), "bare", bevel=0)
    g.add(g.extrude([(.86 * a, z + .86 * b) for a, b in ((1, 0), (.5, .866), (-.5, .866), (-1, 0), (-.5, -.866), (.5, -.866))], X(4000), X(4032), "x"), "steel", bevel=.07)
    for a, b in ((3430, 3512), (3655, 3738)):
        clamp = g.join(g.rod((X(a), 0, 11.9), (X(b), 0, 11.9), 1.14, 26), g.box(((X(a) + X(b)) / 2, 0, (11.9 + z) / 2), (X(b) - X(a), 1.3, 2.4)), g.box(((X(a) + X(b)) / 2, 0, 11.9 + 1.05), (1.2, 1.5, .5)))
        g.add(clamp, "nickel", bevel=.1)


def handle(g):
    # Carry handle folded to the left of the barrel.
    for u in (2190, 2330):
        g.add(g.plate(L((u - 32, 372), (u - 28, 305, .3), (u + 28, 305, .3), (u + 32, 372)), 1.7), "bare", bevel=.12)
    g.add(g.rod((X(2150), 0, Z(330)), (X(2375), 0, Z(330)), .4, 18), "steel", bevel=.06)
    path = smooth([(X(2370), 0, Z(330)), (X(2440), .1, Z(330)), (X(2475), .8, Z(325)), (X(2470), 2.4, Z(305)), (X(2440), 4.6, Z(272)), (X(2405), 5.2, Z(262)), (X(2360), 5.3, Z(260))], 4)
    g.add(wire(g, path, .3), "bare", bevel=0)
    profile = [(0, .6), (.15, .85)]
    for i in range(4):
        profile += [(.6 + i * 2.35, .95), (1.75 + i * 2.35, .76), (2.6 + i * 2.35, .93)]
    profile += [(10.4, .95), (10.6, .7)]
    g.add(g.lathe(profile, (X(2380), 5.3, Z(260)), 20, (0, 180, 0)), "polymer", bevel=0)


def box(g):
    # Belt box with a soft flap that rises to the feed tray.
    x0, x1 = X(1395), X(1795)
    z0, z1 = Z(960), Z(405)
    body = g.meet(g.plate([(x0, z0, .5), (x1, z0, .5), (x1, z1, .3), (x0, z1, .3)], 40), g.extrude([(3.0, z0, .5), (15.2, z0 + .3, .7), (15.6, z1 - .2, .5), (2.9, z1, .2)], x0 - 1, x1 + 1, "x"))
    g.cut(body, g.plate([(x0 + 1.1, z0 + 1.4, .4), (x1 - 1.1, z0 + 1.4, .4), (x1 - 1.1, z1 - 2.2, .4), (x0 + 1.1, z1 - 2.2, .4)], .5, 15.55))
    g.add(body, "canvas", "magazine", bevel=.18)
    for x in (x0, x1):
        g.add(g.box((x, 9.2, (z0 + z1) / 2 - .7), (.24, 9.4, 8.6)), "canvas", "magazine", bevel=.1)
    flap = [(15.9, z1 - 1.8), (15.95, z1 + .1), (15.4, z1 + .55), (9.4, z1 + .75), (6.6, z1 + 1.35), (4.2, z1 + 2.7), (2.75, z1 + 3.2)]
    top = smooth(flap, 3)
    under = [(y - (.22 if i < 5 else 0), z - (.3 if i >= 4 else .1)) for i, (y, z) in enumerate(top)]
    g.add(g.extrude(top + under[::-1], x0 - .25, x1 + .25, "x"), "canvas", "magazine", bevel=.08)
    for x in (x0 + 1.6, x1 - 1.6):
        g.add(g.box((x, 15.95, z1 - 2.2), (1.1, .3, 2.6)), "canvas", "magazine", bevel=.1)
        g.add(g.box((x, 16.05, z1 - 2.7), (1.4, .3, .5)), "steel", "magazine", bevel=.08)
    g.add(g.plate([(x0 + .3, z1 - 7), (x1 - .3, z1 - 7), (x1 - .3, z1 + 1, .2), (x0 + .3, z1 + 1, .2)], .3, 2.7), "earth", bevel=.07)
    for y, z in ((6.0, z1 + .75), (5.0, z1 + 1.25), (4.0, z1 + 1.8), (3.0, z1 + 2.15), (2.0, z1 + 2.2), (.95, z1 + 2.2), (-.1, z1 + 2.2)):
        cartridge(g, (x1 + .45, y, z), 7.0, .56, "magazine")

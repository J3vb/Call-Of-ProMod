"""Shared body of the two long semi-automatic rifles Jay and Siskin.

Proportions follow public side views of the real M14: 1.12 m long. No marks or logos.
"""

from kit import Plan, across, comb, knob, limb

D = Plan(1285, 170, 42.9)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(37)
BONES = dict(bolt=(0, 0, 7), magazine=(16.8, 0, 1), trigger=(5, 0, 1), sight=(0, 0, SIGHT), support_l=(34, 0, 4), muzzle=(82.4, 0, 7))
FAR = 120
STOCK = [(52, 332, 826, 2.0, 3), (130, 316, 838, 2.1, 3), (400, 300, 775, 2.2, 2.8), (700, 293, 672, 2.2, 2.6), (900, 288, 588, 2.1, 2.5),
         (1000, 292, 583, 2.0, 2.5), (1075, 312, 596, 1.95, 2.5), (1130, 318, 606, 1.9, 2.5), (1160, 308, 590, 1.9, 2.5), (1230, 272, 497, 1.95, 2.5),
         (1340, 226, 430, 2.2, 3), (1500, 213, 411, 2.45, 4), (1900, 213, 408, 2.6, 4.5), (2200, 213, 372, 2.6, 4.5), (2500, 215, 342, 2.5, 4),
         (3000, 215, 335, 2.4, 4), (3500, 215, 326, 2.3, 4), (3545, 219, 318, 2.15, 4)]


def build(g, magazine_end, glass=False):
    stock(g)
    receiver(g)
    front(g)
    mount(g)
    sights(g)
    magazine(g, magazine_end)


def stock(g):
    body = limb(g, D, STOCK)
    g.cut(body, g.box((X(1960), 0, Z(150)), (28, 2.9, 4.6)), g.lathe([(X(2200), 1.0), (X(3700), .85)], (0, 0, 7), 24))
    for s in (-1, 1):
        g.cut(body, g.plate(L((2430, 232, .4), (2900, 232, .3), (2900, 290, .3), (2440, 290, .6)), .3, 2.5 * s))
    g.add(body, "ash", bevel=.05, segments=1)
    pad = g.meet(limb(g, D, [(30, 336, 822, 2.0, 3), (60, 330, 828, 2.06, 3)]), g.box((X(45), 0, 0), (.62, 6, 40)))
    g.add(pad, "rubber", bevel=.12)
    g.add(g.bar(L((40, 330), (60, 312, .3), (180, 304)), 2.4, .22), "pewter", bevel=.05)
    for s in (-1, 1):
        g.add(g.lathe([(0, .62), (.1, .62), (.16, .5)], (X(1710), 2.48 * s, Z(312)), 20, (0, 0, 90 * s)), "phosphate", bevel=0)
    g.add(g.bar(L((400, 772), (420, 812, .4), (505, 790, .4), (520, 742)), .5, .3), "phosphate", bevel=.05)
    # Trigger guard, trigger and catch.
    g.add(g.bar(L((1425, 405), (1432, 500, .8), (1505, 548, .9), (1580, 528, .7), (1612, 470, .5), (1625, 405)), 1.5, .26), "pewter", bevel=.07)
    g.add(g.bar(L((1510, 400), (1490, 450, .8), (1500, 495, .6), (1520, 516)), .85, .36), "pewter", "trigger", bevel=.08)
    g.add(g.plate(L((1770, 405), (1825, 405), (1812, 484, .2), (1794, 484, .2)), 1.5), "pewter", bevel=.07)


def receiver(g):
    # Round-shouldered steel body with the sloping heel behind the rear sight.
    side = g.plate(L((1362, 228), (1372, 176, .6), (1400, 146, .4), (1535, 112, .3), (1640, 118, .3), (1660, 136, .2), (2000, 132, .3), (2110, 106, .3),
                     (2240, 100, .1), (2240, 232)), 6)
    body = g.meet(side, g.extrude(across([(.7, Z(98)), (1.2, Z(110)), (1.5, Z(135)), (1.62, Z(165)), (1.62, Z(235))]), -FAR, FAR, "x"),
                  g.extrude([(X(1355), -1.15, .4), (X(1530), -1.75, 1), (X(2300), -1.75), (X(2300), 1.75), (X(1530), 1.75, 1), (X(1355), 1.15, .4)], -20, 30, "z"))
    g.cut(body, g.box((X(1870), -.8, Z(118)), (7.6, 2.4, 2.1)))
    g.add(body, "pewter", bevel=.1)
    g.add(g.lathe([(X(1690), .85), (X(1980), .85), (X(2000), .75)], (0, -.45, Z(150)), 24), "steel", "bolt", bevel=0)
    # Operating rod with its hook handle on the right.
    rod = g.plate(L((2010, 160, .1), (2110, 158, .2), (2110, 206, .2), (2700, 206), (2790, 214, .2), (2700, 232), (2060, 232, .2), (2000, 226, .2)), .8, -2.0)
    g.add(rod, "phosphate", "bolt", bevel=.1)
    handle = g.rod((X(2040), -1.9, Z(172)), (X(2025), -3.3, Z(160)), .5, 16, .42)
    g.add(handle, "phosphate", "bolt", bevel=.12)
    g.add(g.lathe([(0, .55), (.35, .55), (.42, .44)], (X(1480), 1.6, Z(200)), 18, (0, 0, 90)), "pewter", bevel=0)


def front(g):
    # Vented steel cover between receiver and hand guard.
    cover = g.meet(g.plate(L((2235, 98), (2890, 104), (2890, 222), (2235, 222)), 5),
                   g.extrude(across([(.8, Z(97)), (1.3, Z(108)), (1.62, Z(140)), (1.7, Z(222))]), -FAR, FAR, "x"))
    for u in (2390, 2520, 2650, 2780):
        for s in (-1, 1):
            g.cut(cover, g.plate(L((u - 44, 118, .15), (u + 44, 118, .15), (u + 44, 148, .15), (u - 44, 148, .15)), .8, 1.5 * s))
    g.add(cover, "pewter", bevel=.06)
    g.add(g.lathe([(X(2240), 1.12), (X(2880), 1.12)], (0, 0, 7), 20), "void", bevel=0)
    # Ribbed hand guard.
    guard = limb(g, D, [(2872, 100, 244, 2.0, 3), (2890, 90, 246, 2.2, 3), (3520, 96, 240, 2.12, 3), (3545, 104, 236, 1.95, 3)], step=1.2)
    g.cut(guard, *[g.join(g.box((X(2925 + i * 40), 0, Z(80)), (.34, 6, .95)), g.box((X(2925 + i * 40), 2.3, Z(160)), (.34, .75, 3.2)),
                          g.box((X(2925 + i * 40), -2.3, Z(160)), (.34, .75, 3.2))) for i in range(15)])
    g.add(guard, "polymer", bevel=.05, segments=1)
    band = limb(g, D, [(3535, 112, 330, 2.1, 3.4), (3592, 116, 326, 2.02, 3.4)])
    g.add(band, "phosphate", bevel=.14)
    g.add(g.lathe([(X(3560), .74), (X(4350), .68)], (0, 0, 7), 28), "pewter", bevel=0)
    # Gas cylinder and its lock.
    low = Z(259)
    g.add(g.lathe([(X(3560), .74), (X(3850), .74), (X(3856), .6), (X(3870), .42), (X(3880), .52), (X(3940), .52), (X(3950), .42)], (0, 0, low), 24), "pewter", bevel=0)
    clamp = g.join(g.lathe([(X(3752), 1.0), (X(3762), 1.08), (X(3842), 1.08), (X(3852), 1.0)], (0, 0, 7), 26),
                   g.lathe([(X(3752), .9), (X(3762), .98), (X(3842), .98), (X(3852), .9)], (0, 0, low), 26), g.box((X(3802), 0, Z(215)), (2.1, 1.25, 1.6)))
    g.add(clamp, "pewter", bevel=.05, segments=1)
    # Slotted flash hider with the front sight base and lug.
    cage = g.pipe([(X(4345), .86), (X(4355), .95), (X(4440), .95), (X(4450), 1.04), (X(4500), 1.04), (X(4510), .84), (X(4800), .84), (X(4818), .74)], .52, (0, 0, 7), 30, depth=7.8)
    for a in range(30, 390, 60):
        g.cut(cage, g.move(g.box((X(4655), 0, .9), (6.2, .26, 1.0)), (0, 0, 7), (a, 0, 0)))
    g.add(cage, "pewter", bevel=.03, segments=1)
    g.add(g.lathe([(X(4500), .5), (X(4505), .5)], (0, 0, 7), 14), "void", bevel=0)
    g.add(g.plate(L((4388, 190), (4462, 190), (4462, 262, .1), (4448, 262, .1), (4448, 226, .1), (4400, 226, .1), (4400, 262, .1), (4388, 262, .1)), .9), "pewter", bevel=.05)


def mount(g):
    # Bare metal side plate on the left that carries a short toothed rail.
    plate = g.plate(L((1975, 84, .2), (2320, 84, .2), (2320, 232, .3), (2290, 250, .3), (1990, 250, .3), (1975, 232, .3)), .55, 1.98)
    g.cut(plate, *[g.rod((X(u), 1, Z(v)), (X(u), 3, Z(v)), r, 18) for u, v, r in ((2070, 146, .42), (2222, 146, .42), (2146, 196, .24))])
    g.cut(plate, g.plate(L((2110, 226), (2180, 226), (2180, 252), (2110, 252)), .3, 2.3))
    g.add(plate, "pewter", bevel=.07)
    for u in (2070, 2222):
        g.add(g.rod((X(u), 1.6, Z(146)), (X(u), 1.95, Z(146)), .4, 16), "void", bevel=0)
    top = g.extrude([(2.25, Z(100)), (2.25, Z(84), .1), (1.05, Z(66), .1), (-1.05, Z(66), .1), (-1.05, Z(86), .1), (.9, Z(86)), (1.7, Z(100))], X(1890), X(2325), "x")
    g.add(top, "pewter", bevel=.06)
    g.add(g.plate(comb(X(1890), X(2325), Z(70), Z(66), Z(46), 1.7, .42), 2.1), "pewter", bevel=.05, segments=1)
    g.add(knob(g, (X(1935), 1.85, Z(196)), .62, .75, (-90, 0, 0), 16), "pewter", bevel=0)
    g.add(g.rod((X(1935), 2.5, Z(196)), (X(1935), 2.85, Z(196)), .3, 14), "pewter", bevel=.06)


def sights(g):
    # Rear: two round ears with knurled drums and a ring aperture between them.
    base = g.plate(L((1540, 125), (1546, 96, .5), (1590, 82, .5), (1634, 96, .5), (1642, 125)), 2.5)
    g.cut(base, g.box((X(1590), 0, Z(86)), (4, 1.5, 1.3)))
    g.add(base, "phosphate", bevel=.09)
    for s in (-1, 1):
        g.add(knob(g, (X(1590), 1.22 * s, Z(92)), .78, .62, (-90 * s, 0, 0), 22), "pewter", bevel=0)
        g.add(g.lathe([(0, .5), (.12, .5), (.2, .36)], (X(1590), 1.8 * s, Z(92)), 18, (0, 0, 90 * s)), "pewter", bevel=0)
    g.add(g.box((X(1592), 0, (SIGHT + Z(100)) / 2 - .2), (.55, .8, SIGHT - Z(100) - .2)), "phosphate", bevel=.06)
    g.add(g.pipe([(X(1582), .42), (X(1584), .5), (X(1602), .5), (X(1604), .42)], .27, (0, 0, SIGHT), 22, depth=5), "phosphate", bevel=.02, segments=1)
    # Front: blade between two flared ears.
    g.add(g.box((X(4425), 0, Z(116)), (1.5, 1.0, 1.3)), "pewter", bevel=.08)
    for s in (-1, 1):
        ear = g.extrude([(.3 * s, Z(116)), (.5 * s, Z(116)), (.62 * s, Z(70)), (.84 * s, Z(30), .08), (.68 * s, Z(28), .06), (.42 * s, Z(72))][::s], X(4400), X(4452), "x")
        g.add(ear, "pewter", bevel=.04)
    g.add(g.box((X(4425), 0, (Z(110) + SIGHT) / 2), (.7, .18, SIGHT - Z(110))), "black", "sight", bevel=.02)


def magazine(g, end):
    drop = lambda u, v: (u + (v - 390) * .06, v)
    outline = lambda grow, top, low: L(drop(1850 - grow, top), drop(2146 + grow, top), drop(2148 + grow, low - 22), drop(1850 - grow, low))
    g.add(g.plate(outline(0, 385, end), 2.45), "nickel", "magazine", bevel=.16)
    for s in (-1, 1):
        for a, b in ((1874, 1892), (2032, 2064)):
            g.add(g.plate(L(drop(a, 425), drop(b, 425), drop(b, end - 30), drop(a, end - 24)), .16, 1.24 * s), "nickel", "magazine", bevel=.06)
    g.add(g.plate(outline(9, end - 14, end + 10), 2.7), "nickel", "magazine", bevel=.08)

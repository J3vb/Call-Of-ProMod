"""Egret. Long battle rifle: slim body, ring front sight, straight ribbed magazine, sliding stock.

Proportions follow public side views of the real G3A4: 1.02 m with the stock out. No marks or logos.
The bore sits at Z 10 so the trigger meets the shared hand pose. Sight line at Z 15.6.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, rivet

D = Plan(450.6, 54, 3.92, bore=10, muzzle=-1)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = 15.6
EYE = -14
BONES = dict(bolt=(0, 0, 10), magazine=(15, 0, 5), trigger=(5, 0, 4), sight=(0, 0, SIGHT), support_l=(31, 0, 7),
             muzzle=(72.2, 0, 10), handle=(38.67, 2.4, 13.75))
FAR = 90


def build(g):
    stock(g)
    receiver(g)
    lower(g)
    front(g)
    sights(g)
    magazine(g)


def stock(g):
    for s in (-1, 1):
        rail = g.plate([(X(556), 9.95, .2), (X(400), 9.95), (X(400), 8.5), (X(556), 8.5, .2)], .42, 1.62 * s)
        g.cut(rail, g.plate([(X(552), 9.45), (X(402), 9.45), (X(402), 9.0), (X(552), 9.0)], .16, 1.86 * s))
        g.add(rail, "moss", bevel=.07)
    # Bent sheet butt with a rubber face.
    path = L((553, 50.6), (567.5, 50.6, .7), (566.5, 62, 3), (562, 83))
    g.add(g.bar(path, 3.7, .75), "phosphate", bevel=.14)
    g.add(g.bar(L((569, 52), (568, 63, 3), (563.6, 82)), 3.4, .55), "rubber", bevel=.12)
    g.add(g.plate(L((551, 53), (567, 53), (565, 66, .6), (556, 61, .6)), 2.9), "phosphate", bevel=.12)
    cap = g.meet(g.plate(L((466, 40.8, .3), (480, 41, .6), (484, 47, .5), (485.5, 60, .5), (486, 69, .6), (480, 70, .4), (466, 64)), 8),
                 g.extrude(across([(.85, Z(40.5)), (1.35, Z(43)), (1.85, Z(49)), (1.92, Z(54)), (1.92, Z(64)), (1.4, Z(71))]), -FAR, FAR, "x"))
    g.add(cap, "moss", bevel=.13)
    g.add(g.lathe([(0, .6), (1.1, .6), (1.4, .45)], (X(485), 0, Z(53)), 20, (0, 0, 180)), "worn", bevel=.05)
    for s in (-1, 1):
        g.pin(X(478), Z(64.5), s, 1.8, .34, "worn")


def receiver(g):
    shape = across([(.55, Z(41.5)), (1.05, Z(42.6)), (1.5, Z(45.4)), (1.64, Z(49)), (1.64, Z(52.5)), (1.46, Z(53.4)), (1.46, Z(57)), (1.64, Z(58)),
                    (1.64, Z(61)), (1.3, Z(62.5))])
    body = g.meet(g.plate(L((373, 41.5, .2), (468, 41.5), (468, 62), (373, 62, .2)), 8), g.extrude(shape, -FAR, FAR, "x"))
    g.cut(body, g.box((X(404), -1.7, Z(48)), (6.6, 1.7, 1.75)))
    for s in (-1, 1):
        g.cut(body, g.plate(L((420, 47, .3), (455, 47, .3), (455, 49.2, .3), (420, 49.2, .3)), .12, 1.64 * s))
    g.add(body, "moss", bevel=.07)
    g.add(g.lathe([(X(420), 1.0), (X(388), 1.0)], (0, -.25, Z(48.6)), 24), "worn", "bolt", bevel=0)
    for u in (388, 425):
        for s in (-1, 1):
            g.add(g.box((X(u), 1.02 * s, Z(43)), (1.7, .5, .5), (-38 * s, 0, 0)), "moss", bevel=.1)


def lower(g):
    # Magazine well with pressed panels.
    well = g.plate(L((372, 59, .2), (409, 59, .2), (409, 71, .2), (406, 77.5, .2), (374, 77.5, .2), (372, 70)), 3.1)
    g.cut(well, g.box((X(390.5), 0, Z(76)), (7.2, 2.3, 7)))
    for s in (-1, 1):
        g.cut(well, g.plate(L((377, 63, .4), (403, 63, .4), (403, 74, .4), (377, 74, .4)), .14, 1.55 * s))
    g.add(well, "moss", bevel=.12)
    frame = g.plate(L((406, 60), (482, 60, .3), (482, 66, .6), (468, 74, .8), (462, 80, .5), (441, 80, .5), (438, 77, .3), (409, 77, .3)), 3.05)
    g.add(frame, "polymer", bevel=.16)
    for s in (-1, 1):
        lever = g.plate(L((451, 64.6, .5), (446, 64.8, .4), (435, 66.4, .25), (435, 68.6, .25), (446, 70.4, .4), (451, 70.6, .5)), .28, 1.62 * s)
        g.add(lever, "worn", bevel=.07)
        g.pin(X(448.4), Z(67.6), s, 1.74, .46, "worn", slot=True)
        for u, v, c in ((432, 64.8, "white"), (431.4, 67.6, "signal"), (432, 70.4, "signal")):
            rivet(g, X(u), Z(v), s, 1.53, .17, c)
        for u, v in ((474, 64), (413, 64)):
            rivet(g, X(u), Z(v), s, 1.53, .28, "worn")
    g.add(g.bar(L((440, 78), (437, 91, .9), (430, 95, .7), (415, 94, .7), (411, 76)), 1.5, .32), "polymer", bevel=.09)
    g.add(g.bar(L((433.5, 75), (429.5, 84, 1), (431, 89, .5), (434, 91.5)), .85, .42), "worn", "trigger", bevel=.1)
    g.add(g.plate(L((406.5, 76), (411, 76), (410.5, 84, .2), (407.5, 84, .2)), 1.4), "worn", bevel=.08)
    edges = [(77, 440, 462, 1.42), (83, 441, 463, 1.46), (90, 443.5, 466, 1.56), (98, 447, 469, 1.64), (106, 450.5, 472, 1.62), (112, 453, 473, 1.54), (115, 455, 472, 1.4)]
    grip = lambda grow: g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(a) - X(b)) / 2 + grow / 3, w + grow, 2.8, 28) for v, a, b, w in edges], "z")
    g.add(grip(0), "polymer", bevel=.12)
    for s in (-1, 1):
        panel = g.plate(L((445, 85, .4), (460, 85, .4), (469, 108, .4), (455.5, 109, .4)), 1.4, 1.7 * s)
        g.add(g.meet(panel, grip(.06)), "pebble", bevel=.03, segments=1)


def front(g):
    # Cocking tube over a slim handguard, folded bipod below.
    high = Z(44)
    tube = g.lathe([(X(375), .8), (X(229), .8)], (0, 0, high), 28)
    g.cut(tube, g.plate(L((272, 41.8), (318, 41.8), (318, 44), (272, 44)), 1.4, 1.0))
    g.add(tube, "moss", bevel=.03)
    g.add(g.rod((X(299), .3, high + .2), (X(299), 1.7, high + .9), .3, 16), "worn", "handle", bevel=.03)
    g.add(g.loft([g.pill(y, X(299), z, a, b, 2.4, 18) for y, z, a, b in
                  ((1.4, high + .85, .55, .42), (1.8, high + 1.0, .9, .52), (2.7, high + 1.3, .95, .52), (3.0, high + 1.4, .75, .38))], "y"),
          "polymer", "handle", bevel=.06)
    guard = D.skin(g, [(374, 46.6, 63, 1.9), (366, 46.4, 63.4, 2.08), (300, 46.4, 63, 2.04), (242, 46.8, 62.4, 1.95), (236, 47.4, 61.6, 1.8)], 4, 32)
    for s in (-1, 1):
        for i in range(4):
            u = 262 + i * 20
            g.cut(guard, g.plate(L((u - 6, 49.4, .2), (u + 6, 49.4, .2), (u + 6, 51.4, .2), (u - 6, 51.4, .2)), .7, 2.05 * s))
        g.cut(guard, g.plate(L((246, 55.4), (332, 55.4), (332, 56), (246, 56)), .12, 2.06 * s))
        ring = g.lathe([(0, .95), (.22, .95), (.3, .8), (.3, .45), (.1, .4)], (X(345), 1.98 * s, Z(53.4)), 24, (0, 0, 90 * s))
        g.add(ring, "worn", bevel=0)
    g.add(guard, "polymer", bevel=.12)
    g.add(D.skin(g, [(240, 46.6, 62.8, 1.96), (232, 46.8, 62.4, 1.9)], 4, 32), "moss", bevel=.12)
    for s in (-1, 1):
        g.add(g.rod((X(236), .85 * s, Z(64.6)), (X(330), .85 * s, Z(64.6)), .32, 14), "nickel", bevel=.04)
        foot = g.plate(L((342, 66.5, .2), (320, 66.5, .3), (324, 63.5, .3), (338, 62.6, .3)), .5, 1.0 * s)
        g.add(foot, "nickel", bevel=.1)
        g.add(g.lathe([(0, .5), (.35, .5)], (X(236), .75 * s, Z(63.8)), 16, (0, 0, 90 * s)), "moss", bevel=.06)
    # Barrel and slotted flash hider.
    g.add(g.lathe([(X(240), .84), (X(205), .8), (X(188), .76)], (0, 0, 10), 28), "moss", bevel=0)
    cage = g.pipe([(X(191), .95), (X(189.5), 1.06), (X(182), 1.06), (X(181), .98), (X(169), .98), (X(167.6), 1.06), (X(166.8), .98)], .56, (0, 0, 10), 28, depth=4.4)
    for a in range(0, 360, 60):
        g.cut(cage, g.move(g.box((X(175), 0, .95), (2.4, .32, .8)), (0, 0, 10), (a, 0, 0)))
    g.add(cage, "moss", bevel=.035, segments=1)
    g.add(g.lathe([(X(184.4), .54), (X(184), .54)], (0, 0, 10), 16), "void", bevel=0)


def sights(g):
    tower = g.plate(L((239, 41, .3), (234, 38.6, .2), (225, 38.6, .2), (223.6, 45, .4), (225, 60, .4), (232, 62, .3), (239, 60, .2)), 5)
    g.meet(tower, g.extrude(across([(.55, 17), (.75, Z(39)), (.95, Z(43)), (.92, Z(48)), (1.12, Z(53)), (1.08, Z(57)), (.6, Z(62))]), -FAR, FAR, "x"))
    g.add(tower, "moss", bevel=.11)
    g.add(g.pipe([(X(232), 1.42), (X(226), 1.42)], 1.18, (0, 0, SIGHT), 36, depth=8), "moss", bevel=.06)
    g.add(g.lathe([(0, .26), (.3, .16), (SIGHT - 14.25, .1)], (X(229), 0, 14.25), 12, (0, -90, 0)), "black", "sight", bevel=0)
    # Rear sight: square base, two rounded ears and a drum between them.
    g.add(g.plate(L((467, 42), (466, 38.4, .15), (444, 38.4, .15), (443, 42)), 2.5), "moss", bevel=.08)
    for s in (-1, 1):
        ear = g.plate(L((465, 39), (465, 33.5, .8), (460, 30.6, 1.0), (450, 30.6, 1.0), (445, 34, .8), (445, 39)), .3, 1.24 * s)
        g.add(ear, "nickel", bevel=.08)
    drum = g.lathe([(-.8, .84), (-.65, .96), (.65, .96), (.8, .84)], (X(455), 0, SIGHT - .6), 28, (0, 62, 0))
    g.cut(drum, g.lathe([(-4, .24), (4, .24)], (X(455), 0, SIGHT), 18))
    g.cut(drum, g.box((X(455), 0, SIGHT + .75), (5, .34, .6)))
    g.add(drum, "nickel", bevel=.04)
    g.pin(X(455), SIGHT - .7, -1, 1.38, .38, "worn", slot=True)


def magazine(g):
    # Straight steel box with pressed ribs, leaning a little forward.
    lean = lambda v: -(v - 60) * .045
    box = lambda a, b, top, end: L((a + lean(top), top), (b + lean(top), top), (b + lean(end), end), (a + lean(end), end))
    g.add(g.plate(box(377, 404, 60, 117), 2.2), "phosphate", "magazine", bevel=.16)
    for a, b in ((379, 383.5), (387.6, 393.4), (397.5, 402)):
        for s in (-1, 1):
            g.add(g.plate(box(a, b, 82, 112), .2, 1.1 * s), "phosphate", "magazine", bevel=.07)
    for v in (88, 101):
        g.add(g.plate(box(383, 398, v, v + 2.4), 2.34), "phosphate", "magazine", bevel=.06)
    g.add(g.plate(box(375.6, 405.4, 116, 119.4), 2.55), "phosphate", "magazine", bevel=.09)

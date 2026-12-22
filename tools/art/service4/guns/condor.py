"""Condor. Heavy long-range rifle: boxed receiver, vented fore end, square double-port brake, deep magazine.

Proportions follow public side views of the real M82A1: 1.45 m long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, comb, knob, rivet, scope, smooth

D = Plan(466, 152, 13.8, bore=10.5)
X, Z, P, L = D.x, D.z, D.p, D.path
AXIS = Z(32)
SIGHT = AXIS
EYE = -18
BONES = dict(bolt=(0, 0, 10.5), magazine=(16, 0, 4), trigger=(5, 0, 3), sight=(0, 0, AXIS), support_l=(35, 0, 7), muzzle=(111, 0, 10.5))
FAR = 150


def build(g):
    receiver(g)
    lower(g)
    butt(g)
    fore(g)
    barrel(g)
    optic(g)


def receiver(g):
    # Folded sheet tube: narrow flat top, straight sides, seam between the two halves.
    shape = across([(1.35, Z(112)), (1.75, Z(116)), (2.3, Z(134)), (2.35, Z(140)), (2.35, Z(166))])
    top = g.meet(g.plate(L((48, 112, .2), (1322, 112, .2), (1322, 167), (48, 167)), 8), g.extrude(shape, -FAR, FAR, "x"))
    g.cut(top, g.plate(L((464, 148, .2), (520, 148, .2), (590, 133, .3), (815, 133, .2), (815, 168), (464, 168)), 2.2, -2.2))
    slots(g, top, 138)
    g.add(top, "graphite", bevel=.1, segments=1)
    low = g.meet(g.plate(L((62, 166, .1), (1322, 166, .1), (1322, 192, .3), (62, 190, .3)), 8),
                 g.extrude(across([(2.42, Z(166)), (2.42, Z(182)), (2.0, Z(192))]), -FAR, FAR, "x"))
    slots(g, low, 181)
    g.add(low, "phosphate", bevel=.08, segments=1)
    # Bolt carrier and return spring in the open side.
    g.add(g.box(((X(540) + X(812)) / 2, -.9, Z(152)), (X(812) - X(540), 1.6, 2.4)), "steel", "bolt", bevel=.1)
    g.add(g.rod((X(466), -1.0, Z(158)), (X(545), -1.0, Z(158)), .5, 16), "steel", bevel=0)
    for i in range(7):
        g.add(g.lathe([(X(470 + i * 8), .5), (X(471 + i * 8), .66), (X(474 + i * 8), .66), (X(475 + i * 8), .5)], (0, -1.0, Z(158)), 14), "steel", bevel=0)
    g.add(g.loft([g.pill(-1.6, X(796), Z(152), .4, .5, 3, 14), g.pill(-2.8, X(795), Z(158), .4, .9, 3, 14), g.pill(-3.6, X(797), Z(172), .35, 1.4, 3, 14)], "y"), "steel", "bolt", bevel=.07)
    for s in (-1, 1):
        g.add(g.rod((X(72), 2.35 * s, Z(124)), (X(100), 2.35 * s, Z(140)), .2, 10), "steel", bevel=0)
        for u in (120, 330, 860, 940, 1310):
            rivet(g, X(u), Z(160), s, 2.35, .2, "steel")


def slots(g, obj, v):
    cutters = []
    for i in range(8):
        u = 978 + i * 41.5
        for s in (-1, 1):
            cutters.append(g.plate(L((u - 14, v - 8, .5), (u + 14, v - 8, .5), (u + 14, v + 7, .5), (u - 14, v + 7, .5)), 1.5, 2.4 * s, .9))
    g.cut(obj, *cutters)


def lower(g):
    body = g.plate(L((408, 188), (584, 188), (584, 236, .2), (456, 236, .4)), 3.0)
    g.add(body, "graphite", bevel=.14)
    for s in (-1, 1):
        for u, v, r in ((487, 212, .45), (525, 219, .22), (462, 202, .22)):
            g.pin(X(u), Z(v), s, 1.48, r, "steel", slot=r > .4)
    # Slanted housing around the magazine.
    well = g.plate(L((573, 178, .2), (848, 178, .2), (816, 222, .3), (573, 276, .2)), 5.2)
    g.cut(well, g.box((X(692), 0, Z(258)), (14.8, 3.9, 6)))
    for s in (-1, 1):
        g.cut(well, g.plate(L((584, 258, .2), (800, 214, .2), (800, 217, .2), (584, 262, .2)), .14, 2.6 * s))
        g.cut(well, g.plate(L((584, 188, .2), (830, 188, .2), (830, 190, .2), (584, 190, .2)), .12, 2.6 * s))
    g.add(well, "graphite", bevel=.14)
    mag = g.plate(L((592, 238), (792, 200), (794, 352, .3), (594, 382, .3)), 3.6)
    g.add(mag, "phosphate", "magazine", bevel=.22)
    for s in (-1, 1):
        for u in (612, 664, 716, 768):
            drop = -(u - 594) * .15
            g.add(g.plate(L((u - 6, 262 + drop), (u + 6, 260 + drop), (u + 6, 370 + drop, .2), (u - 6, 372 + drop, .2)), .22, 1.8 * s), "phosphate", "magazine", bevel=.08)
    g.add(g.plate(L((589, 374, .1), (798, 343, .1), (798, 354, .2), (592, 386, .2)), 4.0), "phosphate", "magazine", bevel=.1)
    g.add(g.plate(L((576, 268), (588, 266), (586, 294, .3), (580, 298, .2)), 1.6), "steel", bevel=.08)
    # Pistol grip with finger swells.
    edges = [(230, 452, 501, 1.45), (244, 446, 502, 1.5), (268, 432, 492, 1.6), (290, 420, 490, 1.65), (300, 414, 482, 1.62), (318, 402, 476, 1.6), (340, 388, 466, 1.62), (358, 380, 458, 1.6), (372, 420, 452, 1.35)]
    grip = lambda grow: g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2 + grow / 3, w + grow, 2.8, 28) for v, a, b, w in edges], "z")
    g.add(grip(0), "polymer", bevel=.12)
    for s in (-1, 1):
        panel = g.plate(L((456, 256, .4), (480, 256, .4), (474, 300, .5), (446, 352, .5), (398, 344, .5), (430, 292, .5)), 1.3, 1.6 * s)
        g.add(g.meet(panel, grip(.06)), "pebble", bevel=.03, segments=1)
    g.add(g.bar(L((500, 232), (503, 274, .8), (542, 284, .8), (576, 270)), 1.5, .28), "graphite", bevel=.07)
    g.add(g.bar(L((532, 232), (528, 250, .6), (532, 262, .4), (541, 272)), .85, .4), "steel", "trigger", bevel=.08)


def butt(g):
    pad = g.plate(L((4, 140, .4), (18, 120, .5), (42, 114, .2), (62, 118, .1), (62, 296, .1), (44, 294, .3), (12, 280, .5), (22, 222, 2)), 4.4)
    for i in range(5):
        for s in (-1, 1):
            g.cut(pad, g.plate(L((24, 142 + i * 28, .3), (44, 142 + i * 28, .3), (44, 156 + i * 28, .3), (24, 156 + i * 28, .3)), .8, 2.2 * s))
    for i in range(9):
        g.cut(pad, g.box((X(10), 0, Z(146 + i * 15)), (1.4, 3.4, .3)))
    g.add(pad, "rubber", bevel=.16)
    # Sheet frame under the tube.
    frame = g.plate(L((60, 186), (250, 186), (214, 279, .3), (64, 298, .3)), 1.7)
    g.cut(frame, g.plate(L((66, 180), (236, 180), (210, 236, .5), (66, 260, .3)), 4))
    g.add(frame, "graphite", bevel=.12)
    g.add(g.box((X(64), 0, Z(238)), (.5, 2.5, 8.0)), "phosphate", bevel=.08)


def fore(g):
    # Inner liner behind the slots, rail pieces, folded grip and bipod.
    g.add(g.rod((X(955), 0, Z(152)), (X(1300), 0, Z(152)), 1.72, 24), "void", bevel=0)
    for u in range(975, 1290, 24):
        g.add(g.lathe([(X(u), 1.72), (X(u + 3), 1.86), (X(u + 8), 1.86), (X(u + 11), 1.72)], (0, 0, 10.5), 12), "steel", bevel=0)
    rail = g.plate(comb(X(850), X(955), Z(113), Z(107), Z(101), 1.05, .45), 2.1)
    g.add(rail, "phosphate", bevel=.04, segments=1)
    hoop = g.join(g.rod((X(944), 1.4, Z(110)), (X(944), 3.4, Z(116)), .32, 14), g.rod((X(944), 3.3, Z(115)), (X(944), 3.9, Z(196)), .32, 14),
                  g.rod((X(948), 3.9, Z(194)), (X(918), 3.9, Z(212)), .32, 14))
    g.add(hoop, "steel", bevel=0)
    handle = g.lathe([(X(800), .5), (X(803), .82)] + [(X(806 + i * 10), .98 if i % 2 else .8) for i in range(12)] + [(X(926), .8), (X(929), .5)], (0, 3.9, Z(212)), 18)
    g.add(handle, "polymer", bevel=0)
    g.add(g.box((X(1165), 0, Z(198)), (4.6, 3.4, 1.4)), "phosphate", bevel=.2)
    g.add(g.rod((X(1180), -2.4, Z(204)), (X(1180), 2.4, Z(204)), .6, 18), "steel", bevel=.06)
    for s in (-1, 1):
        leg = g.plate(L((830, 200, .3), (1182, 197, .4), (1182, 208, .4), (830, 209, .3)), .5, 1.9 * s)
        g.cut(leg, *[g.rod((X(u), 0, Z(204)), (X(u), 4 * s, Z(204)), .24, 8) for u in range(850, 1150, 34)])
        g.add(leg, "phosphate", bevel=.05, segments=1)
        g.add(g.box((X(824), 1.9 * s, Z(206)), (1.1, 1.0, 1.2)), "rubber", bevel=.14)


def barrel(g):
    tube = g.lathe([(X(1300), 1.75), (X(1328), 1.75), (X(1332), 1.42), (X(1378), 1.42), (X(1840), 1.36), (X(1846), 1.42), (X(1872), 1.42)], (0, 0, 10.5), 32)
    for i in range(8):
        a = i * 45 + 22.5
        groove = g.lathe([(X(1372), .05), (X(1386), .34), (X(1826), .34), (X(1840), .05)], (0, 0, 1.52), 10)
        g.cut(tube, g.move(groove, (0, 0, 10.5), (a, 0, 0)))
    g.add(tube, "graphite", bevel=0)
    # Arrow brake with two square ports a side.
    block = g.meet(g.plate(L((1862, 122, .4), (1950, 120, .3), (2000, 130, .3), (2000, 176, .3), (1950, 184, .3), (1862, 182, .4)), 9),
                   g.extrude([(X(1862), -1.7, .3), (X(1884), -3.0, .1), (X(1914), -3.0, .1), (X(1920), -2.2), (X(1934), -3.0, .1), (X(1966), -3.0, .1), (X(2000), -1.4, .2),
                              (X(2000), 1.4, .2), (X(1966), 3.0, .1), (X(1934), 3.0, .1), (X(1920), 2.2), (X(1914), 3.0, .1), (X(1884), 3.0, .1), (X(1862), 1.7, .3)], 0, 30, "z"))
    g.cut(block, g.plate(L((1882, 132, .2), (1912, 132, .2), (1912, 172, .2), (1882, 172, .2)), 9), g.plate(L((1932, 132, .2), (1962, 132, .2), (1962, 172, .2), (1932, 172, .2)), 9),
          g.lathe([(X(1880), .85), (X(2004), .85)], (0, 0, 10.5), 24))
    g.add(block, "graphite", bevel=.1)
    g.add(g.lathe([(X(1868), .82), (X(1870), .82)], (0, 0, 10.5), 16), "void", bevel=0)
    # Folding front sight.
    g.add(g.plate(L((1228, 114), (1232, 101, .3), (1262, 101, .3), (1300, 107, .3), (1304, 114)), 1.6), "graphite", bevel=.1)
    g.add(g.rod((X(1246), -1.1, Z(107)), (X(1246), 1.1, Z(107)), .42, 16), "steel", bevel=.05)
    ears = g.plate(L((1236, 106), (1234, 82, .4), (1246, 74, .4), (1258, 82, .4), (1256, 106)), 1.3)
    g.cut(ears, g.box((X(1246), 0, Z(84)), (3, .7, 1.8)))
    g.add(ears, "graphite", bevel=.07)


def optic(g):
    # Raised base with three windows, folded rear sight behind it.
    base = g.plate(L((548, 116), (552, 86, .3), (742, 86, .3), (746, 116)), 2.2)
    g.cut(base, *[g.plate(L((a, 95, .4), (b, 95, .4), (b, 108, .4), (a, 108, .4)), 5) for a, b in ((562, 610), (622, 672), (684, 734))])
    g.add(base, "pewter", bevel=.1)
    g.add(g.plate(comb(X(552), X(742), Z(88), Z(84), Z(78), 1.3, .42), 2.1), "phosphate", bevel=.04, segments=1)
    x = lambda u: X(u)
    body = [(x(418), 2.35), (x(421), 2.5), (x(498), 2.45), (x(502), 2.3), (x(512), 2.3), (x(545), 1.6), (x(748), 1.6), (x(806), 2.6), (x(862), 2.75), (x(866), 2.85), (x(880), 2.85), (x(882), 2.75)]
    scope(g, AXIS, body, x(646), (x(580), x(716)), Z(82), "phosphate", ring=1.6, drum=1.25)
    g.add(knob(g, (x(500), 0, AXIS), 2.5, 1.0, (0, 90, 0), 32), "phosphate", bevel=0)
    foot = g.plate(L((452, 114), (456, 98, .3), (482, 98, .3), (486, 114)), 2.6)
    g.add(foot, "pewter", bevel=.1)
    for s in (-1, 1):
        g.add(knob(g, (X(468), 1.3 * s, Z(97)), .75, .7, (-90 * s, 0, 0), 20), "pewter", bevel=0)
        g.add(g.plate(L((464, 101, .3), (464, 93, .3), (534, 89, .3), (534, 95, .3)), .4, .75 * s), "pewter", bevel=.08)
    g.add(g.box((X(530), 0, Z(92)), (.7, 1.8, .42)), "pewter", bevel=.07)
    g.add(g.box((X(496), 0, Z(95)), (.6, 1.5, .3)), "pewter", bevel=.05)

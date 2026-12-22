"""Albatross. Shoulder-fired rocket launcher: wooden heat guard, flared rear, two grips and a loaded rocket.

Proportions follow public side views of the real RPG-7: 95 cm tube. No marks or logos.
"""

from math import cos, radians, sin
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, knob, rivet, smooth, wire

D = Plan(705, 147, 12.28, bore=9.5, muzzle=-1)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(46)
EYE = -34
BONES = dict(bolt=(0, 0, 9.5), magazine=(20, 0, 9.5), trigger=(4, 0, 4), sight=(19, 0, SIGHT), support_l=(-14, 0, 2), muzzle=(20, 0, 9.5))
AXIS = (0, 0, 9.5)


def build(g):
    rocket(g)
    tube(g)
    wood(g)
    grips(g)
    sights(g)


def turn(g, rows, n=36):
    return g.lathe([(X(u), r) for u, r in rows], AXIS, n)


def rocket(g):
    g.add(turn(g, [(470, 1.9), (411, 1.95), (409, 2.05), (404, 2.05), (402, 1.98), (396, 1.98), (340, 2.75), (278, 3.72), (262, 4.0), (240, 4.17), (221, 4.2)], 40), "khaki", "magazine", bevel=0)
    g.add(turn(g, [(222, 4.16), (219, 4.08), (217, 4.05), (208, 3.9), (140, 2.72), (70, 1.42), (64, 1.24), (32, 1.2), (30, 1.12), (8, 1.1), (6.5, .98)], 40), "khaki", "magazine", bevel=0)
    g.add(turn(g, [(33, 1.24), (31, 1.3), (28.5, 1.3), (27, 1.2)], 28), "bare", "magazine", bevel=0)
    # Tail tube slides into the launcher.
    g.add(turn(g, [(960, 1.5), (940, 1.72), (470, 1.72)], 20), "khaki", "magazine", bevel=0)
    for i in range(6):
        fin = g.plate(L((408, 124), (440, 122), (461, 112, .1), (463, 128), (463, 134), (408, 134)), .2)
        g.add(g.move(g.move(fin, (0, 0, -9.5)), AXIS, (i * 60, 0, 0)), "khaki", "magazine", bevel=.05, segments=1)


def tube(g):
    body = turn(g, [(912, 3.1), (780, 3.1), (762, 3.0), (748, 2.3), (746, 2.28), (744, 2.32), (718, 2.32), (717, 2.24), (640, 2.24), (639, 2.3), (608, 2.3), (607, 2.2), (560, 2.2), (559, 2.28), (538, 2.28), (537, 2.2), (512, 2.2), (511, 2.24), (468, 2.24), (466, 2.14)], 40)
    g.cut(body, g.lathe([(X(520), 2.0), (X(460), 2.0)], AXIS, 32))
    g.add(body, "phosphate", bevel=0)
    # Rear cone and flared bell, open at the end.
    bell = turn(g, [(1410, 2.12), (1430, 2.16), (1500, 2.6), (1590, 3.45), (1604, 3.8), (1614, 4.7), (1622, 5.72), (1628, 5.95), (1634, 5.95), (1637, 5.75)][::-1], 44)
    g.cut(bell, g.lathe([(X(r), k) for r, k in ((1660, 6.4), (1636, 5.55), (1628, 5.2), (1616, 4.1), (1600, 3.3), (1520, 2.3), (1440, 1.7))], AXIS, 36))
    g.add(bell, "graphite", bevel=0)
    g.add(g.lathe([(X(1443), 1.72), (X(1440), 1.72)], AXIS, 20), "void", bevel=0)
    g.add(turn(g, [(1436, 2.2), (1434, 2.34), (1428, 2.34), (1426, 2.2)], 28), "steel", bevel=0)
    g.add(g.box((X(1431), 0, Z(116)), (.5, .4, .9)), "steel", bevel=.08)
    # Scope bracket on the left side.
    bracket = g.plate(L((762, 152, .3), (892, 148, .3), (892, 168, .3), (884, 174, .3), (770, 175, .4)), .7, 3.2)
    g.cut(bracket, g.plate(L((788, 157, .4), (818, 156.5, .4), (818, 167, .4), (788, 167.5, .4)), 2, 3.4), g.plate(L((832, 156, .4), (872, 155, .4), (872, 166, .4), (832, 166.5, .4)), 2, 3.4), g.plate(L((822, 148), (827, 148), (827, 178), (822, 178)), .3, 3.55))
    g.add(bracket, "phosphate", bevel=.09)
    g.add(g.box((X(828), 2.75, Z(162)), (10, .5, 1.4)), "steel", bevel=.05)
    for u, v in ((774, 163), (877, 159)):
        g.pin(X(u), Z(v), 1, 3.52, .32, "steel", slot=True)


def wood(g):
    # Two shells of heat guard with bands around them.
    guard = g.lathe([(X(u), r) for u, r in smooth([(910, 3.1), (913, 3.38), (925, 3.44), (1060, 3.44), (1130, 3.42), (1170, 3.1), (1210, 2.62), (1240, 2.5), (1300, 2.48), (1404, 2.44), (1412, 2.36), (1415, 2.1)], 3)], AXIS, 40)
    g.add(guard, "cherry", bevel=0)
    for s in (-1, 1):
        g.cut(guard, g.box((X(1160), 3.4 * s, 9.5), (45, .9, .1)))
    for u, r in ((922, 3.46), (1231, 2.54), (1397, 2.5)):
        g.add(g.lathe([(X(u + 6.5), r), (X(u + 6), r + .1), (X(u - 6), r + .1), (X(u - 6.5), r)], AXIS, 36), "phosphate", bevel=0)
        lug = g.box((X(u + 2), 0, 9.5 + r + .55), (.85, .7, 1.1))
        g.add(lug, "phosphate", bevel=.08)
        for s in (-1, 1):
            g.pin(X(u + 2), 9.5 + r + .75, s, .34, .2, "steel", slot=True)


def grips(g):
    # Trigger housing.
    housing = g.plate(L((617, 170), (751, 170), (751, 191, .2), (724, 192, .2), (724, 232, 1), (728, 238, .6), (741, 243, .1), (730, 247, .4), (724, 262), (677, 262), (668, 254, .6), (664, 248, .3), (664, 195, .3), (640, 192, .2), (617, 192, .2)), 2.4)
    g.add(housing, "phosphate", bevel=.1)
    for s in (-1, 1):
        for u in (625, 737):
            g.add(g.plate(L((u - 9, 171), (u + 9, 171), (u + 9, 190, .2), (u - 9, 190, .2)), .3, 1.3 * s), "phosphate", bevel=.06)
            g.pin(X(u), Z(183), s, 1.42, .36, "steel", slot=True)
        for u, v in ((659, 187.5), (717, 181), (668, 243.5), (714, 240)):
            g.pin(X(u), Z(v), s, 1.18, .34, "steel")
    g.add(g.bar(L((627, 192), (619, 205, .6), (619, 232, .8), (628, 240, .6), (660, 247, .3), (670, 252)), 1.3, .3), "phosphate", bevel=.07)
    g.add(g.plate(L((654, 192), (664, 192), (664, 226, .3), (650, 235, .15), (648, 232, .15), (657, 222, .4), (658, 208, .5)), .85), "bare", "trigger", bevel=.1)
    hammer = g.plate(L((725, 192), (741, 192), (741, 206, .2), (749, 211, .1), (748, 214, .1), (739, 212, .3), (735, 222, .3), (725, 228)), .8)
    g.add(hammer, "bare", bevel=.08)
    # Pistol grip with wooden cheeks.
    core = g.plate(L((676, 258), (722, 258), (724, 340, .4), (720, 346, .4), (678, 346, .4), (671, 342, .4)), 2.2)
    g.add(core, "phosphate", bevel=.18)
    ribbed(g, L((678, 262, .2), (713, 262, .2), (708, 341, .4), (674, 341, .4)), 1.2, X(693), 12, .27, (Z(272), Z(309), Z(336)), X(694))
    # Rear grip.
    frame = g.plate(L((837, 193, .2), (916, 193, .2), (914, 204, .6), (899, 220, 1.2), (898, 308, .5), (892, 314, .5), (856, 314, .5), (851, 308, .5), (851, 222, 1.2), (839, 206, .6)), 2.2)
    g.add(frame, "graphite", bevel=.22)
    g.add(g.box((X(877), 0, Z(188)), (4.6, 1.8, 1.2)), "phosphate", bevel=.1)
    ribbed(g, L((861, 196, .2), (889, 196, .2), (888, 307, .2), (859, 307, .2)), 1.2, X(874), 10, .25, (Z(204.5), Z(256), Z(301)), X(874))


def ribbed(g, outline, y, x, count, pitch, screws, sx):
    for s in (-1, 1):
        panel = g.add(g.plate(outline, .5, y * s), "umber", bevel=.1)
        g.cut(panel, *[g.box((x + (i - (count - 1) / 2) * pitch, (y + .28) * s, 0), (.09, .22, 40)) for i in range(count)])
        for z in screws:
            g.pin(sx, z, s, y + .2, .3, "steel", slot=True)


def sights(g):
    # Front base with a folding post.
    for s in (-1, 1):
        cheek = g.plate(L((478, 116), (478, 94, .3), (486, 87, .4), (548, 87, .5), (558, 95, .4), (558, 112, .3), (548, 117), (536, 112, .2), (502, 112, .2), (494, 120)), .36, .82 * s)
        g.cut(cheek, *[g.rod((X(u), .3 * s, Z(95)), (X(u), 2 * s, Z(95)), .42, 16) for u in (505, 527)])
        g.add(cheek, "phosphate", bevel=.07)
        g.pin(X(489), Z(99), s, .98, .22, "steel")
        for u in (489, 545):
            g.add(g.lathe([(0, .5), (.35, .5), (.45, .38)], (X(u), .7 * s, Z(119)), 16, (0, 0, 90 * s)), "phosphate", bevel=0)
    for u in (489, 545):
        g.add(g.box((X(u), 0, Z(118)), (1.4, 1.7, 1.1)), "phosphate", bevel=.1)
    post = g.plate(L((486, 100), (486, 60, .6), (496, 42, .3), (505, 37, .2), (507, 46, .1), (502, 48, .1), (500, 60, .5), (500, 100)), 1.0)
    g.cut(post, g.plate(L((480, 86, .2), (480, 62, .2), (512, 62, .2), (512, 86, .2)), .5))
    g.add(post, "graphite", bevel=.07)
    x = X(502)
    hood = g.pipe([(x - .35, .78), (x + .35, .78)], .56, (0, 0, SIGHT), 26, depth=9)
    g.add(hood, "graphite", bevel=.03, segments=1)
    g.add(g.rod((x, 0, SIGHT - .6), (x, 0, SIGHT), .1, 10, .08), "steel", "sight", bevel=0)
    # Rear base with raised ears, slider drum and tall leaf.
    for s in (-1, 1):
        ear = g.plate(L((787, 104, .2), (789, 84, .5), (797, 79, .4), (808, 80, .4), (820, 95, 1), (836, 95, 1), (850, 80, .4), (862, 80, .4), (871, 90, .4), (872, 104, .2)), .4, 1.0 * s)
        g.add(ear, "phosphate", bevel=.08)
        g.pin(X(858), Z(91), s, 1.18, .34, "steel", slot=True)
        for u in (792, 859):
            g.add(g.plate(L((u - 8, 103), (u + 8, 103), (u + 8, 116, .2), (u - 8, 116, .2)), .4, .95 * s), "phosphate", bevel=.07)
    g.add(g.plate(L((787, 104), (787, 95, .3), (872, 95, .3), (872, 104)), 1.7), "phosphate", bevel=.08)
    x = X(867)
    leaf = g.extrude([(-.85, Z(96)), (.85, Z(96)), (.85, Z(22), .3), (-.85, Z(22), .3)], x - .2, x + .2, "x")
    g.cut(leaf, g.extrude([(-.5, Z(74), .4), (.5, Z(74), .4), (.5, Z(28), .25), (-.5, Z(28), .25)], x - 1, x + 1, "x"))
    g.add(leaf, "graphite", bevel=.05)
    slide = g.extrude([(-.95, Z(63)), (.95, Z(63)), (.95, Z(47), .1), (.3, SIGHT, .05), (.16, SIGHT - .3), (-.16, SIGHT - .3), (-.3, SIGHT, .05), (-.95, Z(47), .1)], x - .34, x + .34, "x")
    g.add(slide, "steel", bevel=.05)
    for s in (-1, 1):
        g.add(knob(g, (x, .9 * s, Z(56)), .55, .75, (-90 * s, 0, 0), 16), "phosphate", bevel=0)

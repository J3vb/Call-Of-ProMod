"""Ptarmigan. Light belt-fed machine gun with a hanging belt drum, wooden furniture and a folded bipod.

Proportions follow public side views of the real RPD: 1.037 m long. No marks or logos.
"""

from math import cos, pi, sin
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, cartridge, knob, lever, rivet, smooth, wire

D = Plan(188, 40, 6.81, bore=10)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(5)
EYE = -8
BONES = dict(bolt=(0, 0, 10), magazine=(20, 0, 2), trigger=(5, 0, 4), sight=(0, 0, SIGHT), support_l=(31, 0, 7), muzzle=(76.5, 0, 10),
             cover=(24.6, 0, 11.9))
FAR = 90
DRUM = 1.1, Z(131)


def build(g):
    stock(g)
    receiver(g)
    lower(g)
    drum(g)
    sights(g)
    fore(g)
    barrel(g)
    bipod(g)


def stock(g):
    side = g.plate(L((10, 53.5, .3), (128, 46.5, .1), (137, 77, .2), (118, 86, 4), (100, 98, 2), (94, 108, 2), (90, 122, 1), (86, 130, 1), (70, 135, 1.5), (50, 134.5, 1), (14, 135.5, .3)), 8)
    core = g.loft([g.pill(X(u), 0, (Z(a) + Z(b)) / 2, w, (Z(a) - Z(b)) / 2, k, 44) for u, a, b, w, k in
                   ((8, 51, 138, 2.1, 5), (50, 49.5, 137, 2.15, 4.6), (92, 47, 134, 2.0, 4), (112, 46.3, 97, 1.85, 3.4), (128, 45, 82, 1.72, 3.2), (140, 44, 78, 1.65, 3.2))])
    wood = g.meet(side, core)
    g.add(wood, "teak", bevel=.1)
    plate = g.plate(L((3, 57, .5), (8, 52, .4), (13, 53, .1), (14.5, 76.5, .1), (24, 77, .5), (28, 81, .5), (24, 86, .5), (15.5, 87, .1), (17, 135.5, .1), (13, 137, .3), (9, 128, 1)), 4.0)
    g.cut(plate, g.box((X(22), 0, Z(81)), (3.4, 3.4, 4)))
    g.add(plate, "phosphate", bevel=.12)
    for s in (-1, 1):
        g.pin(X(21), Z(81.5), s, 1.98, .34, "steel", slot=True)
    neck = g.meet(g.plate(L((127, 46), (150, 42, 1), (161, 38, 1), (167, 28), (173, 28), (173, 69), (155, 73, 1), (136, 78)), 6),
                  g.loft([g.pill(X(u), 0, (Z(a) + Z(b)) / 2, w, (Z(a) - Z(b)) / 2, 3.6, 36) for u, a, b, w in ((126, 44, 82, 1.68), (150, 40, 76, 1.7), (175, 26, 70, 1.8))]))
    g.add(neck, "graphite", bevel=.12)
    for s in (-1, 1):
        g.pin(X(140), Z(68), s, 1.55, .4, "steel", slot=True)
        g.pin(X(167), Z(47), s, 1.7, .3, "steel")


def receiver(g):
    shape = across([(1.5, Z(33)), (1.85, Z(36)), (1.85, Z(61))])
    body = g.meet(g.plate(L((170, 33), (366, 33), (366, 61, .3), (170, 61)), 7), g.extrude(shape, -FAR, FAR, "x"))
    g.cut(body, g.plate(L((262, 50.4), (352, 50.4), (352, 54, .1), (262, 54, .1)), .4, -1.9))
    g.cut(body, g.plate(L((302, 28), (345, 28), (345, 45, .2), (302, 45, .2)), 1.6, 1.5))
    # Open top under the cover: feed tray in front, bolt track behind it.
    g.cut(body, g.plate(L((284, 28), (346, 28), (346, 46), (284, 46)), 2.8), g.plate(L((212, 28), (290, 28), (290, 44), (212, 44)), 2.1))
    tray = g.plate(L((285, 44.8), (345, 44.8), (345, 47), (285, 47)), 3.6, .45)
    g.cut(tray, g.plate(L((300, 43), (350, 43), (350, 46), (300, 46)), .8))
    g.add(tray, "steel", bevel=.05)
    g.add(g.rod((X(216), 0, 9.9), (X(284), 0, 9.9), .8, 20), "steel", bevel=.08)
    g.add(g.box((X(228), 0, 10.65), (2.8, .95, .7)), "worn", bevel=.1)
    g.add(g.lathe([(X(345.4), .5), (X(345.8), .5)], (0, 0, 10), 16), "void", bevel=0)
    g.add(body, "graphite", bevel=.08)
    # Side rails and stamped marks of the construction.
    for s in (-1, 1):
        g.add(g.plate(L((262, 56, .1), (364, 56, .1), (370, 59, .1), (370, 62, .1), (262, 62, .1)), .34, 1.92 * s), "phosphate", bevel=.07)
        g.add(g.plate(L((173, 28, .2), (180, 28, .2), (180, 60, .2), (173, 60, .2)), .3, 1.86 * s), "graphite", bevel=.06)
        g.add(g.plate(L((256, 40, .1), (271, 40, .1), (271, 49, .1), (256, 49, .1)), .14, 1.88 * s), "graphite", bevel=.04)
        for u, v in ((176, 46), (190, 57), (250, 54), (357, 35), (345, 58)):
            rivet(g, X(u), Z(v), s, 1.95, .2, "steel")
    # Rear cap: bright worn slope.
    cap = g.meet(g.plate(L((168, 39), (172, 29, .3), (182, 27, .2), (207, 27, .1), (207, 40), (168, 40)), 7), g.extrude(across([(1.3, Z(26.6)), (1.92, Z(31)), (1.92, Z(40))]), -FAR, FAR, "x"))
    g.add(cap, "pewter", bevel=.1)
    for u, y in ((198, .45), (198, -.45), (193, 0), (203, 0)):
        g.add(g.lathe([(0, .2), (.04, .2)], (X(u), y, Z(27.2)), 10, (0, -90, 0)), "void", bevel=0)
    cover = g.meet(g.plate(L((206, 29, .1), (268, 28.5, .5), (281, 21, .5), (346, 20.5, .3), (357, 24, .4), (357, 39), (206, 39)), 7),
                   g.extrude(across([(1.35, Z(20.4)), (1.75, Z(23)), (1.95, Z(30)), (2.0, Z(39))]), -FAR, FAR, "x"))
    g.cut(cover, g.plate(L((212, 32), (272, 32), (285, 25), (343, 25), (351, 27), (351, 45), (212, 45)), 3.1))
    lever(g, X(222), X(334), Z(33.5))
    g.add(cover, "graphite", "cover", bevel=.12)
    for s in (-1, 1):
        pan = g.plate(L((302, 26, .3), (345, 26, .3), (345, 40, .3), (302, 40, .3)), .34, 1.95 * s)
        g.cut(pan, g.plate(L((307, 29, .2), (340, 29, .2), (340, 36, .2), (307, 36, .2)), .3, 2.08 * s))
        g.add(pan, "phosphate", "cover", bevel=.06)
        g.add(g.box((X(320), 2.0 * s, Z(32)), (2.2, .3, .42)), "steel", "cover", bevel=.06)
    # Charging handle on the right.
    g.add(g.plate(L((282, 24, .2), (292, 24, .2), (292, 53, .3), (283, 53, .3)), .4, -2.15), "steel", "bolt", bevel=.08)
    g.add(g.lathe([(0, .5), (.35, .5), (.5, .34)], (X(288), -2.2, Z(53)), 18, (0, 0, -90)), "steel", "bolt", bevel=0)
    g.add(g.rod((X(287), -2.2, Z(28)), (X(287), -4.2, Z(28)), .36, 16), "steel", "bolt", bevel=.06)
    g.add(g.plate(L((345, 27, .3), (367, 27, .2), (367, 61, .2), (352, 61, .2)), 3.5), "phosphate", bevel=.1)


def lower(g):
    g.add(g.plate(L((172, 60), (258, 60), (258, 67.5, .2), (212, 67, .2), (208, 70, .2), (182, 70, .2), (176, 66, .3)), 2.7), "phosphate", bevel=.1)
    for s in (-1, 1):
        g.add(g.plate(L((206, 61, .2), (214, 61, .2), (217, 67, .2), (208, 67, .2)), .24, 1.42 * s), "steel", bevel=.05)
        g.pin(X(247), Z(63.5), s, 1.33, .3, "steel")
    rows = [(68, 183, 207, 1.25, 4), (76, 182, 207, 1.35, 3.4), (90, 180, 205, 1.5, 3), (105, 176, 201, 1.62, 2.8), (120, 172, 199, 1.68, 2.8), (130, 169, 200, 1.7, 3), (137, 169, 200, 1.6, 3.2)]
    grip = g.meet(g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2 + .05, w, k, 32) for v, a, b, w, k in rows], "z"),
                  g.plate(L((182, 66), (205, 66), (208, 75, 1), (207, 87, 1), (202, 95, 1.2), (199, 108, 2), (198, 118, .6), (201, 125, .6), (199, 132, .6), (194, 135, .5), (171, 132.5, .4), (169, 128, .3), (177, 96, 3)), 6))
    g.add(grip, "teak", bevel=.12)
    for s in (-1, 1):
        g.pin(X(188), Z(104), s, 1.56, .42, "phosphate")
        g.pin(X(188), Z(104), s, 1.6, .24, "steel", slot=True)
    g.add(g.bar(L((207, 69), (208, 82, .8), (215, 90, 1), (232, 90, .8), (241, 84, .8), (243, 66)), 1.2, .24), "phosphate", bevel=.06)
    g.add(g.bar(L((219, 66), (218, 75, .7), (220, 80, .5), (225, 84)), .8, .36), "steel", "trigger", bevel=.08)


def drum(g):
    y, z = DRUM
    # Pressed drum lying across the gun, ribs around the wall, lid at the front.
    wall = [(302, 6.5), (302.6, 7.2), (304, 7.42)]
    for u in (313, 324, 335):
        wall += [(u - 1.6, 7.42), (u - .8, 7.58), (u + .8, 7.58), (u + 1.6, 7.42)]
    wall += [(343, 7.42), (344, 7.62), (346.5, 7.62), (347.4, 7.4), (347.6, 6.4)]
    shell = g.lathe([(X(u), r) for u, r in wall], (0, y, z), 48)
    for u, out in ((302, -1), (347.6, 1)):
        g.cut(shell, g.lathe([(X(u) - .12 if out > 0 else X(u) - 1, 5.9), (X(u) + 1 if out > 0 else X(u) + .12, 5.9)], (0, y, z), 36))
    g.add(shell, "phosphate", "magazine", bevel=0)
    for u, d in ((302, -.12), (347.6, .12)):
        g.add(g.lathe([(X(u) - .05, 2.4), (X(u) + .05, 2.4)], (0, y, z), 28), "steel", "magazine", bevel=.03, segments=1)
        for a in range(4):
            bead = g.box((X(u), 0, 4.1), (.16, .5, 2.6))
            g.add(g.move(bead, (0, y, z), (a * 90 + 45, 0, 0)), "phosphate", "magazine", bevel=.06, segments=1)
    latch = g.plate(L((302, 155, .1), (314, 155, .4), (322, 163, .4), (313, 172, .4), (302, 172, .1)), .3, 0)
    g.add(g.move(latch, (0, y - 5.62, 0)), "steel", "magazine", bevel=.07)
    g.add(wire(g, [(X(302), y - 5.6, Z(98)), (X(298), y - 5.6, Z(100)), (X(297.5), y - 5.6, Z(104)), (X(301), y - 5.6, Z(107))], .14, 8), "steel", "magazine", bevel=0)
    # Hanger between drum and receiver.
    hang = g.plate(L((292, 60), (339, 60), (339, 82, .2), (332, 82, .1), (292, 80.5, .2)), 4.2, .2)
    g.add(hang, "graphite", bevel=.12)
    g.add(g.plate(L((337, 70, .2), (345, 72, .2), (347, 84, .2), (337, 84, .2)), 2.0, .4), "phosphate", bevel=.08)
    g.add(g.box((X(324), 4.4, Z(74)), (6.5, 2.0, 3.6), (28, 0, 0)), "phosphate", "magazine", bevel=.2)
    # Visible belt climbing to the feed tray.
    path = smooth([(5.4, Z(76)), (5.1, Z(66)), (4.4, Z(56)), (3.4, Z(47)), (2.2, Z(42)), (.9, Z(40.5)), (-.2, Z(40.5))], 2)
    for a, b in path:
        cartridge(g, (X(343), a, b), 5.8, .52, "magazine")


def sights(g):
    # Tangent rear sight.
    base = g.plate(L((281, 22), (282, 12, .3), (290, 9, .5), (298, 13, .3), (330, 14.5, .2), (337, 18, .2), (337, 22)), 2.0)
    g.add(base, "phosphate", "cover", bevel=.1)
    leaf = g.plate(L((286, 11, .2), (326, 11.5, .1), (326, 14, .1), (286, 14, .1)), 1.35)
    g.add(leaf, "steel", "cover", bevel=.06)
    notch = g.box((X(288), 0, Z(8.4)), (.5, 1.9, 1.5))
    g.cut(notch, g.box((X(288), 0, Z(5.4)), (2, .34, 1.1)))
    g.add(notch, "phosphate", "cover", bevel=.05)
    for s in (-1, 1):
        g.add(knob(g, (X(293), 1.0 * s, Z(12)), .62, .5, (-90 * s, 0, 0), 16), "steel", "cover", bevel=0)
        g.add(g.box((X(322), .85 * s, Z(12.5)), (.9, .5, .8)), "steel", "cover", bevel=.08)
    # Front tower with a slotted ring.
    tower = g.plate(L((678, 34), (680, 24, .2), (683, 12, .3), (690, 12, .3), (693, 24, .2), (694, 34)), 1.5)
    g.cut(tower, g.plate(L((683, 28, .2), (690, 28, .2), (688.5, 19, .2), (684.5, 19, .2)), 4))
    g.add(tower, "graphite", bevel=.09)
    g.add(g.rod((X(684), -1.1, Z(23)), (X(684), 1.1, Z(23)), .34, 14), "steel", bevel=.05)
    hood = g.pipe([(X(682), 1.0), (X(691), 1.0)], .76, (0, 0, SIGHT), 32, depth=9)
    g.cut(hood, g.box((X(686.5), 0, SIGHT + 1), (3, .62, 1)))
    g.add(hood, "graphite", bevel=.03, segments=1)
    g.add(g.lathe([(0, .2), (.6, .15), (SIGHT - Z(12), .1)], (X(686.5), 0, Z(12)), 12, (0, -90, 0)), "steel", "sight", bevel=0)


def fore(g):
    side = L((363, 34, .5), (364, 24, .6), (371, 20.5, .8), (379, 23, .8), (386, 29.5, 1.2), (418, 30.5, 1.2), (426, 23, .8), (434, 20.5, .8), (441, 24, .6), (442, 34, .5),
             (441, 48, 1), (442, 62, .5), (441, 72, .6), (434, 76, .8), (426, 73, .8), (419, 68, 1.2), (386, 68, 1.2), (379, 74, .8), (371, 76, .8), (364, 72, .6), (363, 62, .5), (364.5, 48, 1))
    shape = g.loft([g.pill(X(u), 0, Z(48.5), w, 4.4, 3.4, 44) for u, w in ((360, 2.3), (375, 2.55), (402, 2.75), (430, 2.55), (445, 2.3))])
    guard = g.meet(g.plate(side, 8), shape)
    for s in (-1, 1):
        groove = L((379, 46, .5), (384, 42.5, .5), (420, 42.5, .5), (426, 46, .5), (426, 51, .5), (420, 55, .5), (384, 55, .5), (379, 51, .5))
        g.cut(guard, g.plate(groove, .5, 2.86 * s))
        g.add(g.plate(L((384, 47, .3), (388, 45, .4), (417, 45, .4), (421, 47, .3), (421, 50.5, .3), (417, 52.5, .4), (388, 52.5, .4), (384, 50.5, .3)), .5, 2.5 * s), "teak", bevel=.14)
    g.add(guard, "teak", bevel=.1)
    for s in (-1, 1):
        for u, v in ((370.5, 26.5), (434.5, 26.5), (370.5, 71), (434.5, 71)):
            g.add(g.lathe([(-.5, .5), (0, .5), (.05, .42)], (X(u), 2.02 * s, Z(v)), 18, (0, 0, 90 * s)), "void", bevel=0)
            g.pin(X(u), Z(v), s, 2.05, .34, "worn", slot=True)


def barrel(g):
    g.add(g.lathe([(X(355), 1.25), (X(441), 1.25), (X(442), .92), (X(550), .9), (X(645), .84), (X(646), .95), (X(657), .95), (X(658), .84), (X(692), .84), (X(693), .98), (X(703), .98), (X(704), .84), (X(707), .84), (X(709), .72)], (0, 0, 10), 28), "graphite", bevel=0)
    bore = g.lathe([(X(709) - .1, .44), (X(709) + .02, .44)], (0, 0, 10), 14)
    g.add(bore, "void", bevel=0)
    # Gas tube, brackets and the round regulator.
    g.add(g.lathe([(X(441), .9), (X(514), .9), (X(515), 1.08), (X(530), 1.08), (X(548), 1.16), (X(556), 1.1), (X(558), .9)], (0, 0, Z(55)), 26), "graphite", bevel=0)
    for a, b, w in ((441, 452.5, 1.2), (503, 514, 1.15), (542, 560, 1.2)):
        strap = g.join(g.rod((X(a), 0, 10), (X(b), 0, 10), w, 24), g.box(((X(a) + X(b)) / 2, 0, (10 + Z(55)) / 2), (X(b) - X(a), 1.5, 2.2)), g.rod((X(a), 0, Z(55)), (X(b), 0, Z(55)), w, 24))
        g.add(strap, "phosphate", bevel=.08)
    for s in (-1, 1):
        g.add(g.lathe([(0, 1.0), (.4, 1.0), (.5, .86), (.5, .5), (.38, .44)], (X(551), 1.0 * s, Z(54)), 24, (0, 0, 90 * s)), "steel", bevel=0)
        g.pin(X(507), Z(33.5), s, 1.05, .22, "steel")
    g.add(g.plate(L((511, 60), (514.5, 60), (514.5, 72, .1), (511, 72, .1)), .5), "steel", bevel=.07)
    g.add(g.rod((X(440), 0, Z(47.5)), (X(504), 0, Z(47.5)), .22, 10), "steel", bevel=0)


def bipod(g):
    base = g.join(g.rod((X(658), 0, 10), (X(680), 0, 10), 1.14, 26), g.plate(L((659, 40), (679, 40), (679, 56, .3), (673, 62, .3), (661, 58, .3)), 1.8))
    g.add(base, "graphite", bevel=.1)
    g.add(g.plate(L((664, 54, .3), (678, 54, .3), (680, 66, .5), (674, 71, .5), (664, 69, .4)), 2.4), "phosphate", bevel=.12)
    g.add(g.rod((X(672), -2.0, Z(63)), (X(672), 2.0, Z(63)), .4, 16), "steel", bevel=.06)
    for s in (-1, 1):
        y = 1.35 * s
        g.add(g.loft([g.pill(X(u), y, Z(v), w, h, 3.4, 20) for u, v, w, h in ((646, 64.5, .52, .52), (660, 63.5, .55, .85), (682, 62.5, .5, .8), (685, 62.5, .4, .6))]), "phosphate", bevel=.06)
        g.add(g.rod((X(463), y, Z(77)), (X(652), y, Z(64.3)), .5, 18, .54), "graphite", bevel=0)
        g.add(g.rod((X(449), y, Z(78)), (X(466), y, Z(76.8)), .64, 18), "steel", bevel=.08)
        foot = g.plate(L((444, 70, .5), (450, 67, .4), (451, 88, .4), (446, 90, .5)), 1.5, y)
        g.add(foot, "phosphate", bevel=.18)

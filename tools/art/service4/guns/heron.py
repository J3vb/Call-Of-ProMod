"""Heron. Long burst rifle: solid stock, railed handguard and a detachable carry handle.

Proportions follow public side views of the real M16A4: 1 m long. No marks or logos.
The bore sits at Z 8.9 so the trigger meets the shared hand pose. Sight line at Z 15.2.
"""

from math import cos, radians, sin
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, between, comb, rivet, smooth

SIGHT = 15.2
EYE = -14
BONES = dict(bolt=(0, 0, 8.9), magazine=(12, 0, 4), trigger=(5, 0, 4), sight=(0, 0, 15.2), support_l=(25, 0, 5.5),
             muzzle=(69.6, 0, 8.9))
D = Plan(243, 61.5, 7.9, bore=8.9)
X, Z, P, L = D.x, D.z, D.p, D.path
FAR = 80


def build(g):
    stock(g)
    upper(g)
    lower(g)
    handle(g)
    handguard(g)
    barrel(g)
    magazine(g)


def stock(g):
    rows = [(0, 47.5, 149, 1.5), (30, 47.5, 145.5, 1.62), (90, 47.5, 126, 1.66), (140, 47.5, 110, 1.66), (180, 47.5, 96.5, 1.66),
            (200, 47.5, 90, 1.66), (218, 47.5, 87, 1.7)]
    body = g.meet(D.skin(g, rows, 3.1, 28), g.plate(L((11, 40), (218, 40), (218, 160), (20.5, 160)), 8))
    # Slight side relief below the tube.
    for s in (-1, 1):
        g.cut(body, g.plate(L((60, 86, .6), (186, 86, .6), (176, 92, .6), (60, 125, .6)), .16, 1.68 * s))
    g.add(body, "polymer", bevel=.08)
    pad = g.meet(D.skin(g, [(u, a - .3, b + .3, w + .03) for u, a, b, w in rows], 3.1, 28),
                 g.plate(L((7.5, 40), (10.6, 40), (20.2, 160), (17, 160)), 8))
    for i in range(8):
        v = 64 + i * 9.5
        g.cut(pad, g.box((P(8.8 + (v - 55) * .078, v)[0] - .1, 0, Z(v)), (.28, 1.9, .3), (0, 5, 0)))
    g.add(pad, "pebble", bevel=.05)
    loop = g.plate(L((50, 138), (74, 131), (74, 141, .5), (54, 147, .5)), .5)
    g.cut(loop, g.plate(L((55, 139), (70, 135), (70, 139, .2), (57, 143, .2)), 2))
    g.add(loop, "phosphate", bevel=.06)


def upper(g):
    shape = across([(.62, Z(45.6)), (1.0, Z(47)), (1.32, Z(51)), (1.42, Z(56)), (1.42, Z(76)), (1.3, Z(82.5))])
    body = g.meet(g.plate(L((224, 45, .2), (372, 45, .2), (372, 82, .3), (224, 82, .2)), 8), g.extrude(shape, -FAR, FAR, "x"))
    g.cut(body, g.plate(L((300, 55, .25), (361, 55, .25), (361, 71, .25), (300, 71, .25)), 1.6, -1.6))
    g.add(body, "phosphate", bevel=.07)
    # Bolt carrier in the port, dust cover hanging below it.
    g.add(g.lathe([(X(296), .92), (X(330), .92), (X(330.5), .8), (X(364), .8)], (0, -.12, 8.75), 24), "worn", "bolt", bevel=0)
    g.add(g.plate(L((301, 72, .1), (361, 72, .1), (361, 84, .2), (301, 84, .2)), .12, -1.5), "phosphate", bevel=.03)
    g.add(g.rod((X(299), -1.47, Z(72)), (X(363), -1.47, Z(72)), .13, 10), "worn", bevel=0)
    deflector = g.loft([g.pill(X(u), y, Z(v), a, b, 2.6, 16) for u, y, v, a, b in
                        ((287, -1.35, 62, .1, .7), (294, -1.55, 62, .42, .9), (299, -1.45, 62, .3, .85))])
    g.add(deflector, "phosphate", bevel=.04)
    # Forward assist: angled tube with a ribbed button.
    turn = (0, 0, 208)
    seat = (X(293), -1.15, Z(54))
    g.add(g.lathe([(-.4, .72), (1.35, .72), (1.45, .64)], seat, 24, turn), "phosphate", bevel=0)
    g.add(g.lathe([(1.4, .42), (1.75, .42), (1.75, .62), (2.15, .62), (2.25, .5)], seat, 18, turn), "worn", bevel=.03)
    # Charging handle: a T bar above the stock.
    g.add(g.plate(L((222, 44.5), (240, 44.5), (240, 48.5), (222, 48.5)), 1.1), "phosphate", bevel=.05)
    bar = g.extrude([(-3.0, X(221), .3), (3.1, X(221), .3), (3.1, X(229), .3), (1.4, X(230), .3),
                     (-1.4, X(230), .3), (-3.0, X(229), .3)], Z(48.5), Z(44.5), "z")
    # The contour above is (y, x): swap into gun space.
    for vert in bar.data.vertices:
        vert.co.x, vert.co.y = vert.co.y, vert.co.x
    bar.data.flip_normals()
    g.add(bar, "phosphate", bevel=.06)
    # Rail on the upper receiver under the handle.
    g.add(g.plate(comb(X(228), X(374), Z(47), Z(45.2), Z(42.8), 1.02), 2.05), "phosphate", bevel=.03, segments=1)


def lower(g):
    body = g.plate(L((222, 79), (378, 79, .2), (378, 88, .3), (366, 92), (366, 113.5, .1), (312, 123, .1), (311, 101),
                     (266, 101), (236, 103, .3), (220, 88, .3)), 2.5)
    g.cut(body, g.box((X(338.5), 0, Z(116)), (6.2, 1.96, 4.4), (0, 10, 0)))
    g.add(body, "phosphate", bevel=.1)
    # Magazine well skin with its raised panel and flared mouth.
    well = g.plate(L((312, 87, .4), (366, 87, .4), (366, 112, .1), (312, 121.5, .1)), 2.84)
    g.cut(well, g.box((X(338.5), 0, Z(110)), (6.2, 1.96, 9), (0, 10, 0)))
    for s in (-1, 1):
        g.cut(well, g.plate(L((321, 93, .3), (358, 93, .3), (358, 107, .3), (321, 113, .3)), .1, 1.42 * s))
    g.add(well, "phosphate", bevel=.07)
    ring = g.lathe([(X(217), 1.72), (X(226), 1.72)], (0, 0, Z(66)), 28)
    g.join(ring, g.plate(L((217, 66), (226, 66), (226, 90, .3), (217, 88, .3)), 2.5))
    g.add(ring, "phosphate", bevel=.07)
    for u, v in ((230, 86), (371, 84), (279, 92), (298, 92)):
        for s in (-1, 1):
            rivet(g, X(u), Z(v), s, 1.25, .34 if v < 90 else .24, "worn")
    # Controls: selector and bolt catch left, magazine release right with its fence.
    g.pin(X(252), Z(92), 1, 1.27, .5, "worn")
    g.add(g.plate(L((249, 90, .1), (268, 90.5, .2), (268, 93.5, .2), (249, 94.5, .1)), .3, 1.48), "worn", bevel=.07)
    g.pin(X(252), Z(92), -1, 1.27, .42, "worn")
    catch = g.plate(L((303, 79, .3), (311, 79, .3), (311, 90), (309, 97, .2), (305, 97, .2), (303, 90)), .34, 1.42)
    g.add(catch, "worn", bevel=.07)
    fence = g.plate(L((298, 86, .4), (314, 86, .3), (314, 100, .3), (301, 99, .4)), .3, -1.35)
    g.add(fence, "phosphate", bevel=.06)
    button = g.box((X(307), -1.62, Z(92)), (.95, .34, .8))
    for i in (-1, 0, 1):
        g.cut(button, g.box((X(307), -1.8, Z(92) + i * .24), (1.2, .1, .08)))
    g.add(button, "worn", bevel=.05)
    # Trigger and guard.
    g.add(g.bar(L((268, 100), (271, 121.5, .5), (309, 124.5, .5), (314, 112)), 1.15, .24), "phosphate", bevel=.06)
    g.add(g.bar(L((280, 99), (284.5, 109, .8), (281, 116, .5), (277, 119.5)), .72, .36), "worn", "trigger", bevel=.09)
    # Grip with a finger bump and checkered sides.
    edges = [(98, 238, 269), (106, 233, 264), (118, 226, 257), (132, 219, 252), (140, 215, 253.5), (146, 212, 249),
             (160, 204, 243), (170, 199.5, 239), (177, 199, 236)]
    grip = g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2, 1.3 if v < 170 else 1.22, 2.7, 26)
                   for v, a, b in edges], "z")
    g.add(grip, "polymer", bevel=.1)
    for s in (-1, 1):
        panel = g.plate(L((236, 116, .3), (250, 116, .3), (240, 150, .3), (233, 168, .3), (207, 165, .3), (216, 146, .3)), 1, 1.3 * s)
        g.meet(panel, g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2 + .02, 1.36, 2.7, 26)
                              for v, a, b in edges], "z"))
        g.add(panel, "pebble", bevel=.03, segments=1)


def handle(g):
    body = g.plate(L((246, 43), (240, 24, .4), (243, 17, .3), (268, 15.5, .2), (370, 17, .2), (374, 22, .3), (371, 43)), 1.5)
    g.cut(body, g.plate(L((281, 33, .7), (279, 25, .6), (288, 20.5, .5), (358, 21.5, .5), (366, 26, .5), (362, 33.5, .5)), 4))
    g.cut(body, g.plate(L((284, 10), (376, 10), (376, 17.8), (284, 17.8)), .7))
    g.add(body, "phosphate", bevel=.1)
    # Clamp foot and the two knurled nuts on the left.
    g.add(g.extrude(across([(.75, Z(35)), (1.25, Z(38.5)), (1.25, Z(43.5)), (1.1, Z(45))]), X(246), X(371), "x"), "phosphate", bevel=.07)
    for u in (276, 353):
        nut = g.lathe([(0, .3), (.1, .3), (.1, .68), (.62, .68), (.7, .6), (.7, .25), (.95, .25)], (X(u), 1.2, Z(40)), 24, (0, 0, 90))
        for i in range(12):
            a = radians(i * 30)
            g.cut(nut, g.box((X(u) + .7 * cos(a), 1.56, Z(40) + .7 * sin(a)), (.1, .8, .1), (0, -i * 30, 0)))
        g.add(nut, "worn", bevel=0)
        g.pin(X(u), Z(40), -1, 1.22, .3, "worn")
    # Tapered tower under the rear sight with the range drum behind a window, and the long clamp tube.
    tower = g.meet(g.plate(L((239, 43.5, .2), (243, 19), (270, 19, .3), (282, 36, .4), (284, 43.5, .2)), 5),
                   g.extrude(across([(1.18, Z(18)), (1.2, Z(23)), (1.52, Z(41)), (1.52, Z(44))]), -FAR, FAR, "x"))
    g.cut(tower, g.box((X(260), 1.5, Z(29)), (1.9, .9, 1.0)))
    g.add(tower, "phosphate", bevel=.1)
    drum = g.lathe([(-.45, .62), (.45, .62)], (X(260), .72, Z(29)), 20, (0, 90, 0))
    g.cut(drum, *[g.box((X(260) + .62 * sin(radians(a)), .72 + .62 * cos(radians(a)), Z(29)), (.05, .16, .5), (0, 0, -a)) for a in range(-60, 61, 20)])
    g.add(drum, "steel", bevel=0)
    g.add(g.lathe([(X(288), .3), (X(289), .44), (X(345), .44), (X(346), .3)], (0, 1.42, Z(40.5)), 18), "phosphate", bevel=0)
    # Rear sight: two ears, elevation wheel, round aperture and windage knob.
    house = g.plate(L((242, 20), (243, 10, .4), (249, 4.5, .4), (264, 5, .5), (268, 10, .3), (272, 17), (270, 22)), 2.7)
    g.cut(house, g.box((X(255), 0, SIGHT + .1), (5, 1.6, 2.3)))
    g.add(house, "phosphate", bevel=.09)
    wheel = g.lathe([(-.28, 1.0), (.28, 1.0)], (X(254), 0, Z(21.5)), 24, (0, 90, 0))
    g.add(wheel, "worn", bevel=.05)
    ring = g.pipe([(X(254) - .1, .46), (X(254), .54), (X(254) + .4, .54), (X(254) + .5, .46)], .33, (0, 0, SIGHT), 28, depth=4)
    g.add(ring, "phosphate", bevel=.03)
    g.add(g.box((X(254) + .2, 0, SIGHT - 1.0), (.34, .62, 1.1)), "phosphate", bevel=.05)
    knob = g.lathe([(0, .5), (.12, .62), (.5, .62), (.6, .5)], (X(256), -1.34, Z(11)), 20, (0, 0, -90))
    g.add(knob, "worn", bevel=.03)
    rivet(g, X(256), Z(11), 1, 1.34, .3, "worn")


def handguard(g):
    g.add(g.lathe([(X(366), 1.3), (X(367), 1.75), (X(375), 1.75), (X(377), 2.55), (X(386), 2.6), (X(391), 2.35)], (0, 0, 8.9), 32), "phosphate", bevel=.06)
    # Octagonal core with oval vents between the four rails.
    core = g.lathe([(X(389), 2.42), (X(622), 2.36)], (0, 0, 8.9), 8, (22.5, 0, 0))
    cuts = []
    for k in range(4):
        for i in range(7):
            slot = g.loft([g.pill(d, 0, 0, 1.3, .4, 2.6, 12) for d in (1.75, 3)], "z")
            g.move(slot, (0, 0, 0), (45 + 90 * k, 0, 0))
            g.move(slot, (X(408) + i * 4.2, 0, 8.9))
            cuts.append(slot)
    g.cut(core, *cuts)
    g.add(core, "phosphate", bevel=.05, segments=1)
    top = g.plate(comb(X(391), X(621), 10.9, 11.45, 11.85, 1.02), 2.06)
    g.add(top, "phosphate", bevel=.03, segments=1)
    x0, x1 = X(391), X(621)
    for k in (1, 2, 3):
        rail = g.box(((x0 + x1) / 2, 0, 2.25), (x1 - x0, 1.9, .7))
        ends = [g.plate(comb(a, b, 2.4, 2.62, 2.98, 1.02), 2.06) for a, b in ((x0, x0 + 3), (x1 - 3, x1))]
        cover = g.meet(g.plate(comb(x0 + 3.2, x1 - 3.2, 2.3, 2.98, 3.12, 1.18, .3), 4),
                       g.extrude([(-1.32, 2.2), (1.32, 2.2), (1.32, 2.82), (1.02, 3.13), (-1.02, 3.13), (-1.32, 2.82)], x0, x1, "x"))
        for obj, finish, seg in ((rail, "phosphate", 1), (ends[0], "phosphate", 1), (ends[1], "phosphate", 1), (cover, "polymer", 1)):
            g.move(obj, (0, 0, 0), (90 * k, 0, 0))
            g.move(obj, (0, 0, 8.9))
            g.add(obj, finish, bevel=.03 if finish == "phosphate" and obj is rail else 0, segments=seg)


def barrel(g):
    g.add(g.lathe([(X(600), .82), (X(668), .82), (X(670), .95), (X(700), .95), (X(702), .84), (X(758), .84)], (0, 0, 8.9), 28),
          "gunmetal", bevel=0)
    # Triangular front sight base.
    post = g.plate(L((622, 53, .3), (647, 12, .2), (650, 9, .1), (661, 9, .2), (664, 28, .2), (667, 53, .3), (667, 71, .2),
                     (660, 82, .3), (647, 82, .3), (640, 72, .3), (622, 72, .3)), 4)
    g.meet(post, g.extrude(across([(.5, 17), (.5, Z(45)), (1.1, Z(53)), (1.16, Z(62)), (1.1, Z(70)), (.42, Z(76)), (.42, 4)]),
                           -FAR, FAR, "x"))
    g.cut(post, g.plate(L((637, 48, .3), (650, 25, .3), (656, 25, .3), (658, 48, .3)), 4))
    # Open between the two ears, so that the target stays in view round the post.
    g.cut(post, g.box((X(656), 0, 15.3), (4, .72, 2.4)))
    g.add(post, "phosphate", bevel=.08)
    g.add(g.lathe([(0, .3), (.4, .3), (.45, .1), (SIGHT - 14.1, .085)], (X(656), 0, 14.1), 12, (0, -90, 0)), "black", "sight", bevel=0)
    for s in (-1, 1):
        for u in (631, 661):
            rivet(g, X(u), Z(70), s, 1.0, .2, "worn")
    loop = g.plate(L((645, 80), (662, 80), (661, 90, .4), (646, 90, .4)), .4)
    g.cut(loop, g.plate(L((648, 82), (659, 82), (658, 87.5, .2), (649, 87.5, .2)), 2))
    g.add(loop, "phosphate", bevel=.05)
    # Birdcage muzzle device with open slots.
    g.add(g.lathe([(X(755), .98), (X(758), 1.02), (X(761), .98)], (0, 0, 8.9), 24), "worn", bevel=0)
    cage = g.pipe([(X(761), 1.0), (X(763), 1.1), (X(768), 1.1), (X(769.5), 1.0), (X(787), 1.0), (X(788), 1.1), (X(791), 1.1), (X(792.5), 1.0)],
                  .62, (0, 0, 8.9), 28, depth=3.2)
    for a in (0, 60, 120, 240, 300):
        g.cut(cage, g.move(g.box((X(778), 0, .95), (1.9, .3, .8)), (0, 0, 8.9), (a, 0, 0)))
    g.add(cage, "gunmetal", bevel=.035, segments=1)
    g.add(g.lathe([(X(766), .62), (X(767.5), .62)], (0, 0, 8.9), 16), "void", bevel=0)


def magazine(g):
    rear = smooth([(314.5, 92), (315, 120), (318, 150), (323, 180), (331, 205)], 3)
    face = smooth([(361.5, 92), (362, 113), (365, 143), (369.5, 171), (376.5, 193)], 3)
    line = lambda a, b, i=0, j=None: L(*between(rear[i:j], face[i:j], a, b))
    g.add(g.plate(line(0, 1), 1.9), "phosphate", "magazine", bevel=.14)
    for a, b in ((.08, .17), (.36, .46), (.64, .74), (.9, .98)):
        g.add(g.plate(line(a, b, 3, -1), 2.1), "phosphate", "magazine", bevel=.08)
    # Olive tape around the lowest part, in two uneven turns, then the floor plate.
    for i, (a, b) in enumerate(((8, 12), (9, 13))):
        g.add(g.plate(line(-.02 - i * .012, 1.02 + i * .012, a, b), 2.2 + i * .05), "tape", "magazine", bevel=.1)
    g.add(g.plate(L((329.5, 203), (376, 191), (378.5, 196, .1), (331, 209, .1)), 2.3), "phosphate", "magazine", bevel=.06)

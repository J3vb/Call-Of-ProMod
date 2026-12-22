"""Wren. Service pistol with an open-top slide and a round trigger guard.

Proportions follow public side views of the real Beretta 92 family: 21.7 cm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, rivet, smooth

SIGHT = 9
EYE = -38
BONES = dict(bolt=(0, 0, 7.62), magazine=(-2, 0, 0), trigger=(3.5, 0, 4.4), sight=(0, 0, 9), support_l=(3, 0, 0),
             muzzle=(15.9, 0, 7.62))
D = Plan(478, 59, 29.4, bore=7.62, muzzle=-1)
X, Z, P, L = D.x, D.z, D.p, D.path
FAR = 30


def build(g):
    slide(g)
    frame(g)
    controls(g)
    grip(g)
    sights(g)


def slide(g):
    side = g.plate(L((37, 38, .15), (62, 33, .1), (92, 33, .2), (108, 52, .5), (352, 52, .5), (368, 33, .2), (546, 32, .3),
                     (570, 60, .5), (591, 104, .1), (37, 105, .1)), 5)
    body = g.meet(side, g.extrude(across([(.62, Z(31)), (.95, Z(36)), (1.24, Z(50)), (1.36, Z(66)), (1.38, Z(106))]), -FAR, FAR, "x"))
    # Open top: the barrel lies in a long cutout between two thin walls.
    g.cut(body, g.box((X(230), 0, Z(38)), (X(100) - X(360), 1.75, 2.3)))
    g.cut(body, g.lathe([(X(362), .8), (FAR, .8)], (0, 0, 7.62), 28))
    for s in (-1, 1):
        for i in range(11):
            u = 380 + i * 11
            g.cut(body, g.plate(L((u + 5, 66), (u + 10, 66), (u + 4, 103), (u - 1, 103)), .16, 1.38 * s))
        g.cut(body, g.plate(L((110, 88), (360, 88), (360, 91), (110, 91)), .08, 1.38 * s))
    g.add(body, "slate", "bolt", bevel=.05)
    # Barrel with a stepped chamber block and an open muzzle.
    tube = g.pipe([(X(360), .7), (X(30), .7), (X(16), .73), (X(11), .66)], .45, (0, 0, 7.62), 32, depth=3)
    g.add(tube, "slate", bevel=.03)
    g.add(g.lathe([(X(80), .44), (X(78), .44)], (0, 0, 7.62), 16), "void", bevel=0)
    chamber = g.meet(g.plate(L((296, 40, .2), (366, 40), (366, 84), (296, 84)), 1.7),
                     g.lathe([(-5, .84), (20, .84)], (0, 0, 7.62), 28))
    g.add(chamber, "slate", bevel=.05)
    g.add(g.lathe([(X(110), .33), (X(36), .33), (X(33), .25)], (0, 0, Z(91)), 18), "slate", bevel=0)
    # Extractor on the right, hammer slot at the back.
    g.add(g.plate(L((366, 56), (428, 56, .1), (428, 63, .1), (366, 63)), .1, -1.33), "slate", "bolt", bevel=.03)


def frame(g):
    # Dust cover to beavertail in one contour; the round guard is part of it.
    back = smooth([(637, 136), (626, 150), (606, 160), (593, 176), (587, 196), (590, 226), (602, 262), (619, 300), (631, 344),
                   (632, 372), (629, 402)], 3)
    fore = smooth([(484, 402), (474, 360), (462, 316), (453, 276), (446, 249)], 3)
    bow = smooth([(432, 243), (408, 246), (382, 250), (350, 249), (322, 242), (300, 226), (288, 203), (283, 178), (274, 160),
                  (254, 149), (228, 144)], 3)
    contour = L((38, 105), (591, 104), (612, 116, .5), *back, *fore, *bow, (84, 140, .15), (80, 133, .2), (38, 131, .2))
    window = L(*smooth([(424, 158), (433, 178), (434, 202), (424, 224), (402, 236), (372, 240), (344, 237), (318, 224), (303, 204),
                        (297, 182), (304, 166), (320, 158)], 3))
    outer = g.cut(g.plate(contour, 2.5), g.plate(window, 6), g.plate(L((444, 246), (700, 214), (700, 500), (444, 500)), 6))
    core = g.meet(g.plate(contour, 2.5), g.plate(L((436, 262), (436, 240), (700, 206), (700, 500), (444, 500)), 6))
    g.meet(core, g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(a) - X(b)) / 2 + .03, 1.25, k, 36) for v, a, b, k in
                         ((200, 432, 592, 40), (246, 443, 597, 40), (266, 450, 603, 12), (300, 458, 619, 6), (345, 470, 632, 4.4),
                          (402, 484, 630, 4.4), (412, 486, 630, 4.4))], "z"))
    g.cut(core, g.plate(L((496, 190), (566, 190), (604, 410), (506, 410)), 1.66))
    g.add(core, "slate", bevel=.05)
    # The guard is slimmer than the frame.
    for s in (-1, 1):
        g.cut(outer, g.plate(L((240, 160), (300, 160, .4), (430, 160, .4), (442, 262), (240, 262)), .8, 1.3 * s))
    g.add(outer, "slate", bevel=.13)
    for s in (-1, 1):
        shelf = g.plate(L((84, 105), (590, 105), (590, 114, .1), (84, 114, .1)), .12, 1.26 * s)
        g.add(shelf, "slate", bevel=.03, segments=1)
    g.add(g.bar(L((392, 150), (378, 186, 1.2), (356, 214, .8), (338, 224)), .82, .34), "slate", "trigger", bevel=.09)
    # Magazine: body in the grip, floor plate with a toe.
    g.add(g.box((P(545, 300)[0], 0, P(545, 300)[1]), (3.2, 1.55, 7), (0, 12, 0)), "slate", "magazine", bevel=.15)
    g.add(g.plate(L((474, 403, .1), (630, 403, .1), (628, 413, .1), (480, 415, .2)), 2.35), "black", "magazine", bevel=.06)


def controls(g):
    # Takedown lever, slide release and trigger bar.
    g.add(g.plate(L((286, 116, .3), (304, 108, .3), (344, 112, .2), (342, 124, .2), (310, 128, .3), (302, 146, .2), (290, 146, .2)),
                  .24, 1.36), "slate", bevel=.05)
    g.pin(X(299), Z(120), 1, 1.46, .26, "slate")
    g.pin(X(299), Z(124), -1, 1.25, .28, "slate")
    release = g.plate(L((362, 118, .1), (398, 104, .2), (470, 106, .2), (472, 116, .2), (420, 118, .4), (400, 130, .3), (364, 132, .2)),
                      .26, 1.38)
    g.cut(release, *[g.box((X(374 + i * 6), 1.52, Z(124)), (.07, .1, .7)) for i in range(5)])
    g.add(release, "slate", bevel=.04)
    g.add(g.plate(L((330, 134, .2), (470, 126, .2), (476, 134, .2), (402, 144, .4), (336, 146, .2)), .16, -1.32), "slate", bevel=.04)
    # Safety levers with a red dot on the slide.
    for s in (-1, 1):
        lever = g.plate(L((508, 60, .2), (524, 46, .5), (542, 48, .4), (546, 66, .4), (530, 76, .4), (498, 84, .2), (490, 78, .2)),
                        .3, 1.42 * s)
        g.cut(lever, *[g.plate(L((499 + i * 6, 60), (501 + i * 6, 60), (499 + i * 6, 88), (497 + i * 6, 88)), .1, 1.58 * s) for i in range(3)])
        g.add(lever, "slate", "bolt", bevel=.05)
        g.pin(X(531), Z(60), s, 1.56, .22, "slate", "bolt", slot=True)
        rivet(g, X(520), Z(92), s, 1.37, .15, "signal", "bolt")
    hammer = g.plate(L((560, 104), (556, 66, .3), (560, 44, .3), (578, 37, .5), (596, 48, .5), (594, 66, .4), (580, 84, .6), (582, 108)), .95)
    g.cut(hammer, g.rod((X(577), -2, Z(56)), (X(577), 2, Z(56)), .2, 16))
    g.add(hammer, "slate", bevel=.07)
    g.pin(X(456), Z(222), 1, 1.27, .3, "slate")
    rivet(g, X(456), Z(222), -1, 1.25, .2, "slate")


def grip(g):
    # Two scales on a rounded palm section, checkered field with a plain boss.
    edge = [(120, 520, 2.2, 1.44), (170, 522, 2.3, 1.5), (230, 526, 2.4, 1.66), (300, 540, 2.6, 1.72), (360, 556, 2.8, 1.68), (404, 562, 2.9, 1.6)]
    shape = lambda grow: g.loft([g.pill(Z(v), X(u), 0, a + grow, w + grow, 3.2, 32) for v, u, a, w in edge], "z")
    for s in (-1, 1):
        scale = g.plate(L((470, 138, .3), (570, 134, .5), (578, 170, .8), (574, 200, .8), (590, 262, 1.4), (620, 345, .8), (618, 394, .3),
                          (494, 396, .2), (468, 300, .8), (458, 244, .4), (466, 200, .5)), 1.0, 1.5 * s)
        g.add(g.meet(scale, shape(0)), "scale", bevel=.07)
        field = g.plate(L((480, 166, .3), (562, 166, .4), (562, 206, .5), (578, 270, .8), (606, 348, .5), (604, 372, .3), (504, 374, .3),
                          (482, 300, .5), (472, 246, .3), (478, 206, .3)), 1.0, 1.62 * s)
        g.meet(field, shape(.05))
        g.cut(field, g.lathe([(-3, .85), (3, .85)], (X(522), 0, Z(243)), 28, (0, 0, 90)))
        g.add(field, "scale", bevel=.03, segments=1)
        for u, v, y in ((498, 150, 1.42), (556, 384, 1.6)):
            g.pin(X(u), Z(v), s, y, .24, "slate", slot=True)
        g.add(g.lathe([(1.3, .8), (1.72, .8), (1.78, .72), (1.78, .5), (1.72, .46)], (X(522), 0, Z(243)), 28, (0, 0, 90 * s)), "scale", bevel=0)


def sights(g):
    front = g.plate(L((40, 36), (44, 20, .1), (58, 18.6, .05), (64, 20), (68, 36)), .32)
    g.add(front, "black", "bolt", bevel=.03)
    rear = g.plate(L((500, 36), (506, 22, .05), (512, 18, .05), (530, 18, .05), (534, 36)), 2.1)
    g.cut(rear, g.box((X(516), 0, SIGHT), (3, .42, .66)))
    g.add(rear, "black", "bolt", bevel=.03)
    # Three night-sight dots facing the shooter.
    for u, y, r in ((62, 0, .09), (531, .52, .12), (531, -.52, .12)):
        x = X(u) - (.17 if u < 100 else .08)
        g.add(g.lathe([(0, r), (.12, r)], (x, y, SIGHT - .28), 10), "tritium", "bolt", bevel=0)

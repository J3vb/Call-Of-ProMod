"""Twite. Tiny machine pistol: ribbed steel body, wire stock folded over the top, curved magazine, red wood grip.

Proportions follow public side views of the real vz. 61: 27 cm folded. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, between, rivet, smooth

D = Plan(85, 83, 24.5, bore=8.45)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(10)
EYE = -30
BONES = dict(bolt=(0, 0, 8.45), magazine=(10, 0, 5), trigger=(4.5, 0, 4), sight=(0, 0, SIGHT), support_l=(10, 0, 2), muzzle=(23.8, 0, 8.45))
FAR = 40


def build(g):
    body(g)
    wire(g)
    grip(g)
    magazine(g)


def body(g):
    upper = g.meet(g.plate(L((60, 40, .2), (512, 38, .3), (521, 60), (521, 104), (60, 104)), 5),
                   g.extrude(across([(.7, Z(37)), (1.08, Z(43)), (1.24, Z(54)), (1.24, Z(105))]), -FAR, FAR, "x"))
    g.cut(upper, g.plate(L((300, 30), (425, 30), (425, 56, .1), (300, 56, .1)), 1.5))
    for s in (-1, 1):
        g.cut(upper, g.plate(L((284, 64, .2), (455, 62, .2), (455, 73, .2), (284, 73, .2)), .24, 1.24 * s),
              g.plate(L((284, 88, .1), (500, 88, .1), (500, 92, .1), (284, 92, .1)), .14, 1.24 * s))
    g.add(upper, "gunmetal", bevel=.06)
    g.add(g.box((X(362), 0, Z(56)), (5.2, 1.4, .5)), "steel", "bolt", bevel=.06)
    # Two pressed bands and the rear cap.
    for u, r in ((131, 5), (178, 5), (92, 4)):
        band = g.meet(g.plate(L((u - r, 36), (u + r, 36), (u + r, 101, .1), (u - r, 101, .1)), 5),
                      g.extrude(across([(.78, Z(34.5)), (1.18, Z(41)), (1.36, Z(53)), (1.36, Z(102))]), -FAR, FAR, "x"))
        g.add(band, "steel" if r == 5 else "gunmetal", bevel=.07)
    cap = g.plate(L((56, 36, .2), (74, 34, .1), (74, 106, .2), (108, 112, .2), (108, 122, .1), (70, 120, .3), (54, 104, .2)), 2.7)
    g.add(cap, "gunmetal", bevel=.08)
    lower = g.plate(L((56, 102), (521, 102), (519, 117, .2), (480, 119, .6), (444, 140, .5), (400, 146, .2), (316, 162, .3), (272, 173, .3), (30, 173, .1), (28, 166, .2), (52, 150, .5), (57, 136, .3)), 2.42)
    for s in (-1, 1):
        g.cut(lower, g.plate(L((110, 122, .1), (392, 122, .1), (392, 126, .1), (110, 126, .1)), .14, 1.21 * s))
        g.add(g.plate(L((317, 127, .2), (390, 127, .2), (390, 146, .2), (324, 156, .2)), .22, 1.24 * s), "gunmetal", bevel=.06)
        g.add(g.plate(L((188, 154, .2), (240, 152, .1), (247, 138, .2), (262, 136, .2), (280, 156, .2), (280, 170, .1), (188, 170, .1)), .16, 1.26 * s), "steel", bevel=.05)
        for u, v, r in ((165, 154, .17), (135, 126, .15), (188, 126, .15), (408, 134, .28), (408, 112, .14), (432, 111, .12), (260, 143, .3)):
            rivet(g, X(u), Z(v), s, 1.21 if u != 260 else 1.33, r, "steel")
        # Grooved cocking button on both sides.
        button = g.lathe([(-.2, .5), (.25, .5), (.3, .8), (.45, .8), (.48, .68), (.6, .66), (.62, .5), (.74, .48), (.76, .3), (.86, .24)], (X(478), 1.2 * s, Z(63)), 22, (0, 0, 90 * s))
        g.add(button, "phosphate", "bolt", bevel=0)
    g.add(lower, "phosphate", bevel=.08)
    # Flared collar, barrel.
    g.add(g.lathe([(X(512), 1.22), (X(526), 1.0), (X(536), 1.02), (X(560), 1.22), (X(567), 1.2), (X(569), 1.08)], (0, 0, 8.45), 28), "gunmetal", bevel=0)
    g.add(g.pipe([(X(560), .48), (X(664), .48), (X(667), .42)], .24, (0, 0, 8.45), 22, depth=2), "gunmetal", bevel=0)
    g.add(g.lathe([(X(660) - 1.4, .23), (X(660) - 1.3, .23)], (0, 0, 8.45), 12), "void", bevel=0)
    # Sights.
    front = g.plate(L((484, 40), (487, 16, .1), (510, 16, .1), (513, 40)), 1.15)
    g.cut(front, g.box((X(498), 0, SIGHT), (3, .72, 1.1)))
    g.add(front, "phosphate", bevel=.05)
    g.add(g.lathe([(0, .13), (SIGHT - Z(36), .08)], (X(498), 0, Z(36)), 10, (0, -90, 0)), "steel", "sight", bevel=0)
    rear = g.plate(L((138, 42), (141, 13, .1), (160, 9, .1), (164, 42)), 1.2)
    g.cut(rear, g.box((X(150), 0, SIGHT + .2), (3, .32, .8)))
    g.add(rear, "phosphate", bevel=.05)
    # Trigger and guard.
    g.add(g.bar(L((168, 240), (182, 252, .5), (244, 252, 1), (275, 218, 1), (268, 184, .8), (252, 171)), .8, .2), "phosphate", bevel=.05)
    g.add(g.bar(L((198, 170), (194, 196, .6), (200, 220, .6), (212, 235)), .55, .36), "steel", "trigger", bevel=.09)


def wire(g):
    # Bent wire stock: over the top, down in front of the muzzle and back up.
    side = L((38, 78), (36, 44, .5), (60, 25, .5), (560, 27, .8), (591, 52, .7), (593, 160, .7), (616, 188, .8), (643, 166, .7), (652, 70, .5), (640, 48, .5), (627, 62, .4), (627, 160))
    for s in (-1, 1):
        g.add(g.bar(side, .44, .44, 1.12 * s, step=.45), "gunmetal", bevel=.13)
        g.add(g.plate(L((78, 17, .2), (118, 17, .2), (118, 34, .2), (78, 34, .2)), .72, 1.12 * s), "gunmetal", bevel=.18)
        g.add(g.lathe([(0, .74), (.34, .74), (.42, .62)], (X(36), 1.28 * s, Z(84)), 22, (0, 0, 90 * s)), "steel", bevel=0)
        rivet(g, X(36), Z(84), s, 1.68, .24, "gunmetal")
    for u, v in ((616, 186), (640, 50)):
        g.add(g.rod((X(u), -1.2, Z(v)), (X(u), 1.2, Z(v)), .22, 14), "gunmetal", bevel=0)
    g.add(g.rod((X(36), -1.3, Z(84)), (X(36), 1.3, Z(84)), .6, 20), "steel", bevel=.04)
    g.add(g.plate(L((36, 72), (62, 60), (62, 106), (40, 104, .3)), 1.5), "gunmetal", bevel=.1)


def grip(g):
    side = g.plate(L((28, 174, .1), (169, 174, .1), (169, 238, .3), (148, 250, .7), (136, 278, .8), (139, 393, .1), (20, 393, .2), (23, 335, 1), (45, 275, 1.2), (56, 228, 1), (48, 198, .8), (28, 186, .2)), 5)
    body = g.meet(side, g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2, w, 3.2, 28) for v, a, b, w in
                                ((170, 10, 180, 1.36), (215, 20, 180, 1.4), (260, 28, 164, 1.45), (320, 14, 146, 1.6), (396, 12, 146, 1.66))], "z"))
    for s in (-1, 1):
        for u in (60, 74, 88, 102):
            g.cut(body, g.plate(L((u - 3, 288, .1), (u + 3, 288, .1), (u, 378, .1), (u - 6, 378, .1)), .3, 1.62 * s))
    g.add(body, "padauk", bevel=.1)
    for u in (68, 119):
        g.add(g.box((X(u), 0, Z(397)), (.5, 1.2, .9)), "phosphate", bevel=.08)


def magazine(g):
    rear = smooth([(303, 150), (308, 210), (325, 275), (348, 335), (378, 396)], 3)
    face = smooth([(377, 140), (384, 200), (400, 262), (418, 312), (442, 360)], 3)
    line = lambda a, b, i=0, j=None: L(*between(rear[i:j], face[i:j], a, b))
    g.add(g.plate(line(0, 1), 1.75), "pewter", "magazine", bevel=.18)
    for s in (-1, 1):
        g.add(g.plate(line(.12, .2, 2, -1), .14, .87 * s), "pewter", "magazine", bevel=.05)
        g.add(g.plate(line(.62, .7, 2, -2), .14, .87 * s), "pewter", "magazine", bevel=.05)
    g.add(g.plate(line(-.03, 1.03, -2), 1.95), "gunmetal", "magazine", bevel=.08)

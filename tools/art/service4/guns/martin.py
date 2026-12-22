"""Martin. Heavy polymer pistol with a boxy laser unit under the frame.

Proportions follow public side views of the real USP .45: 20 cm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, rivet, smooth

SIGHT = 9
EYE = -38
D = Plan(428, 48, 29.5, bore=7.54, muzzle=-1)
X, Z, P, L = D.x, D.z, D.p, D.path
BONES = dict(bolt=(0, 0, 7.54), magazine=(-2, 0, 0), trigger=(3.8, 0, 4), sight=(0, 0, 9), support_l=(3, 0, 0),
             muzzle=(15.2, 0, 7.54))
FAR = 30


def build(g):
    slide(g)
    frame(g)
    grip(g)
    laser(g)


def slide(g):
    side = g.plate(L((12, 19, .15), (548, 19, .1), (573, 102), (42, 102, .1), (8, 88, .1), (8, 32, .15)), 5)
    body = g.meet(side, g.extrude(across([(1.0, Z(18)), (1.42, Z(37)), (1.46, Z(44)), (1.46, Z(103))]), -FAR, FAR, "x"))
    for s in (-1, 1):
        g.cut(body, g.plate(L((-5, 38), (316, 38, .3), (328, 50, .3), (328, 65, .3), (316, 77, .3), (-5, 77)), .2, 1.5 * s))
        for i in range(8):
            u = 424 + i * 17
            g.cut(body, g.plate(L((u, 44), (u + 5, 44), (u + 17, 95), (u + 12, 95)), .2, 1.46 * s))
    g.cut(body, g.box((X(278), -.75, Z(30)), (3.05, 2.2, 1.6)))
    g.cut(body, g.lathe([(X(330), .78), (FAR, .78)], (0, 0, 7.54), 28))
    g.cut(body, g.box((X(566), 0, Z(66)), (1.1, .8, 2.4)))
    g.add(body, "gunmetal", "bolt", bevel=.055)
    # Barrel: chamber block in the port, long threaded muzzle.
    g.add(g.meet(g.box((X(278), 0, Z(40)), (3.0, 1.9, 1.75)), g.lathe([(-5, 1.02), (20, 1.02)], (0, 0, 7.54), 28)), "worn", bevel=.05)
    tube = g.pipe([(X(240), .7), (X(-4), .7), (X(-5), .64)] + [(X(-5) + .14 * i + d, r) for i in range(3) for d, r in ((.03, .64), (.07, .72), (.11, .64))]
                  + [(X(-21), .64)], .47, (0, 0, 7.54), 28, depth=3)
    g.add(tube, "gunmetal", bevel=0)
    g.add(g.lathe([(X(60), .46), (X(58), .46)], (0, 0, 7.54), 16), "void", bevel=0)
    hammer = g.plate(L((556, 98), (552, 44, .3), (562, 30, .3), (574, 36, .3), (576, 48, .3), (566, 58, .4), (570, 98)), .66)
    g.add(hammer, "black", bevel=.07)
    front = g.plate(L((32, 22), (36, 8, .05), (46, 5, .04), (54, 5, .04), (59, 22)), .36)
    g.add(front, "black", "bolt", bevel=.03)
    rear = g.plate(L((490, 24), (500, 5, .05), (522, 5, .05), (528, 24)), 2.1)
    g.cut(rear, g.box((X(510), 0, SIGHT), (3, .44, .7)))
    g.add(rear, "black", "bolt", bevel=.03)
    for u, y in ((55, 0), (524, .56), (524, -.56)):
        g.add(g.lathe([(0, .1), (.12, .1)], (X(u) - .1, y, SIGHT - .32), 10), "tritium", "bolt", bevel=0)


def frame(g):
    front = [(396, 243), (386, 230, .2), (376, 222, .2), (354, 219, .8), (317, 228, 1), (222, 229, .5), (207, 219, .5), (198, 198, .8), (186, 146, .6), (170, 137, .4),
             (22, 136, .4), (10, 124, .2), (10, 95)]
    contour = L((42, 104), (573, 102), (586, 140, .3), (552, 154, .8), (532, 172, .8), (527, 200, .8), (540, 243), *front)
    body = g.plate(contour, 2.86)
    window = L((205, 150, .3), (214, 143, .3), (352, 141, .5), (366, 158, .5), (366, 188, .7), (354, 206, .5), (320, 218, .6), (278, 216, .8), (222, 219, .3), (211, 208, .4))
    g.cut(body, g.plate(window, 6))
    for s in (-1, 1):
        g.cut(body, g.plate(L((160, 140), (190, 140), (372, 140), (372, 250), (160, 250)), .9, 1.5 * s))
        g.cut(body, g.plate(L((44, 116, .1), (222, 116, .1), (222, 126, .1), (44, 126, .1)), .3, 1.43 * s))
        g.cut(body, g.plate(L((248, 104), (252, 104), (254, 138), (250, 138)), .12, 1.43 * s))
    g.add(g.join(body, straps(g)), "polymer", bevel=.08)
    g.add(g.bar(L((300, 138), (320, 162, 1), (314, 192, .8), (281, 209)), .82, .36), "polymer", "trigger", bevel=.1)
    release = g.plate(L((268, 106, .3), (416, 104, .1), (418, 126, .2), (350, 128, .3), (322, 133, .3), (276, 133, .5), (266, 118, .4)), .22, 1.5)
    g.cut(release, *[g.box((X(350 + i * 10), 1.62, Z(116)), (.1, .12, .55)) for i in range(7)])
    g.add(release, "black", bevel=.05)
    g.pin(X(282), Z(117), 1, 1.6, .28, "gunmetal")
    g.pin(X(282), Z(117), -1, 1.43, .28, "gunmetal")
    for s in (-1, 1):
        lever = g.plate(L((456, 112, .2), (490, 108, .4), (516, 101, .3), (536, 100, .5), (546, 114, .4), (536, 128, .4), (500, 126, .4), (462, 125, .2)), .28, 1.54 * s)
        g.add(lever, "black", bevel=.07)
        g.pin(X(530), Z(113), s, 1.66, .26, "gunmetal", slot=True)
        rivet(g, X(553), Z(110), s, 1.43, .1, "signal")
        rivet(g, X(553), Z(119), s, 1.43, .1, "white")
        g.add(g.plate(L((358, 208, .2), (378, 196, .2), (384, 214, .2), (372, 222, .2)), .3, 1.4 * s), "black", bevel=.06)


def straps(g):
    """Grip body, squared at the top where it runs into the frame."""
    rows = [(205, 384, 527), (236, 392, 539), (262, 402, 550), (300, 411, 563), (340, 421, 577), (372, 427, 588), (402, 429, 590)]
    body = g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(a) - X(b)) / 2, w, k, 32)
                   for (v, a, b), w, k in zip(rows, (1.43, 1.44, 1.5, 1.56, 1.58, 1.58, 1.56), (16, 12, 7, 5, 4.4, 4.2, 4.2))], "z")
    # Ribs on the front and back straps.
    cuts = []
    for i in range(11):
        v = 246 + i * 11
        cuts += [g.box((X(395 + (v - 240) * .27) + .02, 0, Z(v)), (.16, 1.5, .12)), g.box((X(543 + (v - 243) * .36) - .02, 0, Z(v)), (.2, 1.5, .12))]
    g.cut(body, *cuts)
    g.cut(body, g.box((X(500), 0, Z(400)), (3.2, 1.9, 5), (0, 14, 0)))
    return body


def grip(g):
    for s in (-1, 1):
        field = g.plate(L((392, 150, .3), (436, 148, .8), (476, 168, .8), (502, 200, .8), (532, 262, .8), (562, 366, .4), (552, 386, .3), (452, 386, .3), (444, 317, .4),
                          (422, 233, .5)), .5, 1.55 * s)
        g.meet(field, g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(a) - X(b)) / 2, w, 4.2, 32) for v, a, b, w in
                              ((140, 350, 560, 1.52), (200, 372, 540, 1.52), (236, 390, 542, 1.52), (300, 409, 565, 1.63), (372, 425, 590, 1.65), (402, 427, 592, 1.62))], "z"))
        g.add(field, "pebble", bevel=.04, segments=1)
    g.add(g.box((X(505), 0, Z(300)), (3.0, 1.6, 7), (0, 14, 0)), "gunmetal", "magazine", bevel=.15)
    g.add(g.plate(L((430, 403), (566, 403), (566, 420, .2), (426, 437, .2), (408, 433, .2), (411, 424, .2), (426, 418, .3)), 2.95), "polymer", "magazine", bevel=.12)


def laser(g):
    # Boxed aiming unit: main case, rear switch housing, dial and front lenses.
    case = g.plate(L((8, 139, .2), (180, 139, .2), (192, 200, .3), (170, 262, .3), (166, 302, .2), (8, 302, .2), (4, 290), (4, 262, .3), (8, 240)), 3.1)
    for s in (-1, 1):
        for i in range(9):
            g.cut(case, g.plate(L((16 + i * 16, 262), (23 + i * 16, 262), (23 + i * 16, 296), (16 + i * 16, 296)), .24, 1.55 * s))
        g.cut(case, g.plate(L((10, 252), (176, 252), (176, 255), (10, 255)), .14, 1.55 * s))
    g.add(case, "phosphate", bevel=.12)
    g.add(g.plate(L((160, 226, .3), (236, 226, .3), (240, 286, .3), (160, 290, .3)), 2.5), "phosphate", bevel=.12)
    for s in (-1, 1):
        dial = g.lathe([(0, 1.25), (.12, 1.25), (.2, 1.12), (.2, .8), (.34, .74), (.34, .3), (.2, .24)], (X(116), 1.5 * s, Z(200)), 28, (0, 0, 90 * s))
        g.add(dial, "phosphate", bevel=0)
        for u, v, r in ((32, 156, .24), (46, 182, .3), (158, 160, .24), (204, 250, .34), (24, 236, .2)):
            g.pin(X(u), Z(v), s, 1.52 if u < 170 else 1.22, r, "gunmetal", slot=r > .25)
    lens = g.pipe([(X(10), .95), (X(-14), .95), (X(-17), .86)], .7, (0, .25, Z(218)), 24, depth=.45)
    g.add(lens, "gunmetal", bevel=.04)
    g.add(g.lathe([(X(-8), .68), (X(-9.5), .68)], (0, .25, Z(218)), 20), "glass", bevel=0)
    g.add(g.lathe([(X(10), .34), (X(-15), .34), (X(-16), .28)], (0, 0, Z(108)), 16), "gunmetal", bevel=0)
    g.add(g.lathe([(X(-16), .17), (X(-17), .17)], (0, 0, Z(108)), 12), "signal", bevel=0)

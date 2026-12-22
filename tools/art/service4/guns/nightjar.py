"""Nightjar. Semi-automatic shotgun: ghost ring sights, side shell holder, ribbed fore end, tube stock with cheek rest.

Proportions follow public side views of the real M4 Super 90: 1.01 m long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, limb, rivet, smooth

D = Plan(815, 100, 26.6, bore=9.8)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(18)
EYE = -14
BONES = dict(bolt=(0, 0, 9.8), magazine=(18, 0, 6), trigger=(5.6, 0, 4), sight=(0, 0, SIGHT), support_l=(34, 0, 6), muzzle=(70.1, 0, 9.8),
             round=(19.5, 0, Z(178)))
FAR = 90


def build(g):
    stock(g)
    receiver(g)
    grip(g)
    front(g)
    sights(g)
    shells(g)


def stock(g):
    def tube(a, b, r0, r1, finish):
        g.add(g.rod((X(a[0]), 0, Z(a[1])), (X(b[0]), 0, Z(b[1])), r0, 24, r1), finish, bevel=.07)
    tube((805, 172), (505, 243), .92, .92, "gunmetal")
    tube((524, 238), (110, 337), 1.28, 1.36, "polymer")
    rest = g.plate(L((157, 178, .3), (584, 129, .2), (598, 142, .2), (560, 172, .5), (440, 226, .8), (392, 238, .4), (366, 276, .6), (322, 302, 1), (220, 302, 1.6), (172, 262, 1.4)), 2.7)
    for s in (-1, 1):
        g.cut(rest, g.plate(L((372, 222, .4), (410, 218, .5), (416, 238, .5), (400, 262, .5), (372, 262, .4)), .24, 1.35 * s))
    g.add(rest, "ash", bevel=.4, segments=3)
    frame = g.plate(L((92, 184, .2), (158, 184, .1), (158, 204, .2), (150, 300, .2), (228, 312), (196, 378, 1.5), (158, 404, 1), (140, 478, .4), (92, 498, .2)), 2.5)
    g.cut(frame, g.plate(L((120, 216, .2), (133, 216, .2), (133, 302, .2), (120, 302, .2)), 5), g.plate(L((139, 216, .2), (152, 216, .2), (150, 302, .2), (139, 302, .2)), 5),
          g.rod((X(137), -3, Z(411)), (X(137), 3, Z(411)), .36, 16))
    g.add(frame, "ash", bevel=.2)
    pad = g.plate(L((10, 204, .5), (58, 186, .3), (96, 186), (96, 500), (42, 518, .4), (26, 508, .4)), 3.9)
    for i in range(14):
        g.cut(pad, g.box((X(14 + i * .9), 0, Z(214 + i * 21)), (.5, 3.2, .26)))
    g.add(pad, "rubber", bevel=.3, segments=3)


def receiver(g):
    shape = across([(.72, Z(60)), (1.25, Z(66)), (1.62, Z(86)), (1.7, Z(110)), (1.7, Z(235))])
    body = g.meet(g.plate(L((784, 199, .2), (806, 132, .4), (880, 94, .8), (950, 62, .6), (1465, 62), (1465, 226, .2), (1190, 222, .3), (1170, 199, .2)), 6), g.extrude(shape, -FAR, FAR, "x"),
                  g.extrude([(X(780), -1.2, .5), (X(940), -1.75, 1), (X(1500), -1.75), (X(1500), 1.75), (X(940), 1.75, 1), (X(780), 1.2, .5)], 0, 30, "z"))
    g.cut(body, g.plate(L((1226, 74, .2), (1436, 74, .2), (1436, 122, .2), (1226, 122, .2)), 1.2, -1.75), g.plate(L((1074, 103, .3), (1230, 103), (1230, 120), (1074, 120, .3)), .8, -1.75))
    for s in (-1, 1):
        g.cut(body, g.plate(L((960, 150, .1), (1460, 150, .1), (1460, 153, .1), (960, 153, .1)), .1, 1.7 * s))
        for u, v, r in ((1152, 166, .22), (1394, 166, .3), (884, 180, .24)):
            rivet(g, X(u), Z(v), s, 1.69, r, "steel")
    g.add(body, "ash", bevel=.12)
    g.add(g.lathe([(X(1215), 1.1), (X(1440), 1.1)], (0, -.42, 9.8), 24), "steel", "bolt", bevel=0)
    g.add(g.loft([g.pill(-1.4, X(1392), Z(100), .3, .3, 2.4, 16), g.pill(-2.6, X(1390), Z(100), .32, .32, 2.4, 16), g.pill(-3.1, X(1390), Z(100), .5, .5, 2.4, 16), g.pill(-3.4, X(1390), Z(100), .36, .36, 2.4, 16)], "y"), "steel", "bolt", bevel=0)
    g.add(g.rail(X(1105), X(1465), Z(36) - 9.8, axis=9.8, height=.95), "phosphate", bevel=.03, segments=1)
    g.add(g.box((X(1330), 0, Z(224)), (8.5, 1.8, .3)), "steel", bevel=.06)


def grip(g):
    rows = [(204, 772, 908, 1.5, 4), (236, 752, 922, 1.55, 3.4), (268, 770, 920, 1.6, 3), (300, 783, 902, 1.6, 2.8), (350, 762, 884, 1.62, 2.8), (400, 738, 866, 1.66, 2.8), (440, 716, 850, 1.7, 2.8), (470, 703, 852, 1.7, 2.9), (492, 716, 866, 1.6, 3), (508, 800, 868, 1.2, 3)]
    body = g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2, w, p, 32) for v, a, b, w, p in rows], "z")
    for i in range(13):
        v = 296 + i * 12.5
        for s in (-1, 1):
            g.cut(body, g.box((X(835 - i * 5), 1.62 * s + .06 * s * i / 12, Z(v)), (3.4, .22, .13), (0, -6, 0)))
    horn = g.plate(L((704, 262, .3), (712, 232, .8), (760, 204, .5), (840, 204), (840, 262), (780, 292), (766, 266, .6), (724, 262, .2)), 2.3)
    g.add(body, "polymer", bevel=.05, segments=1)
    g.add(horn, "polymer", bevel=.35, segments=3)
    g.add(g.plate(L((860, 199), (1180, 199), (1120, 224, .5), (1090, 226), (950, 226, .3), (955, 290, .3), (914, 300, .5), (870, 270)), 2.5), "polymer", bevel=.18)
    g.add(g.bar(L((925, 268), (958, 293, .4), (1030, 291, .9), (1072, 268, .8), (1096, 232, .6), (1150, 210)), 1.6, .3), "polymer", bevel=.09)
    g.add(g.bar(L((966, 214), (960, 244, .6), (968, 266, .5), (982, 282)), .8, .42), "steel", "trigger", bevel=.09)
    g.pin(X(935), Z(222), 1, 1.2, .4, "steel")
    g.pin(X(935), Z(222), -1, 1.2, .4, "steel")


def front(g):
    g.add(g.pipe([(X(1455), 1.42), (X(1640), 1.2), (X(1780), 1.05), (X(2676), 1.02), (X(2680), .96)], .84, (0, 0, 9.8), 32, depth=4), "gunmetal", bevel=0)
    g.add(g.lathe([(X(2680) - 3.9, .83), (X(2680) - 3.8, .83)], (0, 0, 9.8), 18), "void", bevel=0)
    low = Z(178)
    tube = [(X(1980), 1.18), (X(2570), 1.18)]
    g.add(g.lathe(tube, (0, 0, low), 30), "gunmetal", bevel=0)
    cap = g.lathe([(X(2566), 1.36), (X(2572), 1.46), (X(2618), 1.46), (X(2624), 1.3), (X(2632), 1.42), (X(2672), 1.42), (X(2690), 1.12), (X(2694), .7)], (0, 0, low), 28)
    for i in range(12):
        g.cut(cap, g.move(g.box((X(2652), 0, 1.45), (1.3, .22, .2)), (0, 0, low), (i * 30, 0, 0)))
    g.add(cap, "steel", bevel=.03, segments=1)
    clamp = g.plate(L((2530, 116), (2632, 116), (2624, 140, .2), (2612, 150), (2612, 200), (2572, 200), (2572, 150), (2545, 134, .2)), 1.5)
    g.add(clamp, "gunmetal", bevel=.09)
    guard = limb(g, D, [(1458, 104, 236, 1.8, 3.2), (1480, 100, 239, 2.02, 3), (1700, 98, 240, 2.1, 2.9), (1880, 100, 238, 2.05, 2.9), (1975, 102, 232, 1.9, 3), (1987, 106, 228, 1.75, 3)], step=1.2)
    for i in range(18):
        for s in (-1, 1):
            g.cut(guard, g.box((X(1586 + i * 16.5), 2.1 * s, Z(185)), (.26, .42, 3.3)))
    g.cut(guard, g.lathe([(X(1400), 1.45), (X(1640), 1.24), (X(2100), 1.1)], (0, 0, 9.8), 28))
    g.add(guard, "ash", bevel=.05, segments=1)
    band = limb(g, D, [(1984, 126, 226, 1.45, 3), (2040, 126, 224, 1.4, 3), (2046, 122, 228, 1.55, 3), (2060, 122, 228, 1.55, 3)], step=3)
    g.add(band, "steel", bevel=.06)
    g.add(g.plate(L((2042, 222), (2054, 222), (2052, 246, .2), (2042, 244, .2)), .5), "steel", bevel=.06)


def sights(g):
    # Ghost ring between tall wings.
    base = g.plate(L((950, 66), (955, 38, .4), (985, 26, .3), (1030, 30, .3), (1086, 33, .2), (1096, 66)), 2.2)
    g.add(base, "ash", bevel=.1)
    for s in (-1, 1):
        wing = g.plate(L((952, 60), (956, 36, .5), (978, 4, .4), (1006, 4, .4), (1030, 28, .6), (1050, 60)), .36, 1.12 * s)
        g.add(wing, "ash", bevel=.1)
        g.pin(X(992), Z(34), s, 1.28, .4, "steel", slot=True)
    ring = g.pipe([(X(986), .62), (X(996), .62)], .42, (0, 0, SIGHT), 26, depth=5)
    g.add(ring, "phosphate", bevel=.04, segments=1)
    g.add(g.box((X(991), 0, (SIGHT + Z(34)) / 2 - .35), (.36, .7, SIGHT - Z(34))), "phosphate", bevel=.04)
    g.add(g.plate(L((2538, 78), (2550, 58, .2), (2624, 58, .2), (2642, 78)), 1.5), "phosphate", bevel=.07)
    for s in (-1, 1):
        g.add(g.plate(L((2556, 62), (2566, 16, .3), (2600, 14, .3), (2618, 40, .2), (2622, 62)), .24, .62 * s), "phosphate", bevel=.06)
    g.add(g.box((X(2586), 0, (SIGHT + Z(62)) / 2), (.4, .24, SIGHT - Z(62))), "steel", "sight", bevel=.03)
    g.add(g.lathe([(0, .1), (.08, .1)], (X(2586) - .24, 0, SIGHT - .25), 10), "white", "sight", bevel=0)


def shells(g):
    # Six spare shells in a carrier on the left side.
    plate = g.plate(L((1166, 72, .3), (1444, 72, .3), (1444, 214, .3), (1166, 214, .3)), .3, 1.86)
    g.add(plate, "polymer", bevel=.08)
    band = g.plate(L((1172, 112, .2), (1438, 112, .2), (1438, 172, .2), (1172, 172, .2)), 1.5, 2.6)
    places = [1196 + i * 43.6 for i in range(6)]
    g.cut(band, *[g.rod((X(u), 2.98, Z(230)), (X(u), 2.98, Z(60)), 1.0 * .82, 18) for u in places])
    g.add(band, "polymer", bevel=.05, segments=1)
    for u in places:
        at = (X(u), 2.98, Z(224))
        shell(g, at, (0, -90, 0))
    # Loose shell behind the loading gate, for the reload.
    shell(g, (19.5 - 2.87, 0, Z(178)), bone="round")


def shell(g, base, turn=(0, 0, 0), bone="root"):
    g.add(g.lathe([(.0, .72), (.08, .86), (.2, .86), (.24, .79), (1.5, .79)], base, 18, turn), "brass", bone, bevel=0)
    g.add(g.lathe([(1.45, .78), (5.6, .78), (5.75, .68), (5.75, .3), (5.62, .2)], base, 18, turn), "hull", bone, bevel=0)

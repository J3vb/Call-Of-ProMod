"""Dipper. Small stamped submachine gun: magazine in the grip, round sight ears, ribbed fore end, folded stock.

Proportions follow public side views of the real Mini-Uzi: 36 cm folded. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, knob, rivet, smooth

D = Plan(255, 107, 18.7, bore=8.7)
X, Z, P, L = D.x, D.z, D.p, D.path
SIGHT = Z(26)
EYE = -26
BONES = dict(bolt=(0, 0, 8.7), magazine=(0, 0, 0), trigger=(4, 0, 4), sight=(0, 0, SIGHT), support_l=(12, 0, 6), muzzle=(23, 0, 8.7))
FAR = 40


def build(g):
    receiver(g)
    sights(g)
    lower(g)
    front(g)
    stock(g)


def receiver(g):
    shape = across([(.85, Z(47)), (1.3, Z(52)), (1.52, Z(64)), (1.58, Z(76)), (1.58, Z(131))])
    body = g.meet(g.plate(L((42, 60, .2), (122, 58, .1), (214, 54, .5), (246, 48, .8), (418, 48, .5), (440, 55, .3), (562, 60, .1), (562, 131), (42, 131, .2)), 5), g.extrude(shape, -FAR, FAR, "x"))
    g.cut(body, g.plate(L((212, 60, .2), (306, 60, .2), (306, 102, .2), (212, 102, .2)), 1.1, -1.75))
    g.cut(body, g.box((X(372), 0, Z(48)), (6.6, .62, 1.0)))
    g.add(body, "soot", bevel=.09)
    g.add(g.rod((X(200), -.55, Z(82)), (X(320), -.55, Z(82)), .95, 20), "steel", "bolt", bevel=0)
    # Pressed grooves run along both sides, longer on the left.
    for s, spans in ((1, ((222, 386, 86), (222, 386, 102), (222, 386, 118), (72, 168, 86))), (-1, ((322, 378, 89), (322, 378, 109), (72, 146, 115)))):
        for a, b, v in spans:
            g.add(g.lathe([(X(a), .04), (X(a) + .25, .24), (X(b) - .25, .24), (X(b), .04)], (0, 1.55 * s, Z(v)), 12), "soot", bevel=0)
    # Top cover seam and the knurled cocking knob.
    g.add(g.plate(L((126, 59), (128, 53, .2), (160, 52, .2), (164, 58)), 1.6), "phosphate", bevel=.07)
    g.add(g.rod((X(378), 0, Z(52)), (X(378), 0, Z(40)), .55, 18), "steel", "bolt", bevel=0)
    # A wide slot through the knob keeps the line of sight free.
    for part in (knob(g, (X(378), 0, Z(43)), .95, 1.35, teeth=20), g.lathe([(0, .88), (.12, .8)], (X(378), 0, Z(43) + 1.35), 20, (0, -90, 0))):
        g.cut(part, g.box((X(378), 0, SIGHT + .6), (4, .9, 2.0)))
        g.add(part, "phosphate", "bolt", bevel=0)
    for s in (-1, 1):
        for u, v in ((58, 122), (540, 120), (398, 96)):
            rivet(g, X(u), Z(v), s, 1.57, .18, "steel")


def sights(g):
    for u, w, r in ((86, .34, 36), (524, .34, 27)):
        base = g.plate(L((u - r, 62), (u - r + 2, 54, .1), (u + r - 2, 54, .1), (u + r, 62)), 2.6)
        g.add(base, "phosphate", bevel=.06)
        for s in (-1, 1):
            arc = smooth([(u - r, 60), (u - r + 1, 36), (u - r * .62, 16), (u, 6), (u + r * .62, 16), (u + r - 1, 36), (u + r, 60)], 3)
            ear = g.plate(L(*arc), w, 1.08 * s)
            g.add(ear, "soot", bevel=.08)
            g.add(g.lathe([(0, .82), (.14, .82), (.2, .7), (.2, .3), (.1, .24)], (X(u), 1.22 * s, Z(34)), 22, (0, 0, 90 * s)), "steel", bevel=0)
    leaf = g.box((X(88), 0, Z(40) + .12), (.3, 1.5, 2.14))
    g.cut(leaf, g.lathe([(-20, .2), (20, .2)], (0, 0, SIGHT), 20))
    g.add(leaf, "steel", bevel=.05)
    g.add(g.lathe([(0, .3), (.4, .2), (SIGHT - Z(56), .1)], (X(524), 0, Z(56)), 12, (0, -90, 0)), "steel", "sight", bevel=0)


def lower(g):
    frame = g.plate(L((170, 128), (398, 128), (398, 163, .2), (300, 168, .2), (172, 168, .3)), 2.7)
    for s in (-1, 1):
        g.cut(frame, g.plate(L((212, 134, .3), (384, 134, .3), (384, 146, .3), (212, 158, .3)), .16, 1.35 * s))
        g.pin(X(188), Z(148), s, 1.3, .42, "worn")
        g.pin(X(371), Z(142), s, 1.3, .3, "steel")
        g.add(g.plate(L((232, 138, .1), (262, 138, .1), (262, 146, .1), (232, 146, .1)), .34, 1.36 * s), "steel", bevel=.07)
    g.add(frame, "phosphate", bevel=.1)
    rows = [(166, 182, 298, 1.3, 5), (185, 200, 297, 1.32, 4), (215, 205, 297, 1.38, 3.6), (245, 200, 297, 1.44, 3.4), (285, 192, 297, 1.5, 3.4), (322, 194, 298, 1.5, 3.6), (338, 206, 300, 1.46, 3.8), (347, 222, 302, 1.36, 4)]
    shape = lambda k: g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2 + k / 3, w + k, p, 28) for v, a, b, w, p in rows], "z")
    g.add(shape(0), "polymer", bevel=.08)
    for s in (-1, 1):
        panel = g.plate(L((232, 240, .3), (268, 216, .3), (268, 330, .3), (228, 330, .3)), 1.2, 1.45 * s)
        panel = g.meet(panel, shape(.09))
        for i in range(12):
            g.cut(panel, g.box((X(248), 1.55 * s, Z(224 + i * 9)), (3, .5, .2)))
        g.add(panel, "polymer", bevel=0)
        for v in (243, 295):
            g.pin(X(216), Z(v), s, 1.36, .26, "worn", slot=True)
    for i in range(9):
        g.add(g.box((X(196), 0, Z(262 + i * 8)), (.5, 1.7, .16)), "polymer", bevel=.05, segments=1)
    g.add(g.plate(L((184, 182, .2), (206, 184), (206, 240), (194, 246, .3), (185, 232, .4)), 1.2), "steel", bevel=.12)
    g.add(g.plate(L((230, 330), (290, 330), (291, 434), (230, 434)), 2.0), "phosphate", "magazine", bevel=.14)
    g.add(g.plate(L((227, 429, .1), (294, 429, .1), (294, 438, .1), (227, 438, .1)), 2.25), "phosphate", "magazine", bevel=.07)
    for s in (-1, 1):
        for u in (246, 270):
            g.add(g.plate(L((u - 5, 345), (u + 5, 345), (u + 5, 358, .2), (u - 5, 358, .2)), .12, 1.0 * s), "phosphate", "magazine", bevel=.05)
    g.add(g.bar(L((300, 168), (302, 213, .4), (340, 235, .5), (376, 235, .6), (397, 214, .6), (397, 160)), 1.2, .24), "phosphate", bevel=.07)
    g.add(g.bar(L((330, 164), (326, 190, .7), (334, 208, .6), (348, 217)), .75, .4), "steel", "trigger", bevel=.09)


def front(g):
    # Fore end lofted with its grooves in place.
    outer = [(1.3, Z(80)), (1.72, Z(90)), (1.86, Z(110)), (1.84, Z(140)), (1.5, Z(158)), (1.2, Z(163))]
    inner = [(1.18, Z(83)), (1.58, Z(92)), (1.72, Z(110)), (1.70, Z(139)), (1.38, Z(155.5)), (1.1, Z(160))]
    stations = [(402, outer)]
    for i in range(13):
        u = 411 + i * 9
        stations += [(u, outer), (u + .7, inner), (u + 3.6, inner), (u + 4.3, outer)]
    nose = [(w * .93, max(z, Z(148))) for w, z in outer[:3]] + [(1.72, Z(134)), (1.4, Z(145)), (1.1, Z(149))]
    stations += [(526, outer), (553, [(w * .97, z if i < 4 else z + .35) for i, (w, z) in enumerate(outer)]), (561, nose)]
    guard = g.loft([(X(u), across(p)) for u, p in stations])
    g.add(guard, "polymer", bevel=0)
    for s in (-1, 1):
        for u in (440, 508):
            g.add(g.lathe([(0, .5), (.14, .5), (.2, .4)], (X(u), 1.74 * s, Z(143)), 18, (0, 0, 90 * s)), "polymer", bevel=0)
            g.pin(X(u), Z(143), s, 1.9, .28, "worn", slot=True)
    g.add(g.lathe([(X(556), 1.3), (X(568), 1.3)], (0, 0, 8.7), 26), "steel", bevel=.04)
    g.add(knob(g, (X(568), 0, 8.7), 1.56, 2.3, (0, 90, 0), 30, .05), "phosphate", bevel=0)
    g.add(g.lathe([(X(566), 1.3), (X(568), 1.45), (X(611), 1.45), (X(615), 1.25)], (0, 0, 8.7), 26), "phosphate", bevel=0)
    g.add(g.plate(L((556, 72), (570, 72), (570, 54, .1), (564, 54, .1), (562, 64), (556, 64)), .9), "phosphate", bevel=.05)
    g.add(g.pipe([(X(600), .74), (X(683), .74), (X(685), .66)], .42, (0, 0, 8.7), 24, depth=2.4), "soot", bevel=0)
    g.add(g.lathe([(X(685) - 2.3, .41), (X(685) - 2.2, .41)], (0, 0, 8.7), 12), "void", bevel=0)


def stock(g):
    # Hinge drum at the back, strut along the right side, butt hanging in front of the hand.
    g.add(g.rod((X(27), -1.35, Z(60)), (X(27), -1.35, Z(130)), .5, 18), "steel", bevel=.08)
    for a, b in ((62, 74), (80, 110), (116, 128)):
        g.add(g.rod((X(27), -1.35, Z(a)), (X(27), -1.35, Z(b)), .74, 22), "soot", bevel=.07)
    g.add(g.lathe([(-.16, .42), (0, .5), (.16, .42)], (X(27), -1.35, Z(138)), 16, (0, 0, 90)), "steel", bevel=0)
    for v in (68, 122):
        g.add(g.box((X(38), -1.0, Z(v)), (1.2, 1.3, .55)), "soot", bevel=.08)
    g.add(g.plate(L((24, 80, .2), (68, 80, .2), (68, 110, .2), (24, 110, .2)), .5, -1.98), "soot", bevel=.09)
    strut = g.bar(L((60, 95), (165, 94, 2), (252, 140, 2.5), (494, 180)), .42, .92, -1.98)
    g.add(strut, "soot", bevel=.1)
    butt = g.plate(L((474, 186, .2), (490, 166, .3), (512, 190, .4), (512, 350, .3), (501, 373, .2), (494, 372, .1), (494, 212, .6)), 2.9, -.55)
    g.add(butt, "soot", bevel=.12)

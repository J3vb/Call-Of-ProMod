"""Swift. Compact roller-delayed submachine gun: slim body, ring front sight, sliding stock.

Proportions follow public side views of the real MP5 A3: 66 cm with the stock out. No marks or logos.
The bore sits at Z 10 so the trigger meets the shared hand pose. Sight line at Z 15.2.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import Plan, across, between, rivet, smooth

SIGHT = 15.2
EYE = -14
BONES = dict(bolt=(0, 0, 10), magazine=(13, 0, 4), trigger=(5, 0, 4), sight=(0, 0, 15.2), support_l=(22, 0, 6.5),
             muzzle=(37.3, 0, 10), handle=(24.38, 2.2, 13.56))
D = Plan(425, 98, 14.6, bore=10)
X, Z, P, L = D.x, D.z, D.p, D.path
FAR = 60


def build(g):
    stock(g)
    receiver(g)
    lower(g)
    front(g)
    sights(g)
    magazine(g)


def stock(g):
    # Two rails, the end cap and a curved ribbed butt.
    for s in (-1, 1):
        rail = g.plate(L((52, 100, .3), (640, 100), (640, 122), (52, 122, .3)), .42, 1.62 * s)
        g.cut(rail, g.plate(L((70, 108), (630, 108), (630, 114), (70, 114)), .16, 1.86 * s))
        g.add(rail, "moss", bevel=.07)
    butt = g.plate(L((38, 70, .5), (62, 76, .5), (70, 100, .8), (68, 128, .8), (52, 160, 1), (44, 236, .5), (30, 246, .3),
                     (8, 240, .4), (5, 160), (14, 78, .4)), 8)
    g.meet(butt, g.loft([g.pill(Z(v), X(38), 0, 4, w, 5, 28) for v, w in
                         ((68, 1.5), (80, 1.95), (125, 2.05), (160, 1.8), (235, 1.65), (250, 1.45))], "z"))
    g.cut(butt, *[g.box((P(6 + max(0, 125 - v) * .1, v)[0], 0, Z(v)), (.36, 6, .3)) for v in range(92, 236, 12)])
    g.add(butt, "polymer", bevel=.09)
    cap = g.plate(L((308, 58, .6), (322, 47, .4), (380, 47), (380, 156, .2), (322, 156, .7), (308, 130, .5)), 8)
    g.meet(cap, g.extrude(across([(.9, Z(46)), (1.4, Z(56)), (1.86, Z(80)), (1.92, Z(100)), (1.92, Z(128)), (1.6, Z(157))]), -FAR, FAR, "x"))
    g.add(cap, "moss", bevel=.12)
    for s in (-1, 1):
        g.pin(X(354), Z(142), s, 1.75, .32, "worn")
    g.add(g.lathe([(0, .55), (.5, .55), (.6, .45)], (X(308), 0, Z(90)), 20, (0, 0, 180)), "worn", bevel=.04)
    hook = g.plate(L((292, 118, .3), (314, 118), (314, 150, .2), (296, 150, .3)), .5, 1.2)
    g.cut(hook, g.plate(L((298, 124, .2), (310, 124, .2), (310, 144, .2), (300, 144, .2)), 2, 1.2))
    g.add(hook, "worn", bevel=.07)
    # Release lever under the cap.
    g.add(g.plate(L((318, 154), (352, 154), (346, 168, .3), (322, 166, .3)), 1.6), "moss", bevel=.08)


def receiver(g):
    shape = across([(.55, Z(48)), (1.05, Z(52)), (1.45, Z(62)), (1.6, Z(76)), (1.6, Z(94)), (1.42, Z(97)), (1.42, Z(112)),
                    (1.6, Z(115)), (1.6, Z(126)), (1.3, Z(130))])
    body = g.meet(g.plate(L((376, 48), (657, 48, .2), (657, 128, .2), (376, 128)), 8), g.extrude(shape, -FAR, FAR, "x"))
    g.cut(body, g.plate(L((552, 62, .2), (606, 62, .2), (606, 89, .2), (552, 89, .2)), 1.7, -1.8))
    for s in (-1, 1):
        # Pressed dimple and stiffening line.
        g.cut(body, g.plate(L((400, 70, .3), (530, 70, .3), (530, 78, .3), (400, 78, .3)), .12, 1.6 * s))
    g.add(body, "moss", bevel=.07)
    g.add(g.lathe([(X(540), .95), (X(620), .95)], (0, -.25, Z(76)), 24), "worn", "bolt", bevel=0)
    g.add(g.box((X(566), -1.12, Z(74)), (.5, .3, .5)), "worn", "bolt", bevel=.06)
    # Raised collars where the receiver takes the cocking tube.
    for u, r in ((598, 1.72), (646, 1.78)):
        hoop = g.meet(g.lathe([(X(u) - .55, r - .12), (X(u) - .4, r), (X(u) + .4, r), (X(u) + .55, r - .12)], (0, 0, Z(70)), 28), g.box((X(u), 0, Z(70) + 1.15), (3, 5, 1.4)))
        g.add(hoop, "moss", bevel=.06)
    # Weld line pads on top, the claw rail bumps.
    for u in (470, 625):
        for s in (-1, 1):
            g.add(g.box((X(u), 1.0 * s, Z(53)), (1.5, .5, .5), (-38 * s, 0, 0)), "moss", bevel=.1)


def lower(g):
    well = g.plate(L((572, 122), (642, 120, .2), (644, 188, .1), (580, 192, .1), (572, 160)), 2.9)
    g.cut(well, g.box((X(613), 0, Z(180)), (3.0, 1.95, 7)))
    for s in (-1, 1):
        g.cut(well, g.plate(L((588, 134, .3), (630, 134, .3), (630, 176, .3), (588, 176, .3)), .12, 1.45 * s))
    g.add(well, "moss", bevel=.1)
    frame = g.plate(L((376, 124), (574, 124), (592, 130, .3), (590, 172, .3), (574, 194, .3), (478, 194, .4), (470, 212, .5),
                      (398, 206, .6), (376, 156, .4)), 2.98)
    g.add(frame, "moss", bevel=.16)
    # Plain raised panel around the selector.
    for s in (-1, 1):
        g.add(g.plate(L((392, 134, .4), (548, 134, .4), (548, 180, .5), (410, 180, .8)), .14, 1.5 * s), "moss", bevel=.05)
        lever = g.plate(L((456, 150, .4), (474, 148, .4), (500, 156, .3), (506, 164, .3), (498, 170, .3), (470, 172, .4), (456, 168, .4)), .3, 1.7 * s)
        g.add(lever, "moss", bevel=.09)
        g.pin(X(466), Z(160), s, 1.82, .4, "steel", slot=True)
        # Fire marks: a row of outlined cells, one red cell and one white. No lettering.
        cells = [(404 + i * 13, 140, 5, "signal") for i in range(8)] + [(526, 152, 6, "signal"), (524, 170, 6, "white")]
        for u, v, half, colour in cells:
            cell = g.plate(L((u - half, v), (u - half + 2, v - 3.2), (u + half - 2, v - 3.2), (u + half, v), (u + half - 2, v + 3.2), (u - half + 2, v + 3.2)), .06, 1.585 * s)
            g.cut(cell, g.plate(L((u - half + 2, v), (u - half + 3, v - 1.6), (u + half - 3, v - 1.6), (u + half - 2, v), (u + half - 3, v + 1.6), (u - half + 3, v + 1.6)), 1, 1.585 * s))
            g.add(cell, colour, bevel=0)
        # Stepped lock plates between the housing and the magazine well.
        g.add(g.plate(L((556, 126, .1), (590, 126, .3), (590, 176, .3), (576, 192, .3), (556, 184, .2), (562, 152, .3)), .18, 1.54 * s), "moss", bevel=.06)
        g.add(g.box((X(577), 1.66 * s, Z(152)), (.9, .22, .8)), "steel", bevel=.08)
        rivet(g, X(396), Z(148), s, 1.5, .24, "worn")
        rivet(g, X(580), Z(150), s, 1.44, .28, "worn")
    guard = g.bar(L((474, 196), (464, 232, .8), (486, 246, .6), (548, 243, .6), (566, 190)), 1.5, .34)
    g.add(guard, "polymer", bevel=.1)
    g.add(g.bar(L((487, 188), (499, 212, .9), (494, 228, .5), (482, 236)), .8, .4), "worn", "trigger", bevel=.1)
    g.add(g.plate(L((566, 188), (582, 188), (582, 206, .2), (570, 218, .3), (564, 214, .2)), 1.3), "worn", bevel=.09)
    # Grip: swept back, with a palm swell and a thumb rest.
    edges = [(186, 402, 478, 1.42), (205, 398, 470, 1.44), (228, 384, 458, 1.55), (255, 368, 449, 1.68), (282, 353, 438, 1.7),
             (305, 346, 428, 1.62), (322, 350, 420, 1.5)]
    grip = lambda grow: g.loft([g.pill(Z(v), (X(a) + X(b)) / 2, 0, (X(b) - X(a)) / 2 + grow / 3, w + grow, 2.8, 28)
                                for v, a, b, w in edges], "z")
    g.add(grip(0), "polymer", bevel=.12)


def front(g):
    # Cocking tube above, slim handguard below with shallow ribs.
    tube = g.lathe([(X(650), .7), (X(893), .7), (X(897), .6)], (0, 0, Z(58)), 28)
    g.cut(tube, g.plate(L((706, 50, .1), (800, 50, .1), (800, 57, .1), (706, 57, .1)), 1.4, .9))
    g.add(tube, "moss", bevel=.03)
    g.add(g.rod((X(781), .3, Z(54)), (X(781), 1.5, Z(49)), .28, 16), "worn", "handle", bevel=.03)
    g.add(g.loft([g.pill(y, X(781), Z(v), a, b, 2.4, 18) for y, v, a, b in
                  ((1.3, 50, .5, .4), (1.7, 48, .85, .5), (2.5, 45, .9, .5), (2.8, 44, .7, .36))], "y"), "polymer", "handle", bevel=.06)
    rows = [(652, 72, 140, 1.55), (668, 70, 147, 1.86), (700, 70, 147, 1.98), (780, 70, 142, 1.94), (850, 70, 130, 1.72),
            (886, 72, 121, 1.5), (892, 74, 117, 1.35)]
    guard = D.skin(g, rows, 3, 28)
    for s in (-1, 1):
        g.cut(guard, g.plate(L((640, 66), (900, 66), (900, 74), (640, 74)), .5, 2.0 * s))
    g.add(guard, "polymer", bevel=.1)
    for s in (-1, 1):
        g.pin(X(872), Z(84), s, 1.9, .26, "steel")
    # Barrel with three lugs, dark crown.
    g.add(g.lathe([(X(640), .74), (X(905), .74), (X(906), .62), (X(922), .62)], (0, 0, 10), 28), "moss", bevel=0)
    tip = g.pipe([(X(920), .7), (X(923), .76), (X(964), .76), (X(969), .68)], .46, (0, 0, 10), 28, depth=1.6)
    g.join(tip, *[g.move(g.box((X(944), 0, .74), (.8, .5, .42)), (0, 0, 10), (a, 0, 0)) for a in (0, 120, 240)])
    g.add(tip, "moss", bevel=.05)
    g.add(g.lathe([(X(944), .44), (X(946), .44)], (0, 0, 10), 14), "void", bevel=0)


def sights(g):
    # Ring front sight on a short tower that also ends the cocking tube.
    tower = g.plate(L((890, 48, .3), (895, 34, .2), (914, 34, .2), (918, 60, .3), (921, 84), (921, 110, .3), (912, 116, .2),
                      (892, 116, .2)), 5)
    g.meet(tower, g.extrude(across([(.55, 17), (.7, Z(44)), (.82, Z(58)), (.8, Z(74)), (1.0, Z(92)), (.98, Z(106)), (.6, Z(116))]),
                            -FAR, FAR, "x"))
    g.add(tower, "moss", bevel=.1)
    ring = g.pipe([(X(893), 1.36), (X(916), 1.36)], 1.1, (0, 0, SIGHT), 36, depth=8)
    g.add(ring, "moss", bevel=.06)
    g.add(g.lathe([(0, .26), (.3, .16), (SIGHT - 13.95, .1)], (X(905), 0, 13.95), 12, (0, -90, 0)), "black", "sight", bevel=0)
    # Rear drum: low base, tilted drum with four openings.
    g.add(g.plate(L((378, 52), (380, 42, .15), (452, 42, .15), (456, 52)), 3.1), "moss", bevel=.09)
    for s in (-1, 1):
        ear = g.plate(L((386, 46), (388, 16, .5), (398, 8, .4), (424, 8, .5), (438, 24, .5), (446, 46)), .34, 1.32 * s)
        g.add(ear, "moss", bevel=.09)
    drum = g.lathe([(-.75, .8), (-.6, .92), (.6, .92), (.75, .8)], (X(414), 0, 14.62), 28, (0, 62, 0))
    g.cut(drum, g.lathe([(-4, .24), (4, .24)], (X(414), 0, SIGHT), 18))
    g.cut(drum, g.box((X(414), 0, SIGHT + .75), (5, .34, .6)))
    g.add(drum, "worn", bevel=.04)
    g.pin(X(414), 14.4, -1, 1.5, .36, "worn", slot=True)


def magazine(g):
    rear = smooth([(594, 130), (595, 190), (608, 250), (638, 320), (677, 390)], 4)
    face = smooth([(634, 130), (635, 185), (646, 233), (674, 298), (716, 366)], 4)
    line = lambda a, b, i=0, j=None: L(*between(rear[i:j], face[i:j], a, b))
    g.add(g.plate(line(0, 1), 1.75), "phosphate", "magazine", bevel=.16)
    # Plain sides with one deep channel near the back edge.
    for a, b in ((.03, .2), (.34, .97)):
        g.add(g.plate(line(a, b, 4, -1), 1.95), "phosphate", "magazine", bevel=.1)
    g.add(g.plate(line(-.09, 1.09, -2), 2.05), "phosphate", "magazine", bevel=.09)

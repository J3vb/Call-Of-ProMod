"""Merlin. Bolt-action marksman rifle: thick olive stock, heavy barrel, folded bipod. The scope is a separate mesh."""

from solid import Sheet

S = Sheet([(0, -33.4), (25, -31), (335, -1.5), (440, 5), (560, 16), (930, 52), (1250, 81)], [(408, 7), (600, 7 - 192 / 10.94)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
BONES = {"muzzle": (81, 0, 7)}


def build(g):
    # Stock: side contour met with a top view, then heavily rounded.
    stock = g.plate(L((40, 432, .5), (270, 420, .4), (284, 432, 1), (306, 470, 1.6), (344, 455, 2), (424, 420, 1.5), (452, 414, .5), (928, 414, .3),
                      (934, 440, 1), (922, 468, .8), (640, 477, .8), (612, 469, .6), (440, 470, .5), (392, 480, 1), (377, 500, 1),
                      (378, 555, 1), (362, 580, .8), (312, 566, 1), (288, 558, .8), (182, 554, .3), (182, 582, .3), (40, 588, .4)), 9)
    g.meet(stock, g.extrude([(-30, -2.1, .8), (-12, -2.1, 3), (-3.5, -1.75, 3), (2, -2.35, 2), (8, -2.6, 3), (46, -2.75, 3), (53, -2.2, 1),
                             (53, 2.2, 1), (46, 2.75, 3), (8, 2.6, 3), (2, 2.35, 2), (-3.5, 1.75, 3), (-12, 2.1, 3), (-30, 2.1, .8)], -20, 20, "z"))
    g.cut(stock, g.lathe([(17, 1.3), (60, 1.3)], (0, 0, 7), 28))
    g.add(stock, "olive", bevel=.7, segments=4)
    pad = g.plate(L((18, 436, .5), (44, 432, .1), (44, 588, .1), (20, 586, .5)), 4.3)
    g.add(pad, "rubber", bevel=.35, segments=3)
    g.add(g.plate(L((40, 432, .1), (48, 432, .1), (48, 588, .1), (40, 588, .1)), 4.36), "black", bevel=.1)
    # Rubbery texture where the hands go.
    for s in (-1, 1):
        g.add(g.plate(L((330, 480, 1), (366, 486, .8), (368, 552, .8), (354, 566, .6), (318, 556, .8), (312, 500, 1)), .1, 1.83 * s), "stipple", bevel=.04)
        g.add(g.plate(L((650, 430, .8), (900, 428, .8), (898, 454, .8), (652, 460, .8)), .1, 2.70 * s), "stipple", bevel=.04)
    # Saddle cheek piece with two clamp screws a side.
    saddle = g.plate(L((78, 412, .5), (268, 402, .6), (276, 414, .4), (262, 470, .5), (250, 482, .5), (112, 500, .8), (98, 494, .4), (80, 430, .3)), 5.1)
    g.cut(saddle, g.plate(L((60, 436, .6), (300, 426, .6), (300, 520), (60, 520)), 4.18))
    g.add(saddle, "polymer", bevel=.32, segments=4)
    for s in (-1, 1):
        for u in (150, 184):
            g.add(g.plate(L((u - 5, 452, .4), (u + 5, 452, .4), (u + 5, 482, .4), (u - 5, 482, .4)), .1, 2.55 * s), "void", bevel=0)
            g.pin(X(u), Z(462), s, 2.58, .62, "satin", slot=True)
        g.pin(X(95), Z(556), s, 2.08, .45, "black")
        g.pin(X(890), Z(442), s, 2.72, .4, "black")
    # Barrelled action.
    action = g.lathe([(-1.6, 1.35), (-1.4, 1.62), (16.6, 1.62), (17.2, 1.75), (18.4, 1.75)], (0, 0, 7), 36)
    g.cut(action, g.box((8.7, RIGHT * 1.5, 7.55), (7.4, 1.9, 1.7)))
    g.add(action, "black", bevel=.05)
    barrel = g.lathe([(18.2, 1.62), (24, 1.55), (34, 1.32), (80.4, 1.12), (81, .95)], (0, 0, 7), 36)
    g.cut(barrel, g.lathe([(78, .42), (80.7, .42), (81.2, .75)], (0, 0, 7), 20))
    g.add(barrel, "black", bevel=.03)
    g.add(g.lathe([(78, .4), (78.1, .4)], (0, 0, 7), 14), "void", bevel=0)
    # Scope rail, same height and place as on the older rifle.
    g.add(g.box((11.6, 0, 8.7), (17.0, 1.7, .7)), "black", bevel=.1)
    g.add(g.rail(3.1, 20.1, 2.27, width=2.1, height=.75), "black", bevel=0)
    # Bolt with a swept handle on the right.
    g.add(g.lathe([(-4.4, .7), (-4.2, 1.0), (-3.0, 1.12), (-1.7, 1.2), (-1.5, 1.2)], (0, 0, 7), 28), "black", "bolt", bevel=0)
    g.add(g.lathe([(-1.6, 1.0), (13, 1.0)], (0, 0, 7), 28), "satin", "bolt", bevel=0)
    arm = g.rod((.3, RIGHT * 1.0, 7.0), (1.0, RIGHT * 3.7, 5.5), .5, 18, .38)
    g.join(arm, g.rod((1.0, RIGHT * 3.65, 5.55), (.7, RIGHT * 4.7, 4.3), .38, 18, .42))
    g.add(arm, "black", "bolt", bevel=0)
    g.add(g.lathe([(-1.0, .3), (-.8, .62), (-.3, .88), (.3, .9), (.75, .68), (.95, .3)], (.6, RIGHT * 5.1, 3.8), 24, (0, 50, -90)), "black", "bolt", bevel=0)
    # Bottom metal, guard, trigger, hinged floor plate.
    g.add(g.box((8.9, 0, 1.35), (14.0, 2.3, .45)), "black", bevel=.12)
    g.add(g.bar([(1.8, 1.5), (2.0, .3, .5), (3.0, -1.0, .8), (5.9, -1.0, .8), (7.1, .3, .6), (7.6, 1.5)], 1.35, .26), "black", bevel=.07)
    g.add(g.bar([(4.7, 2.2), (4.9, 1.2, .4), (4.55, .4, .4), (4.9, -.4)], .8, .32), "worn", "trigger", bevel=.07)
    g.add(g.box((11.6, 0, 1.12), (6.4, 1.9, .4)), "black", "magazine", bevel=.1)
    # Bipod, folded forward along the barrel.
    g.add(g.box((43.0, 0, 1.25), (3.4, 3.0, 1.0)), "black", bevel=.2)
    g.add(g.rod((43.2, -2.0, 1.0), (43.2, 2.0, 1.0), .5, 18), "black", bevel=.05)
    for s in (-1, 1):
        a, b = (43.6, 1.35 * s, .9), (66.0, 1.75 * s, 3.3)
        at = lambda t: tuple(p + (q - p) * t for p, q in zip(a, b))
        g.add(g.rod(at(0), at(.62), .58, 18), "black", bevel=.04)
        g.add(g.rod(at(.60), at(.66), .72, 18), "black", bevel=.05)
        g.add(g.rod(at(.62), at(.95), .38, 14), "worn", bevel=0)
        g.add(g.rod(at(.93), at(1.02), .62, 16, .7), "rubber", bevel=.08)
        spring = [g.rod(at(.10 + i * .035), at(.122 + i * .035), .2, 10) for i in range(11)]
        for coil in spring:
            g.add(g.move(coil, (0, .2 * s, .82)), "worn", bevel=0)

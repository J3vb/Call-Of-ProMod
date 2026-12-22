"""Shrike. Very short carbine: black polymer fore-end, under-folding stock, curved orange magazine."""

from math import cos, radians, sin

from solid import Sheet, curve, ring

BONES = {"muzzle": (41.3, 0, 7)}
S = Sheet([(0, 41.3 - 1253 / 18.4), (1253, 41.3)], [(403, 12), (493, 7), (840, 7 - 347 / 18.4)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1


def build(g):
    # Stamped receiver with trunnions and rivets.
    body = g.plate(L((418, 474, .1), (884, 474, .1), (884, 538, .2), (782, 540), (660, 546), (430, 546, .3), (418, 530, .2)), 3.2)
    for s in (-1, 1):
        g.cut(body, g.plate(L((668, 508, .3), (742, 508, .3), (742, 528, .3), (668, 528, .3)), .16, 1.6 * s))
    g.add(body, "steel", bevel=.09)
    for u, v in ((436, 500), (450, 526), (470, 500), (792, 490), (812, 516), (840, 490), (862, 520), (560, 534), (640, 534)):
        for s in (-1, 1):
            g.pin(X(u), Z(v), s, 1.6, .2, "steel")
    # Pressed dust cover: a smooth arch, one stiffening bead and the port on the right.
    def arch(grow=0):
        return [(-1.52 - grow, 7.6), (-1.52 - grow, 9.0)] + [((1.38 + grow) * cos(radians(a)), 9.25 + (1.48 + grow) * sin(radians(a)))
                for a in range(170, 5, -10)] + [(1.52 + grow, 9.0), (1.52 + grow, 7.6)]
    cover = g.plate(L((420, 478), (423, 462, .8), (446, 428, 1.1), (470, 417, 1), (690, 417), (690, 478)), 8)
    g.meet(cover, g.extrude(arch(), -30, 40, "x"))
    g.cut(cover, g.plate(L((566, 474), (584, 453, .3), (700, 453), (700, 480), (566, 480)), 1.6, RIGHT * 1.6))
    g.add(cover, "steel", bevel=.07, segments=3)
    bead = g.plate(L((548, 478), (548, 400), (556, 400), (556, 478)), 8)
    g.meet(bead, g.extrude(arch(.09), -30, 40, "x"))
    g.add(bead, "steel", bevel=.07, segments=3)
    g.add(g.box((X(436), 0, Z(438)), (.5, 1.1, .8), (0, 48, 0)), "steel", bevel=.08)
    for i in range(3):
        g.add(g.box((X(433.5 + i * 3.6), 0, Z(441 - i * 5)), (.62, .9, .1), (0, 48, 0)), "worn", bevel=.02)
    # Bolt carrier with its handle.
    g.add(g.rod((X(585), -.35, Z(462)), (X(745), -.35, Z(462)), .92, 20), "worn", "bolt", bevel=0)
    handle = g.rod((X(712), RIGHT * .8, Z(464)), (X(716), RIGHT * 3.1, Z(456)), .34, 16, .42)
    g.join(handle, g.lathe([(-.3, .0), (-.25, .25), (0, .46), (.3, .46), (.5, .25), (.52, 0)], (X(716), RIGHT * 3.1, Z(456)), 16, (0, 0, -90)))
    g.add(handle, "worn", "bolt", bevel=0)
    g.add(g.box((X(714), RIGHT * 1.2, Z(464)), (1.5, .9, .8)), "worn", "bolt", bevel=.12)
    # Hinged top cover block and rear sight.
    block = g.plate(L((684, 426), (700, 418, .2), (842, 420, .3), (884, 432, .2), (884, 478), (684, 478)), 2.9)
    g.cut(block, g.box((X(760), RIGHT * 1.5, Z(464)), (X(835) - X(690), 1.2, 1.0)))
    g.add(block, "steel", bevel=.2, segments=3)
    base = g.plate(L((672, 428), (690, 410, .2), (724, 410, .2), (744, 428)), 1.9)
    g.add(base, "steel", bevel=.07)
    for s in (-1, 1):
        dome = [(676, 426), (683, 416, .4)] + [(706 + 15 * cos(radians(a)), 409 - 15 * sin(radians(a))) for a in range(160, 15, -12)] + [(730, 416, .4), (738, 426)]
        g.add(g.plate(L(*dome), .3, 1.05 * s), "steel", bevel=.06)
        g.pin(X(706), Z(410), s, 1.2, .16, "worn")
    leaf = g.box((X(700), 0, 11.45), (.3, 1.7, 1.1))
    g.cut(leaf, g.box((X(700), 0, 12), (1, .42, .8)))
    g.add(leaf, "black", bevel=.03)
    # Safety lever and its pivot.
    lever = g.plate(L((508, 486, .3), (536, 484, .3), (560, 496, .3), (646, 516, .2), (648, 526, .2), (556, 512, .3), (520, 512, .4),
                      (506, 500, .3)), .16, RIGHT * 1.72)
    g.join(lever, g.plate(L((628, 512), (650, 516), (648, 528), (626, 524)), .4, RIGHT * 1.84))
    g.add(lever, "worn", bevel=.04)
    g.pin(X(522), Z(498), RIGHT, 1.78, .34, "steel")
    # Fore-end: two moulded polymer halves, slotted above, with a deep swell in front of the magazine.
    upper = g.plate(L((884, 422, .5), (1062, 425, .6), (1066, 466), (884, 466)), 8)
    g.meet(upper, g.extrude([(-1.75, 8), (-1.8, 9.3, .9), (-.9, 10.8, .9), (.9, 10.8, .9), (1.8, 9.3, .9), (1.75, 8)], 0, 60, "x"))
    g.soften(upper, .25, 2200, .11)
    for s in (-1, 1):
        for u in (930, 1010):
            g.cut(upper, g.plate(L((u - 24, 443, .15), (u + 24, 443, .15), (u + 24, 451, .15), (u - 24, 451, .15)), 1.4, 1.9 * s))
    g.add(upper, "polymer")
    lower = g.plate(L((862, 470, .1), (1070, 470, .1), (1070, 522, .5), (1000, 532, 3), (950, 541, 3), (898, 566, .9), (872, 566, .7), (862, 548, .3)), 8)
    g.meet(lower, g.extrude([(-1.3, 1.6, .6), (-2.0, 3.6, 1.2), (-2.2, 6.0, 1), (-1.8, 8.4, .3), (1.8, 8.4, .3), (2.2, 6.0, 1), (2.0, 3.6, 1.2),
                             (1.3, 1.6, .6)], 0, 60, "x"))
    g.soften(lower, .38, 3600, .13)
    for s in (-1, 1):
        g.cut(lower, g.plate(L((890, 474, .2), (1040, 474, .5), (1022, 492, .5), (906, 492, .5)), .7, 2.25 * s))
    g.add(lower, "polymer")
    g.add(g.lathe([(X(864) - .3, 2.0), (X(872), 2.0)], (0, 0, 6.8), 28), "steel", bevel=.06)
    # Gas block, front sight, muzzle booster.
    g.add(g.plate(L((1064, 440, .1), (1086, 440, .1), (1116, 468, .3), (1118, 506, .2), (1070, 510, .2)), 2.1), "steel", bevel=.14)
    g.add(g.plate(L((1080, 450), (1086, 420, .2), (1110, 420, .2), (1116, 474)), 1.5), "steel", bevel=.1)
    for s in (-1, 1):
        ear = g.extrude([(s * (.95 * cos(radians(a))), 12.15 + .95 * sin(radians(a))) for a in range(-75, 60, 15)] +
                        [(s * (.70 * cos(radians(a))), 12.15 + .70 * sin(radians(a))) for a in range(45, -90, -15)],
                        X(1087), X(1109), "x")
        g.add(ear, "steel", bevel=.04)
    g.add(g.rod((X(1098), 0, 10.7), (X(1098), 0, 12), .15, 12, .11), "black", bevel=0)
    g.add(g.lathe([(X(860), .85), (X(1130), .85)], (0, 0, 7), 28), "steel", bevel=0)
    booster = g.lathe([(X(1120), .95), (X(1124), 1.18), (X(1168), 1.18), (X(1172), 1.06), (X(1200), 1.06), (X(1207), .72), (X(1218), .72),
                       (X(1253), 1.18)], (0, 0, 7), 32)
    g.cut(booster, g.lathe([(X(1214), .4), (X(1254), 1.02)], (0, 0, 7), 28))
    for a, b in ring(4, 1.2, turn=.5):
        g.cut(booster, g.box((X(1253), a, 7 + b), (1.0, .5, .5)))
    g.add(booster, "black", bevel=.05)
    g.add(g.lathe([(X(1213), .42), (X(1215), .42)], (0, 0, 7), 16), "void", bevel=0)
    # Grip.
    grip = g.plate(L((446, 540), (538, 540), (533, 584, .4), (512, 632, .8), (494, 692, .5), (484, 716, .4), (428, 704, .4), (424, 688, .3),
                     (446, 612, 1)), 6)
    lean = [(540, 492, 2.6, 1.35), (600, 484, 2.4, 1.42), (660, 468, 2.3, 1.5), (720, 456, 2.4, 1.55)]
    g.meet(grip, g.loft([g.pill(Z(v), X(u), 0, a, b, 3.2, 36) for v, u, a, b in lean], "z"))
    for s in (-1, 1):
        g.cut(grip, g.plate(L((462, 586, .25), (514, 586, .25), (482, 692, .3), (438, 684, .3)), .5, 1.72 * s))
    g.join(grip, g.rod((X(486), -.9, Z(702)), (X(486), .9, Z(702)), .6, 20))
    g.add(g.soften(grip, .17, 3200, .1), "polymer")
    g.add(g.bar(L((538, 544), (538, 600, 1.1), (645, 600, .5), (646, 546)), 1.5, .22), "steel", bevel=.04)
    g.add(g.plate(L((636, 546), (656, 546), (656, 584, .2), (646, 604, .1), (638, 584)), 1.1), "worn", bevel=.08)
    g.add(g.bar(L((566, 540), (574, 558, .5), (568, 572, .5), (580, 588)), .75, .3), "worn", "trigger", bevel=.07)
    # Magazine: one even curve, two long side ribs and a notched front rail.
    front = curve([(784, 520), (786, 552), (798, 612), (824, 690), (862, 768)])
    back = curve([(666, 520), (668, 560), (684, 650), (710, 730), (740, 790), (772, 836)])
    g.add(g.plate(L(*front, *back[::-1]), 2.25), "bakelite", "magazine", bevel=.22, segments=4)

    def strip(a, b, width):
        pair = lambda t: [tuple(p + (q - p) * t for p, q in zip(back[round(i * (len(back) - 1) / 24)], front[round(i * (len(front) - 1) / 24)])) for i in range(3, 24)]
        return g.plate(L(*pair(b), *pair(a)[::-1]), width)
    g.add(strip(.80, 1.025, 2.5), "bakelite", "magazine", bevel=.1, segments=3)
    g.add(strip(.10, .19, 2.42), "bakelite", "magazine", bevel=.07, segments=3)
    foot = g.plate(L((770, 830), (860, 762), (868, 772, .1), (776, 844, .1)), 2.55)
    g.add(foot, "black", "magazine", bevel=.07)
    # Under-folding stock, open: two pressed struts and a curved shoulder loop.
    for s in (-1, 1):
        strut = g.plate(L((432, 488, .4), (462, 494, .5), (460, 522, .5), (400, 526, .2), (72, 545, .2), (70, 524, .2), (400, 498, .2)), .5, 1.86 * s)
        for a, b in ((110, 236), (262, 386)):
            mid = lambda u: 534.5 - (u - 72) * .068
            g.cut(strut, g.plate(L((a, mid(a) - 5, .2), (b, mid(b) - 6, .2), (b, mid(b) + 6, .2), (a, mid(a) + 5, .2)), .3, 2.12 * s))
        g.add(strut, "steel", bevel=.12, segments=3)
        wheel = g.lathe([(-.15, .95), (.2, .95), (.3, .82), (.3, .5), (.2, .45), (.2, .3), (.34, .28), (.36, 0)], (X(446), 1.95 * s, Z(508)), 30, (0, 0, 90 * s))
        g.add(wheel, "steel", bevel=.03)
        line = curve([(60, 498), (70, 520), (77, 552), (74, 600), (62, 650), (56, 672)])
        g.add(g.bar(L(*line), .62, .95, 1.75 * s), "steel", bevel=.2, segments=3)
    for u, v in ((62, 502), (58, 668)):
        g.add(g.rod((X(u), -1.7, Z(v)), (X(u), 1.7, Z(v)), .42, 18), "steel", bevel=.08)
    for u, v in ((74, 533), (330, 510)):
        g.add(g.rod((X(u), -1.9, Z(v)), (X(u), 1.9, Z(v)), .28, 14), "steel", bevel=0)

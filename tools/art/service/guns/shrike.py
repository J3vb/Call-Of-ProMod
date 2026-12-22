"""Shrike. Very short carbine: black polymer fore-end, under-folding stock, curved orange magazine."""

from math import cos, radians, sin

from solid import Sheet, ring

BONES = {"muzzle": (41.3, 0, 7)}
S = Sheet([(0, 41.3 - 1253 / 18.4), (1253, 41.3)], [(403, 12), (493, 7), (840, 7 - 347 / 18.4)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1


def build(g):
    # Stamped receiver with trunnions and rivets.
    body = g.plate(L((418, 474, .1), (884, 474, .1), (884, 538, .2), (782, 540), (660, 546), (430, 546, .3), (418, 530, .2)), 3.2)
    for s in (-1, 1):
        g.cut(body, g.plate(L((668, 508, .3), (742, 508, .3), (742, 528, .3), (668, 528, .3)), .16, 1.6 * s))
    g.add(body, "blued", bevel=.09)
    for u, v in ((436, 500), (450, 526), (470, 500), (792, 490), (812, 516), (840, 490), (862, 520), (560, 534), (640, 534)):
        for s in (-1, 1):
            g.pin(X(u), Z(v), s, 1.6, .2, "blued")
    # Pressed dust cover with stiffening ribs; the port opens on the right.
    arch = [(-1.5, 7.6), (-1.5, 9.3, .9), (-.8, 10.75, .6), (.8, 10.75, .6), (1.5, 9.3, .9), (1.5, 7.6)]
    cover = g.plate(L((420, 478), (428, 452, .4), (452, 428, .6), (690, 424), (690, 478)), 8)
    g.meet(cover, g.extrude(arch, -30, 40, "x"))
    g.cut(cover, g.box(((X(590) + X(700)) / 2, RIGHT * 1.5, Z(462)), (X(700) - X(590), 1.6, 1.15)))
    g.add(cover, "blued", bevel=.06)
    for u in (480, 520, 560):
        rib = g.plate(L((u, 478), (u + 3, 424), (u + 15, 424), (u + 18, 478)), 8)
        g.meet(rib, g.extrude([(a * 1.05, 7.7 + (b - 7.6) * 1.03, *r) for a, b, *r in arch], -30, 40, "x"))
        g.add(rib, "blued", bevel=.05)
    # Bolt carrier with its handle.
    g.add(g.rod((X(585), -.35, Z(462)), (X(745), -.35, Z(462)), .92, 20), "worn", "bolt", bevel=0)
    handle = g.rod((X(712), RIGHT * .8, Z(464)), (X(716), RIGHT * 3.1, Z(456)), .34, 16, .42)
    g.join(handle, g.lathe([(-.3, .0), (-.25, .25), (0, .46), (.3, .46), (.5, .25), (.52, 0)], (X(716), RIGHT * 3.1, Z(456)), 16, (0, 0, -90)))
    g.add(handle, "worn", "bolt", bevel=0)
    g.add(g.box((X(714), RIGHT * 1.2, Z(464)), (1.5, .9, .8)), "worn", "bolt", bevel=.12)
    # Hinged top cover block and rear sight.
    block = g.plate(L((684, 426), (700, 418, .2), (842, 420, .3), (884, 432, .2), (884, 478), (684, 478)), 2.9)
    g.cut(block, g.box((X(760), RIGHT * 1.5, Z(464)), (X(835) - X(690), 1.2, 1.0)))
    g.add(block, "blued", bevel=.2, segments=3)
    base = g.plate(L((672, 428), (690, 410, .2), (724, 410, .2), (744, 428)), 1.9)
    g.add(base, "blued", bevel=.07)
    for s in (-1, 1):
        g.add(g.plate(L((674, 424), (690, 394, .5), (712, 394, .5), (738, 424)), .28, 1.05 * s), "blued", bevel=.06)
    leaf = g.box((X(700), 0, 11.45), (.3, 1.7, 1.1))
    g.cut(leaf, g.box((X(700), 0, 12), (1, .42, .8)))
    g.add(leaf, "black", bevel=.03)
    # Safety lever and its pivot.
    lever = g.plate(L((508, 486, .3), (536, 484, .3), (560, 496, .3), (646, 516, .2), (648, 526, .2), (556, 512, .3), (520, 512, .4),
                      (506, 500, .3)), .16, RIGHT * 1.72)
    g.join(lever, g.plate(L((628, 512), (650, 516), (648, 528), (626, 524)), .4, RIGHT * 1.84))
    g.add(lever, "worn", bevel=.04)
    g.pin(X(522), Z(498), RIGHT, 1.78, .34, "blued")
    # Fore-end: two polymer halves with vents and a finger swell.
    upper = g.plate(L((888, 424, .4), (1066, 426, .4), (1068, 466), (888, 466)), 8)
    g.meet(upper, g.extrude([(-1.75, 8), (-1.75, 9.2, .6), (-.9, 10.8, .7), (.9, 10.8, .7), (1.75, 9.2, .6), (1.75, 8)], 0, 60, "x"))
    for u in (912, 954, 996, 1038):
        g.cut(upper, g.extrude([(*P(u - 13, 444), .2), (*P(u + 13, 444), .2), (*P(u + 13, 455), .2), (*P(u - 13, 455), .2)], -3, 3, "y"))
    g.add(upper, "polymer", bevel=.08)
    lower = g.plate(L((864, 470, .1), (1070, 470, .1), (1070, 530, .3), (1040, 540, .5), (884, 548, .4), (864, 542, .2)), 8)
    g.meet(lower, g.extrude([(-1.5, 3), (-2.15, 5.0, .8), (-2.15, 7.4, .5), (-1.8, 8.4, .2), (1.8, 8.4, .2), (2.15, 7.4, .5), (2.15, 5.0, .8),
                             (1.5, 3)], 0, 60, "x"))
    for s in (-1, 1):
        g.cut(lower, g.plate(L((884, 484, .2), (1030, 484, .4), (1016, 500, .4), (884, 500, .2)), .6, 2.25 * s))
        for i in range(6):
            g.cut(lower, g.plate(L((900 + i * 24, 510), (908 + i * 24, 510), (908 + i * 24, 556), (900 + i * 24, 556)), .22, 2.12 * s))
    g.add(lower, "polymer", bevel=.12)
    g.add(g.lathe([(X(864) - .3, 2.0), (X(872), 2.0)], (0, 0, 6.8), 28), "blued", bevel=.06)
    # Gas block, front sight, muzzle booster.
    g.add(g.plate(L((1064, 440, .1), (1086, 440, .1), (1116, 468, .3), (1118, 506, .2), (1070, 510, .2)), 2.1), "blued", bevel=.14)
    g.add(g.plate(L((1080, 450), (1086, 420, .2), (1110, 420, .2), (1116, 474)), 1.5), "blued", bevel=.1)
    for s in (-1, 1):
        ear = g.extrude([(s * (.95 * cos(radians(a))), 12.15 + .95 * sin(radians(a))) for a in range(-75, 60, 15)] +
                        [(s * (.70 * cos(radians(a))), 12.15 + .70 * sin(radians(a))) for a in range(45, -90, -15)],
                        X(1087), X(1109), "x")
        g.add(ear, "blued", bevel=.04)
    g.add(g.rod((X(1098), 0, 10.7), (X(1098), 0, 12), .15, 12, .11), "black", bevel=0)
    g.add(g.lathe([(X(860), .85), (X(1130), .85)], (0, 0, 7), 28), "blued", bevel=0)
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
    g.add(grip, "polymer", bevel=.07)
    for s in (-1, 1):
        field = g.plate(L((464, 590, .2), (512, 590, .2), (482, 686, .2), (440, 680, .2)), 2, 2.2 * s)
        g.meet(field, g.loft([g.pill(Z(v), X(u), 0, a + .04, b + .05, 3.2, 36) for v, u, a, b in lean], "z"))
        g.add(field, "pebble", bevel=.03)
    g.add(g.bar(L((538, 544), (538, 582, .4), (552, 599, .5), (644, 599, .2), (646, 546)), 1.5, .22), "blued", bevel=.04)
    g.add(g.plate(L((636, 546), (656, 546), (656, 584, .2), (646, 604, .1), (638, 584)), 1.1), "worn", bevel=.08)
    g.add(g.bar(L((566, 540), (574, 558, .5), (568, 572, .5), (580, 588)), .75, .3), "worn", "trigger", bevel=.07)
    # Magazine with a ribbed front spine.
    front = L((782, 520), (784, 552), (798, 612), (824, 690), (862, 768))
    back = L((772, 836), (740, 790), (710, 730), (684, 650), (668, 560), (666, 520))
    g.add(g.plate(front + back, 2.3), "bakelite", "magazine", bevel=.2, segments=3)
    line = [(784, 552), (798, 612), (824, 690), (862, 768)]
    spine = L(*line) + L(*[(u - 26, v + 6) for u, v in reversed(line)])
    g.add(g.plate(spine, 2.52), "bakelite", "magazine", bevel=.08)
    for i in range(9):
        t = i / 8 * 2.86 + .08
        k = min(2, int(t))
        (a, b), (c, d) = line[k], line[k + 1]
        u, v = a + (c - a) * (t - k), b + (d - b) * (t - k)
        g.add(g.box((X(u - 9), 0, Z(v + 2)), (1.0, 2.72, .24), (0, 14 + t * 5, 0)), "bakelite", "magazine", bevel=.05)
    foot = g.plate(L((770, 830), (860, 762), (868, 772, .1), (776, 844, .1)), 2.55)
    g.add(foot, "bakelite", "magazine", bevel=.07)
    # Under-folding stock, open: two struts and a hinged butt plate.
    for s in (-1, 1):
        g.add(g.plate(L((436, 492, .3), (462, 500, .4), (458, 520, .4), (400, 522, .2), (76, 542, .2), (72, 524, .2), (400, 500, .2)), .42, 1.86 * s),
              "blued", bevel=.1)
        g.add(g.lathe([(-.15, .82), (.2, .82), (.28, .7)], (X(446), 1.9 * s, Z(508)), 24, (0, 0, 90 * s)), "blued", bevel=0)
    plate = g.plate(L((62, 500, .3), (80, 508, .3), (84, 560, 1), (66, 660, .4), (52, 666, .3), (48, 640, .5), (64, 560, 1), (56, 510, .2)), 4.3)
    g.cut(plate, g.plate(L((40, 548), (95, 548), (90, 636, .3), (40, 636, .3)), 2.5))
    g.add(plate, "blued", bevel=.12)
    for u, v in ((74, 533), (330, 510)):
        g.add(g.rod((X(u), -1.9, Z(v)), (X(u), 1.9, Z(v)), .28, 14), "blued", bevel=0)

"""Harrier. Large gas-operated pistol with a fixed ribbed barrel and a chrome finish.

Proportions follow public side views of the real Desert Eagle: 27 cm long, 15.8 cm tall. No marks or logos.
"""

SIGHT = 9
EYE = -38
BONES = {"bolt": (0, 0, 6), "magazine": (-2, 0, -5), "sight": (0, 0, 9), "support_l": (2, 2, -1),
         "muzzle": (19.75, 0, 6.42)}
SCALE = 45.5  # drawing units per centimetre


def P(u, v, r=0):
    """Side drawing (muzzle left, v down) to gun space. The sights sit at Z 9."""
    p = 20.5 - (u - 12) / SCALE, 9 - (v - 8) / SCALE
    return (*p, r) if r else p


def L(*points):
    return [P(*p) for p in points]


def across(points):
    """Cross-section from (half width, v) pairs, top to bottom."""
    right = [(w, P(0, v)[1]) for w, v in points]
    return right + [(-w, z) for w, z in reversed(right)]


def build(g):
    far = 30
    X = lambda u: P(u, 0)[0]
    Z = lambda v: P(0, v)[1]
    # Fixed barrel: ribbed block in front, round barrel behind.
    side = g.plate(L((12, 46), (528, 46), (548, 60, .5), (566, 100, .5), (590, 127), (150, 127), (150, 227),
                     (48, 227, .1), (30, 212, .3), (13, 158)), 8)
    block = g.meet(side, g.extrude(across([(.62, 40), (.62, 56), (1.16, 63), (1.34, 126), (1.36, 156), (1.6, 164), (1.6, 212), (1.42, 230)]),
                                   -far, far, "x"))
    for u in (170, 468):
        g.cut(block, g.box((X(u), 0, Z(45)), (.2, 3, .3)))
    g.cut(block, g.lathe([(X(150), .66), (30, .66)], (0, 0, 7.05), 32))
    g.cut(block, g.lathe([(X(12) - .14, .66), (X(12) + .02, .86), (30, .86)], (0, 0, 7.05), 32))
    g.add(block, "chrome", bevel=.05)
    g.add(g.lathe([(X(890), .93), (X(545), .93)], (0, 0, 7.25), 36), "satin", bevel=0)
    g.add(g.lathe([(X(60), .7), (X(60) + .1, .7)], (0, 0, 7.05), 24), "void", bevel=0)
    # Slide: two arms under the barrel, tall rear block with sloped shoulders.
    slide = g.plate(L((152, 129, .06), (690, 129, .55), (722, 104, .3), (736, 33, .08), (902, 33, .15), (930, 48, .3),
                      (1046, 50, .3), (1084, 66, .3), (1112, 96, .15), (1141, 182), (1141, 224), (152, 224, .06)), 8)
    g.meet(slide, g.extrude(across([(.98, 30), (1.02, 40), (1.6, 88), (1.64, 98), (1.64, 226)]), -far, far, "x"))
    g.cut(slide, g.lathe([(X(860), .97), (30, .97)], (0, 0, 7.25), 36))
    g.cut(slide, g.box((X(812), -1.5, Z(76)), (3.0, 2.2, 1.65)))
    g.cut(slide, g.box((X(1128), 0, Z(150)), (1.0, 1.0, 3.4)))
    # The arms carry a wide slanted face along the top, ending where the rear block begins.
    for s in (-1, 1):
        g.cut(slide, g.extrude([(1.32 * s, Z(128)), (1.32 * s, Z(100)), (1.9 * s, Z(100)), (1.9 * s, Z(191)), (1.64 * s, Z(163))], X(730), X(140), "x"))
        for i in range(12):
            u = 762 + i * 29
            top = 92 if u < 915 else (190 if u < 1050 else 112)
            lean = (222 - top) * .2
            g.cut(slide, g.plate(L((u + 26 - lean, top), (u + 37 - lean, top), (u + 37, 219), (u + 26, 219)), .16, 1.64 * s))
        g.cut(slide, g.plate(L((922, 76, .25), (1062, 76, .7), (1078, 110, .7), (1058, 150, .5), (1010, 184, .2),
                               (944, 184, .3), (922, 150, .3)), .18, 1.64 * s))
    g.add(slide, "chrome", "bolt", bevel=.045)
    # Bolt face seen through the port.
    g.add(g.lathe([(X(1000), .82), (X(800), .82), (X(796), .7)], (0, 0, 7.25), 24), "worn", "bolt", bevel=0)
    for s in (-1, 1):
        lever = g.plate(L((1033, 70, .8), (1070, 74, .8), (1072, 142, .8), (1010, 146, .5), (950, 128, .2), (936, 92, .25)),
                        .2, 1.66 * s)
        g.add(lever, "satin", "bolt", bevel=.04)
        thumb = g.plate(L((940, 124, .15), (962, 126, .1), (1012, 176, .1), (962, 178, .2), (934, 150, .2)), .34, 1.78 * s)
        for i in range(5):
            u = 948 + i * 12
            g.cut(thumb, g.plate(L((u, 122 + i * 6), (u + 5, 122 + i * 6), (u - 4, 182), (u - 9, 182)), .1, 1.95 * s))
        g.add(thumb, "satin", "bolt", bevel=.03)
        g.pin(X(1033), Z(108), s, 1.76, .36, "worn", "bolt", slot=True)
    # Frame, one contour from dust cover to beavertail and magazine well.
    frame = g.plate(L((76, 226), (1140, 224, .3), (1192, 226, 1.4), (1256, 248, .2), (1242, 268, .2), (1186, 260, 1.6),
                      (1112, 280, 1.8), (1082, 345, 1.2), (1084, 384), (1050, 384), (1050, 500), (1095, 663), (1160, 663, .1),
                      (1160, 690, .3), (1140, 698, .2),
                      (850, 698, .12), (846, 684, .15), (872, 640, .6), (852, 440, .6), (820, 402, .5),
                      (640, 405, .2), (612, 398, .1), (622, 296, .5), (602, 256, .8), (530, 233, .8), (90, 233, .1)), 2.7)
    g.cut(frame, g.plate(L((664, 264, .5), (752, 264, .3), (806, 284, .7), (832, 326, .8), (808, 374, .7), (766, 390, .4),
                           (640, 387, .35), (638, 300, .4)), 6))
    for s in (-1, 1):
        g.cut(frame, g.plate(L((560, 262), (772, 262, .3), (812, 300, .5), (846, 420, .3), (846, 460), (560, 460)), 1.2, 1.38 * s))
    g.add(frame, "satin", bevel=.16, segments=3)
    g.add(g.plate(L((560, 214), (1135, 214), (1135, 262, .3), (985, 262, .1), (830, 262, .3), (640, 246, .4), (560, 232)), 2.96),
          "satin", bevel=.06)
    # Trigger.
    g.add(g.bar(L((775, 250), (786, 300, 1), (772, 350, 1), (726, 380)), .85, .34), "satin", "trigger", bevel=.07, segments=3)
    # Wrap-round rubber grip with a pebbled field and a plain boss.
    grip = g.plate(L((850, 290, .1), (928, 304, .1), (964, 290, .1), (970, 243, .06), (1024, 243, .1), (1050, 325, .6),
                     (1088, 378, .6), (1092, 440, 1.5), (1152, 560, 1.6), (1166, 640, .8), (1160, 662, .2), (908, 664, .15),
                     (884, 640, .3), (868, 440, 1)), 5)
    # Palm swell: the rounded section follows the slant of the grip.
    swell = [(230, 960, 3.2, 1.46), (300, 966, 3.2, 1.5), (390, 978, 2.72, 1.64), (480, 996, 2.56, 1.72),
             (570, 1022, 2.92, 1.74), (640, 1036, 2.98, 1.7), (680, 1040, 2.98, 1.62)]
    g.meet(grip, g.loft([g.pill(Z(v), X(u), 0, a, b, 4.2, 40) for v, u, a, b in swell], "z"))
    g.add(g.soften(grip, .14, 3000, .09), "polymer")
    for s in (-1, 1):
        field = g.plate(L((862, 312, .1), (1036, 312, .2), (1060, 392, .8), (1072, 460, .8), (1128, 576, .6), (1138, 632, .3),
                          (1118, 652, .2), (918, 654, .2), (900, 618, .4), (880, 440, .8)), 1.5, 1.8 * s)
        g.meet(field, g.loft([g.pill(Z(v), X(u), 0, a + .04, b + .05, 4.2, 40) for v, u, a, b in swell], "z"))
        g.cut(field, g.lathe([(-3, .86), (3, .86)], (X(985), 0, Z(472)), 32, (0, 0, 90)))
        g.add(field, "pebble", bevel=.04)
        g.pin(X(985), Z(472), s, 1.68, .76, "polymer")
        for u, v, r in ((625, 277, .36), (778, 262, .27), (820, 379, .32)):
            g.pin(X(u), Z(v), s, 1.48 if v < 270 else .78, r, "satin")
    # Slide release and takedown button on the left.
    release = g.plate(L((822, 250, .1), (890, 246, .1), (912, 230), (958, 230, .06), (962, 270, .06), (826, 271, .1)), .3, 1.56)
    for i in range(4):
        g.cut(release, g.box((X(858), 1.72, Z(253 + i * 5)), (1.4, .12, .05)))
    g.add(release, "satin", bevel=.03)
    g.pin(X(628), Z(236), 1, 1.46, .44, "satin")
    # Hammer and sights. Notch and post meet at Z 9.
    g.add(g.plate(L((1100, 98), (1112, 92, .1), (1184, 90, .1), (1190, 100, .1), (1160, 130, .8), (1142, 170, .5),
                    (1140, 215), (1100, 215)), .82), "satin", bevel=.07)
    rear = g.plate(L((998, 62), (1000, 44, .06), (1014, 20, .1), (1044, 11, .05), (1053, 11), (1053, 62)), 2.0)
    g.cut(rear, g.box((X(1030), 0, Z(8)), (4, .46, .7)))
    g.add(rear, "black", "bolt", bevel=.04)
    g.add(g.plate(L((36, 50), (37, 10, .04), (50, 8, .05), (92, 38, .1), (92, 50)), .34), "black", bevel=.03)
    # Magazine: a real body inside the grip for the reload, and its floor plate.
    lean = 9.5
    g.add(g.box((P(985, 480)[0], 0, P(985, 480)[1]), (4.2, 1.75, 9.2), (0, lean, 0)), "satin", "magazine", bevel=.2, segments=3)
    g.add(g.plate(L((842, 698, .1), (1082, 702), (1083, 726, .05), (870, 724, .1), (840, 714, .1)), 2.5), "black",
          "magazine", bevel=.06)

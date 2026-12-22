"""Osprey. Pump shotgun: one-piece pistol-grip stock, vented heat shield, ghost-ring sights."""

from solid import Sheet, ring

# The receiver is shortened so the pump rests under the support hand at X 21.
S = Sheet([(0, -29), (14, -28), (395, 0), (450, 3), (690, 15.6), (812, 16.6), (1010, 28.6), (1240, 60)],
          [(20, 12), (56, 7), (97, 4.15), (280, -8.4)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
BONES = {"muzzle": (60, 0, 7), "pump": (21, 0, 3)}


def build(g):
    # Receiver with a rounded back.
    body = g.plate(L((446, 100), (448, 74, .5), (482, 50, 1.5), (560, 43, 2), (692, 43, .1), (692, 112, .1), (468, 112, .3)), 8)
    g.meet(body, g.extrude([(-1.8, 2), (-1.8, 7.2, .9), (-1.1, 8.9, .6), (1.1, 8.9, .6), (1.8, 7.2, .9), (1.8, 2)], -10, 30, "x"))
    g.cut(body, g.box(((X(566) + X(664)) / 2, RIGHT * 1.7, 7.15), (X(664) - X(566), 1.5, 1.9)))
    for s in (-1, 1):
        g.cut(body, g.plate(L((470, 92), (692, 92), (692, 94), (470, 94)), .08, 1.8 * s))
    g.add(body, "black", bevel=.1)
    g.add(g.lathe([(X(545), 1.15), (X(655), 1.15), (X(658), 1.0)], (0, 0, 7.1), 28), "chrome", "bolt", bevel=0)
    g.add(g.box((X(600), RIGHT * 1.15, 6.9), (2.4, .2, .35)), "worn", "bolt", bevel=.04)
    for u, v in ((476, 100), (640, 102)):
        for s in (-1, 1):
            g.pin(X(u), Z(v), s, 1.8, .24, "worn")
    # Stock and grip in one moulding.
    stock = g.plate(L((452, 74, .3), (430, 62, .8), (392, 68, 1), (24, 104, .5), (14, 116, .5), (34, 256, .5), (48, 263, .4), (104, 238, .8),
                      (352, 130, 1.5), (386, 126, 1.2), (397, 158, 1.4), (374, 222, 1.5), (346, 260, .3), (352, 267, .2), (412, 275, .3),
                      (424, 266, .3), (421, 238, 1), (450, 164, 1), (450, 112, .2)), 8)
    g.meet(stock, g.extrude([(-29, -1.75, .5), (-8, -1.55, 3), (-1, -1.7, 1), (4, -1.8), (4, 1.8), (-1, 1.7, 1), (-8, 1.55, 3), (-29, 1.75, .5)],
                            -12, 12, "z"))
    g.add(stock, "polymer", bevel=.55, segments=4)
    pad = g.plate(L((4, 116, .3), (18, 112, .1), (38, 256, .1), (26, 258, .3)), 3.6)
    g.cut(pad, *[g.box((X(6 + i * 2.2), 0, Z(130 + i * 13)), (.5, 5, .3)) for i in range(9)])
    g.add(pad, "rubber", bevel=.12)
    for s in (-1, 1):
        for i in range(6):
            g.add(g.box((X(410 - i * 5), 1.68 * s, Z(158 + i * 14)), (2.6, .14, .3), (0, -18, 0)), "pebble", bevel=.05)
    # Trigger group.
    guard = g.plate(L((462, 108), (464, 128, .5), (482, 147, .9), (514, 147, .9), (534, 122, .4), (548, 120, .2), (548, 108)), 1.5)
    g.cut(guard, g.plate(L((474, 112), (476, 128, .4), (488, 139, .6), (508, 139, .6), (524, 120, .4), (526, 112)), 5))
    g.add(guard, "black", bevel=.12)
    g.add(g.bar(L((494, 108), (500, 120, .5), (494, 130, .4), (500, 136)), .8, .32), "worn", "trigger", bevel=.07)
    # Barrel, magazine tube, clamp and cap.
    barrel = g.lathe([(X(680), 1.12), (X(1236), 1.12), (60, 1.04)], (0, 0, 7), 36)
    g.cut(barrel, g.lathe([(57, .92), (61, .92)], (0, 0, 7), 28))
    g.add(barrel, "blued", bevel=.04)
    g.add(g.lathe([(57, .9), (57.1, .9)], (0, 0, 7), 20), "void", bevel=0)
    g.add(g.lathe([(X(684), 1.22), (55.4, 1.22)], (0, 0, 4.15), 32), "blued", bevel=0)
    cap = g.lathe([(55.2, 1.3), (55.4, 1.42), (57.4, 1.42), (57.7, 1.2), (57.7, .55), (58.7, .55), (58.8, .4)], (0, 0, 4.15), 32)
    g.cut(cap, *[g.box((56.6, a, 4.15 + b), (2.2, .22, .22), (0, 0, 0)) for a, b in ring(12, 1.45)])
    g.add(cap, "black", bevel=.04)
    clamp = g.extrude([(-1.45, 3.9, .9), (-1.45, 7.2, .9), (-.6, 8.4, .5), (.6, 8.4, .5), (1.45, 7.2, .9), (1.45, 3.9, .9), (.6, 2.65, .5),
                       (-.6, 2.65, .5)], 53.2, 54.7, "x")
    g.add(clamp, "black", bevel=.1)
    # Pressed heat shield over the barrel.
    a, b = X(694), 45.5
    shield = g.lathe([(a, 1.75), (b, 1.75)], (0, 0, 7), 40)
    g.cut(shield, g.lathe([(a - 1, 1.5), (b + 1, 1.5)], (0, 0, 7), 40), g.box(((a + b) / 2, 0, 5.2), (60, 6, 3.0)))
    count = 11
    for i in range(count):
        x = a + 1.9 + i * (b - a - 3.4) / (count - 1)
        for turn in (-42, 0, 42):
            slot = g.extrude([(x - .75, -.3, .28), (x + .75, -.3, .28), (x + .75, .3, .28), (x - .75, .3, .28)], .8, 3, "z")
            g.cut(shield, g.move(slot, (0, 0, 7), (turn, 0, 0)))
    g.add(shield, "black", bevel=.03, segments=1)
    # Ghost ring in a protected housing, hooded post in front.
    g.add(g.plate([(15.9, 8.4), (16.2, 10.2, .3), (19.4, 10.2, .4), (20.6, 8.4)], 2.1), "black", bevel=.12)
    for s in (-1, 1):
        g.add(g.plate([(16.2, 9.6), (16.3, 12.8, .4), (18.0, 12.8, .7), (19.5, 9.8)], .32, 1.22 * s), "black", bevel=.07)
    aperture = g.lathe([(17.0, .86), (17.35, .86)], (0, 0, 12), 36)
    g.join(aperture, g.box((17.17, 0, 10.9), (.35, 1.0, 1.3)))
    g.cut(aperture, g.lathe([(16, .56), (18, .56)], (0, 0, 12), 32))
    g.add(aperture, "black", bevel=.05)
    g.add(g.plate([(41.4, 8.3), (43.0, 10.4, .6), (44.6, 10.6, .2), (45.2, 8.3)], 1.0), "black", bevel=.1)
    for s in (-1, 1):
        g.add(g.plate([(43.0, 10.0), (43.4, 12.7, .4), (44.5, 12.7, .4), (44.8, 10.0)], .2, .62 * s), "black", bevel=.05)
    g.add(g.rod((44, 0, 10.4), (44, 0, 12), .16, 12, .12), "black", bevel=0)
    g.add(g.lathe([(43.85, .0), (43.86, .09), (43.9, .09)], (0, 0, 11.9), 10), "white", bevel=0)
    # Ribbed pump on two action bars.
    a, b = X(812), X(1010)
    profile = [(a, 1.6), (a + .15, 1.85), (a + 1.4, 1.95)]
    for i in range(9):
        x = a + 1.7 + i * 1.02
        profile += [(x, 1.95), (x + .1, 2.18), (x + .62, 2.18), (x + .72, 1.95)]
    profile += [(b - .9, 1.95), (b - .15, 1.8), (b, 1.55)]
    pump = g.lathe(profile, (0, 0, 4.15), 32, squash=1)
    g.cut(pump, g.box(((a + b) / 2, 0, 6.75), (30, 6, 2)))
    g.cut(pump, g.lathe([(a - 1, 1.26), (b + 1, 1.26)], (0, 0, 4.15), 28))
    g.add(pump, "polymer", "pump", bevel=.05, segments=1)
    for s in (-1, 1):
        g.add(g.box(((X(640) + a) / 2 + .6, 1.42 * s, 4.7), (a - X(640) + 1.2, .16, .75)), "worn", "pump", bevel=.04)

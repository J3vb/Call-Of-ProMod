"""Osprey. Pump shotgun: one-piece pistol-grip stock, vented heat shield, ghost-ring sights."""

from solid import Sheet, ring

# The receiver is shortened so the pump rests under the support hand at X 21.
S = Sheet([(0, -29), (14, -28), (395, 0), (450, 3), (690, 15.6), (812, 16.6), (1010, 28.6), (1240, 60)],
          [(20, 12), (56, 7), (97, 4.15), (280, -8.4)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
# "gate" is the hinged loading gate: its front swings up. "round" is one shell, placed by its middle
# behind the gate, and it parks in the mouth of the magazine tube.
BONES = {"muzzle": (60, 0, 7), "pump": (21, 0, 3), "gate": (9.1, 0, 3.4), "round": (12.2, 0, 4.5)}
LOOSE = {"round": (6.4, 0, -.35)}


def shell(g, place, bone):
    """12 gauge shell, base at the given place, crimp forward."""
    head = g.lathe([(0, 1.0), (.03, 1.12), (.15, 1.12), (.2, 1.03), (1.5, 1.03), (1.53, 1.0)], place, 28)
    g.cut(head, g.lathe([(-.1, .36), (.03, .36)], place, 16))
    g.add(head, "brass", bone, bevel=0)
    g.add(g.lathe([(0, .34), (.02, .34), (.04, .3)], place, 16), "satin", bone, bevel=0)
    hull = g.lathe([(1.4, 1.0), (5.8, 1.0), (5.93, .93), (5.95, .82), (5.8, .7), (5.7, 0)], place, 28)
    for turn in (0, 60, 120):
        crease = g.box((5.85, 0, 0), (.3, 1.7, .05))
        g.cut(hull, g.move(crease, place, (turn, 0, 0)))
    g.add(hull, "shell", bone, bevel=0)


def build(g):
    # Receiver with a rounded back.
    body = g.plate(L((446, 100), (448, 74, .5), (482, 50, 1.5), (560, 43, 2), (692, 43, .1), (692, 112, .1), (468, 112, .3)), 8)
    g.meet(body, g.extrude([(-1.8, 2), (-1.8, 7.5, 1.3), (-.95, 8.9, .9), (.95, 8.9, .9), (1.8, 7.5, 1.3), (1.8, 2)], -10, 30, "x"))
    g.cut(body, g.box(((X(566) + X(664)) / 2, RIGHT * 1.7, 7.15), (X(664) - X(566), 1.5, 1.9)))
    # Loading port underneath, open to the magazine tube.
    g.cut(body, g.box((12.2, 0, 4.1), (6.5, 2.36, 3.0)), g.lathe([(15, 1.21), (17, 1.21)], (0, 0, 4.15), 32))
    for s in (-1, 1):
        g.cut(body, g.plate(L((470, 92), (692, 92), (692, 94), (470, 94)), .08, 1.8 * s))
    g.add(body, "black", bevel=.1)
    g.add(g.lathe([(X(545), 1.15), (X(655), 1.15), (X(658), 1.0)], (0, 0, 7.1), 28), "chrome", "bolt", bevel=0)
    g.add(g.box((X(600), RIGHT * 1.15, 6.9), (2.4, .2, .35)), "worn", "bolt", bevel=.04)
    for u, v in ((476, 100), (640, 102)):
        for s in (-1, 1):
            g.pin(X(u), Z(v), s, 1.8, .24, "worn")
    # Stock and grip in one moulding.
    outline = [(438, 58, .4), (457, 85, .4), (452, 116, .6), (454, 140, 1), (457, 166, .9), (436, 201, 1.2), (423, 242, 1), (423, 262, .5), (429, 278, .2),
               (405, 274, .5), (352, 265, .4), (380, 210, 1.5), (398, 175, 1.2), (404, 143, .9), (394, 126, .8), (380, 124, .8), (356, 134, 1),
               (264, 179), (103, 242), (52, 262, .2), (34, 106, .2), (358, 76, 2), (403, 67, 1.5)]
    stock = g.plate(L(*outline), 8)
    g.meet(stock, g.extrude([(-29, -1.8, .5), (-8, -1.6, 3), (-1, -1.65, 1), (4, -1.75), (4, 1.75), (-1, 1.65, 1), (-8, 1.6, 3), (-29, 1.8, .5)],
                            -12, 12, "z"))
    g.add(g.soften(stock, .62, 5200), "composite")
    pad = g.plate(L((14, 114, .5), (24, 105, .4), (36, 104, .1), (55, 261, .1), (44, 266, .4), (34, 260, .5)), 3.55)
    g.add(g.soften(pad, .35, 1400, .13), "rubber")
    # Trigger group.
    guard = g.plate(L((462, 108), (463, 151, 1.2), (526, 151, 1.2), (536, 124, .5), (554, 121, .3), (548, 108)), 1.5)
    g.cut(guard, g.plate(L((474, 112), (474, 145, .9), (522, 145, .9), (528, 112)), 5))
    g.add(guard, "black", bevel=.12)
    g.add(g.plate(L((482, 108), (494, 108), (489, 124, .7), (494, 140, .1), (488, 136, .3), (480, 122, .7)), .75), "worn", "trigger", bevel=.1)
    # Barrel, magazine tube, clamp and cap.
    barrel = g.lathe([(X(680), 1.12), (X(1236), 1.12), (60, 1.04)], (0, 0, 7), 36)
    g.cut(barrel, g.lathe([(57, .92), (61, .92)], (0, 0, 7), 28))
    g.add(barrel, "blued", bevel=.04)
    g.add(g.lathe([(57, .9), (57.1, .9)], (0, 0, 7), 20), "void", bevel=0)
    tube = g.lathe([(X(684), 1.22), (55.4, 1.22)], (0, 0, 4.15), 32)
    g.cut(tube, g.lathe([(14, 1.14), (23, 1.14)], (0, 0, 4.15), 32))
    g.add(tube, "blued", bevel=0)
    gate = g.extrude([(-1.1, 3.2, .1), (1.1, 3.2, .1), (1.1, 3.6), (.95, 3.6), (.6, 3.36, .3), (-.6, 3.36, .3), (-.95, 3.6), (-1.1, 3.6)], 9.05, 15.15, "x")
    g.add(gate, "satin", "gate", bevel=.03)
    x, y, z = BONES["round"]
    shell(g, (x - 2.975, y, z), "round")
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

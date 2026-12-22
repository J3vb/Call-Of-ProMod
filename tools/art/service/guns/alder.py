"""Alder. Bolt-action service rifle of the 1930s: walnut stock, turned-down bolt, tangent sight."""

from math import cos, radians, sin

from solid import Sheet

S = Sheet([(0, 81 - 1277 / 11.5), (1277, 81)], [(480, 7), (680, 7 - 200 / 11.5)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
BONES = {"muzzle": (81, 0, 7)}

# Stock outline: drawing X, top and bottom edge, half width, squareness of the section.
STOCK = [(0, 527, 660, 2.05, 2.5), (130, 516, 625, 2.1, 2.4), (225, 507, 594, 2.0, 2.3), (258, 506, 592, 1.92, 2.2), (290, 500, 601, 1.82, 2.2),
         (316, 493, 592, 1.75, 2.2), (342, 487, 560, 1.7, 2.2), (374, 483, 546, 1.8, 2.4), (436, 482, 541, 2.15, 2.9), (560, 482, 530, 2.3, 3.0),
         (770, 483, 523, 2.1, 2.8), (960, 484, 515, 1.8, 2.6), (1066, 484, 508, 1.52, 2.6)]


def section(g, u, grow=0):
    """Oval cross-section of the stock at one place, smooth between the measured stations."""
    i = max(0, min(len(STOCK) - 2, sum(row[0] <= u for row in STOCK) - 1))
    before, a, b, after = STOCK[max(0, i - 1)], STOCK[i], STOCK[i + 1], STOCK[min(len(STOCK) - 1, i + 2)]
    span = b[0] - a[0]
    t = (u - a[0]) / span
    at = []
    for k in range(1, 5):
        step = (b[k] - a[k]) / span
        left = (a[k] - before[k]) / (a[0] - before[0]) if before is not a else step
        right = (after[k] - b[k]) / (after[0] - b[0]) if after is not b else step
        # Harmonic slopes never overshoot the outline.
        near = 2 * left * step / (left + step) if left * step > 0 else 0
        far = 2 * right * step / (right + step) if right * step > 0 else 0
        at.append(a[k] * (1 + 2 * t) * (1 - t) ** 2 + near * span * t * (1 - t) ** 2
                  + b[k] * t * t * (3 - 2 * t) + far * span * t * t * (t - 1))
    top, bottom, half, power = at
    return g.pill(X(u), 0, (Z(top) + Z(bottom)) / 2, half + grow, (Z(top) - Z(bottom)) / 2 + grow, power, 40)


def build(g):
    # One-piece stock, skinned over oval sections. The semi-grip sits where the authored right hand closes.
    stock = g.loft([section(g, u) for u in range(16, 1065, 12)] + [section(g, 1064)])
    g.cut(stock, g.lathe([(3.0, 1.45), (63, 1.0)], (0, 0, 7), 28), g.box((10, 0, 8.6), (15, 2.5, 2.6)))
    # Sling slot through the butt.
    g.cut(stock, g.plate(L((192, 530, .3), (206, 530, .3), (206, 566, .3), (192, 566, .3)), 9),
          g.plate(L((204, 530, .3), (250, 528, .3), (250, 566, .3), (204, 566, .3)), .7, RIGHT * 2.05))
    # Clearance for the bolt handle.
    g.cut(stock, g.lathe([(-1.4, 1.2), (1.4, 1.2)], (X(418), RIGHT * 2.7, Z(512)), 24, (0, 0, 90)))
    g.add(stock, "walnut", bevel=.09)
    butt = g.loft([section(g, u, grow) for u, grow in ((2, -.55), (3, -.25), (7, .0), (12, .07), (32, .07))])
    g.add(butt, "worn", bevel=.04)
    for s in (-1, 1):
        disc = g.lathe([(-.1, 1.42), (.08, 1.42), (.14, 1.3), (.06, .62), (.1, .55), (.1, .3), (-.05, .28), (-.05, 0)], (X(145), 2.06 * s, Z(566)), 32, (0, 0, 90 * s))
        g.add(disc, "worn", bevel=0)
        g.pin(X(575), Z(500), s, 2.24, .5, "worn", slot=True)
    # Upper handguard around the barrel.
    for a, b, r in ((770, 958, 1.72), (978, 1066, 1.42)):
        guard = g.lathe([(X(a), r), (X(b), r * .96)], (0, 0, 7), 40)
        g.cut(guard, g.box(((X(a) + X(b)) / 2, 0, 5.1), (40, 8, 3.2)))
        g.add(guard, "walnut", bevel=.1)
    # Receiver: ring, bridge, open action between them.
    ring_ = g.lathe([(X(548), 1.72), (X(606), 1.72), (X(610), 1.5), (X(668), 1.35)], (0, 0, 7), 36)
    g.add(ring_, "blued", bevel=.05)
    bridge = g.lathe([(X(424), 1.68), (X(468), 1.68)], (0, 0, 7), 36)
    g.cut(bridge, g.box((X(434), RIGHT * 1.6, 7.6), (1.4, 1.6, 2.6)))
    g.join(bridge, g.box((X(458), 0, 8.45), (1.6, 1.8, .9)))
    g.cut(bridge, g.box((X(458), 0, 8.95), (.35, 1.3, .8)))
    g.add(bridge, "blued", bevel=.07)
    g.add(g.box(((X(466) + X(552)) / 2, 1.35, 7.2), (X(552) - X(466), .5, 1.5)), "blued", bevel=.06)
    g.add(g.box(((X(466) + X(552)) / 2, RIGHT * 1.35, 6.4), (X(552) - X(466), .5, .8)), "blued", bevel=.06)
    # Bolt, shroud, wing safety, turned-down handle.
    g.add(g.lathe([(X(400), 1.0), (X(560), 1.0)], (0, 0, 7), 32), "satin", "bolt", bevel=0)
    g.add(g.box((X(505), RIGHT * .95, 7.35), (X(545) - X(462), .3, .7)), "satin", "bolt", bevel=.06)
    shroud = g.lathe([(X(372), .62), (X(375), .8), (X(386), .85), (X(390), 1.15), (X(414), 1.3)], (0, 0, 7), 32)
    g.add(shroud, "blued", "bolt", bevel=.03)
    g.add(g.plate(L((388, 468), (390, 458, .15), (408, 458, .15), (410, 468)), 1.0), "blued", "bolt", bevel=.08)
    g.add(g.extrude([(-.3, 8.4), (.3, 8.4), (.45, 9.0, .2), (1.5, 9.25, .25), (1.5, 9.7, .25), (-.3, 9.4, .3)], X(393), X(401), "x"), "worn", "bolt", bevel=.08)
    handle = g.rod((X(418), RIGHT * .8, 7.0), (X(418), RIGHT * 2.5, 6.3), .52, 18, .42)
    g.join(handle, g.rod((X(418), RIGHT * 2.45, 6.35), (X(416), RIGHT * 3.0, 4.6), .42, 18, .38))
    g.add(handle, "satin", "bolt", bevel=0)
    ball = [(.98 * sin(radians(a)), .98 * cos(radians(a))) for a in range(-90, 91, 18)]
    ball[0], ball[-1] = (-.98, 0), (.98, 0)
    g.add(g.lathe(ball, (X(415), RIGHT * 3.05, 4.0), 24), "satin", "bolt", bevel=0)
    # Barrel, bands, bayonet lug, cleaning rod.
    barrel = g.lathe([(X(600), 1.3), (X(700), 1.15), (X(980), .92), (X(1272), .82), (81, .68)], (0, 0, 7), 32)
    g.cut(barrel, g.lathe([(78, .38), (80.8, .38), (81.2, .6)], (0, 0, 7), 20))
    g.add(barrel, "blued", bevel=.03)
    g.add(g.lathe([(78, .36), (78.1, .36)], (0, 0, 7), 14), "void", bevel=0)

    def band(a, b, half, low, high, finish="worn", bevel=.08):
        obj = g.extrude([(-half, low, 1.0), (-half, 7.2, 1.2), (-.7, high, .7), (.7, high, .7), (half, 7.2, 1.2), (half, low, 1.0)], X(a), X(b), "x")
        g.add(obj, finish, bevel=bevel)

    band(958, 979, 1.86, Z(516), 8.85)
    band(1064, 1084, 1.62, Z(512), 8.62)
    band(1098, 1118, 1.55, Z(511), 8.5)
    band(1082, 1100, 1.36, Z(508), 8.3, "blued")
    for s in (-1, 1):
        g.add(g.plate(L((1074, 488, .2), (1110, 488, .2), (1110, 500, .2), (1074, 500, .2)), .22, 1.55 * s), "worn", bevel=.06)
        g.pin(X(1074), Z(494), s, 1.62, .24, "worn", slot=True)
    g.add(g.plate(L((1110, 488), (1166, 488, .1), (1166, 500, .1), (1110, 502)), .95), "blued", bevel=.08)
    g.add(g.lathe([(X(1110), .27), (X(1240), .27), (X(1243), .36), (X(1254), .36), (X(1256), .2)], (0, 0, Z(503)), 14), "worn", bevel=0)
    # Tangent sight set for long range, and a hooded post on a tall ramp. Both meet at Z 12.
    g.add(g.plate(L((664, 468), (668, 458, .2), (764, 458, .2), (770, 468)), 1.9), "blued", bevel=.1)
    leaf = g.plate([(X(676), 11.35), (X(676), 12.0, .1), (X(682), 12.0, .1), (X(686), 11.75), (X(764), 9.05, .1), (X(764), 8.55, .1), (X(684), 11.2)], 1.3)
    g.cut(leaf, g.extrude([(-.02, 11.5), (.22, 12.3), (-.22, 12.3)], X(668), X(692), "x"))
    g.add(leaf, "blued", bevel=.05)
    slider = g.box((X(716), 0, 10.62), (1.5, 1.9, .8), (0, 21.5, 0))
    g.add(slider, "worn", bevel=.1)
    for s in (-1, 1):
        g.add(g.plate([(X(690), 8.6), (X(712), 10.5, .8), (X(752), 9.3, .8), (X(764), 8.6)], .26, .82 * s), "blued", bevel=.06)
    g.add(g.lathe([(X(1228), 1.02), (X(1260), 1.02)], (0, 0, 7), 28), "blued", bevel=.06)
    g.add(g.plate([(X(1226), 7.7), (X(1236), 10.6, .8), (X(1257), 10.6, .2), (X(1260), 7.7)], .85), "blued", bevel=.08)
    hood = g.lathe([(X(1232), 1.02), (X(1260), 1.02)], (0, 0, 11.55), 32)
    g.cut(hood, g.lathe([(70, .86), (90, .86)], (0, 0, 11.55), 32))
    g.add(hood, "worn", bevel=.03)
    g.add(g.extrude([(-.16, 10.5), (.16, 10.5), (.03, 12), (-.03, 12)], X(1243), X(1249), "x"), "black", bevel=0)
    # Bottom metal: trigger guard, trigger, floor plate.
    g.add(g.bar(L((362, 542), (372, 576, 1.6), (430, 576, 1.6), (434, 538)), 1.3, .26), "worn", bevel=.07)
    g.add(g.plate(L((345, 543, .1), (372, 540), (372, 547), (347, 551, .1)), 1.5), "worn", bevel=.06)
    g.add(g.bar(L((400, 536), (404, 548, .5), (398, 558, .4), (404, 566)), .75, .32), "worn", "trigger", bevel=.07)
    g.add(g.plate(L((428, 536), (552, 528), (552, 534, .1), (430, 545, .1)), 2.2), "worn", "magazine", bevel=.1)
    g.add(g.box((X(494), 0, Z(515)), (8.4, 1.9, 2.6)), "blued", "magazine", bevel=.1)

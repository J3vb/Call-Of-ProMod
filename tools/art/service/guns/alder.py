"""Alder. Bolt-action service rifle of the 1930s: walnut stock, turned-down bolt, tangent sight."""

from math import cos, radians, sin

from solid import Sheet, curve

S = Sheet([(0, 81 - 1277 / 11.5), (1277, 81)], [(480, 7), (680, 7 - 200 / 11.5)])
X, Z, P, L = S.X, S.Z, S.P, S.L
RIGHT = -1
# Reload parts, placed by the centre of the lowest cartridge base in the open action. They park in the butt.
SEAT = {"clip": (10.0, 0, 8.9), "rounds": (10.0, 0, 8.9), "round": (10.0, 0, 6.35)}
BONES = {"muzzle": (81, 0, 7), **SEAT}
LOOSE = {"clip": (-37.5, 0, -13.1), "rounds": (-37.5, 0, -13.1), "round": (-37.5, 0, -4.35)}

# Stock outline: drawing X, top and bottom edge, half width, squareness of the section.
STOCK = [(0, 527, 662, 2.05, 2.5), (130, 516, 620, 2.1, 2.4), (205, 507, 590, 2.03, 2.3), (240, 503.5, 580, 1.97, 2.25), (262, 510, 583, 1.9, 2.2),
         (278, 513.5, 589, 1.85, 2.2), (296, 510.5, 582, 1.8, 2.2), (312, 505, 566, 1.76, 2.2), (332, 497, 551, 1.72, 2.2), (357, 489.5, 543, 1.74, 2.3),
         (395, 485, 538, 1.95, 2.6), (440, 482, 535.5, 2.15, 2.9), (560, 482, 529.5, 2.3, 3.0), (770, 483, 523, 2.1, 2.8), (960, 484, 515, 1.8, 2.6),
         (1066, 484, 508, 1.52, 2.6)]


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


def lean(obj):
    """The butt is cut at a slant: the toe sits further forward than the heel."""
    for vert in obj.data.vertices:
        fade = max(0, 1 - (vert.co.x - X(0)) / (X(215) - X(0)))
        vert.co.x += (Z(525) - vert.co.z) / (Z(525) - Z(660)) * 1.9 * fade
    return obj


def cartridge(g, place, bone):
    """7.92 mm rifle cartridge, base at the given place, bullet forward."""
    case = g.lathe([(0, .5), (.03, .56), (.06, .597), (.13, .597), (.16, .52), (.24, .52), (.34, .592), (4.55, .545), (5.02, .456), (5.7, .45), (5.71, .41)], place, 24)
    g.cut(case, g.lathe([(-.1, .255), (.02, .255)], place, 16))
    g.add(case, "brass", bone, bevel=0)
    g.add(g.lathe([(.0, .24), (.018, .24), (.03, .2)], place, 16), "satin", bone, bevel=0)
    nose = [(5.6, .41), (5.75, .41), (6.1, .405), (6.6, .36), (7.1, .28), (7.6, .175), (7.95, .075), (8.05, .0)]
    g.add(g.lathe(nose, place, 20), "copper", bone, bevel=0)


def reload_parts(g):
    """Metal strip, the stack of five cartridges that sits in it, and one loose cartridge."""
    pitch = 1.2
    for i in range(5):
        x, y, z = SEAT["rounds"]
        cartridge(g, (x, y, z + i * pitch), "rounds")
    x, y, z = SEAT["clip"]
    low, high = z - .56, z + 4 * pitch + .56
    # Folded steel: back plate and two lips that hook over the rims.
    half = [(-.13, 0), (-.13, .74, .08), (.27, .74, .05), (.27, .52, .05), (.17, .52), (.17, .66), (-.03, .66), (-.03, 0)]
    for s in (-1, 1):
        fold = g.extrude([(x + p[0], y + s * p[1], *p[2:]) for p in half], low, high, "z")
        g.cut(fold, *[g.box((x - .1, y, z + (i + .5) * pitch), (.5, .5, .42)) for i in range(4)])
        g.add(fold, "gunmetal", "clip", bevel=.02)
    cartridge(g, SEAT["round"], "round")


def build(g):
    # One-piece stock, skinned over oval sections. The semi-grip sits where the authored right hand closes.
    stock = g.loft([section(g, u) for u in range(16, 1065, 12)] + [section(g, 1064)])
    lean(stock)
    g.cut(stock, g.lathe([(3.0, 1.45), (63, 1.0)], (0, 0, 7), 28), g.box((10, 0, 8.6), (15, 2.5, 2.6)),
          g.box((14.15, 0, 5.2), (8.5, 1.4, 2.4)))
    # Sling slot through the butt.
    g.cut(stock, g.plate(L((196, 535, .25), (203, 535, .25), (203, 561, .25), (196, 561, .25)), 9),
          g.plate(L((188, 528, .5), (220, 528, .5), (220, 568, .5), (188, 568, .5)), .9, RIGHT * 2.1),
          g.plate(L((214, 531, .3), (250, 532, .8), (250, 561, .8), (214, 562, .3)), .5, RIGHT * 2.1))
    # Scooped recess behind the bolt knob.
    scoop = g.plate(L((386, 499, 1.2), (442, 499, 1.2), (440, 531, 1.3), (390, 531, 1.3)), 2, RIGHT * 2.75)
    g.cut(stock, scoop, g.lathe([(-1.4, 1.2), (1.4, 1.2)], (X(417), RIGHT * 2.9, Z(510)), 24, (0, 0, 90)))
    g.add(stock, "walnut", bevel=.09)
    butt = g.loft([section(g, u, grow) for u, grow in ((2, -.55), (3, -.25), (7, .0), (12, .07), (24, .07), (33, .07))])
    lean(butt)
    g.add(butt, "worn", bevel=.04)
    for s in (-1, 1):
        disc = g.lathe([(-.3, 1.5), (.0, 1.5), (.05, 1.42), (.16, .62), (.16, .42), (-.2, .4), (-.2, 0)], (X(144), 2.0 * s, Z(564)), 36, (0, 0, 90 * s))
        g.add(disc, "satin", bevel=0)
        g.add(g.lathe([(.08, .41), (.1, .41)], (X(144), 2.0 * s, Z(564)), 20, (0, 0, 90 * s)), "void", bevel=0)
        washer = g.lathe([(-.2, .68), (.04, .68), (.08, .6), (.08, .42), (.02, .4), (.02, .12), (-.05, .1)], (X(573), 2.24 * s, Z(500)), 28, (0, 0, 90 * s))
        g.add(washer, "satin", bevel=0)
    # Upper handguard around the barrel.
    for a, b, r in ((770, 958, 1.72), (978, 1066, 1.42)):
        guard = g.lathe([(X(a), r), (X(b), r * .96)], (0, 0, 7), 40)
        g.cut(guard, g.box(((X(a) + X(b)) / 2, 0, 5.1), (40, 8, 3.2)))
        g.add(guard, "walnut", bevel=.1)
    # Receiver: ring, bridge, open action between them.
    ring_ = g.lathe([(X(548), 1.72), (X(606), 1.72), (X(610), 1.5), (X(668), 1.35)], (0, 0, 7), 36)
    # Bored for the bolt, with a chamber in front and a notch for the bullet tips.
    g.cut(ring_, g.lathe([(X(540), 1.04), (20.4, 1.04), (20.7, .62), (30, .62)], (0, 0, 7), 32), g.box((17.4, 0, 8.4), (2.0, 1.1, 2.4)))
    g.add(ring_, "steel", bevel=.05)
    g.add(g.lathe([(21.9, .7), (22.0, .7)], (0, 0, 7), 20), "void", bevel=0)
    bridge = g.lathe([(X(424), 1.68), (X(468), 1.68)], (0, 0, 7), 36)
    g.cut(bridge, g.box((X(434), RIGHT * 1.6, 7.6), (1.4, 1.6, 2.6)))
    g.join(bridge, g.box((X(458), 0, 8.45), (1.6, 1.8, .9)))
    # Guide for the stripper clip, open towards the magazine.
    g.cut(bridge, g.box((9.82, 0, 8.9), (.5, 1.64, 1.7)), g.box((10.5, 0, 8.9), (1.0, 1.28, 1.7)), g.lathe([(-10, 1.02), (20, 1.02)], (0, 0, 7), 32))
    g.add(bridge, "steel", bevel=.07)
    g.add(g.box(((X(466) + X(552)) / 2, 1.35, 7.2), (X(552) - X(466), .5, 1.5)), "steel", bevel=.06)
    g.add(g.box(((X(466) + X(552)) / 2, RIGHT * 1.35, 6.4), (X(552) - X(466), .5, .8)), "steel", bevel=.06)
    # Bolt, shroud, wing safety, turned-down handle.
    g.add(g.lathe([(X(400), 1.0), (X(560), 1.0)], (0, 0, 7), 32), "satin", "bolt", bevel=0)
    g.add(g.box((X(505), RIGHT * .95, 7.35), (X(545) - X(462), .3, .7)), "satin", "bolt", bevel=.06)
    g.add(g.lathe([(X(368), .55), (X(370), .62), (X(378), .62)], (0, 0, 6.9), 28), "steel", "bolt", bevel=.03)
    shroud = g.lathe([(X(373), .8), (X(376), 1.02), (X(384), 1.02), (X(386), .9), (X(389), .9), (X(391), 1.12), (X(410), 1.2), (X(412), 1.1)], (0, 0, 7), 36)
    g.add(shroud, "steel", "bolt", bevel=.03)
    # Wing safety, lying to the left over its barrel-shaped seat.
    g.add(g.rod((X(379), 0, 8.35), (X(410), 0, 8.35), .5, 24), "steel", "bolt", bevel=.06)
    wing = g.extrude([(-.42, 8.2), (.3, 8.0), (.55, 8.65, .2), (1.55, 8.95, .3), (1.65, 9.5, .3), (.3, 9.15, .4), (-.45, 9.0, .3)], X(379), X(387), "x")
    g.add(wing, "worn", "bolt", bevel=.1, segments=3)
    # Handle: root on the bolt body, sweeping down to a pear-shaped knob.
    sweep = curve([(-.6, 7.25), (-1.7, 7.1), (-2.55, 6.35), (-2.95, 5.2), (-3.1, 4.2)], 5)
    arm = None
    for (y0, z0), (y1, z1) in zip(sweep, sweep[1:]):
        piece = g.rod((X(417), y0, z0), (X(417), y1, z1), .46, 18)
        arm = piece if arm is None else g.join(arm, piece, g.lathe([(-.46 * cos(radians(t)), .46 * sin(radians(t))) for t in range(0, 181, 30)], (X(417), y0, z0), 18))
    g.soften(arm, .16, 900, .08)
    g.add(arm, "steel", "bolt")
    pear = g.lathe([(-1.05, 0), (-1.0, .3), (-.75, .7), (-.3, .95), (.1, .97), (.5, .82), (.85, .56), (1.05, .46)], (X(416), RIGHT * 3.1, 3.55), 28, (0, -90, 0))
    g.add(pear, "steel", "bolt", bevel=0)
    # Magazine well: steel walls and the follower with its raised rib.
    well = g.box((14.15, 0, 4.9), (8.5, 1.56, 1.6))
    g.cut(well, g.box((14.15, 0, 5.6), (8.2, 1.26, 2.6)))
    g.add(well, "steel", bevel=0)
    floor = g.lathe([(10.4, 1.43), (17.8, 1.43)], (0, 0, 7), 32)
    g.cut(floor, g.lathe([(9, 1.12), (19, 1.12)], (0, 0, 7), 32), g.box((14, 0, 8.2), (10, 4, 3.4)), g.box((14.15, 0, 5.6), (8.2, 1.26, 2.6)))
    g.add(floor, "steel", bevel=0)
    follower = g.box((14.15, 0, 4.95), (8.1, 1.24, .4))
    g.join(follower, g.plate([(10.6, 5.0), (17.4, 5.0), (17.2, 5.4, .1), (10.8, 5.4, .1)], .5, .3))
    g.add(follower, "satin", bevel=.04)
    reload_parts(g)
    # Barrel, bands, bayonet lug, cleaning rod.
    barrel = g.lathe([(X(600), 1.3), (X(700), 1.15), (X(980), .92), (X(1272), .82), (81, .68)], (0, 0, 7), 32)
    g.cut(barrel, g.lathe([(78, .38), (80.8, .38), (81.2, .6)], (0, 0, 7), 20))
    g.add(barrel, "steel", bevel=.03)
    g.add(g.lathe([(78, .36), (78.1, .36)], (0, 0, 7), 14), "void", bevel=0)

    def band(a, b, half, low, high, finish="worn", bevel=.08):
        obj = g.extrude([(-half, low, 1.0), (-half, 7.2, 1.2), (-.7, high, .7), (.7, high, .7), (half, 7.2, 1.2), (half, low, 1.0)], X(a), X(b), "x")
        g.add(obj, finish, bevel=bevel)

    band(958, 979, 1.86, Z(516), 8.85)
    band(1064, 1084, 1.62, Z(512), 8.62)
    band(1098, 1118, 1.55, Z(511), 8.5)
    band(1082, 1100, 1.36, Z(508), 8.3, "steel")
    for s in (-1, 1):
        g.add(g.plate(L((1074, 488, .2), (1110, 488, .2), (1110, 500, .2), (1074, 500, .2)), .22, 1.55 * s), "worn", bevel=.06)
        g.pin(X(1074), Z(494), s, 1.62, .24, "worn", slot=True)
    g.add(g.plate(L((1110, 488), (1166, 488, .1), (1166, 500, .1), (1110, 502)), .95), "steel", bevel=.08)
    g.add(g.lathe([(X(1110), .27), (X(1240), .27), (X(1243), .36), (X(1254), .36), (X(1256), .2)], (0, 0, Z(503)), 14), "worn", bevel=0)
    # Tangent sight set for long range, and a hooded post on a tall ramp. Both meet at Z 12.
    g.add(g.plate(L((664, 468), (668, 458, .2), (764, 458, .2), (770, 468)), 1.9), "steel", bevel=.1)
    leaf = g.plate([(X(676), 11.35), (X(676), 12.0, .1), (X(682), 12.0, .1), (X(686), 11.75), (X(764), 9.05, .1), (X(764), 8.55, .1), (X(684), 11.2)], 1.3)
    g.cut(leaf, g.extrude([(-.02, 11.5), (.22, 12.3), (-.22, 12.3)], X(668), X(692), "x"))
    g.add(leaf, "steel", bevel=.05)
    slider = g.box((X(716), 0, 10.62), (1.5, 1.9, .8), (0, 21.5, 0))
    g.add(slider, "worn", bevel=.1)
    for s in (-1, 1):
        g.add(g.plate([(X(690), 8.6), (X(712), 10.5, .8), (X(752), 9.3, .8), (X(764), 8.6)], .26, .82 * s), "steel", bevel=.06)
    g.add(g.lathe([(X(1228), 1.02), (X(1260), 1.02)], (0, 0, 7), 28), "steel", bevel=.06)
    g.add(g.plate([(X(1226), 7.7), (X(1236), 10.6, .8), (X(1257), 10.6, .2), (X(1260), 7.7)], .85), "steel", bevel=.08)
    hood = g.lathe([(X(1232), 1.02), (X(1260), 1.02)], (0, 0, 11.55), 32)
    g.cut(hood, g.lathe([(70, .86), (90, .86)], (0, 0, 11.55), 32))
    g.add(hood, "worn", bevel=.03)
    g.add(g.extrude([(-.16, 10.5), (.16, 10.5), (.03, 12), (-.03, 12)], X(1243), X(1249), "x"), "black", bevel=0)
    # Bottom metal: trigger guard, trigger, floor plate.
    hoop = curve([(362, 541), (366, 555), (378, 569), (398, 576), (418, 570), (430, 556), (433, 536)])
    g.add(g.bar(L(*hoop), 1.25, .22), "steel", bevel=.06)
    g.add(g.plate(L((345, 543, .1), (372, 540), (372, 547), (347, 551, .1)), 1.5), "steel", bevel=.06)
    g.add(g.plate(L((394, 532), (404, 532), (393, 552, .8), (397, 568, .1), (392, 568, .1), (386, 552, .8)), .7), "steel", "trigger", bevel=.1)
    g.add(g.plate(L((428, 536), (552, 528), (552, 534, .1), (430, 545, .1)), 2.2), "steel", "magazine", bevel=.1)
    g.add(g.box((X(494), 0, Z(515)), (8.4, 1.9, 2.6)), "steel", "magazine", bevel=.1)

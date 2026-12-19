"""Street dressing built from the supplied views, in metres with north along +Y."""

from math import cos, sin, tau
from random import Random


def _palm(g, name, position, yaw, height, lean, seed):
    """Date palm with a bowed trunk, old cut stems and individually folded leaflets."""
    g.asset(name, position, yaw)
    rng = Random(seed)
    jitter = rng.uniform

    def axis(t):
        return lean * t**1.4, 0.13 * sin(t * 3.14), t * height

    sections = int(height / 0.19)
    for i in range(sections):
        t = i / sections
        radius = 0.19 + 0.14 * (1 - t)**8 + 0.1 * t**10 + jitter(0, 0.018)
        root, tip = axis(t), axis((i + 1) / sections)
        g.cyl("bark", root, tip, radius, n=11, r2=radius * 1.08)
        for k in range(7):
            a = (k + (i % 2) * 0.5) * tau / 7
            cut = [(root[0] + r * cos(a + s), root[1] + r * sin(a + s), root[2] + z)
                   for r, s, z in ((radius, 0, 0), (radius * 1.04, .42, .11),
                                   (radius + .036 + .12 * t**8, 0, .19), (radius * 1.04, -.42, .11))]
            g.face("wood_dark" if rng.random() < .24 else "bark", cut)

    for i in range(28):
        t = (i + .5) / 28
        a = i * 2.4 + jitter(-.13, .13)
        length = (.79 + 1.91 * sin(3.14 * t)**.72) * jitter(.88, 1.13)
        lift = 1.75 + 2.1 * t
        droop = 4.2 - 3.47 * t
        shade = ("dry_leaf" if i < 4 else
                 rng.choice(("frond", "leaf", "frond", "date_leaf")))

        def rib(u, v=0, dz=0):
            r = u * length
            x, y, z = axis(.954 + t * .046)
            return (x + cos(a) * r - sin(a) * v, y + sin(a) * r + cos(a) * v,
                    z + lift * u - droop * u * u + dz)

        for k in range(8):
            g.cyl(shade, rib(k / 8), rib((k + 1) / 8), .042 - .004 * k,
                  n=5, r2=.038 - .004 * k)
        for side in (-1, 1):
            for j in range(22):
                u = .09 + .039 * j + jitter(-.008, .008)
                span = side * (.09 + .33 * sin(3.14 * u)**.65) * jitter(.87, 1.14)
                bend = jitter(.10, .29)
                sweep = jitter(.06, .17)
                base = rib(u)
                end = rib(u + sweep, span, -bend)
                ridge = rib(u + sweep * .43, span * .45, -.23 * bend)
                left = rib(u + sweep * .43 - .017, span * .46, -.23 * bend - .045)
                right = rib(u + sweep * .43 + .017, span * .46, -.23 * bend - .045)
                # The two halves of the leaf share a ridge, and catch different highlights.
                for tri in ((base, right, ridge), (ridge, right, end),
                            (base, ridge, left), (left, ridge, end)):
                    g.face(shade, tri if side > 0 else tri[::-1])
    for i in range(5):
        a = i * 1.25
        g.ball("wood_dark", (lean + .32 * cos(a), .32 * sin(a), height - .35),
               (.15, .16, .32), n=7)


def _loft(g, material, sections):
    """Join body cross sections along the vehicle axis. Widths are half widths."""
    rings = [[(x, -bottom, lo), (x, bottom, lo), (x, top, hi), (x, -top, hi)]
             for x, bottom, top, lo, hi in sections]
    g.face(material, rings[0][::-1])
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            g.face(material, (a[i - 1], a[i], b[i], b[i - 1]))
    g.face(material, rings[-1])


def _wheel(g, x, y, radius, paint):
    side = 1 if y > 0 else -1
    r = radius
    rim = y + side * r * .352

    def disc(mat, d1, d2, size, n=16):
        g.cyl(mat, (x, y + side * r * d1, r), (x, y + side * r * d2, r), r * size, n=n)

    disc("rubber", -.32, .32, .98, 20)
    disc("black", .32, .34, .82)
    disc(paint, .34, .36, .58)
    disc("black", .36, .37, .44, 12)
    disc(paint, .37, .45, .26, 10)
    for i in range(20):
        a = i * tau / 20
        g.cyl("rubber", (x + .965 * r * cos(a), y - r * .32, r + .965 * r * sin(a)),
              (x + .965 * r * cos(a + .1), y + r * .32, r + .965 * r * sin(a + .1)),
              .035 * r, n=4)
        if i % 4 == 0:
            g.cyl("metal", (x + .32 * r * cos(a), rim, r + .32 * r * sin(a)),
                  (x + .32 * r * cos(a), rim + side * r * .05, r + .32 * r * sin(a)), .018, n=6)


def _vehicle(g, model, position, yaw, paint):
    """Longitudinal frame facing +X. Each model gets its own body, cab and trim."""
    g.asset(model, position, yaw)
    pickup, scout, van = model == "Pickup", model == "Scout", model == "Carrier"
    military = scout or van
    length, width, radius, wheelbase = {
        "Carrier": (4.38, 1.99, .445, 3.0),
        "Scout": (3.74, 1.71, .398, 2.49),
        "Pickup": (4.85, 1.86, .38, 3.12),
        "Wreck": (4.23, 1.72, .317, 2.57),
    }[model]
    wide, end = width * .5, length * .5
    sill = radius + .106
    waist = 1.18 if military else 1.09 if pickup else .87
    roof = 1.92 if military else 1.79 if pickup else 1.42
    front = .92 if van else .46 if scout else 1.08 if pickup else .99
    back = -1.65 if van else -1.45 if scout else -.49 if pickup else -1.52
    a = front - (.13 if military else .48)
    b = back + (.04 if van or pickup else .64)
    cabin = wide - (.13 if military else .06)
    top = cabin - .07

    # Ladder frame, axle housings, outriggers and tires.
    g.box("black", (0, 0, sill - .09), (length - .24, width * .69, .25))
    for x in (-wheelbase * .5, wheelbase * .5):
        g.cyl("black", (x, -.85 * wide, radius), (x, .85 * wide, radius), .085)
        for side in (-1, 1):
            y = side * (wide - radius * .18)
            _wheel(g, x, y, radius, paint)
            g.box(paint, (x, y, radius * 2 + .076), (radius * 2.48, .34, .089))
            g.box("rubber", (x - radius - .07, y, .43), (.048, .28, .47))
    # Body panels end at the wheel wells.
    _loft(g, paint, [(-end, wide - .23, wide - .17, sill, waist - .10),
                     (-end + .14, wide - .22, wide - .16, sill, waist),
                     (front, wide - .22, wide - .16, sill, waist),
                     (end, wide - .25, wide - .17, sill, waist - .11)])
    arch = wheelbase * .5 - radius - .06
    for side in (-1, 1):
        g.box(paint, (0, side * (wide - .138), (sill + waist) / 2),
              (2 * arch, .262, waist - sill))
        g.box("metal", (0, side * wide, sill - .04), (2 * arch, .145, .092))
        g.box(paint, (0, side * (wide - .118), waist - .09), (length - .22, .21, .165))
        for sign in (-1, 1):
            margin = end - wheelbase / 2 - radius
            g.box(paint, ((end - margin * .5) * sign, side * (wide - .15), (sill + waist) / 2),
                  (margin, .27, waist - sill - .035))

    # Radio truck, uncovered patrol car, short cab pickup and a weathered sedan.
    if not scout:
        _loft(g, "glass", [(back, cabin, top, waist, waist + .025),
                           (b, cabin, top, waist, roof - .035),
                           (a, cabin, top, waist, roof - .035),
                           (front, cabin, top, waist, waist + .025)])
        g.box(paint, ((a + b) / 2, 0, roof), (a - b + .12, top * 2 + .08, .086))
        if van:
            g.cyl("black", (-.29, 0, roof + .05), (-.29, 0, roof + .14), .49, n=16)
            g.cyl(paint, (-.29, 0, roof + .14), (-.29, 0, roof + .17), .466, n=16)
            g.box("metal", (-.19, 0, roof + .194), (.15, .036, .055))
            g.cyl("wire", (-1.6, -.73, roof), (-1.87, -.73, roof + 1.5), .011, n=6)
    else:
        g.box("black", (-.48, 0, waist + .003), (1.76, 1.24, .036))
        for y in (-.39, .39):
            g.box("olive", (-.74, y, waist + .086), (.2, .5, .47))
            g.ball("rubber", (-.74, y, waist + .354), (.115, .193, .13))
        g.cyl("rubber", (-end, 0, 1.05), (-end - .24, 0, 1.05), radius, n=18)
        g.cyl(paint, (-end - .24, 0, 1.05), (-end - .27, 0, 1.05), .188, n=12)
        g.box(paint, (a, 0, roof), (.055, 2 * top, .055))
        g.cyl("rubber", (-.93, -.66, waist), (-.93, -.66, roof), .048)
        g.cyl("rubber", (-.93, .66, waist), (-.93, .66, roof), .048)
        g.cyl("rubber", (-.93, -.66, roof), (-.93, .66, roof), .048)
    for side in (-1, 1):
        g.cyl(paint, (front, side * cabin, waist), (a, side * top, roof), .053, n=7)
        g.cyl("metal", (front - .1, side * .56, waist + .017),
              (front - .13, side * (wide + .101), waist + .21), .025, n=6)
        g.box(paint, (front - .13, side * (wide + .098), waist + .23), (.09, .16, .196))
        g.box("glass", (front - .18, side * (wide + .098), waist + .23), (.018, .15, .179))
        if not scout:
            g.cyl(paint, (back, side * cabin, waist), (b, side * top, roof), .071)
            if not pickup:
                g.cyl(paint, (-.21, side * cabin, waist), (-.21, side * top, roof), .052)
            for x in ((-.23, -.97) if van else (-.22,)):
                g.box("black", (x, side * (wide - .006), waist - .227), (.017, .013, .43))
                g.box("metal", (x + .14, side * (wide + .002), waist - .091), (.164, .04, .037))
        if pickup:
            g.box(paint, ((back - end) / 2, side * (wide - .065), waist + .099),
                  (end + back, .094, .216))
        if van:
            g.box(paint, ((back - end) / 2, side * (cabin - .034), waist + .08),
                  (end + back, .085, .173))
    if pickup:
        g.box("wood_dark", ((back - end) / 2, 0, waist + .025), (end + back, width - .174, .058))
        for i in range(-5, 6):
            g.box("rust", ((back - end) / 2, i * .148, waist + .066), (end + back, .019, .025))
        g.box(paint, (-end, 0, waist - .091), (.119, width, .59))

    # Lamps, grille, underguard, registration plate, hood cooling louvers and brush bar.
    g.box("black", (end + .012, 0, waist - .234), (.063, width * .59, .25))
    for i in range(-4, 5):
        g.box(paint, (end + .058, i * width * .062, waist - .234), (.033, .035, .25))
    g.box("metal", (end + .097, 0, sill + .048), (.225, width + .04, .154))
    g.box("metal", (-end - .068, 0, sill), (.143, width + .05, .134))
    g.box("paper", (end + .213, 0, sill + .064), (.016, .32, .117))
    if military:
        for i in range(9):
            x = front + .15 + i * .065
            g.box("black", (x, 0, waist - .11 * (x - front) / (end - front)),
                  (.033, .74, .038))
    for s in (-1, 1):
        y = s * wide * .747
        g.cyl("black", (end - .12, y, waist - .218), (end + .048, y, waist - .218), .109, n=12)
        g.cyl("cream", (end + .048, y, waist - .218), (end + .071, y, waist - .218), .086, n=12)
        g.box("red", (-end - .063, y, waist - .181), (.065, .109, .19))
        if pickup or van:
            g.cyl("metal", (end + .152, y, sill), (end + .152, y, waist + .03), .03)
    if pickup or van:
        g.cyl("metal", (end + .152, -.8 * wide, waist + .03),
              (end + .152, .8 * wide, waist + .03), .029)


def _checkpoint(g):
    g.asset("RoadBarrier", (13.94, 4.65, 0), 102)
    profile = [(-.36, 0), (.36, 0), (.36, .14), (.175, .48),
               (.117, .91), (-.117, .91), (-.175, .48), (-.36, .14)]
    left, right = [[(x, y, z) for y, z in profile] for x in (-1.47, 1.47)]
    g.face("cement", left[::-1])
    g.face("cement", right)
    for i in range(len(profile)):
        g.face("cement", (left[i - 1], left[i], right[i], right[i - 1]))
    for x in (-.89, .89):
        g.tube("rust", [(x - .062, 0, .908), (x - .041, 0, .976),
                       (x + .041, 0, .976), (x + .062, 0, .908)], .013, n=5)
        for side in (-1, 1):
            g.box("metal", (x, side * .359, .049), (.254, .019, .096))
            g.cyl("wood_dark", (x, 0, .69), (x, side * .157, .69), .023, n=7)
    g.instance("RoadBarrier", (13.95, 1.1, 0), 93)
    g.instance("RoadBarrier", (13.96, -2.37, 0), 86)
    g.instance("RoadBarrier", (-12.71, -10.08, 0), 88)

    # Fabric-lined wire baskets on the street side of the open section of fence.
    g.asset("SandBasket", (12.92, -2.12, 0))
    g.box("ochre", (0, 0, .57), (1.019, 1.039, 1.14))
    g.box("sand", (0, 0, 1.138), (1.023, 1.038, .047))
    for side in (-1, 1):
        for i in range(-4, 5):
            g.cyl("wire", (side * .522, i * .13, 0), (side * .522, i * .13, 1.17), .009, n=4)
            g.cyl("wire", (i * .13, side * .528, 0), (i * .13, side * .528, 1.17), .009, n=4)
    for i in range(10):
        z = .025 + i * .126
        g.tube("wire", [(-.524, -.528, z), (-.524, .528, z), (.524, .528, z),
                        (.524, -.528, z), (-.524, -.528, z)], .01, n=5)
    for i in range(1, 5):
        g.instance("SandBasket", (12.92, -2.12 + 1.108 * i, 0), (0, 2, 0, -1, 0)[i])


def _utility(g):
    poles = [(19.75, -15.12, -.03), (19.75, 4.02, -.03), (19.75, 19.8, -.03)]
    g.asset("UtilityPole", poles[0])
    g.cyl("cement", (0, 0, 0), (0, 0, 7.24), .164, n=10, r2=.094)
    g.box("wood_dark", (0, 0, 6.91), (1.61, .127, .136))
    for side in (-1, 1):
        g.cyl("metal", (0, 0, 6.21), (side * .68, 0, 6.91), .032, n=6)
        g.cyl("metal", (0, 0, 6.35), (0, side * .66, 6.74), .024, n=6)
        g.cyl("metal", (0, side * .66, 6.74), (0, side * .66, 6.98), .023, n=6)
    for x in (-.69, .36, .69):
        g.cyl("metal", (x, 0, 6.88), (x, 0, 7.22), .03, n=6)
        for z in (7.02, 7.08, 7.14):
            g.cyl("glass", (x, 0, z), (x, 0, z + .039), .077, n=8, r2=.051)
    g.box("metal", (-.14, 0, 4.58), (.207, .244, .42))
    g.cyl("wire", (-.123, 0, 1.22), (-.123, 0, 6.91), .021, n=5)
    for pole in poles[1:]:
        g.instance("UtilityPole", pole)
    g.asset("ServiceLines", poles[0])
    for y0, y1 in zip(poles, poles[1:]):
        for x, sag in ((-.69, .89), (.36, 1.074), (.69, 1.12)):
            points = []
            for i in range(17):
                t = i / 16
                y = y0[1] + t * (y1[1] - y0[1]) - poles[0][1]
                points.append((x, y, 7.176 - 4 * sag * t * (1 - t)))
            g.tube("wire", points, .016, n=5)
    for y in (-.66, .66):
        g.tube("wire", [(0, y + 19.14, 6.98), (1, y + 19.14, 6.59),
                        (2.9, y + 19.14, 6.27)], .012, n=5)


def _verge(g):
    rng = Random(501)
    g.asset("DryGrass", (19.58, 4.139, -.03))
    for i in range(43):
        x, y = rng.uniform(-.256, .256), rng.uniform(-.17, .17)
        angle = rng.uniform(0, tau)
        w, h = rng.uniform(.049, .195), rng.uniform(.067, .28)
        a, b = .018 * sin(angle), .018 * cos(angle)
        mx, my = x + w * .416 * cos(angle), y + w * .416 * sin(angle)
        tip = (x + w * cos(angle), y + w * sin(angle), .58 * h)
        mat = rng.choice(("dry_leaf", "leaf", "date_leaf"))
        g.face(mat, [(x - a, y + b, 0), (x + a, y - b, 0), (mx + a, my - b, h), (mx - a, my + b, h)])
        g.face(mat, [(mx - a, my + b, h), (mx + a, my - b, h), tip])
    for x, y in ((19.41, 3.88), (20.2, 4.12), (13.64, -4.01), (13.65, 6.9),
                 (16.15, -12.98), (14.91, 13.91), (-13.72, -8.97), (-13.91, 11.39),
                 (-12.97, -12.89), (12.81, -7.89), (17.24, 12.51), (20.6, 9.02)):
        g.instance("DryGrass", (x, y, -.03 if x > 16 else 0), rng.uniform(-180, 180))

    g.asset("CurbLitter", (12.5, 0, 0))
    for i in range(72):
        x, y = rng.uniform(.31, 8.29), rng.uniform(-13.5, 13.5)
        if i < 13:
            g.box(rng.choice(("paper", "ochre", "rust")), (x, y, -.016 if x > 3.5 else .014),
                  (rng.uniform(.087, .246), .126, .028), rng.uniform(-180, 180))
        else:
            g.ball(rng.choice(("cement", "sand", "ochre")), (x, y, -.017 if x > 3.5 else .013),
                   (rng.uniform(.035, .12), .069, rng.uniform(.021, .056)), n=5)
    g.box("cement", (6.64, -1.73, .006), (1.32, .94, .072), 44)
    g.box("metal", (6.64, -1.73, .046), (.866, .568, .033), 44)
    # Discarded fuel drum, a loose wheel and a timber pallet by the service door.
    g.cyl("rust", (.92, 9.19, .41), (.71, 10.37, .41), .41, n=12)
    for t in (.1, .34, .82):
        x, y = .92 - .21 * t, 9.19 + 1.18 * t
        g.cyl("wood_dark", (x, y, .41), (x - .01, y + .064, .41), .431, n=12)
    for i in range(15):
        a, b = i * tau / 15, (i + 1) * tau / 15
        g.cyl("rubber", (3.29 + .251 * cos(a), 13.07 + .251 * sin(a), .085),
              (3.29 + .251 * cos(b), 13.07 + .251 * sin(b), .085), .088, n=7)
    for y in (1.62, 2.03, 2.44):
        g.box("wood_dark", (8.54, y, .044), (1.27, .12, .148))
    for i in range(7):
        g.box("wood", (8.01 + i * .18, 2.03, .133), (.132, 1.01, .04))


def build(g):
    g.mat("date_leaf", "#636849", kind="cloth", scale=1.6)
    g.mat("dry_leaf", "#857352", kind="cloth", scale=1.6)
    g.mat("convoy", "#55563f", kind="metal", scale=1.7)
    g.mat("ivory", "#c5b697", kind="metal", scale=2.1)
    _palm(g, "DatePalm", (-13.6, 11.4, 0), -32, 9.32, .87, 904)
    _palm(g, "LeaningDate", (13.55, 13.3, 0), 28, 8.51, 1.2, 71)
    g.instance("LeaningDate", (13.82, -13.1, 0), 155)
    g.instance("LeaningDate", (-17.8, -14.5, -.03), 73)

    _vehicle(g, "Carrier", (-15.68, -9.79, -.03), 5, "convoy")
    _vehicle(g, "Scout", (-14.99, -12.23, -.03), 5, "olive")
    _vehicle(g, "Pickup", (16.36, 10.98, -.03), -114, "ivory")
    _vehicle(g, "Wreck", (-20.77, -12.19, -.03), 4, "rust")
    g.instance("Wreck", (15.27, 16.9, -.03), -53)
    _checkpoint(g)
    _utility(g)
    _verge(g)

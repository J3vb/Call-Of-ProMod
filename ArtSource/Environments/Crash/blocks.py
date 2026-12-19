"""Original street buildings. Ground is at zero, front is -Y, units are metres."""
from math import cos, sin, tau
from random import Random

import architecture


GROUND = .08
UPPER = 3.50
ROOF = 6.92


def solid(g, mat, center, size):
    g.box(mat, center, size)
    g.collider(center, size)


class Elevation(architecture.Wall):
    """Local positive depth points into the street. Openings are cut through both skins."""

    def __init__(self, g, origin, axis):
        super().__init__(g, origin, axis)
        self.width = 12 if axis[0] else 9.44

    def panel(self, mat, x, z, width, height):
        self.box(mat, x, -.14, z, width, .28, height)
        size = (width, .28, height) if self.axis[0] else (.28, width, height)
        self.g.collider(self.point(x, -.14, z), size)

    def wall(self, mat, trim, base, openings):
        """Each aperture supplies the centre, width and optionally sill height."""
        cursor = -self.width/2
        top = base + 3.20
        for x, width, sill in (*openings, (self.width/2, 0, 0)):
            edge = x-width/2
            assert edge > cursor
            center = (edge+cursor)/2
            self.panel(mat, center, base+1.6, edge-cursor, 3.20)
            self.box("cement", center, .009, base+.16, edge-cursor, .045, .32)
            self.box(trim, center, -.282, base+.46, edge-cursor, .014, .92)
            self.box("wood_dark", center, -.29, base+.93, edge-cursor, .018, .035)
            self.box("cement", center, -.292, base+.052, edge-cursor, .028, .104)
            if not width:
                break
            if sill:
                self.panel(mat, x, base+sill/2, width, sill)
                self.box("chalk", x, -.07, base+sill, width+.24, .556, .09)
                self.box(trim, x, -.282, base+min(sill, .92)/2, width, .014, min(sill, .92))
            crown = base+2.6
            self.panel(mat, x, (crown+top)/2, width, top-crown)
            self.box("cement", x, -.073, crown+.076, width+.38, .52, .15)
            for sign in (-1, 1):
                u = x+sign*(width/2+.055)
                self.box(trim, u, .016, (base+sill+crown)/2, .11, .069, 2.6-sill)
                self.box("wood_dark", u, -.29, (base+sill+crown)/2, .097, .05, 2.6-sill)
                for h in (.18, 1.26):
                    self.box("rust", u, .052, base+sill+h, .097, .024, .128)
                if not sill:
                    self.box("chalk", u, .038, base+.27, .16, .117, .55)
            cursor = x+width/2

    def arch(self, x, width, accent):
        """Small voussoirs follow a shallow arch above the rectangular passage."""
        def corner(i, outer, d):
            angle = tau*i/32
            return x+cos(angle)*(width/2+.155*outer), d, GROUND+2.6+sin(angle)*(.433+.133*outer)

        for i in range(16):
            a, b = i+.03, i+.97
            mat = accent if i % 2 else "chalk"
            self.face(mat, corner(a, 0, .155), corner(a, 1, .155),
                      corner(b, 1, .155), corner(b, 0, .155))
            for k in (0, 1):
                self.face(mat, corner(a, k, .155), corner(b, k, .155),
                          corner(b, k, 0), corner(a, k, 0))
        for sign in (-1, 1):
            u = x+sign*(width/2+.084)
            self.box("sand", u, .09, 1.39, .168, .18, 2.62)
            for h in (.25, 2.54):
                self.box(accent, u, .126, h, .34, .27, .226)
                self.box("chalk", u, .142, h+.12, .39, .292, .053)

    def scar(self, x, z, w, h, seed):
        self.erosion(x, z, w, h, seed, brick=True)
        rng = Random(seed)
        for direction in (-1, 1):
            a, b = x, z+direction*h*.38
            for i in range(7):
                u, v = a+rng.uniform(-.135, .12), b+direction*rng.uniform(.028, .082)
                self.face("wood_dark", (a, .026, b), (a+.024-i*.003, .026, b),
                          (u+.021-i*.003, .026, v), (u, .026, v))
                a, b = u, v

    def chips(self, x, z, seed):
        """Pitted plaster with a light fractured rim and an irregular dark core."""
        rng = Random(seed)
        for i in range(13):
            u = x+rng.uniform(-.35, .35)
            v = z+rng.uniform(-.38, .38)+.27*(u-x)
            radius = rng.uniform(.026, .089)
            rim = [(cos(j*tau/8)*radius*rng.uniform(.72, 1.42),
                    sin(j*tau/8)*radius*rng.uniform(.65, 1.28)) for j in range(8)]
            for k, (color, scale) in enumerate((("chalk", 1.12), ("metal", .83), ("wood_dark", .44))):
                self.face(color, *((u+a*scale, .009+.003*k+.0005*i, v+b*scale+.005*k) for a,b in rim))

    def drain(self, x, h):
        self.g.tube("metal", [self.point(x, d, z) for d, z in
                              ((.29, .13), (.105, .33), (.105, h-.46), (.25, h-.29),
                               (.25, h+.31), (-.33, h+.31))], .061, 10)
        for i in range(round(h/1.26)):
            self.box("rust", x, .09, .66+i*1.26, .152, .18, .046)
        self.box("cement", x, .13, 1.67, .331, .205, .46)
        self.box("metal", x, .25, 1.68, .28, .064, .355)
        for k in range(4):
            self.box("black", x, .284, 1.68+k*.033, .184, .01, .012)


def shell(g, name, mat, trim, portals):
    g.group = "Buildings"
    g.asset(name)
    front = Elevation(g, (0, -5), (1, 0))
    rear = Elevation(g, (0, 5), (-1, 0))
    left = Elevation(g, (-6, 0), (0, -1))
    right = Elevation(g, (6, 0), (0, 1))
    walls = front, rear, left, right
    solid(g, "cement", (0, 0, -.02), (12, 10, .20))
    for wall, cuts in zip(walls, portals, strict=True):
        wall.wall(mat, trim, GROUND, cuts)
    # Inlaid tile border, suspended light fittings and surface conduit.
    for k in (-1, 1):
        g.box(trim, (k*5.31, 0, .085), (.13, 8.74, .012))
        g.box(trim, (0, k*4.31, .085), (10.53, .13, .012))
        g.box("metal", (1.63, k*2.7, 3.241), (1.57, .34, .097))
        for s in (-1, 1):
            g.cyl("cream", (.925, k*2.7+s*.067, 3.192), (2.33, k*2.7+s*.067, 3.192), .029, 6)
        end = -3.27 if name == "LanternHouse" else -5.77
        g.box("wood_dark", ((end+5.77)/2, k*1.95, 3.195), (5.77-end, .17, .18))
    g.box("wire", (1.63, 0, 3.265), (.028, 9.53, .033))
    for wall in walls:
        wall.box("cement", 0, .05, UPPER-.11, wall.width+.23, .165, .22)
        wall.box("chalk", 0, .064, UPPER-.038, wall.width+.31, .19, .072)
    rear.drain(5.52, UPPER if name == "CopperMarket" else ROOF)
    return walls


def parapet(g, z, mat, breach=False):
    for sign in (-1, 1):
        runs = [(-6, 6, .69)]
        if sign < 0 and breach:
            runs = [(-6, -4.1, .69), (-4.1, -3.64, .48), (-3.64, -3.1, .27),
                    (-3.1, -2.05, .11), (-2.05, -1.7, .39), (-1.7, 6, .69)]
            for i in range(7):
                x = -3.98+.347*i
                g.cyl("rust", (x, -4.84, z), (x+.18*cos(i), -4.88, z+.77+.13*sin(i)), .015, 6)
                g.box("brick", (x, -4.51+.27*cos(i), z+.064), (.25, .22, .128), i*37)
        for a, b, h in runs:
            solid(g, mat, ((a+b)/2, sign*4.86, z+h/2), (b-a, .28, h))
            if h > .66:
                g.box("chalk", ((a+b)/2, sign*4.86, z+h), (b-a, .385, .084))
        solid(g, mat, (sign*5.86, 0, z+.345), (.28, 9.44, .69))
        g.box("chalk", (sign*5.86, 0, z+.69), (.385, 9.41, .084))


def stair(g):
    # A full-height slot above a straight flight leaves 2 m landings at both ends.
    solid(g, "sand", (1.30, 0, UPPER-.11), (9.4, 10, .22))
    for sign in (-1, 1):
        solid(g, "sand", (-4.70, sign*3.86, UPPER-.11), (2.6, 2.28, .22))
    tread = 5.44/18
    for i in range(18):
        h = (UPPER-GROUND)*(i+1)/18
        y = -2.72+tread*(i+.5)
        solid(g, "plaster", (-4.56, y, GROUND+h/2), (2.32, tread, h))
        g.box("chalk", (-4.56, y, GROUND+h-.026), (2.32, tread+.02, .055))
        g.box("wood_dark", (-4.56, y-tread/2-.012, GROUND+h-.056), (2.32, .018, .061))
    # Right cheek supports the stair and separates the room from the stairwell.
    solid(g, "brick", (-3.31, 0, 1.677), (.18, 5.44, 3.20))
    solid(g, "sand", (-3.31, 0, UPPER+.464), (.18, 5.44, .928))
    g.box("wood_dark", (-3.31, 0, UPPER+.935), (.243, 5.5, .078))
    solid(g, "sand", (-4.56, -2.80, UPPER+.46), (2.32, .16, .92))
    g.box("wood_dark", (-4.56, -2.8, UPPER+.935), (2.32, .23, .078))
    for x in (-5.58, -3.51):
        g.cyl("wood_dark", (x, -2.72, 1.07), (x, 2.72, 4.49), .044)
        for i in range(7):
            z = .17+i*.57
            g.cyl("metal", (x, -2.72+i*5.44/6, z-.12), (x, -2.72+i*5.44/6, z+.9), .024)


def lantern_house(g, outside_stair=False):
    template = "StairHouse" if outside_stair else "LanternHouse"
    f, b, l, r = shell(g, template, "plaster", "sea_paint", (
        [(-4, 2.3, 0), (2.3, 2.5, .97)], [(-1.6, 2.5, 0), (3.4, 1.5, 1.13)],
        [], [(-2.39, 1.78, .97), (1.7, 2.34, 0)]))
    stair(g)
    f.wall("sea_paint", "chalk", UPPER, [(-3.48, 1.87, .987), (1.8, 2.6, 0)])
    b.wall("sea_paint", "chalk", UPPER, [(-3.68, 1.75, .97), (3.5, 2.15, .97)])
    l.wall("sea_paint", "chalk", UPPER, [(-2.56, 1.8, .97), (1.55, 1.76, .97)])
    east = (3.80, 1.62, 0) if outside_stair else (2.0, 1.78, .97)
    r.wall("sea_paint", "chalk", UPPER, [(-2.04, 2.5, .97), east])
    solid(g, "cement", (0, 0, ROOF-.11), (12.36, 10.36, .22))
    parapet(g, ROOF, "sea_paint", breach=True)
    f.ac(4.61, 5.23)
    b.ac(-.83, 4.5)
    f.scar(-1.78, 4.98, 1.28, 1.94, 6)
    f.scar(-.98, 1.19, 2.88, 1.29, 13)
    l.scar(.5, 1.94, 4.8, 1.97, 8)
    l.window(3.12, .72, 1.2, 1.52, "boards")
    l.window(-3.05, .86, 1.5, 1.61, "shut")
    r.scar(-.41, 5.57, .73, 1.26, 56)
    f.drain(-5.65, ROOF)
    f.awning(-3.4, 6.43, 2.88, "red", 1.2)
    f.chips(4.95, 1.69, 23)
    f.scar(4.81, .78, 1.44, .83, 47)
    b.chips(.94, 1.85, 24)
    # Painted louvres pulled clear of the lower opening.
    for sign in (-1, 1):
        x = 2.3+sign*1.67
        f.box("wood_dark", x, .085, 1.87, .545, .11, 1.48)
        for j in range(11):
            f.box("sea_paint", x, .14, 1.22+j*.13, .52, .043, .115)
        for side in (-1, 1):
            f.box("sea_paint", x+side*.293, .132, 1.87, .069, .11, 1.55)
    # The balcony is accessible through the wide first-floor door.
    solid(g, "cement", (1.8, -6.1, UPPER-.11), (5.71, 2.2, .22))
    solid(g, "sea_paint", (1.8, -7.09, UPPER+.47), (5.71, .22, .94))
    g.box("chalk", (1.8, -7.09, UPPER+.95), (5.82, .31, .108))
    for x in (-.94, 4.54):
        solid(g, "sea_paint", (x, -5.99, UPPER+.47), (.22, 1.98, .94))
        g.box("chalk", (x, -5.99, UPPER+.95), (.305, 1.96, .108))
        g.cyl("wood_dark", (x, -7.09, 4.46), (x, -7.09, 6.27), .076, 8)
    for i in range(14):
        f.box("sand", -.52+i*.357, 2.219, 4.068, .239, .051, .443)
        f.box("sea_paint", -.52+i*.357, 2.248, 4.068, .147, .027, .357)
    f.awning(1.8, 6.59, 5.96, "wood_dark", 2.27)
    architecture.tank(g, -3.44, 1.8, ROOF)
    architecture.aerial(g, -1.18, 3.3, ROOF)
    architecture.dish(g, 3.97, -2.48, ROOF, 134)
    # Short divider offsets the sightline between ground-level doors.
    solid(g, "sand", (-.53, -.68, 1.68), (.28, 3.08, 3.2))
    g.box("sea_paint", (-.53, -.68, .53), (.302, 3.12, .91))
    for i, mat in enumerate(("red", "cream", "sea_paint")):
        y = -1.81+i*.834
        g.box("wood_dark", (-.353, y, 1.87), (.085, .72, 1.14))
        g.box(mat, (-.305, y, 1.87), (.024, .649, 1.06))
        for j in range(3):
            g.box("wood", (-.288, y, 1.47+j*.097), (.017, .52-j*.073, .027))
    solid(g, "wood_dark", (1.15, 1.6, UPPER+.49), (2.42, .65, .98))
    g.box("wood", (1.15, 1.6, UPPER+.99), (2.49, .72, .071))
    for i in range(4):
        g.box("wood", (.294+i*.576, 1.27, UPPER+.53), (.537, .042, .742))
        g.box("metal", (.294+i*.576, 1.235, UPPER+.765), (.168, .061, .041))

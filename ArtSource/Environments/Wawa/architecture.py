"""Architectural shells for the screenshot study. Distances are in metres.

The front of each asset faces local -Y. The side helpers use coordinates
(across, outward, height) so the same window and canopy fit any wall.
"""
import math
from random import Random


class Wall:
    def __init__(self, g, origin=(0, 0), axis=(1, 0)):
        self.g, self.origin, self.axis = g, origin, axis
        self.yaw = math.degrees(math.atan2(axis[1], axis[0]))

    def point(self, x, d, z):
        i, j = self.axis
        return self.origin[0] + x*i + d*j, self.origin[1] + x*j - d*i, z

    def box(self, mat, x, d, z, width, depth, height):
        self.g.box(mat, self.point(x, d, z), (width, depth, height), self.yaw)

    def bar(self, mat, start, end, radius, n=6):
        self.g.cyl(mat, self.point(*start), self.point(*end), radius, n)

    def face(self, mat, *points):
        self.g.face(mat, [self.point(*p) for p in points])

    def window(self, x, z, w=1.2, h=1.56, style="shut", canopy=None):
        """Sill elevation z. Recess liners, woodwork and overhanging drip edge."""
        c = z + h/2
        self.box("cement", x, .027, c, w+.16, .08, h+.16)
        self.box("black", x, .071, c, w, .05, h)
        self.box("plaster", x, .093, z-.04, w+.28, .22, .095)
        for side in (-1, 1):
            self.box("wood_dark", x+side*(w/2-.025), .11, c, .058, .078, h)
        for v in (z+.04, z+h-.04):
            self.box("wood_dark", x, .11, v, w-.1, .075, .075)

        if style in ("glass", "open", "bars"):
            self.box("dustyglass", x, .108, c, w-.13, .02, h-.16)
            for i in range(-1, 2):
                self.box("wood_dark", x+i*w/4, .14, c, .038, .06, h-.12)
            self.box("wood_dark", x, .14, z+h*.69, w, .055, .05)
        if style in ("open", "shut", "half"):
            width = min(w*.27, .53) if style == "open" else w*.48
            gap = (w+width)/2+.05 if style == "open" else w*.243
            for side in (-1, 1):
                if style == "half" and side == 1:
                    continue
                cx = x+side*gap
                self.box("wood_dark", cx, .118, c, width, .052, h-.085)
                for k in (-1, 1):
                    self.box("silt", cx+k*(width/2-.035), .16, c, .062, .05, h-.085)
                rows = max(4, round((h-.15)/.091))
                pitch = (h-.15)/rows
                for i in range(rows):
                    b = z+.082+i*pitch
                    a = width/2-.055
                    self.face("silt", (cx-a, .191, b), (cx+a, .191, b),
                              (cx+a, .15, b+pitch*.85), (cx-a, .15, b+pitch*.85))
                for i in (-1, 0, 1):
                    self.box("silt", cx, .163, c+i*(h/2-.085), width, .062, .068)
        if style == "bars":
            for k in range(-4, 5):
                self.bar("metal", (x+k*w/10, .22, z), (x+k*w/10, .22, z+h), .018)
            for k in range(1, 6):
                self.box("metal", x, .211, z+k*h/6, w+.12, .036, .038)
        if style == "boards":
            for i in range(7):
                self.box(("silt", "wood", "silt")[i % 3], x, .13, z+(i+.5)*h/7,
                         w-.08, .045, h/7-.022)
            for k in (-1, 1):
                self.box("rust", x+k*w*.31, .17, c, .071, .042, h+.06)
        if canopy:
            self.awning(x, z+h+.16, w+.38, canopy)

    def awning(self, x, z, w, color, depth=.78):
        """Sagging striped canvas, scalloped valance and folded steel struts."""
        count = round(w/.156)
        for i in (-1, 1):
            u = x+i*(w*.5-.09)
            self.bar("rust", (u, .04, z-.76), (u, depth, z-.32), .017)
        self.bar("metal", (x-w/2, depth, z-.33), (x+w/2, depth, z-.33), .019)
        for k in range(count):
            u = x-w*.5 + k*w/count
            v = u + w/count
            col = color if k % 2 == 0 else "cream"
            for d, e, y, t in ((.015, depth*.52, z, z-.205),
                               (depth*.52, depth, z-.205, z-.32)):
                self.face(col, (u, e, t), (v, e, t), (v, d, y), (u, d, y))
            self.face(col, (u, depth, z-.46), ((u+v)/2, depth, z-.5),
                      (v, depth, z-.46), (v, depth, z-.32), (u, depth, z-.32))

    def door(self, x, z, mat="teal"):
        self.box("cement", x, .023, z+1.12, 1.36, .12, 2.37)
        self.box("wood_dark", x, .091, z+1.09, 1.16, .05, 2.18)
        self.box(mat, x, .135, z+1.07, 1.06, .048, 2.14)
        for i in (-1, 1):
            for h in (.56, 1.58):
                self.box("metal", x+i*.24, .167, z+h, .406, .02, .87)
                self.box(mat, x+i*.24, .182, z+h, .366, .021, .815)
        self.box("rust", x+.43, .2, z+1.01, .08, .045, .18)
        self.bar("metal", (x+.27, .246, z+1.06), (x+.43, .246, z+1.06), .023)
        self.box("cement", x, .14, z+.04, 1.43, .41, .083)

    def garage(self, x, w):
        self.box("cement", x, .06, 1.38, w+.34, .18, 2.87)
        self.box("black", x, .152, 1.37, w+.08, .032, 2.74)
        for i in range(27):
            self.box("metal", x, .18, .05+i*.1, w, .047, .094)
        for i in (-1, 1):
            self.box("silt", x+i*(w/2+.055), .205, 1.37, .1, .13, 2.74)
            self.box("black", x+i*.68, .214, .42, .24, .05, .047)
        self.box("cement", x, .107, 2.825, w+.6, .44, .197)

    def balcony(self, x, z, w, depth=1.18, supports=False):
        self.box("cement", x, depth/2-.02, z-.11, w, depth+.06, .22)
        self.box("plaster", x, depth, z-.051, w+.02, .09, .11)
        for h in (.14, .78, .93):
            mat = "rust" if h == .93 else "metal"
            self.box(mat, x, depth-.09, z+h, w-.16, .04, .045)
            for s in (-1, 1):
                self.box(mat, x+s*(w/2-.085), depth/2, z+h, .04, depth-.145, .045)
        count = round((w-.16)/.27)
        for i in range(count+1):
            a = x+(i/count-.5)*(w-.16)
            thickness = .05 if i % 4 == 0 or i == count else .021
            self.box("metal", a, depth-.09, z+.473, thickness, .035, .946)
        for s in (-1, 1):
            self.box("metal", x+s*(w/2-.085), depth*.5, z+.473, .04, .038, .946)
        if supports:
            count = max(2, round(w/1.23))
            for i in range(count):
                u = x+w*((i+.5)/count-.5)
                self.bar("wood_dark", (u, .02, z-1.11), (u, depth-.13, z-.2), .095, 4)

    def ac(self, x, z):
        self.box("cement", x, .231, z, 1.04, .47, .71)
        self.bar("black", (x-.119, .46, z), (x-.119, .49, z), .291, 18)
        self.bar("metal", (x-.119, .48, z), (x-.119, .512, z), .091, 10)
        for k in range(-3, 4):
            self.box("metal", x-.119, .508, z+.064*k, .52, .035, .02)
        for i in range(6):
            self.box("metal", x+.26+.031*i, .478, z, .017, .026, .46)
        for i in (-1, 1):
            self.box("rust", x+i*.32, .25, z-.389, .064, .512, .079)
        self.g.tube("metal", [self.point(x+.53, .163, z), self.point(x+.7, .093, z-.12),
                              self.point(x+.7, .093, z-.95), self.point(x+.45, 0, z-1)], .024, 6)

    def erosion(self, x, z, w, h, seed, brick=False):
        """A ragged edge, aggregate exposed through chipped plaster and run-off."""
        rng = Random(seed)
        edges = []
        for i in range(33):
            a = i * math.tau/32
            r = rng.uniform(.72, 1) if i else .85
            edges.append((math.cos(a)*w*r*.5, math.sin(a)*h*r*.5))
        edges[-1] = edges[0]
        for (u, v), (p, q) in zip(edges, edges[1:]):
            self.face("cement", (x, .012, z), (x+u, .012, z+v), (x+p, .012, z+q))
            if brick:
                self.face("brick", (x, .022, z), (x+.92*u, .022, z+.92*v),
                          (x+.92*p, .022, z+.92*q))
            if rng.random() < .34:
                a = x+u*1.08
                b = z+v*1.09
                self.face("cement", (a-.045, .015, b), (a, .015, b-rng.uniform(.072, .205)),
                          (a+.051, .015, b+.013))


def house(g, name, location, yaw, width, depth, floors, mat, base="brick"):
    g.asset(name, (*location, 0), yaw)
    h = floors*3.1
    g.box(base, (0, depth/2, 1.5), (width, depth, 3.2))
    g.box(mat, (0, depth/2, (h+3.1)/2), (width, depth, h-3.1))
    for k in range(1, floors+1):
        g.box("cement", (0, depth/2, k*3.1), (width+.174, depth+.178, .166))
    g.box("cement", (0, depth/2, .2), (width+.067, depth+.07, .42))
    g.box("cement", (0, depth/2, h+.297), (width, depth, .53))
    for sign in (-1, 1):
        x = sign*(width/2-.128)
        y = depth/2+sign*(depth/2-.128)
        g.box(mat, (x, depth/2, h+.74), (.256, depth-.51, .38))
        g.box(mat, (0, y, h+.74), (width, .256, .38))
        g.box("chalk", (x, depth/2, h+.963), (.36, depth-.62, .08))
        g.box("chalk", (0, y, h+.963), (width+.104, .36, .08))
    front = Wall(g)
    left = Wall(g, (-width/2, depth/2), (0, -1))
    right = Wall(g, (width/2, depth/2), (0, 1))
    for side in (left, right):
        for k in range(1, floors):
            side.window(-depth*.25, 3.1*k+.83, 1.13, 1.52, "shut", "teal" if k == 1 else None)
            side.window(depth*.25, 3.1*k+.83, 1.31, 1.52, "glass")
    front.bar("metal", (width/2-.21, .075, .31), (width/2-.21, .075, h+.36), .058)
    for k in range(floors):
        front.box("rust", width/2-.21, .081, 3.1*k+.8, .14, .138, .046)
    return front, left, right


def tank(g, x, y, z):
    """Elevated corrugated header tank on a braced square stand."""
    corners = [(x-.63, y-.63), (x+.63, y-.63), (x+.63, y+.63), (x-.63, y+.63)]
    for i, (u, v) in enumerate(corners):
        a, b = corners[(i+1) % 4]
        g.cyl("metal", (u, v, z), (u, v, z+1.62), .075, 6)
        g.cyl("metal", (u, v, z+.14), (a, b, z+1.5), .042, 6)
        g.cyl("metal", (a, b, z+.14), (u, v, z+1.5), .042, 6)
    g.cyl("silt", (x, y, z+.81), (x, y, z+1.61), .19, 20, .985)
    g.cyl("cement", (x, y, z+1.6), (x, y, z+4), .99, 24)
    for h in (1.61, 2.04, 3.47, 3.96):
        g.cyl("metal", (x, y, z+h), (x, y, z+h+.058), 1.02, 24)
    g.cyl("cement", (x, y, z+4), (x, y, z+4.18), 1, 24, .36)
    g.tube("rust", [(x+.63, y+.86, z+.1), (x+.63, y+.86, z+4.23),
                    (x+.63, y+.4, z+4.23), (x+.63, y+.4, z+4)], .042, 7)


def dish(g, x, y, z, yaw):
    g.cyl("metal", (x, y, z), (x, y, z+1.32), .05, 7)
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)

    def point(d, u=0, v=0):
        return x+c*u-s*(d*.94-v*.34), y+s*u+c*(d*.94-v*.34), z+1.28+v*.94+d*.34

    ring = [point(.18, .78*math.cos(i*math.tau/24), .78*math.sin(i*math.tau/24))
            for i in range(24)]
    for i, p in enumerate(ring):
        g.face("cement", [point(0), p, ring[i-1]])
        if i % 8 == 2:
            g.cyl("metal", p, point(.72), .014, 5)
    g.cyl("metal", point(.61), point(.82), .071, 8)


def aerial(g, x, y, h, dx=1.64):
    g.cyl("metal", (x, y, h), (x, y, h+2.67), .025, 6)
    g.cyl("metal", (x-dx/2, y, h+2.6), (x+dx/2, y, h+2.6), .016, 5)
    for i in range(7):
        a = x+dx*(i/6-.5)
        b = .26+.045*i
        g.cyl("metal", (a, y-b, h+2.63), (a, y+b, h+2.63), .014, 5)
    g.cyl("metal", (x-.84, y, h+2.17), (x+.84, y, h+2.17), .018, 6)


def plant(g, x, y, z):
    g.cyl("rust", (x, y, z), (x, y, z+.39), .15, 10, .24)
    g.cyl("wood_dark", (x, y, z+.39), (x, y, z+.415), .247, 10)
    for k in range(7):
        a = k*math.tau/7
        u, v = math.sin(a), math.cos(a)
        h = .95 + .3*math.sin(k*7)
        g.cyl("frond", (x, y, z+.41), (x+u*.26, y+v*.26, z+h), .022, 5)
        g.ball("leaf" if k % 3 else "frond", (x+u*.26, y+v*.26, z+h), (.117, .067, .209), 6)


def west(g):
    front, left, right = house(g, "BazaarFlats", (-12.5, .25), 90, 17.5, 9.5, 4, "chalk")
    for x in (-5.85, 0, 5.85):
        front.garage(x, 3.19)
    left.garage(0, 3.14)
    right.ac(-.4, 5.21)
    right.ac(-.46, 8.29)
    front.erosion(-3.64, 1.07, 1.07, 1.17, 7)
    for i, z in enumerate((3.1, 6.2, 9.3)):
        if i == 1:
            for x in (-7.02, -4.46):
                front.window(x, z+.78, 1.03, 1.55, "open", "teal")
        else:
            front.window(-5.84, z+.747, 3.12, 1.77, "open", "ochre" if i else None)
        for k, x in enumerate((-1.37, 3.23)):
            front.door(x, z, "teal" if (i+k) % 2 == 0 else "silt")
            front.window(x+1.94, z+.785, 1.04, 1.44, "half" if k else "shut")
            front.balcony(x+.38, z+.03, 2.85, 1.19)
        front.window(7.21, z+.8, 1.06, 1.54, "shut")
        if i == 2:
            front.awning(2.16, z+2.718, 10.35, "red", 1.62)
            left.awning(0, z+2.71, 8.74, "ochre", .73)
        elif i == 1:
            front.awning(3.57, z+2.61, 2.79, "ochre", 1.5)
    plant(g, 4.59, -.43, 6.23)
    # Sunshade visible from above, tucked under the red canvas.
    g.cyl("wood_dark",(3.41,-.82,6.23),(3.41,-.82,8.52),.027,8)
    def rim(i):
        a = i*math.tau/12
        return (3.41+.97*math.cos(a),-.82+.97*math.sin(a),8.12)
    for i in range(12):
        g.face("ochre",[(3.41,-.82,8.54),rim(i),rim(i+1)])
        g.cyl("wood_dark",(3.41,-.82,8.5),rim(i),.012,5)
    g.box("chalk", (-.17, 2.99, 14.11), (5.06, 3.74, 2.41))
    g.box("cement", (-.17, 2.99, 15.36), (5.32, 4.04, .16))
    tank(g, -4.96, 2.2, 12.96)
    dish(g, .89, 2.3, 15.44, -58)
    aerial(g, -2.04, 2.7, 15.44)
    g.box("teal", (7.02, 2.02, 13.78), (1.84, 1.45, 1.71))
    for k in range(7):
        g.box("glass", (6.28+k*.249, 1.28, 13.79), (.121, .067, 1.3))


def north(g):
    f, left, right = house(g, "MintHouse", (-8.49, 15.72), 0, 9.81, 8.89, 3, "chalk", "cement")
    for k in (1, 2):
        for i, x in enumerate((-3.36, -1.16, 1.16, 3.36)):
            f.window(x, k*3.1+.77, 1.17, 1.54, "shut", ("ochre", "red", "teal")[(k+i) % 3])
        right.ac(0, 3.1*k+1.51)
    f.ac(-.12, 4.59)
    f.erosion(1.37, 6.43, 1.75, .54, 4)
    tank(g, -2.91, 2.96, 9.86)
    dish(g, 1.02, 1.35, 9.86, -123)
    dish(g, 2.41, 3.02, 9.86, -143)
    aerial(g, -.78, 3.4, 9.86)
    g.box("teal", (3.15, 5.56, 10.52), (2.31, 1.69, 1.33))
    for k in range(8):
        g.box("glass", (2.17+k*.274, 4.692, 10.53), (.179, .037, .89))

    f, left, right = house(g, "CactusTerrace", (5.52, 15.39), 0, 14.61, 8.1, 2, "plaster")
    f.door(0, 3.1)
    for i in (-1, 1):
        f.window(i*4.29, 3.99, 3.18, 1.34, "boards")
        f.window(i*4.56, 1.1, 2.44, 1.39)
    f.balcony(0, 3.10, 14.6, 1.41)
    plant(g, 1.97, -.72, 3.1)
    plant(g, -6.79, -1.02, 3.1)
    f.erosion(1.84, 4.96, .73, 1.74, 15)
    f.box("cement", 0, .068, 6.352, 14.76, .239, .76)
    g.box("chalk", (-.47, 6.41, 7.61), (4.11, 3.2, 1.72))
    aerial(g, -1.59, 5.91, 8.46)


def east(g):
    f, left, right = house(g, "CourtyardLoggias", (22.52, 8.32), -90, 11.56, 8.2, 3, "plaster", "cement")
    for k in (1, 2):
        z = k*3.1
        f.box("silt", -.31, .035, z+1.52, 6.07, .107, 2.95)
        f.door(-.19, z, "wood_dark")
        f.window(-2.01, z+.78, 1.27, 1.41)
        f.box("cement", -.31, .67, z, 6.39, 1.51, .239)
        f.box("plaster", -.31, .67, z+2.98, 6.39, 1.51, .319)
        for x in (-3.38, 2.76):
            f.box("plaster", x, .71, z+1.5, .276, 1.47, 3.04)
        for x in (-3.34, -.31, 2.72):
            f.box("chalk", x, 1.303, z+.55, .28, .292, 1.08)
        for h in (.28, .92):
            f.box("cement", -.31, 1.32, z+h, 6.21, .237, .152)
        for i in range(28):
            x = i*.211-3.27
            for h in (z+.32, z+.583):
                f.bar("plaster", (x, 1.32, h), (x+.211, 1.32, h+.27), .028, 4)
                f.bar("plaster", (x+.211, 1.32, h), (x, 1.32, h+.27), .028, 4)
        f.awning(-.31, z+2.835, 6.61, "cement", 1.88)
        f.window(-4.54, z+.91, .78, 1.32, "shut", "ochre")
        f.ac(4.79, z+1.62)
        f.erosion(3.65, z+1.37, .88, 2.44, k+4)
    aerial(g, 3.79, 1.43, 9.86)
    aerial(g, 1.79, 5.36, 9.86, 2.1)

    f, left, right = house(g, "OchreDuplex", (22.26, -7.24), -90, 15.92, 9.23, 3, "ochre", "cement")
    for k in (1, 2):
        z = k*3.1
        for sign in (-1, 1):
            f.window(sign*3.98, z+.74, 3.09, 1.63, "boards", "blue" if k == 2 else None)
            for x in (1.41, 6.56):
                f.window(sign*x, z+.75, .81, 1.59, "half")
    f.box("cement", 0, .091, 6.25, 16.02, .112, .23)
    g.box("plaster", (1.56, 5, 10.53), (4.91, 3.84, 1.38))
    g.box("cement", (1.56, 5, 11.24), (5.12, 4.03, .14))


def south(g):
    f, left, right = house(g, "RadioShop", (7.225, -13.6), 180, 10.45, 7.2, 2, "lime", "lime")
    f.window(-2.87, 1.06, 1.4, 1.39, "bars")
    f.window(-1.10, 1.06, 1.4, 1.39, "bars")
    f.door(.626, 0)
    f.erosion(2.59, 1.78, 1.76, 2.24, 21, True)
    f.erosion(-3.37, .59, 1.72, .62, 16, True)
    f.balcony(-1.19, 3.18, 3.97, .67, True)
    for i in range(4):
        f.window(i*1.72-3.86, 3.81, 1.14, 1.47, "half" if i == 2 else "shut",
                 "teal" if i < 2 else "red")
    f.ac(2.57, 4.71)
    f.window(4.12, 3.82, .93, 1.49)
    g.box("plaster", (-1.71, 3.48, 7.67), (3.64, 3.08, 1.83))
    g.box("cement", (-1.71, 3.48, 8.64), (3.78, 3.27, .17))
    dish(g, -2.84, 1.1, 6.76, -166)
    dish(g, .97, .99, 6.76, -127)
    aerial(g, -1.41, 3.24, 8.71)
    for row in range(2):
        for i in range(5-row):
            g.ball("sand",(4.78-i*.54-row*.25,.26,7.19+.165*row),(.303,.23,.118),10)
    for x in (4.39,5.08):
        for y in (.63,1.52):
            g.cyl("rust",(x,y,6.31),(x,y,7.58),.035,6)
    g.box("teal",(4.735,1.075,7.88),(.86,1.06,.83))
    for i in range(6):
        g.box("wire",(4.735,.533,7.625+.106*i),(.71,.026,.057))

    f, left, right = house(g, "SouthResidences", (-5.96, -16.57), 180, 12.3, 8.2, 4, "plaster")
    for k in (1, 2, 3):
        z = k*3.1
        for s in (-1, 1):
            f.window(3.14*s, z+.78, 2.34, 1.67, "shut" if k == 1 else "glass")
            if k > 1:
                f.door(1.18*s, z, "silt")
                f.balcony(2.83*s, z+.04, 5.55, 1.51)
            else:
                f.ac(1.11*s, z+.87)
    f.erosion(5.36, 7.12, .91, 2.55, 2)
    g.box("cement", (1.05, 4.91, 13.97), (4.1, 4.63, 2.13))


def skyline(g):
    # Stepped tower visible over the low terrace, then progressively simpler
    # apartment blocks in the sightlines between the detailed buildings.
    g.asset("CornicheTower", (1.1, 43.1, 0), 12)
    g.box("plaster", (0, 0, 14.04), (19.5, 13.5, 28.08))
    for k in range(9):
        z = k*3.12
        for sign in (-1, 1):
            g.box("silt", (0, sign*6.79, z+1.82), (18.7, .103, 1.61))
            g.box("silt", (sign*9.79, 0, z+1.82), (.103, 12.63, 1.61))
            for i in range(12):
                g.box("cement", (i*1.62-8.91, sign*6.84, z+1.82), (.163, .145, 1.73))
        g.box("chalk", (0, 0, z+2.98), (20.47, 14.47, .36))
    g.box("cement", (-1.23, 0, 29.08), (11.41, 8.22, 2.04))

    g.asset("DistantCourt", (-32.89, -11.71, 0), 90)
    g.box("cement", (0, 0, 6.18), (12.08, 9.8, 12.36))
    for k in range(4):
        z = k*3.1
        g.box("plaster", (0, 0, z+3.1), (12.4, 10.02, .241))
        for i in range(5):
            g.box("silt", (i*2.39-4.78, -4.93, z+1.67), (1.32, .114, 1.58))
        for i in range(4):
            g.box("silt", (6.08, i*2.46-3.69, z+1.67), (.113, 1.37, 1.58))
    g.box("plaster", (3.19, .58, 13.42), (4.03, 4.36, 2.01))
    aerial(g, 2.77, .49, 14.4)
    for x, y, z, angle in [(-32, 4.4, -2, 90), (-25, 21, 0, 60), (-17, 38, -.4, 0),
                           (41, 8, 0, -90), (33, -19, -3.2, -119), (21, -28, -5, 192),
                           (22, 29, -4.4, -26),
                           (-5, -38, -3, 180), (-19, -31, -1, 145)]:
        g.instance("DistantCourt", (x, y, z), angle)


def build(g):
    g.mat("silt", "#897761", "wood", 2)
    g.mat("lime", "#b6b4a2", "plaster", 4)
    g.mat("dustyglass", "#776f61", "glass", 2)
    west(g)
    north(g)
    east(g)
    south(g)
    skyline(g)

"""Ground pieces, the dry stream with its bridges, trees, hedges, grass and crops.

Stream and track pieces join end to end: both ends share one cross-section. The turf edge
of a stream piece lies at ground level, so the ground below it needs a hole.
"""
from random import Random

from kit import *

GREEN = ("leaf_a", "leaf_b", "leaf_a", "leaf_c")
GRASS = ("grass_a", "grass_b", "grass_a", "grass_dry")


def straight(length):
    return length, lambda s, y: (s-length/2, y)


def bend(radius, angle):
    """Turns left. The entry sits at the pivot, heading +X."""
    length = radius*radians(angle)
    return length, lambda s, y: ((radius-y)*sin(s/radius), radius-(radius-y)*cos(s/radius))


def ribbon(g, path, ys, height, mats, step=.4, blocks=2.0, under=.35, hulls=None):
    """Skin over a cross-section that follows a path. mats(y, z) picks the surface."""
    length, at = path
    n = max(2, round(length/step))
    grid = [[(*at(length*i/n, y), height(i/n, y)) for y in ys] for i in range(n+1)]
    for i in range(n):
        for j in range(len(ys)-1):
            q = [grid[i][j], grid[i+1][j], grid[i+1][j+1], grid[i][j+1]]
            g.face(mats((ys[j]+ys[j+1])/2, sum(p[2] for p in q)/4), q)
    m = max(1, round(length/blocks))
    edges = hulls or ys
    for i in range(m):
        for a, b in zip(edges, edges[1:]):
            top = [(*at(length*s/m, y), height(s/m, y)) for s in (i, i+1) for y in (a, b)]
            g.hull(top+[(x, y, z-under) for x, y, z in top])
    return grid


def stream(g):
    rng = Random(131)
    ys = [-3, -2.7, -2.3, -1.95, -1.6, -1.3, -1.0, -.7, -.35, 0, .35, .7, 1.0, 1.3, 1.6, 1.95, 2.3, 2.7, 3]
    coarse = [-3, -2.3, -1.6, -1.0, 0, 1.0, 1.6, 2.3, 3]
    def shape(t, y):
        """Turf edge, a steep bank and a dished bed. Uneven only between the ends."""
        k = sin(pi*t)
        w = y+.22*k*sin(5.1*t+1)
        a = abs(w)
        if a > 2.3:
            z = -.02*(3-a)/.7-.04*max(0, 2.7-a)/.4
        elif a > 1.0:
            u = (2.3-a)/1.3
            z = -.06-1.08*(u*u*(3-2*u))
        else:
            z = -1.14-.07*(1-a*a)
        inner = max(0, 1-abs(y)/2.95)
        return z+k*inner*(.05*sin(9*t+y*2.3)+.04*sin(y*5+t*17))
    def skin(y, z):
        return "meadow" if abs(y) > 2.1 else "soil" if abs(y) > .85 else "gravel"
    def dress(path, count=1.0):
        length, at = path
        for _ in range(int(length*9*count)):
            t = rng.uniform(.03, .97)
            y = rng.gauss(0, .55)
            s = rng.uniform(.08, .3)*(1.6 if rng.random() < .1 else 1)
            x, v = at(length*t, y)
            rock(g, rng.choice(("rock", "rock_warm")), (x, v, shape(t, y)+s*.16), (s*1.25, s, s*.6), rng, .7, 8)
        for _ in range(int(length*70*count)):
            t = rng.uniform(.01, .99)
            y = rng.choice((-1, 1))*rng.uniform(1.2, 2.95)
            x, v = at(length*t, y)
            blade(g, rng.choice(GRASS), x, v, shape(t, y)-.02, rng.uniform(.15, .5), .02, rng.uniform(.2, .8), rng.uniform(0, tau))
    for name, path in (("StreamStraight", straight(8)), ("StreamBend", bend(9, 45))):
        g.asset(name, "Ground")
        ribbon(g, path, ys, shape, skin, .32, hulls=coarse)
        dress(path)
    # The bed climbs out here, so players can walk in
    g.asset("StreamRamp", "Ground")
    def rising(t, y):
        u = t*t*(3-2*t)
        return shape(0, y)*(1-u)
    path = straight(6)
    ribbon(g, path, ys, rising, lambda y, z: "meadow" if abs(y) > 2.1 or z > -.12 else "soil" if abs(y) > .85 or z > -.7 else "gravel", .3, 1.0, hulls=coarse)
    for _ in range(260):
        t, y = rng.uniform(.0, 1), rng.uniform(-2.9, 2.9)
        if abs(y) < 1.2 and t < .6:
            continue
        x, v = path[1](6*t, y)
        blade(g, rng.choice(GRASS), x, v, rising(t, y)-.02, rng.uniform(.12, .4), .02, rng.uniform(.2, .8), rng.uniform(0, tau))
    for _ in range(18):
        t, y = rng.uniform(.02, .6), rng.gauss(0, .5)
        s = rng.uniform(.1, .28)
        x, v = path[1](6*t, y)
        rock(g, "rock", (x, v, rising(t, y)+s*.15), (s*1.25, s, s*.6), rng, .7, 8)

    g.asset("FootBridge", "Ground")
    for s in (-1, 1):
        for y in range(8):
            a, b = -3.2+y*.8, -2.4+y*.8
            za, zb = .1+.18*cos(a*pi/6.4), .1+.18*cos(b*pi/6.4)
            f = Frame(g, (s*.55, a, za-.12), (0, b-a, zb-za), (0, 0, 1))
            f = Frame(g, f.o, f.u, cross((1, 0, 0), f.u))
            f.box("darkwood", .41, 0, 0, .84, .18, .14)
        for y in (-2.7, -.9, .9, 2.7):
            z = .1+.18*cos(y*pi/6.4)
            g.box("oldwood", (s*.68, y, z+.42), (.08, .08, 1.12))
        for a, b in ((-2.7, -.9), (-.9, .9), (.9, 2.7)):
            for h in (.5, .94):
                za, zb = .1+.18*cos(a*pi/6.4)+h, .1+.18*cos(b*pi/6.4)+h
                if s == 1 and h == .5 and a == -.9:
                    continue
                g.obox("oldwood", (s*.73, (a+b)/2, (za+zb)/2), (unit((0, b-a, zb-za)), (1, 0, 0), cross(unit((0, b-a, zb-za)), (1, 0, 0))), (1.85, .035, .1))
        g.collider((s*.7, 0, .72), (.08, 5.5, 1.1))
    for i in range(33):
        y = -3.2+(i+.5)*6.4/33
        if i == 21:
            continue
        z = .1+.18*cos(y*pi/6.4)
        slope = -.18*pi/6.4*sin(y*pi/6.4)
        d = unit((0, 1, slope))
        q = rng.uniform(-.012, .012)
        g.obox(rng.choice(("oldwood", "oldwood", "darkwood")), (rng.uniform(-.02, .02), y, z), ((1, q, 0), d, cross((1, 0, 0), d)), (1.36, .178, .045))
    for i in range(4):
        a, b = -3.2+i*1.6, -1.6+i*1.6
        g.hull([(x, y, .12+.18*cos(y*pi/6.4)-q) for x in (-.68, .68) for y in (a, b) for q in (0, .15)])

    g.asset("RoadBridge", "Ground")
    slab(g, "concrete", -2.3, -3.6, 2.3, 3.6, .06, .36)
    g.box("gravel", (0, 0, .066), (3.7, 7.2, .012))
    for s in (-1, 1):
        # Parapet with a gap where a machine went through
        for a, b in ((-3.6, .55), (1.9, 3.6)) if s > 0 else ((-3.6, 3.6),):
            g.solid_box("concrete", (s*2.12, (a+b)/2, .46), (.28, b-a, .8))
            g.box("concrete", (s*2.12, (a+b)/2, .9), (.38, b-a+.04, .1))
        if s > 0:
            for i in range(5):
                g.cyl("rusty", (2.05+.03*i, .55, .25+i*.13), (2.1+.05*i, .8+.05*(i % 3), .28+i*.12), .011, 5)
                g.cyl("rusty", (2.12, 1.9, .25+i*.13), (2.16, 1.7-.04*i, .24+i*.13), .011, 5)
            for i in range(9):
                q = rng.uniform(.12, .32)
                rock(g, "concrete", (rng.uniform(1.8, 2.3), rng.uniform(.7, 1.8), .07+q*.25), (q*1.3, q, q*.7), rng, .4, 7)
        # Abutments face the stream
        wall(g, (-s*2.3, s*2.25), (s*2.3, s*2.25), -1.5, -.3, .5, "fieldstone")
    for y in (-1.1, 0, 1.1):
        g.box("concrete", (0, y, -.4), (4.4, .3, .28))

    g.asset("CulvertPipe", "Ground")
    n = 26
    g.lathe("concrete", (0, -1.2, .55), [(.42, 0), (.55, 0), (.55, 2.4), (.42, 2.4), (.42, 0)], n, (0, 1, 0))
    g.lathe("concrete", (0, 1.0, .55), [(.56, 0), (.62, .03), (.62, .2), (.56, .2)], n, (0, 1, 0))
    for i in range(8):
        a, b = tau*i/8, tau*(i+1)/8
        g.hull([(r*cos(t), y, .55+r*sin(t)) for r in (.42, .57) for t in (a, b) for y in (-1.2, 1.2)])


def ground(g):
    rng = Random(137)
    g.asset("GroundTile", "Ground")
    n = 8
    for i in range(n):
        for j in range(n):
            g.face("meadow", [(-4+i, -4+j, 0), (-3+i, -4+j, 0), (-3+i, -3+j, 0), (-4+i, -3+j, 0)])
    g.collider((0, 0, -.1), (8, 8, .2))
    ys = [-1.9, -1.75, -1.45, -1.15, -.95, -.75, -.5, -.2, .2, .5, .75, .95, 1.15, 1.45, 1.75, 1.9]
    def rut(t, y):
        a = abs(y)
        z = .09-.10*max(0, (a-1.45)/.45)
        z -= .055*max(0, 1-((a-.95)/.32)**2)
        z += .025*max(0, 1-(a/.5)**2)
        return z+.008*sin(pi*t)*sin(t*23+y*3)*(a < 1.7)
    for name, path in (("TrackStraight", straight(8)), ("TrackBend", bend(9, 45))):
        g.asset(name, "Ground")
        length, at = path
        # Edges between grass, dust and mud wander, but meet the next piece
        def worn(s, y, at=at, length=length):
            k = sin(pi*s/length)**.5 if 0 < s < length else 0
            return at(s, y+k*(.075*sin(s*3.1+y*9)+.05*sin(s*7.3+y*4))*(abs(y) < 1.8))
        ribbon(g, (length, worn), ys, rut, lambda y, z: "meadow" if abs(y) < .3 else "mud" if .7 < abs(y) < 1.2 else "track", .2, hulls=[-1.9, 0, 1.9])
        for _ in range(int(length*34)):
            t = rng.uniform(0, 1)
            y = rng.gauss(0, .16) if rng.random() < .55 else rng.choice((-1, 1))*rng.uniform(1.4, 1.95)
            x, v = at(length*t, y)
            blade(g, rng.choice(GRASS), x, v, rut(t, y)-.01, rng.uniform(.06, .2), .014, rng.uniform(.3, .9), rng.uniform(0, tau))
    g.asset("FieldFurrows", "Ground")
    def ridge(t, y):
        return .09+.09*cos(tau*y/.75)+.02*sin(t*31+y*7)
    ribbon(g, straight(6), [-3+6*i/48 for i in range(49)], ridge, lambda y, z: "soil", .3, 6, hulls=[-3, 3])
    g.current["hulls"].clear()
    g.collider((0, 0, .03), (6, 6, .18))
    for name, parts in (("RockSmall", ((0, 0, .62),)), ("RockLarge", ((0, 0, 1.9), (1.15, -.5, .8))), ("RockCluster", ((0, 0, 1.1), (.8, .35, .7), (-.75, .3, .6), (.25, -.75, .45), (-.4, -.65, .3)))):
        g.asset(name, "Ground")
        r = Random(len(name)*3)
        for x, y, s in parts:
            rock(g, "rock" if s > .5 else "rock_warm", (x, y, s*.27), (s*1.15, s*.95, s*.85), r, .62, 14)
            k = s*.5
            g.hull([(x+k*1.0*cos(tau*i/8), y+k*.86*sin(tau*i/8), z) for i in range(8) for z in (0, s*.36)]+[(x+k*.55*cos(tau*i/6), y+k*.5*sin(tau*i/6), s*.66) for i in range(6)])


# ---- trees -------------------------------------------------------------------------------

def limb(g, bark, start, direction, length, r0, r1, rng, bend_up=.15, parts=4, n=7, wander=.12):
    """Tapered, curving branch. Returns the points along it."""
    p, d = start, unit(direction)
    pts = [p]
    for i in range(parts):
        d = unit(add(d, (rng.uniform(-wander, wander), rng.uniform(-wander, wander), bend_up*rng.uniform(.4, 1.3))))
        q = add(p, mul(d, length/parts))
        a, b = r0+(r1-r0)*i/parts, r0+(r1-r0)*(i+1)/parts
        g.cyl(bark, p, q, a, n, b)
        p = q
        pts.append(p)
    return pts


def tree(g, name, seed, height, girth, first, spread, crown, mats, bark="bark_oak", branches=15, leaves=62, size=.17, lean=0, up=.35, rise=.12, twigs=5, trunk_to=.86):
    """crown(t) gives the relative branch length from the first branch (0) to the top (1)."""
    g.asset(name, "Trees")
    rng = Random(seed)
    parts = 9
    pts = [(0, 0, -.15)]
    for i in range(1, parts+1):
        t = i/parts
        pts.append((lean*t*t+rng.uniform(-.05, .05)*height*.12*t, rng.uniform(-.05, .05)*height*.12*t, height*trunk_to*t))
    def radius(t):
        return girth*((1-t)**.8*.9+.1)+girth*.5*max(0, .06-t)/.06
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        g.cyl(bark, a, b, radius(i/parts), 12, radius((i+1)/parts))
    for i in range(6):
        a = tau*i/6+rng.uniform(-.3, .3)
        g.cyl(bark, (girth*.6*cos(a), girth*.6*sin(a), girth*1.3), (girth*2.1*cos(a), girth*2.1*sin(a), -.08), girth*.38, 7, girth*.14)
    def trunk(z):
        for a, b in zip(pts, pts[1:]):
            if z <= b[2] or b is pts[-1]:
                k = min(1, max(0, (z-a[2])/(b[2]-a[2])))
                return add(a, mul(sub(b, a), k))
    for i in range(branches):
        t = (i+rng.uniform(.2, .8))/branches
        z = first+(height*trunk_to-first)*t
        base = trunk(z)
        a = i*2.4+rng.uniform(-.35, .35)
        length = spread*crown(t)*rng.uniform(.82, 1.15)
        thick = min(radius(z/height)*.62, .035+length*.032)
        way = (cos(a), sin(a), up+t*.7)
        path = limb(g, bark, base, way, length, thick, thick*.3, rng, rise)
        for k in range(twigs):
            q = (k+1.2)/(twigs+.2)
            j = min(len(path)-2, int(q*(len(path)-1)))
            start = add(path[j], mul(sub(path[j+1], path[j]), q*(len(path)-1)-j)) if q < 1 else path[-1]
            side = a+(-1)**k*rng.uniform(.5, 1.2)
            w = (cos(side), sin(side), rng.uniform(.0, .7))
            d = length*.36*(1.1-q*.5)
            tip = limb(g, bark, start, w, d, thick*.36, .008, rng, .1, 2, 5)
            if leaves:
                r = max(.34, min(.95, length*.3))
                foliage(g, mats, tip[-1], (r, r, r*.72), int(leaves*(.6+r)), size, rng)
        if leaves:
            r = max(.36, min(.9, length*.27))
            foliage(g, mats, path[-1], (r, r, r*.75), int(leaves*(.6+r)), size, rng)
    if leaves:
        foliage(g, mats, add(pts[-1], (0, 0, height*(1-trunk_to)*.35)), (spread*.3, spread*.3, height*(1-trunk_to)*.8), leaves*3, size, rng)
    for i in range(3):
        z0, z1 = height*.22*i, height*.22*(i+1)
        x, y, _ = trunk((z0+z1)/2)
        w = radius((z0+z1)/2/height)*1.8
        g.collider((x, y, (z0+z1)/2), (w, w, z1-z0))


def trees(g):
    dome = lambda t: .72+.5*sin(pi*(t*.9+.05))-.45*t
    tree(g, "TreeOakLarge", 5, 10.5, .34, 2.5, 4.3, dome, GREEN, branches=17, leaves=66, size=.2)
    tree(g, "TreeOakSmall", 8, 7.2, .2, 2.0, 2.7, dome, GREEN, branches=13, leaves=54, size=.17, twigs=4, lean=.3)
    tree(g, "TreeBirch", 13, 9.4, .13, 2.6, 2.0, lambda t: 1.05-.72*t, ("birch_leaf", "leaf_b", "birch_leaf"), "bark_birch", 17, 42, .12, .35, .75, -.12, 4, .95)
    tree(g, "TreePoplar", 21, 13.5, .22, 1.3, 2.4, lambda t: .75+.3*sin(pi*t)-.5*t, ("leaf_a", "leaf_b", "leaf_c"), "bark_oak", 30, 40, .16, 0, 2.2, .25, 3, .95)
    tree(g, "TreeApple", 34, 4.3, .13, 1.35, 1.9, lambda t: 1.1-.45*t, GREEN, "bark_oak", 11, 48, .13, .25, .4, .1, 4, .8)
    rng = Random(35)
    for _ in range(46):
        a, r = rng.uniform(0, tau), rng.uniform(.7, 1.9)
        g.ball("apple", (.15+r*cos(a), r*sin(a), rng.uniform(1.9, 3.4)), (.042, .042, .04), 8)
    for _ in range(16):
        a, r = rng.uniform(0, tau), rng.uniform(.3, 1.9)
        g.ball("apple", (r*cos(a), r*sin(a), .036), (.042, .042, .038), 8)
    tree(g, "TreeDead", 55, 7.6, .25, 2.3, 3.0, lambda t: .95-.4*t, (), "deadwood", 11, 0, 0, .5, .45, .06, 4, .93)
    g.asset("LogFallen", "Trees")
    rng = Random(141)
    path = limb(g, "bark_oak", (-2.6, -.1, .33), (1, .04, -.01), 5.0, .34, .22, rng, 0, 5, 12, .03)
    g.cyl("cut", (-2.62, -.1, .33), (-2.6, -.1, .33), .335, 12)
    for i, a in ((1, 1.2), (2, -.9), (3, 1.9), (4, .4)):
        limb(g, "bark_oak", path[i], (.7, cos(a)*.9, abs(sin(a))+.2), rng.uniform(.5, 1.3), .08, .03, rng, .1, 3, 7)
    foliage(g, ("leaf_c", "grass_a"), (-.4, 0, .6), (1.8, .22, .07), 260, .07, rng)
    for i in range(3):
        x = -1.75+i*1.67
        g.collider((x, 0, .3), (1.7, .56-.05*i, .62-.04*i), 2)
    g.asset("TreeStump", "Trees")
    g.cyl("bark_oak", (0, 0, -.1), (0, 0, .42), .38, 16, .31)
    g.cyl("cut", (0, 0, .42), (0, 0, .426), .3, 16)
    for i in range(6):
        a = tau*i/6+.3
        g.cyl("bark_oak", (.25*cos(a), .25*sin(a), .22), (.75*cos(a), .75*sin(a), -.06), .13, 8, .04)
    g.collider((0, 0, .21), (.6, .6, .43))


def shrubs(g):
    def bush(name, seed, radii, count, size, mats=GREEN, solid=False):
        g.asset(name, "Shrubs")
        rng = Random(seed)
        for i in range(11):
            a = i*2.4
            limb(g, "bark_oak", (.06*cos(a), .06*sin(a), -.03), (cos(a)*.7, sin(a)*.7, 1), radii[2]*1.4, .022, .006, rng, .1, 3, 5)
        for i in range(9):
            a = i*2.4
            k = .62*(i/9)**.5
            foliage(g, mats, (radii[0]*k*cos(a), radii[1]*k*sin(a), radii[2]*rng.uniform(.75, 1.05)), (radii[0]*.55, radii[1]*.55, radii[2]*.72), count//9, size, rng)
        if solid:
            g.collider((0, 0, radii[2]*.7), (radii[0]*1.2, radii[1]*1.2, radii[2]*1.4))
    bush("BushRound", 61, (.95, .9, .8), 1700, .13)
    bush("BushLow", 62, (.85, .7, .42), 1000, .11, ("leaf_a", "leaf_dry", "leaf_c", "leaf_b"))
    bush("BushTall", 63, (.95, .95, 1.35), 2300, .15, ("leaf_c", "leaf_a", "leaf_b"))
    def hedge(name, seed, blocks, ragged=.07):
        """Clipped hedge that is growing out. blocks are (x, y, length, depth, height)."""
        g.asset(name, "Shrubs")
        rng = Random(seed)
        for x, y, w, d, h in blocks:
            g.box("leaf_c", (x, y, h*.42), (w-.4, d-.42, h*.84))
            for _ in range(int((w*d+2*(w+d)*h)*330)):
                f = rng.choices((0, 1, 2, 3, 4), (w*d, w*h, w*h, d*h, d*h))[0]
                u, v = rng.uniform(-.5, .5), rng.random()
                k = ragged-.26*rng.random()**1.5
                p, n = (((x+u*w, y+(v-.5)*d, h+k), (0, 0, 1)), ((x+u*w, y-d/2-k, v*h), (0, -1, 0)), ((x+u*w, y+d/2+k, v*h), (0, 1, 0)),
                        ((x-w/2-k, y+u*d, v*h), (-1, 0, 0)), ((x+w/2+k, y+u*d, v*h), (1, 0, 0)))[f]
                leaf(g, rng.choice(GREEN), p, add(n, (rng.uniform(-.9, .9), rng.uniform(-.9, .9), rng.uniform(-.6, .9))), rng.uniform(.08, .15), rng, .34)
            for _ in range(int(w*9)):
                q = (x+rng.uniform(-.5, .5)*w, y+rng.uniform(-.4, .4)*d, h-.05)
                e = limb(g, "bark_oak", q, (rng.uniform(-.3, .3), rng.uniform(-.3, .3), 1), rng.uniform(.12, .34), .006, .003, rng, 0, 2, 3)
                foliage(g, GREEN, e[-1], (.06, .06, .12), 9, .09, rng)
            g.collider((x, y, h/2), (w, d*.9, h))
    hedge("HedgeStraight", 71, ((0, 0, 4, .85, 1.75),))
    hedge("HedgeLow", 72, ((0, 0, 3, .7, .95),))
    hedge("HedgeCorner", 73, ((-.6, 0, 2.05, .85, 1.75), (0, .795, .85, 2.44, 1.75)))
    hedge("HedgeGap", 74, ((-1.35, 0, 1.3, .85, 1.7), (1.4, 0, 1.2, .8, 1.55), (.05, .05, 1.5, .6, .38)), .12)
    g.asset("IvyPanel", "Shrubs")
    rng = Random(77)
    for i in range(9):
        p, d = (rng.uniform(-.9, .9), -.02, 0), (rng.uniform(-.3, .3), 0, 1)
        for k in range(11):
            q = (p[0]+d[0]*.24, -.025, p[2]+.24)
            g.cyl("bark_oak", p, q, .011, 5)
            for _ in range(17):
                s = rng.uniform(.05, .11)
                o = (p[0]+rng.gauss(0, .16), rng.uniform(-.09, -.02), p[2]+rng.uniform(-.1, .3))
                leaf(g, rng.choice(GREEN), o, (rng.uniform(-.7, .7), -.5, rng.uniform(-1, .4)), s, rng, .5)
            p, d = q, (max(-1, min(1, d[0]+rng.uniform(-.5, .5))), 0, 1)
            if rng.random() < .06:
                break


def tuft(g, rng, mats, x, y, n, h, w=.02, r=.08, z=0):
    for _ in range(n):
        a = rng.uniform(0, tau)
        d = r*rng.random()**.5
        blade(g, rng.choice(mats), x+d*cos(a), y+d*sin(a), z-.02, h*rng.uniform(.55, 1.15), w*rng.uniform(.7, 1.2), rng.uniform(.1, .65), a+rng.uniform(-.8, .8))


def grass(g):
    def patch(name, seed, size, tufts, n, h, mats, w=.02, seeds=0, flowers=0):
        g.asset(name, "Grass")
        rng = Random(seed)
        for _ in range(tufts):
            x, y = rng.uniform(-size/2, size/2), rng.uniform(-size/2, size/2)
            k = h*(.75+.35*sin(x*2.1+seed)*cos(y*1.7))
            tuft(g, rng, mats, x, y, n, k, w, .1)
            if rng.random() < seeds:
                top = (x+rng.uniform(-.12, .12), y+rng.uniform(-.12, .12), k*rng.uniform(1.05, 1.35))
                g.cyl("grass_dry", (x, y, 0), top, .0035, 3)
                g.ball("hay_dark", top, (.012, .012, .06), 5)
            if rng.random() < flowers:
                top = (x+rng.uniform(-.1, .1), y+rng.uniform(-.1, .1), k*rng.uniform(.8, 1.2))
                g.cyl("grass_a", (x, y, 0), top, .003, 3)
                mat = rng.choice(("petal", "white_cloth", "white_cloth", "red_cloth"))
                for i in range(6):
                    b = tau*i/6
                    g.face(mat, [top, add(top, (.03*cos(b-.35), .03*sin(b-.35), .008)), add(top, (.036*cos(b), .036*sin(b), .012)), add(top, (.03*cos(b+.35), .03*sin(b+.35), .008))])
    patch("GrassTall", 81, 2.0, 135, 9, .95, GRASS, .022, .5)
    patch("GrassTallDry", 82, 2.0, 125, 9, .85, ("grass_dry", "grass_dry", "grass_b", "hay"), .02, .8)
    patch("GrassShort", 83, 2.0, 150, 8, .26, GRASS, .014)
    patch("GrassFlowers", 84, 2.0, 120, 8, .42, GRASS, .015, .1, .55)
    g.asset("Reeds", "Grass")
    rng = Random(85)
    for _ in range(62):
        x, y = rng.gauss(0, .5), rng.gauss(0, .28)
        h = rng.uniform(1.3, 2.1)
        tuft(g, rng, ("grass_a", "grass_b", "grass_dry"), x, y, 4, h*.85, .024, .05)
        if rng.random() < .55:
            top = (x+rng.uniform(-.1, .1), y+rng.uniform(-.1, .1), h)
            g.cyl("grass_b", (x, y, 0), top, .006, 4)
            g.cyl("bark_oak", add(top, (0, 0, -.05)), add(top, (0, 0, .12)), .02, 8)
    g.asset("Nettles", "Grass")
    rng = Random(86)
    for _ in range(52):
        x, y = rng.uniform(-.8, .8), rng.uniform(-.5, .5)
        h = rng.uniform(.5, 1.05)
        top = (x+rng.uniform(-.1, .1), y+rng.uniform(-.1, .1), h)
        g.cyl("grass_a", (x, y, 0), top, .006, 4)
        for i in range(int(h/.1)):
            t = .25+.75*i*.1/h
            for s in (0, pi):
                a = i*pi/2+s
                leaf(g, rng.choice(("leaf_a", "leaf_c", "leaf_b")), (x+(top[0]-x)*t, y+(top[1]-y)*t, h*t), (cos(a), sin(a), -.15), .13*(1.25-t*.6), rng, .33)


def crops(g):
    rng = Random(91)
    def corn(x, y):
        h = rng.uniform(1.95, 2.45)
        lean = (rng.uniform(-.07, .07), rng.uniform(-.07, .07))
        g.cyl("corn", (x, y, 0), (x+lean[0]*h, y+lean[1]*h, h), .016, 6, .007)
        a0 = rng.uniform(0, pi)
        for i in range(9):
            t = .12+.095*i
            z = h*t
            a = a0+i*pi+rng.uniform(-.35, .35)
            size = .82*(1-abs(t-.5)*.9)
            prev = None
            for k in range(6):
                s = k/5
                r = size*s
                up = z+size*(.62*s-1.02*s*s)
                w = .042*(1-s)**.55*(1 if k else .5)
                px, py = x+lean[0]*z+r*cos(a), y+lean[1]*z+r*sin(a)
                cur = ((px-w*sin(a), py+w*cos(a), up+.012), (px, py, up), (px+w*sin(a), py-w*cos(a), up+.012))
                mat = "leaf_dry" if t < .26 else "corn"
                if prev:
                    if k < 5:
                        g.face(mat, [prev[0], prev[1], cur[1], cur[0]])
                        g.face(mat, [prev[1], prev[2], cur[2], cur[1]])
                    else:
                        g.face(mat, [prev[0], prev[1], cur[1]])
                        g.face(mat, [prev[1], prev[2], cur[1]])
                prev = cur
        for i in range(6):
            a = tau*i/6
            top = (x+lean[0]*h, y+lean[1]*h, h)
            g.cyl("wheat", top, add(top, (.09*cos(a), .09*sin(a), .2)), .005, 3)
        if rng.random() < .75:
            c = (x+lean[0]*h*.45, y, h*.45)
            d = (.35*cos(a0+1), .35*sin(a0+1), 1)
            g.cyl("leaf_b", c, add(c, mul(unit(d), .22)), .034, 7, .018)
            g.cyl("leaf_dry", add(c, mul(unit(d), .21)), add(c, mul(unit(d), .29)), .012, 5, .002)
    g.asset("CornRow", "Crops")
    for i in range(14):
        corn(-1.4+i*.215+rng.uniform(-.04, .04), rng.uniform(-.05, .05))
    g.asset("CornBlock", "Crops")
    for j in range(3):
        for i in range(10):
            corn(-1.0+i*.22+rng.uniform(-.04, .04), (j-1)*.7+rng.uniform(-.05, .05))
    g.asset("WheatPatch", "Crops")
    for _ in range(1050):
        x, y = rng.uniform(-1, 1), rng.uniform(-1, 1)
        h = .82+.06*sin(x*3+y*2)+rng.uniform(-.08, .08)
        a = .6+rng.uniform(-.7, .7)
        s = .1+rng.uniform(-.05, .08)
        top = (x+s*cos(a), y+s*sin(a), h)
        w = .0045
        g.face("wheat", [(x-w, y, 0), (x+w, y, 0), (top[0]+w, top[1], h), (top[0]-w, top[1], h)])
        tip = add(top, (.05*cos(a), .05*sin(a), .075))
        m = mul(add(top, tip), .5)
        for q in ((.014, 0), (0, .014)):
            g.face("wheat", [top, add(m, (q[0], q[1], 0)), tip, add(m, (-q[0], -q[1], 0))])
        if rng.random() < .35:
            blade(g, "wheat", x, y, h*.35, .28, .011, .8, a+rng.uniform(-2, 2))
    g.asset("Sunflowers", "Crops")
    for _ in range(13):
        x, y = rng.uniform(-1, 1), rng.uniform(-.45, .45)
        h = rng.uniform(1.4, 2.05)
        g.cyl("corn", (x, y, 0), (x, y-.05, h), .017, 6, .012)
        for i in range(8):
            a = i*2.4
            leaf(g, rng.choice(("leaf_a", "leaf_b")), (x, y-.03, h*(.2+.09*i)), (cos(a), sin(a), .15), .3, rng, .42)
        c, d = (x, y-.1, h+.02), unit((rng.uniform(-.3, .3), -1, rng.uniform(-.35, .1)))
        g.cyl("corn", (x, y-.05, h), c, .014, 5)
        a = unit(cross(d, (0, 0, 1)))
        b = cross(a, d)
        g.cyl("bark_oak", add(c, mul(d, -.02)), add(c, mul(d, .012)), .085, 16)
        for i in range(20):
            t = tau*i/20
            o = add(mul(a, cos(t)), mul(b, sin(t)))
            leaf(g, "petal", add(c, mul(o, .075)), add(o, mul(d, .22)), .115, rng, .24)
    g.asset("CabbageRow", "Crops")
    for i in range(7):
        x = -1.35+i*.45
        s = rng.uniform(.8, 1.15)
        g.ball("cabbage", (x, 0, .13*s), (.12*s, .12*s, .115*s), 10)
        for k in range(16):
            a = k*2.4
            leaf(g, rng.choice(("cabbage", "cabbage", "leaf_b")), (x+.04*cos(a), .04*sin(a), .04), (cos(a), sin(a), .35+.05*(16-k)), s*(.2+.006*k), rng, .62)
    g.asset("PumpkinPatch", "Crops")
    for x, y, r in ((-.6, .2, .21), (.1, -.35, .17), (.65, .25, .24), (-.15, .45, .13)):
        rows = []
        n = 30
        for j in range(9):
            s = pi*(j/8-.5)*.9999 if j in (0, 8) else pi*(j/8-.5)
            rows.append([(x+r*cos(s)*(1+.09*abs(cos(5*tau*i/n))*1.6)*cos(tau*i/n), y+r*cos(s)*(1+.09*abs(cos(5*tau*i/n))*1.6)*sin(tau*i/n), r*.78+r*.78*sin(s)) for i in range(n)])
        for lo, hi in zip(rows, rows[1:]):
            for i in range(n):
                q = [lo[i], lo[(i+1) % n], hi[(i+1) % n], hi[i]]
                g.face("pumpkin", [q[0], q[2], q[3]] if lo is rows[0] else q[:3] if hi is rows[-1] else q)
        g.cyl("corn", (x, y, r*1.48), (x+.03, y, r*1.48+.07), .018, 6)
    for _ in range(120):
        x, y = rng.uniform(-1, 1), rng.uniform(-.7, .7)
        g.cyl("corn", (x, y, 0), (x, y, rng.uniform(.08, .2)), .005, 3)
        leaf(g, rng.choice(("leaf_a", "leaf_b", "leaf_dry")), (x, y, rng.uniform(.08, .2)), (rng.uniform(-1, 1), rng.uniform(-1, 1), .15), rng.uniform(.13, .22), rng, .55)


def build(g):
    stream(g)
    ground(g)
    trees(g)
    shrubs(g)
    grass(g)
    crops(g)

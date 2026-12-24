"""Terraces, stairs, wells, pottery and planting between the houses. Front is -Y."""
from math import cos, pi, sin, tau
from random import Random

from shape import STONES, Clay, Face, beam, boulder, curve, faces, lathe, quoins, steps


def coping(g, x0, x1, y, z, depth, seed, skip=0):
    """Flat cap stones with uneven edges."""
    r = Random(seed); x = x0
    while x < x1-.05:
        w = min(r.uniform(.45, .85), x1-x); w = x1-x if x1-x-w < .25 else w
        if r.random() >= skip: g.box(r.choice(("fieldstone_pale", "fieldstone")), (x+w/2, y+r.uniform(-.02, .02), z+.05+r.uniform(-.01, .01)), (w-.02, depth+r.uniform(-.03, .03), .12), r.uniform(-1.2, 1.2))
        x += w


def terrace_wall(g, name="TerraceWall", w=6, h=2.4, corner=False):
    """Retaining wall, 2.4 m high. The top is level ground, so rows can climb the hill."""
    g.asset(name); d = 1.4 if not corner else 3
    if corner: w = 3
    g.box("mortar", (0, 0, h/2-.2), (w, d-.02, h+.34)); g.collider((0, 0, h/2), (w, d, h))
    g.box("dusty_roof", (0, .2, h-.01), (w, d-.42, .06))
    s, n, west, east = faces(g, w, d)
    s.rubble(-w/2, w/2, -.3, h, 101+corner); coping(g, -w/2, w/2, -d/2+.17, h-.03, .42, 102)
    west.rubble(-d/2, d/2, -.3, h, 103)
    if corner:
        east.rubble(-d/2, d/2, -.3, h, 104); quoins(g, w, d, -.3, h, seed=105, top=[h, -1, -1, -1]); r = Random(4); y = -d/2+.4
        while y < d/2-.05: q = min(r.uniform(.4, .7), d/2-y); g.box("fieldstone_pale", (-w/2+.17, y+q/2, h+.02), (.42, q-.02, .12), r.uniform(-1, 1)); y += q
    else: east.rubble(-d/2, d/2, -.3, h, 104)
    for x in ((-1.9, 1.7) if not corner else (.3,)):
        s.box("black", x, .02, .5, .13, .06, .16); s.box("fieldstone_pale", x, .04, .66, .4, .12, .12)
    r = Random(106)
    for _ in range(14): boulder(g, r, (r.uniform(-w/2, w/2), -d/2-r.uniform(.05, .4), -.02), r.uniform(.04, .13))


def terrace_corner(g): terrace_wall(g, "TerraceCorner", corner=True)


def terrace_stairs(g):
    """Wide town stairs, 2.4 m up over 3.6 m, between low cheek walls."""
    g.asset("TerraceStairs")
    y, z = steps(g, 0, -1.8, 0, 3, 12, .2, .3, 111, ())
    for s in (-1, 1):
        for k in range(4):
            a, b, h = -1.8+k*.9, -.9+k*.9, .55+k*.6+.25
            f = faces(g, .42, .9, s*1.7, (a+b)/2)
            g.box("mortar", (s*1.7, (a+b)/2, h/2-.1), (.4, .88, h+.2)); g.collider((s*1.7, (a+b)/2, h/2), (.42, .9, h))
            f[0].rubble(-.21, .21, -.2 if not k else h-.62, h, 112+k)
            for q in f[2:]: q.rubble(-.45, .45, -.2, h, 115+k+s)
            g.box("fieldstone_pale", (s*1.7, (a+b)/2, h+.05), (.54, .94, .11))


def garden_wall(g, name="GardenWall", broken=False):
    """Dry-stone wall at chest height."""
    g.asset(name); w, d, h = 4, .46, 1.25
    top = (lambda x: h if x < -.857 else (.34+.1*sin(x*9) if x < .7 else .4+(x-.7)*.62)) if broken else None
    s, n, west, east = faces(g, w, d)
    for i in range(14):
        x = -w/2+(i+.5)*w/14; k = h if not top else min(h, top(x)); g.box("mortar", (x, 0, k/2-.12), (w/14, d-.03, k+.16))
    if not broken: g.collider((0, 0, h/2+.03), (w, d+.06, h+.06))
    else: g.collider((-1.43, 0, h/2), (1.14, d, h)); g.collider((-.1, 0, .2), (1.6, d+.3, .4)); g.collider((1.4, 0, .42), (1.2, d, .84))
    if not broken: s.rubble(-w/2, w/2, -.2, h, 121, size=.95); n.rubble(-w/2, w/2, -.2, h, 122, size=.95)
    else:
        s.rubble(-w/2, -.857, -.2, h, 121, size=.95); s.rubble(-.857, w/2, -.2, h, 127, top=top, size=.95)
        n.rubble(.857, w/2, -.2, h, 122, size=.95); n.rubble(-w/2, .857, -.2, h, 128, top=lambda x: top(-x), size=.95)
        end = Face(g, (-.857, 0), (0, 1), d); end.rubble(-d/2, d/2, .3, h, 129, size=.8)
    west.rubble(-d/2, d/2, -.2, h, 123); east.rubble(-d/2, d/2, -.2, h if not broken else 1.1, 124)
    r = Random(125)
    if not broken: coping(g, -w/2, w/2, 0, h, d+.12, 126)
    else:
        coping(g, -w/2, -.86, 0, h, d+.12, 126)
        for _ in range(110): boulder(g, r, (r.gauss(0, .75), r.gauss(-.1, .5), r.uniform(-.04, .06)), r.uniform(.06, .19))
        for i in range(24): x = -.8+i*.115; boulder(g, r, (x, r.uniform(-.13, .13), top(x)-.12), r.uniform(.12, .2))


def garden_wall_broken(g): garden_wall(g, "GardenWallBroken", True)


def rope(g, pts, r=.014): g.tube("sacking", pts, r, 6)


def well(g):
    """Stone well with a winch, a leather-brown bucket and a drinking trough."""
    g.asset("Well"); r = Random(131); R, h, n = 1.05, .85, 18
    lathe(g, "mortar", [(R-.02, -.2), (R-.02, h), (R-.3, h), (R-.3, -.12)], n=24); g.cyl("black", (0, 0, .02), (0, 0, .05), R-.28, 24)
    for row in range(4):
        for i in range(n):
            a = (i+.5*(row % 2))*tau/n+r.uniform(-.02, .02); z = row*.215+.1
            for q, t in ((R-.03, .13), (R-.33, .1)): g.box(r.choice(STONES), (q*cos(a), q*sin(a), z), (t, tau*q/n-.02, .2), a*360/tau)
    for i in range(12): a, b = (i+.02)*tau/12, (i+.98)*tau/12; e = r.uniform(0, .025); q = [(k*cos(t), k*sin(t)) for k, t in ((R-.38, a), (R+.1+e, a), (R+.12+e, (a+b)/2), (R+.1+e, b), (R-.38, b))]; m = r.choice(("fieldstone_pale", "fieldstone")); lo, hi = [(*v, h-.01) for v in q], [(*v, h+.12+e*.5) for v in q]; g.closed([(m, lo[::-1]), (m, hi)]+[(m, (lo[j-1], lo[j], hi[j], hi[j-1])) for j in range(5)])
    for i in range(8): g.collider(((R-.13)*cos(i*tau/8), (R-.13)*sin(i*tau/8), .46), (.42, .82, .92), i*45)
    g.collider((0, 0, .3), (1.5, 1.5, .6))
    for s in (-1, 1):
        g.box("wood_dark", (s*.98, 0, 1.55), (.14, .16, 1.5)); g.collider((s*.98, 0, 1.6), (.16, .18, 1.6)); g.cyl("wood_dark", (s*.98, -.42, .92), (s*.98, -.02, 1.6), .045, 7)
    g.cyl("wood", (-1.12, 0, 1.95), (1.12, 0, 1.95), .1, 12); g.box("wood_dark", (0, 0, 2.32), (2.4, .15, .11))
    for i in range(9): a = i*.075-.3; g.cyl("sacking", (a, 0, 1.95), (a+.05, 0, 1.95), .122, 12)
    g.tube("wire", [(1.12, 0, 1.95), (1.3, 0, 1.95), (1.3, .2, 1.68), (1.5, .2, 1.68)], .022, 7)
    rope(g, [(.1, -.12, 1.95), (.1, -.12, 1.24)]); lathe(g, "wood", [(.13, .9), (.17, 1.2), (.15, 1.2), (.12, .93)], (.1, -.12, 0), 14)
    for z in (.96, 1.14): g.cyl("rust", (.1, -.12, z), (.1, -.12, z+.025), .172, 14)
    g.tube("wire", [(-.06, -.12, 1.2), (.0, -.12, 1.32), (.2, -.12, 1.32), (.26, -.12, 1.2)], .009, 5)
    x, y = 2, .1; g.collider((x, y, .28), (.75, 1.7, .56))
    for a, b, p, q in ((x-.31, y, .13, 1.7), (x+.31, y, .13, 1.7), (x, y-.785, .5, .13), (x, y+.785, .5, .13)): g.box("fieldstone_pale", (a, b, .25), (p, q, .6))
    g.box("fieldstone_dark", (x, y, .08), (.52, 1.5, .14)); g.box("water", (x, y, .4), (.5, 1.46, .02))


JAR = [(.17, 0), (.2, .02), (.34, .26), (.44, .56), (.42, .82), (.3, 1.02), (.19, 1.1), (.2, 1.17), (.25, 1.2), (.24, 1.23), (.17, 1.2), (.16, 1.05), (.1, 1)]
AMPHORA = [(.09, 0), (.12, .015), (.2, .18), (.235, .36), (.2, .52), (.1, .62), (.085, .72), (.12, .77), (.115, .785), (.07, .75), (.065, .62)]
BOWL = [(.09, 0), (.1, .015), (.2, .09), (.25, .16), (.24, .17), (.19, .11), (.05, .04)]
PITCHER = [(.08, 0), (.13, .05), (.17, .16), (.14, .27), (.08, .34), (.09, .42), (.08, .425), (.06, .35)]


def pot(g, kind, mat, x, y, z=0, s=1, tilt=None, n=24):
    lathe(g, mat, [(r*s, h*s) for r, h in curve(kind, 2)], (x, y, z), n, tilt)
    if kind in (AMPHORA, PITCHER) and tilt is None:
        a, b, c = ((.21, .47, .7), (.15, .22, .39))[kind is PITCHER]
        for e in ((-1, 1) if kind is AMPHORA else (1,)): g.tube(mat, [(x+e*a*s, y, z+b*s), (x+e*a*1.15*s, y, z+(b+c)/2*s), (x+e*a*.95*s, y, z+c*s*.98), (x+e*.08*s, y, z+c*s)], .017*s, 6)
    if kind is JAR:
        for h in (.5, .72): lathe(g, "terracotta_pale" if mat == "terracotta" else "terracotta", [(.41*s, (h-.012)*s), (.449*s, h*s), (.41*s, (h+.012)*s)], (x, y, z), n) if tilt is None else None


def jar_large(g):
    g.asset("JarLarge"); pot(g, JAR, "terracotta_pale", 0, 0, 0, 1, n=28); g.collider((0, 0, .6), (.8, .8, 1.2))
    g.cyl("wood", (0, 0, 1.2), (0, 0, 1.235), .23, 16); g.box("wood_dark", (0, 0, 1.25), (.3, .06, .04))


def pottery(g):
    """Potter's goods set out against a wall, with one broken jar."""
    from mathutils import Matrix
    g.asset("PotterySet"); r = Random(141)
    for x, y, s, m in ((-1.2, .25, 1, "terracotta"), (-.35, .35, .85, "terracotta_pale"), (.42, .3, .95, "terracotta")): pot(g, JAR, m, x, y, 0, s); g.collider((x, y, .58*s), (.78*s, .78*s, 1.16*s))
    for x, y, s, m in ((-.8, -.3, 1, "terracotta_pale"), (-.33, -.42, .85, "terracotta"), (1.1, .4, 1.05, "terracotta_pale"), (.05, -.3, .9, "terracotta")): pot(g, AMPHORA, m, x, y, 0, s)
    for i in range(5): pot(g, BOWL, ("glaze", "terracotta_pale", "terracotta")[i % 3], .62, -.38, i*.06)
    for i in range(3): pot(g, BOWL, ("terracotta", "glaze", "terracotta_pale")[i], 1.15, -.35, i*.06, .85)
    pot(g, PITCHER, "glaze", .33, -.62); pot(g, PITCHER, "terracotta", -1.35, -.45, 0, 1.1)
    pot(g, AMPHORA, "terracotta", 1.55, -.62, .2, 1, Matrix.Rotation(1.45, 3, "Y")@Matrix.Rotation(.5, 3, "Z"))
    for i in range(26):
        a, q = r.uniform(0, tau), r.uniform(.02, .42); x, y = 1.75+q*cos(a), .1+q*sin(a); k = r.uniform(.05, .13); t = r.uniform(0, tau)
        p = [(x+k*cos(t+j*2.1)*r.uniform(.6, 1.2), y+k*sin(t+j*2.1), r.uniform(.004, .05)) for j in range(3)]; m = r.choice(("terracotta", "terracotta_pale"))
        g.closed([(m, p), (m, [(u, v, w+.018) for u, v, w in p][::-1])]+[(m, (p[j-1], p[j], (p[j][0], p[j][1], p[j][2]+.018), (p[j-1][0], p[j-1][1], p[j-1][2]+.018))) for j in range(3)])


def pottery_rack(g):
    """Rough timber shelves with jugs and bowls."""
    g.asset("PotteryRack"); r = Random(143); g.collider((0, 0, .95), (2.1, .55, 1.9))
    for x in (-1, 1):
        for y in (-.22, .22): g.box("wood_dark", (x, y, .95), (.075, .075, 1.9))
        g.cyl("wood_dark", (x, -.22, .1), (x, .22, 1.7), .025, 6)
    for i, z in enumerate((.32, .88, 1.42)):
        for k in range(3): g.box("wood", (0, -.18+k*.18, z), (2.16, .17, .035), r.uniform(-.3, .3))
        x = -.86
        while x < .9:
            k = r.choice((AMPHORA, PITCHER, PITCHER, BOWL)) if z < 1.4 else r.choice((PITCHER, BOWL)); s = r.uniform(.6, .72) if k is AMPHORA else r.uniform(.8, 1)
            m = r.choice(("terracotta", "terracotta_pale", "glaze"))
            for j in range(4 if k is BOWL else 1): pot(g, k, m, x, r.uniform(-.05, .05), z+.018+j*.055, s, n=16)
            x += .36 if k is not BOWL else .5


def oven(g):
    """Outdoor clay bread oven with a stack of brushwood."""
    g.asset("BreadOven"); r = Random(151)
    c = Clay((-1.5, -1.6, -.2), (1.5, 1.4, 2), .05, 15); c.box((0, 0, .2), (2.4, 2.2, .7), .1).ball((0, .1, .5), (1, .95, 1.05), .12).drum((0, .45, 1.45), .17, .5, .15)
    c.hollow_ball((0, .1, .58), (.78, .74, .72)).arch("y", (0, -.8, .56), .62, .56, 1.1).hollow_drum((0, .45, 1.5), .09, 1.2); c.pour(g, "limewash_worn", 1, [("soot", None, lambda p, n: (p.x**2+((p.z-.9)*.8)**2)**.5 < .42 and p.y < -.5 and p.z > .6 or (p.x**2+(p.y-.1)**2+(p.z-.58)**2)**.5 < .77)])
    g.collider((0, 0, .27), (2.4, 2.2, .55)); g.collider((0, .1, 1), (1.6, 1.5, .95))
    for i in range(16): y = r.uniform(-.75, .5); z = .06+.075*(i//4); g.cyl("bark", (1.42+(i % 4)*.09, y-.1, z), (1.42+(i % 4)*.09+r.uniform(-.06, .06), y+r.uniform(.5, .8), z+r.uniform(-.01, .03)), r.uniform(.022, .04), 6)
    g.box("wood", (-1.3, -.55, .75), (.3, .035, .42), 80); g.cyl("wood", (-1.32, -.7, .1), (-1.27, -.35, 1.5), .02, 6)


def olive_press(g):
    """Stone mill basin with an upright runner stone and push beam."""
    g.asset("OlivePress"); R = 1.25
    lathe(g, "fieldstone_pale", [(R*.92, -.1), (R, .1), (R, .62), (R-.03, .68), (R-.17, .68), (R-.2, .52), (.2, .5)], n=32); lathe(g, "fieldstone", [(.22, .5), (.24, .62), (.17, .72), (.1, .72)], n=16)
    g.cyl("fieldstone", (.3, 0, 1.02), (.66, 0, 1.02), .52, 32); g.cyl("fieldstone_pale", (.27, 0, 1.02), (.69, 0, 1.02), .16, 16); g.cyl("wire", (.68, 0, 1.02), (.71, 0, 1.02), .1, 12)
    g.cyl("wood_dark", (0, 0, .7), (0, 0, 1.75), .09, 10); g.cyl("wood", (-.3, 0, 1.02), (2.3, 0, 1.02), .06, 9); g.cyl("wood_dark", (0, 0, 1.6), (2.1, 0, 1.06), .035, 7)
    r = Random(161)
    for _ in range(90): a, q = r.uniform(0, tau), r.uniform(.4, 1.02); g.ball(r.choice(("olive_leaf", "bark")), (q*cos(a), q*sin(a), .535), (.022, .017, .017), 6)
    for i in range(3): lathe(g, "sacking", [(.3, 0), (.36, .04), (.36, .07), (.3, .1), (.09, .1)], (-1.55, .4, i*.1), 18)
    pot(g, AMPHORA, "terracotta", -1.5, -.4); g.collider((0, 0, .34), (2.2, 2.2, .68)); g.collider((.48, 0, 1.05), (.45, 1, 1))


def cart(g):
    """Two-wheeled farm cart resting on its shafts, with sacks."""
    g.asset("Cart"); r = Random(171); z = .95; lean = .16
    h = lambda y: z+lean*y*.9
    for i in range(7): x = -.6+i*.2; beam(g, "wood", (x, -1.1-r.uniform(0, .05), h(-1.1)), (x, 1.15, h(1.15)), .188, .035)
    for s in (-1, 1):
        g.cyl("wood_dark", (s*.68, -2.75, h(-2.75)-.12), (s*.72, 1.25, h(1.25)-.08), .055, 7)
        for k in range(6): y = -1.05+k*.43; g.box("wood_dark", (s*.76, y, h(y)+.25), (.05, .06, .56))
        for k in (.24, .47): beam(g, "wood", (s*.8, -1.12, h(-1.12)+k), (s*.8, 1.2, h(1.2)+k), .03, .13)
        wx = s*.98; q = .78
        for i in range(24): a, b = i*tau/24, (i+1)*tau/24; g.cyl("wood", (wx, q*.92*cos(a), q+q*.92*sin(a)), (wx, q*.92*cos(b), q+q*.92*sin(b)), .05, 6); g.cyl("rust", (wx, q*cos(a), q+q*sin(a)), (wx, q*cos(b), q+q*sin(b)), .024, 5)
        for i in range(10): a = i*tau/10; g.cyl("wood", (wx, 0, q), (wx, q*.9*cos(a), q+q*.9*sin(a)), .027, 6)
        g.cyl("wood_dark", (wx-.13, 0, q), (wx+.15, 0, q), .1, 12); g.collider((wx, 0, .78), (.16, 1.5, 1.56))
    g.cyl("rust", (-1, 0, .78), (1, 0, .78), .04, 8); g.collider((0, 0, 1.05), (1.5, 2.3, .5))
    for x, y, a in ((-.3, .55, .3), (.32, .6, -.2), (0, .1, .8)): sack(g, x, y, h(y)+.05, .75, a, r.randrange(99))


def pillow(g, mat, center, size, yaw=0, seed=1, n=14, rows=7, power=.62, fold=.012):
    """Filled cloth bag, squarish and a little slumped."""
    r = Random(seed); x, y, z = center; a, b, c = (q/2 for q in size); u, v = cos(yaw), sin(yaw); p1, p2, p3 = (r.uniform(0, 6) for _ in range(3))
    f = lambda q: abs(q)**power*(1 if q > 0 else -1); rings = []
    for j in range(rows+1):
        t = pi*(j/rows-.5); ring = []
        for i in range(n):
            w = tau*i/n; k = 1+.045*sin(3*w+p1)+.03*sin(5*w+p2+j); px, py = a*f(cos(w))*max(.12, cos(t))**.5*k, b*f(sin(w))*max(.12, cos(t))**.5*k
            ring.append((x+px*u-py*v, y+px*v+py*u, z+c*f(sin(t))*(1+.07*sin(2.2*px/a+p3))+fold*sin(9*px/a+p1+3*sin(4*py/b))*cos(t)))
        rings.append(ring)
    g.closed([(mat, rings[0][::-1]), (mat, rings[-1])]+[(mat, (p[i-1], p[i], q[i], q[i-1])) for p, q in zip(rings, rings[1:]) for i in range(n)])


def sack(g, x, y, z, s=1, yaw=0, seed=1):
    pillow(g, "sacking", (x, y, z+.17*s), (.92*s, .55*s, .36*s), yaw, seed, 28, 12, .7, .02)
    for a, b, p, q in ((.4, .5, .11, .045), (.5, .6, .045, .1)): g.cyl("sacking", (x+a*s*cos(yaw), y+a*s*sin(yaw), z+.17*s), (x+b*s*cos(yaw), y+b*s*sin(yaw), z+.19*s), p*s, 12, q*s)
    g.cyl("wire", (x+.485*s*cos(yaw), y+.485*s*sin(yaw), z+.185*s), (x+.51*s*cos(yaw), y+.51*s*sin(yaw), z+.187*s), .055*s, 12)


def grain_sacks(g):
    g.asset("GrainSacks"); g.collider((0, 0, .32), (1.7, 1, .64))
    for i, (x, y, z, a) in enumerate(((-.45, -.2, 0, .1), (-.42, .35, 0, -.15), (.5, -.15, 0, 1.4), (.55, .35, 0, .2), (-.1, .08, .3, .4), (-.3, .1, .58, -.3))): sack(g, x, y, z, 1, a, 180+i)


def olive_tree(g):
    """Old olive with a split trunk and grey-green crown."""
    g.asset("OliveTree"); r = Random(191); g.collider((0, 0, .9), (.7, .6, 1.8))
    ends = []
    def limb(p, d, length, rad, level):
        n = 4
        for i in range(n):
            q = tuple(p[k]+d[k]*length/n for k in range(3)); s = rad*(1-.12); g.cyl("olive_bark", p, q, rad, 9, s); g.ball("olive_bark", q, (s*1.02,)*3, 8)
            d = tuple(d[k]+r.uniform(-.24, .24)+(0, 0, .06)[k] for k in range(3)); m = sum(v*v for v in d)**.5; d = tuple(v/m for v in d); p, rad = q, s
            if level > 1: ends.append(p)
        if level < 3:
            a = r.uniform(0, tau)
            for k in range(3 if level else 4): w = a+k*tau/(3 if level else 4)+r.uniform(-.3, .3); limb(p, (cos(w)*.8, sin(w)*.8, r.uniform(.45, 1)), length*r.uniform(.6, .8), rad*.6, level+1)
    for a in (.4, 2.6): limb((.14*cos(a), .14*sin(a), -.15), (.25*cos(a), .25*sin(a), .95), 1.9, .27, 0)
    for i in range(7): a = i*tau/7; g.cyl("olive_bark", (.2*cos(a), .2*sin(a), .4), (.55*cos(a), .55*sin(a), -.12), .13, 7, .06)
    for x, y, z in ends:
        for _ in range(38):
            a, b, k = r.uniform(0, tau), r.uniform(-.9, .9), r.uniform(.05, .62); p = (x+cos(a)*k, y+sin(a)*k, z+.1+b*.5); t, u, l = r.uniform(0, tau), r.uniform(-.7, .5), r.uniform(.13, .22)
            q = (p[0]+cos(t)*l, p[1]+sin(t)*l, p[2]+u*l); s = (-sin(t)*.038, cos(t)*.038, .016); mid = [(p[i]+q[i])/2 for i in range(3)]
            g.face(r.choice(("olive_leaf", "olive_leaf", "olive_leaf_pale")), [p, tuple(mid[i]+s[i] for i in range(3)), q, tuple(mid[i]-s[i] for i in range(3))])


def prickly_pear(g):
    """Cactus hedge plant with flat pads and fruit."""
    from mathutils import Euler, Matrix, Vector
    g.asset("PricklyPear"); r = Random(201); g.collider((0, 0, .6), (1.4, .9, 1.2))
    def pad(base, m, s, level):
        c = base+m@Vector((0, 0, s*.52)); n = 14; rings = []
        for j in range(7):
            t = pi*(j/6-.5); rings.append([tuple(c+m@Vector((s*.36*cos(t)*cos(i*tau/n)*(1+.12*sin(t)), .045*s*2*cos(t)*sin(i*tau/n), s*.56*sin(t)))) for i in range(n)])
        mat = "cactus" if level > 0 or r.random() < .5 else "cactus_old"
        g.closed([(mat, rings[0][::-1]), (mat, rings[-1])]+[(mat, (p[i-1], p[i], q[i], q[i-1])) for p, q in zip(rings, rings[1:]) for i in range(n)])
        for _ in range(7):
            u, v = r.uniform(-.6, .6), r.uniform(-.7, .7); k = c+m@Vector((u*s*.36, 0, v*s*.56))
            for e in (-1, 1): p = k+m@Vector((0, e*.07*s, 0)); g.cyl("cream", tuple(p), tuple(p+m@Vector((.01, e*.03, .008))), .0022, 3, .0006)
        for k in range(r.choice((1, 2, 2)) if level < 4 else 0):
            a = r.uniform(-.9, .9)+(k-.5)*.9; tip = c+m@Vector((sin(a)*s*.34, 0, cos(a)*s*.52)); pad(tip, m@Euler((r.uniform(-.35, .35), a*.75, r.uniform(-.7, .7))).to_matrix(), s*r.uniform(.72, .95), level+1)
        if level > 2:
            for k in range(2): a = -.35+k*.6; tip = c+m@Vector((sin(a)*s*.35, 0, cos(a)*s*.55)); g.ball("cactus_fruit", tuple(tip), (.026, .026, .04), 9)
    for i in range(6): a = i*tau/6; pad(Vector((.38*cos(a), .24*sin(a), -.06)), Euler((r.uniform(-.3, .3), .35*cos(a), r.uniform(0, 3))).to_matrix(), .46, 0)


MODELS = dict(TerraceWall=terrace_wall, TerraceCorner=terrace_corner, TerraceStairs=terrace_stairs, GardenWall=garden_wall, GardenWallBroken=garden_wall_broken, Well=well, JarLarge=jar_large,
              PotterySet=pottery, PotteryRack=pottery_rack, BreadOven=oven, OlivePress=olive_press, Cart=cart, GrainSacks=grain_sacks, OliveTree=olive_tree, PricklyPear=prickly_pear)

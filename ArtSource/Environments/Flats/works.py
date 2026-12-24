"""Building site next to the flats: scaffold, tower crane, concrete parts and stores."""
from math import cos, pi, sin, tau
from random import Random

from core import gravel, pierced

GROUP = "Works"


def tube(g, a, b, r=.024, mat="flats_galv", n=8):
    g.cyl(mat, a, b, r, n)


def couple(g, *points):
    for p in points: g.block("flats_rust", p, (.075, .075, .06), c=.01)


def scaffold(g):
    L, D, LIFT = 2.5, 1.1, 2.1
    for name, label, extra in (("Scaffold", "Steiger", ""), ("ScaffoldStairs", "Steiger met trap", "stairs"), ("ScaffoldNet", "Steiger met zeil", "net")):
        rng = Random(name); g.new(name, GROUP, label)
        top = 2*LIFT+1.1
        for x in (-L/2, L/2):
            for y in (-D/2, D/2):
                tube(g, (x, y, .06), (x, y, top)); g.block("flats_galv", (x, y, .012), (.15, .15, .02), c=.003); g.block("wood", (x, y, -.02), (.3, .24, .045), c=.006)
                g.collider((x, y, top/2), (.07, .07, top))
            for z in (.25, LIFT-.06, 2*LIFT-.06): tube(g, (x, -D/2-.08, z), (x, D/2+.08, z)); couple(g, (x, -D/2, z), (x, D/2, z))
        for lift in (1, 2):
            z = lift*LIFT
            for y in (-D/2, D/2): tube(g, (-L/2-.1, y, z-.11), (L/2+.1, y, z-.11))
            end = .1 if extra == "stairs" and lift == 1 else L/2   # Way in from the stair landing
            for h in (.5, 1.0): tube(g, (-L/2-.08, -D/2-.045, z+h), (end+.08*(end > 1), -D/2-.045, z+h), .022)
            g.collider(((end-L/2)/2, -D/2, z+.97), (L/2+end, .05, .14)); g.block("flats_ply", ((end-L/2)/2, -D/2+.05, z+.09), (L/2+end, .03, .16), c=.005)
            for i in range(4):
                y = -.36+i*.24
                if lift == 2 and i == 3 and not extra: parts = [(-L/2, .1)]
                else: parts = [(-L/2, L/2)]
                for a, b in parts:
                    e = rng.uniform(.02, .12); g.block(rng.choice(("wood", "silt", "flats_ply")), ((a+b)/2, y, z-.045), (b-a+e, .225, .045), rng.uniform(-.5, .5), c=.005)
            g.collider((0, 0, z-.045), (L, D, .05))
        tube(g, (-L/2, D/2+.05, .3), (L/2, D/2+.05, LIFT-.1))
        tube(g, (L/2, D/2+.05, LIFT+.1), (-L/2, D/2+.05, 2*LIFT-.1))
        if extra == "stairs":   # One flight along the front, wide enough for a player, to a landing beside the first deck
            n, x0, x1, y0, y1, z = 11, -2.1, .1, -D/2-.08, -D/2-1.06, LIFT-.022
            for y in (y0, y1): g.hull("flats_galv", [(x, y+s*.012, h+k) for x, h in ((x0, .02), (x1, z-.2)) for s in (-1, 1) for k in (0, .16)])
            for i in range(n-1):
                x, h = x0+(i+.5)*(x1-x0)/(n-1), (i+1)*z/n
                g.block("flats_ply", (x, (y0+y1)/2, h-.018), (.23, y0-y1, .035), c=.005); g.collider((x, (y0+y1)/2, h-.05), ((x1-x0)/(n-1)+.01, y0-y1, .1))
            for i in range(4): g.block(rng.choice(("wood", "silt", "flats_ply")), ((x1+L/2)/2, -D/2-.18-i*.245, z-.023), (L/2-x1+rng.uniform(0, .05), .235, .045), c=.005)
            g.collider(((x1+L/2)/2, (y1-D/2)/2, z-.025), (L/2-x1, -D/2-y1, .05))
            for x in (x1, L/2):
                tube(g, (x, y1-.03, 0), (x, y1-.03, LIFT+1.1)); g.block("flats_galv", (x, y1-.03, .012), (.15, .15, .02), c=.003); g.collider((x, y1-.03, LIFT/2+.55), (.07, .07, LIFT+1.1))
                tube(g, (x, -D/2, z-.1), (x, y1-.08, z-.1)); couple(g, (x, y1-.03, z-.1))
            for h in (.5, 1.0): tube(g, (x1-.08, y1-.03, z+h), (L/2+.08, y1-.03, z+h), .022); tube(g, (L/2, -D/2+.05, z+h), (L/2, y1-.1, z+h), .022)
            tube(g, (x0, y1-.03, .95), (x1, y1-.03, z+.95), .022); tube(g, (x0, y1-.03, 0), (x0, y1-.03, 1.0))
            g.collider(((x1+L/2)/2, y1-.03, z+.95), (L/2-x1, .05, .14)); g.collider((L/2, (y1-D/2)/2, z+.95), (.05, -D/2-y1, .14))
        if extra == "net":
            for i in range(14):
                for j in range(6):
                    def p(a, b):
                        x, z = -L/2-.05+a*(L+.1)/14, .9+b*(top-1.0)/6
                        torn = .7*max(0, 1-b/1.5)*max(0, (a-8)/6)
                        return x, -D/2-.16-.085*sin(a*2.3+.6*b)*(1-abs(b-3)/3.6)-.05*cos(b*1.6+a*.4), z+torn
                    q = [p(i, j), p(i+1, j), p(i+1, j+1), p(i, j+1)]
                    if (i, j) not in ((3, 2), (4, 2), (12, 0), (13, 0), (13, 1)): g.face("flats_net", q)
    g.new("Ladder", GROUP, "Ladder")
    with g.at((0, 0, 0), (-14, 0, 0)):
        for x in (-.2, .2): g.block("wood", (x, 0, 2.0), (.045, .075, 4.0), c=.008)
        for i in range(13): g.cyl("wood", (-.2, 0, .3+i*.285), (.2, 0, .3+i*.285), .016, 8)
    for i in range(8): g.collider((0, .0+(i+.5)*.12, (i+.5)*.485), (.46, .14, .49))


def lattice(g, mat, length, half, step, r=.05, axis="z"):
    """Square trussed mast along +Z from the origin."""
    c = [(-half, -half), (half, -half), (half, half), (-half, half)]
    for x, y in c: g.block(mat, (x, y, length/2), (.14, .14, length), c=.015)
    n = round(length/step)
    for i in range(n):
        z0, z1 = i*length/n, (i+1)*length/n
        for k in range(4):
            a, b = c[k], c[(k+1) % 4]
            if (i+k) % 2: a, b = b, a
            g.cyl(mat, (*a, z0+.04), (*b, z1-.04), r, 6); g.cyl(mat, (*c[k], z1-.05), (*c[(k+1) % 4], z1-.05), r*.8, 6)


def crane(g):
    M = "flats_yellow"
    g.new("CraneBase", GROUP, "Kraan, voet")
    g.block("flats_screed", (0, 0, .2), (5, 5, .4), c=.05, hit=True)
    for a in (45, 135):
        with g.at((0, 0, .55), (0, 0, a)): g.block(M, (0, 0, 0), (5.6, .32, .3), c=.02, hit=True)
    for i in range(4):
        for s in (-1, 1): g.block("flats_concrete", (s*1.75, 0, .9+i*.48), (1.1, 2.6, .46), c=.03)
        for s in (-1, 1): g.cyl("flats_rust", (s*1.75, -.6, .9+i*.48+.23), (s*1.75, -.5, .9+i*.48+.23), .03, 6)
    for s in (-1, 1): g.collider((s*1.75, 0, 1.6), (1.1, 2.6, 1.9))
    with g.at((0, 0, .7)): lattice(g, M, 5.3, .8, 1.33)
    for x in (-.8, .8):
        for y in (-.8, .8): g.collider((x, y, 3.3), (.16, .16, 5.3))
    for i in range(18): g.cyl("flats_rust", (-.2, .62, .9+i*.28), (.2, .62, .9+i*.28), .013, 6)
    for s in (-1, 1): g.cyl("flats_rust", (s*.2, .62, .75), (s*.2, .62, 6), .018, 6)
    g.new("CraneMast", GROUP, "Kraan, mast 6 m"); lattice(g, M, 6, .8, 1.5)
    for i in range(21): g.cyl("flats_rust", (-.2, .62, .14+i*.286), (.2, .62, .14+i*.286), .013, 5)
    for s in (-1, 1): g.cyl("flats_rust", (s*.2, .62, 0), (s*.2, .62, 6), .018, 6)
    g.collider((0, 0, 3), (1.7, 1.7, 6))
    g.new("CraneTop", GROUP, "Kraan, giek")
    g.lathe("flats_grey", [(1.0, 0), (1.05, .1), (1.05, .35), (.9, .45)], 24); g.block(M, (0, 0, .65), (2, 2, .4), c=.03)
    with g.at((0, 0, .8)):
        c = [(-.7, -.7), (.7, -.7), (.7, .7), (-.7, .7)]
        for x, y in c: g.cyl(M, (x, y, 0), (x*.15, y*.15, 6), .07, 8)
        for i in range(5):
            for k in range(4):
                f = lambda j, q: (c[q][0]*(1-.85*j/5), c[q][1]*(1-.85*j/5), j*6/5)
                g.cyl(M, f(i, k), f(i+1, (k+1) % 4), .035, 6); g.cyl(M, f(i, k), f(i, (k+1) % 4), .035, 6)
    def boom(x0, x1, w, h, n):
        for y in (-w/2, w/2): g.block(M, ((x0+x1)/2, y, 1.1), (abs(x1-x0), .1, .1), c=.01)
        g.cyl(M, (x0, 0, 1.1+h), (x1, 0, 1.1+h), .06, 8)
        for i in range(n):
            a, b = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n; m = (a+b)/2
            for y in (-w/2, w/2): g.cyl(M, (a, y, 1.1), (m, 0, 1.1+h), .03, 6); g.cyl(M, (m, 0, 1.1+h), (b, y, 1.1), .03, 6)
            g.cyl(M, (a, -w/2, 1.1), (b, w/2, 1.1), .025, 6); g.cyl(M, (b, -w/2, 1.1), (b, w/2, 1.1), .025, 6)
    boom(1, 31, 1.1, 1.2, 20); boom(-1, -10, 1.1, .9, 6)
    for i in range(3): g.block("flats_concrete", (-8.2-i*.62, 0, .75), (.55, 1.5, 2.1), c=.03)
    for x, z in ((11, 2.35), (24, 2.35), (-9, 2.05)): g.cyl("flats_rust", (0, 0, 6.8), (x, 0, z), .025, 6)
    g.block("flats_enamel", (1.1, -1.35, .75), (1.5, 1.2, 1.7), c=.06); g.box("flats_pane", (1.86, -1.35, .95), (.02, 1.0, 1.0)); g.box("flats_pane", (1.1, -1.96, .95), (1.2, .02, .9))
    g.block("flats_grey", (19, 0, .92), (1.3, 1.2, .16), c=.02)
    for y in (-.2, .2): g.cyl("wire", (19, y, .9), (19, y*.4, -8), .015, 5)
    g.block("flats_signal", (19, 0, -8.25), (.35, .22, .55), c=.04); g.tube("flats_rust", [(19, 0, -8.5), (19, 0, -8.75), (19.14, 0, -8.9), (19.02, 0, -9.05), (18.86, 0, -8.95)], .04, 8)
    g.collider((0, 0, 3.4), (1.6, 1.6, 6.8)); g.collider((16, 0, 1.6), (30, 1.2, 1.3)); g.collider((-5.5, 0, 1.4), (9, 1.4, 1.6))


def concrete(g):
    g.new("Pipe", GROUP, "Betonnen buis")
    def ring(z0, r0, r1, x0, x1, n=28):
        a = [[(x, r*cos(tau*i/n), z0+r*sin(tau*i/n)) for i in range(n)] for x, r in ((x0, r1), (x1, r1), (x1, r0), (x0, r0))]
        for k in range(4):
            for i in range(n): g.face("flats_screed", (a[k][i], a[k][i-1], a[k-3][i-1], a[k-3][i]))
    def pipe(z0=.95):
        ring(z0, .8, .92, -1.25, 1.02); ring(z0, .8, .98, 1.02, 1.25)
    def hits(y, z0):
        for s in (-1, 1): g.collider((0, y+s*.87, z0), (2.5, .13, 1.1)); g.collider((0, y+s*.66, z0+.66), (2.5, .32, .2)); g.collider((0, y+s*.66, z0-.66), (2.5, .32, .2))
        for s in (-1, 1): g.collider((0, y, z0+s*.87), (2.5, 1.1, .13))
    pipe(); hits(0, .95)
    for s in (-1, 1): g.hull("wood", [(x, s*y, z) for x in (-.6, -.45) for y, z in ((.45, 0), (.9, 0), (.9, .28))])
    g.new("PipeStack", GROUP, "Stapel buizen")
    for y, z in ((-.99, .95), (.99, .95), (0, .95+1.71)):
        with g.at((.1 if z > 1 else 0, y, 0)): pipe(z)
        hits(y, z)
    for s in (-1, 1): g.hull("wood", [(x, s*y, z) for x in (-.6, -.45) for y, z in ((1.45, 0), (1.95, 0), (1.95, .3))])
    g.new("PanelRack", GROUP, "Rek met gevelplaten")
    for x in (-1.1, 1.1):
        for s in (-1, 1): g.block("flats_steelblue", (x, s*.55, .08), (.12, 1.1, .16), c=.01)
        g.hull("flats_steelblue", [(x+d, y, z) for d in (-.05, .05) for y, z in ((-.06, 2.6), (.06, 2.6), (-.36, .14), (.36, .14))])
    g.cyl("flats_steelblue", (-1.3, 0, 2.55), (1.3, 0, 2.55), .05, 10)
    for s, n, mat in ((-1, 2, "flats_pebble"), (1, 1, "flats_concrete")):
        for k in range(n):
            with g.at((0, s*(.5+.2*k), .17), (-s*8, 0, 0)):
                pierced(g, mat, -1.5, 1.5, 0, 2.7, -.08, .08, [(.1 if k == 0 or s > 0 else -.1, .85, 1.5, 1.2)], "flats_screed")
                for x in (-.9, .9): g.tube("flats_rust", [(x-.06, 0, 2.7), (x-.05, 0, 2.8), (x+.05, 0, 2.8), (x+.06, 0, 2.7)], .012, 6)
    g.new("SlabStack", GROUP, "Stapel vloerplaten")
    rng = Random(4)
    for k in range(4):
        z = .12+k*.32; yaw = rng.uniform(-2, 2)
        for x in (-1.3, 1.3): g.block("wood", (x, 0, z-.06), (.1, 1.25, .1), c=.008)
        with g.at((rng.uniform(-.06, .06), 0, z), (0, 0, yaw)):
            g.block("flats_screed", (0, 0, .1), (3.6, 1.2, .2), c=.015)
            for s in (-1, 1):
                for i in range(6): g.cyl("black", (s*1.8, -.45+i*.18, .1), (s*1.803, -.45+i*.18, .1), .062, 12)
    g.collider((0, 0, .65), (3.65, 1.25, 1.3))
    g.new("Barrier", GROUP, "Betonnen wegblok")
    pr = [(-.3, 0), (.3, 0), (.3, .12), (.14, .36), (.09, .85), (-.09, .85), (-.14, .36), (-.3, .12)]
    a, b = [[(x, y, z) for y, z in pr] for x in (-1.0, 1.0)]
    g.closed([("flats_concrete", a), ("flats_concrete", b[::-1])]+[("flats_concrete", (a[k], a[k-1], b[k-1], b[k])) for k in range(8)])
    for k in range(4): g.hull("flats_signal", [(-.8+k*.42+d, s*(y+.004), z) for s in (-1,) for d, y, z in ((0, .127, .48), (.2, .127, .48), (.32, .094, .8), (.12, .094, .8), (0, .12, .48), (.2, .12, .48), (.32, .088, .8), (.12, .088, .8))])
    for x in (-.5, .5): g.tube("flats_rust", [(x-.08, 0, .84), (x-.06, 0, .94), (x+.06, 0, .94), (x+.08, 0, .84)], .013, 6)
    g.collider((0, 0, .2), (2, .5, .4)); g.collider((0, 0, .6), (2, .26, .5))


def frame(g):
    rng = Random(7)
    g.new("FrameColumn", GROUP, "Ruwbouw kolom"); g.block("flats_concrete", (0, 0, 1.4), (.35, .35, 2.8), c=.02, hit=True)
    for x in (-.12, .12):
        for y in (-.12, .12): g.bent((x, y, 2.8), (rng.uniform(-.1, .1), rng.uniform(-.1, .1), 1), rng.uniform(.5, .8), rng, .011, .08)
    g.new("FrameBeam", GROUP, "Ruwbouw balk 6 m"); g.block("flats_screed", (0, 0, -.2), (5.65, .3, .4), c=.02, hit=True)
    for s in (-1, 1):
        for y in (-.1, 0, .1): g.bent((s*2.82, y, -.08), (s, 0, .2), .4, rng, .01, .1)
    g.new("FrameSlab", GROUP, "Ruwbouw vloer 6 x 3 m"); g.block("flats_screed", (0, 0, -.1), (6, 3, .2), c=.012, hit=True)
    for i in range(18): g.bent((-2.85+i*.335, -1.5, -.1), (rng.uniform(-.08, .08), -1, .05), rng.uniform(.25, .5), rng, .008, .12)
    g.new("Formwork", GROUP, "Bekisting")
    g.block("flats_ply", (0, 0, 1.3), (2.7, .025, 2.5), c=.003); g.collider((0, .05, 1.3), (2.7, .15, 2.6))
    for i in range(7): g.block("wood", (-1.3+i*.433, .06, 1.3), (.06, .1, 2.5), c=.006)
    for z in (.4, 1.3, 2.2): g.block("flats_steelblue", (0, .16, z), (2.8, .09, .1), c=.008)
    for x in (-1.0, 1.0): tube(g, (x, .2, 2.1), (x, 1.45, .05), .03, "flats_signal"); tube(g, (x, .2, .4), (x, 1.45, .05), .022, "flats_signal"); g.block("flats_rust", (x, 1.45, .02), (.2, .3, .03), c=.004)
    for z in (.4, 1.3, 2.2):
        for x in (-.8, 0, .8): g.cyl("flats_rust", (x, -.06, z), (x, .26, z), .012, 6)
    g.new("Props", GROUP, "Stempels")
    for x, y in ((-.9, 0), (0, .15), (.9, -.05)):
        tube(g, (x, y, .02), (x, y, 1.6), .032, "flats_signal"); tube(g, (x, y, 1.5), (x, y, 2.55), .024); g.block("flats_rust", (x, y, .01), (.16, .16, .015), c=.003); g.cyl("flats_rust", (x, y, 1.55), (x, y, 1.66), .05, 8); g.collider((x, y, 1.3), (.08, .08, 2.6))
    g.block("wood", (0, .05, 2.63), (2.6, .12, .14), c=.008); g.collider((0, .05, 2.63), (2.6, .12, .14))


def stores(g):
    rng = Random(15)
    def pallet():
        for y in (-.35, 0, .35):
            for x in (-.5, 0, .5): g.block("wood", (x, y, .065), (.14, .1, .09), c=.005)
        for y in (-.35, 0, .35): g.block("wood", (0, y, .01), (1.2, .1, .02), c=.003)
        for i in range(6): g.block("silt", (-.53+i*.212, 0, .122), (.14, .8, .022), c=.003)
    g.new("BrickPallet", GROUP, "Pallet stenen"); pallet()
    for k in range(9):
        for i in range(5):
            for j in range(4):
                if k == 8 and (i > 2 or j > 1): continue
                x, y = -.46+i*.23, -.29+j*.195
                if k % 2: x += rng.uniform(-.008, .008)
                g.box(rng.choice(("flats_brickred", "flats_brickred", "kiln_red")), (x, y, .17+k*.077), (.215, .18, .068), rng.uniform(-2, 2))
    for x, y, a in ((-.8, -.3, 20), (-.75, .15, 70), (.85, -.35, 40), (.2, -.62, 10)): g.box("flats_brickred", (x, y, .034), (.215, .1, .068), a)
    g.collider((0, 0, .45), (1.2, .8, .9))
    g.new("CementPallet", GROUP, "Pallet cementzakken"); pallet()
    for k in range(5):
        for i in range(3):
            for j in range(2):
                if k == 4 and (i, j) not in ((0, 0), (1, 1)): continue
                with g.at((-.4+i*.4, -.2+j*.4, .19+k*.115), (rng.uniform(-4, 4), rng.uniform(-3, 3), 90+rng.uniform(-6, 6))): g.block("flats_ticking", (0, 0, 0), (.38, .39, .12), c=.045); g.box("flats_doorblue", (0, 0, .0605), (.2, .12, .002))
    with g.at((.85, -.3, .06), (0, 5, 60)): g.block("flats_ticking", (0, 0, 0), (.6, .38, .11), c=.045)
    g.collider((0, 0, .38), (1.2, .85, .76))
    g.new("RebarBundle", GROUP, "Bundel betonijzer")
    for x in (-1.6, 1.6): g.block("wood", (x, 0, .05), (.1, .9, .1), c=.006)
    for i in range(34): y, z = rng.gauss(0, .13), .115+.02*rng.randrange(5); a = rng.uniform(-.05, .05); L = rng.uniform(2.3, 2.6); g.tube("flats_rust", [(-L+a, y, z), (0, y+rng.uniform(-.03, .03), z-.004), (L+a, y+rng.uniform(-.08, .08), z-rng.uniform(0, .05))], .011, 5)
    for x in (-1.1, 1.2): g.tube("wire", [(x, .3*cos(tau*i/10), .15+.075*sin(tau*i/10)) for i in range(11)], .006, 4)
    g.collider((0, 0, .11), (4.8, .5, .22))
    g.new("CableDrum", GROUP, "Kabelhaspel")
    for s in (-1, 1):
        with g.at((0, s*.33, .6), (90, 0, 0)): g.lathe("silt", [(.6, -.03), (.6, .03)], 28); g.lathe("flats_rust", [(.09, -.036), (.09, .036)], 12)
        for i in range(6): a = tau*i/6; g.cyl("flats_rust", (.3*cos(a), s*.36, .6+.3*sin(a)), (.3*cos(a), s*.375, .6+.3*sin(a)), .02, 6)
    with g.at((0, 0, .6), (90, 0, 0)): g.lathe("black", [(.4+.02*(k % 2), -.3+k*.04) for k in range(16)], 24)
    g.tube("black", [(.3, -.1, .29), (.62, -.15, .03), (1.0, -.3, .02), (1.3, -.2, .02)], .02, 8); g.collider((0, 0, .6), (1.05, .72, 1.2))
    g.new("Mixer", GROUP, "Betonmolen")
    with g.at((0, 0, .95), (0, 52, 0)): g.lathe("flats_yellow", [(.13, -.42), (.34, -.34), (.42, -.05), (.42, .1), (.26, .42), (.27, .45)], 22, False); g.lathe("flats_screed", [(.25, .45), (.4, .1), (.38, -.1), (.1, -.38)][::1], 22, False); g.lathe("flats_rust", [(.435, .0), (.45, .02), (.45, .05), (.435, .07)], 26, False)
    for s in (-1, 1): g.tube("flats_signal", [(-.5, s*.3, .1), (0, s*.5, .95), (.45, s*.32, .02)], .028, 8); g.cyl("flats_signal", (-.02, s*.5, .93), (-.02, s*.4, .93), .05, 10)
    for s in (-1, 1):
        with g.at((-.5, s*.36, .2), (90, 0, 0)): g.lathe("rubber", [(.17, -.04), (.2, -.025), (.2, .025), (.17, .04)], 18)
    g.cyl("flats_signal", (.45, -.32, .05), (.45, .32, .05), .025, 8); g.block("flats_signal", (-.35, .44, .75), (.4, .22, .34), c=.03); g.tube("flats_rust", [(.0, -.52, .95), (.0, -.62, .95), (.2, -.62, 1.25)], .018, 8)
    g.collider((0, 0, .7), (.95, .95, 1.35))
    g.new("Wheelbarrow", GROUP, "Kruiwagen")
    g.hull("flats_green", [(x, s*y, z) for s in (-1, 1) for x, y, z in ((-.45, .34, .62), (.45, .3, .6), (-.25, .2, .32), (.28, .16, .32))]); g.hull("flats_screed", [(x, s*y, z) for s in (-1, 1) for x, y, z in ((-.4, .3, .626), (.4, .26, .606), (0, .1, .68))])
    for s in (-1, 1): g.tube("flats_rust", [(-.95, s*.29, .62), (-.35, s*.24, .36), (.3, s*.16, .28), (.66, s*.05, .2)], .017, 8); g.tube("flats_rust", [(-.3, s*.24, .35), (-.32, s*.27, 0), (-.12, s*.23, .33)], .014, 8); g.cyl("rubber", (-.95, s*.29, .62), (-.84, s*.28, .575), .024, 8)
    with g.at((.66, 0, .2), (90, 0, 0)): g.lathe("rubber", [(.15, -.045), (.2, -.03), (.2, .03), (.15, .045)], 18); g.lathe("flats_rust", [(.14, -.03), (.14, .03)], 14)
    g.collider((0, 0, .45), (.95, .62, .5))
    g.new("SandHeap", GROUP, "Berg zand"); n = 26
    f = lambda i, j: (1.9*cos(tau*i/n)*j/8, 1.6*sin(tau*i/n)*j/8, .95*(.5+.5*cos(pi*(j/8)**.8))*(1+.12*sin(3*tau*i/n+j*.5)*j/8)-.02*(j == 8))
    for j in range(8):
        for i in range(n): g.face("flats_sand", [f(i, j), f(i, j+1), f(i+1, j+1)]+([f(i+1, j)] if j else []))
    g.collider((0, 0, .15), (2.6, 2.2, .3)); g.collider((0, 0, .38), (1.6, 1.3, .3)); g.collider((0, 0, .65), (.7, .6, .3))
    with g.at((.5, -.5, .4), (28, -14, 0)): g.cyl("wood", (0, 0, .1), (0, 0, 1.1), .017, 8); g.cyl("wood", (-.09, 0, 1.12), (.09, 0, 1.12), .016, 8); g.block("flats_rust", (0, 0, -.02), (.23, .012, .3), c=.004)


def enclosure(g):
    rng = Random(18)
    g.new("Hoarding", GROUP, "Bouwschutting")
    for i in range(15): g.block(rng.choice(("silt", "wood", "flats_ply", "silt")), (-1.4+i*.2, 0, 1.05+rng.uniform(-.03, .03)), (.19, .024, 2.1), rng.uniform(-.6, .6), c=.004) if i != 10 else None
    for z in (.4, 1.7): g.block("wood", (0, .05, z), (3, .07, .09), c=.006)
    for x in (-1.42, 0, 1.42): g.block("wood", (x, .12, 1.1), (.09, .09, 2.2), c=.008)
    for x in (-1.42, 1.42): g.hull("wood", [(x+d, y, z) for d in (-.03, .03) for y, z in ((.15, 1.5), (.15, 1.4), (1.0, 0), (.9, 0))])
    g.collider((0, .04, 1.05), (3, .1, 2.1))
    g.new("MeshFence", GROUP, "Bouwhek")
    for x in (-1.72, 1.72): tube(g, (x, 0, .06), (x, 0, 2.05), .021); g.block("flats_screed", (x, 0, .06), (.24, .7, .12), c=.02, hit=True)
    for z in (.2, 1.1, 2.03): tube(g, (-1.72, 0, z), (1.72, 0, z), .018)
    for i in range(34): x = -1.65+i*.1; g.box("flats_galv", (x, 0, 1.12), (.005, .005, 1.82))
    for i in range(9): g.box("flats_galv", (0, 0, .3+i*.2), (3.4, .005, .005))
    g.block("flats_yellow", (.5, -.03, 1.45), (.6, .012, .42), c=.003); g.hull("black", [(.5+x, -.037, 1.45+z) for x, z in ((-.13, -.13), (.13, -.13), (0, .13), (0, .1))]+[(.5, -.039, 1.45)]); g.box("flats_yellow", (.5, -.041, 1.44), (.03, .003, .12)); g.collider((0, 0, 1.1), (3.4, .05, 2))
    g.new("SiteCabin", GROUP, "Bouwkeet")
    L, D, H = 6.0, 2.4, 2.5
    with g.at((0, -D/2+.06, .3)): pierced(g, "flats_steelblue", -L/2, L/2, 0, H, -.06, .06, [(-1.9, .0001, 1.12, 2.05), (.2, .9, 1.4, .95), (2.0, .9, 1.0, .95)], "flats_ply")
    with g.at((0, D/2-.06, .3)): pierced(g, "flats_ply", -L/2, L/2, 0, H, -.06, .06, [], "flats_steelblue")
    for s in (-1, 1):
        with g.at((s*(L/2-.06), 0, .3), (0, 0, 90)): pierced(g, "flats_steelblue" if s > 0 else "flats_ply", -D/2+.12, D/2-.12, 0, H, -.06, .06, [], "flats_ply" if s > 0 else "flats_steelblue")
    b = g.parts["Flats_SiteCabin"]["boxes"]; b[:] = [q for q in b if q[1][2] > .01]
    g.block("flats_lino", (0, 0, .24), (L-.02, D-.02, .12), c=.004, hit=True); g.block("flats_galv", (0, 0, .3+H+.05), (L+.16, D+.16, .1), c=.015, hit=True)
    for x in (-2.6, 0, 2.6): g.block("flats_screed", (x, 0, .09), (.4, 2.2, .18), c=.02, hit=True)
    for i in range(23):
        x = -2.85+i*.255
        if abs(x+1.9) > .62:
            for z, h in ((.72, .8), (2.52, .5)): g.box("flats_steelblue", (x, -D/2-.012, z), (.07, .028, h))
        g.box("flats_steelblue", (x, D/2+.012, .3+H/2), (.07, .028, H))
    from facade import sash
    with g.at((0, -D/2+.05, .3)): sash(g, .2, .9, 1.4, .95, 0, ("broken", "whole"), rng, split=(0.001,)); sash(g, 2.0, .9, 1.0, .95, 0, ("stub",), rng, split=())
    with g.at((-2.45, -D/2, .32), (0, 0, -100)): g.block("flats_enamel", (.46, 0, 1.0), (.92, .04, 2.0), c=.006, hit=True)
    for i in range(2): g.block("wood", (-1.9, -D/2-.2-.28*(1-i), .1+i*.12), (1.2, .28, .04), c=.006); g.collider((-1.9, -D/2-.2-.28*(1-i), .06+i*.1), (1.2, .3, .12+.1*i))
    g.new("Skip", GROUP, "Puinbak")
    out = [(-1.75, 1.35), (1.75, 1.35), (1.1, 0.08), (-1.1, .08)]
    for s in (-1, 1): g.hull("flats_yellow", [(x, s*(.85+d), z) for x, z in out for d in (0, .035)]); [g.block("flats_yellow", (x, s*.91, .75), (.08, .07, 1.2), c=.01) for x in (-.9, 0, .9)]; g.block("flats_yellow", (0, s*.89, 1.35), (3.55, .09, .09), c=.012); g.collider((0, s*.87, .7), (3.0, .08, 1.35));
    for s in (-1, 1): g.hull("flats_yellow", [(s*(x+d), y, z) for x, z in ((1.75, 1.35), (1.1, .08)) for y in (-.85, .85) for d in (0, .035)]); g.block("flats_yellow", (s*1.76, 0, 1.35), (.09, 1.8, .09), c=.012); g.collider((s*1.45, 0, .7), (.4, 1.7, 1.3))
    g.block("flats_yellow", (0, 0, .06), (2.2, 1.7, .06), c=.005); g.collider((0, 0, .4), (2.6, 1.7, .8)); g.box("flats_earth", (0, 0, .82), (2.9, 1.69, .02))
    for _ in range(20): g.shard(rng.choice(("flats_screed", "flats_pebble", "flats_mint")), (rng.uniform(-1.2, 1.2), rng.uniform(-.55, .55), .9+rng.uniform(0, .18)), (rng.uniform(.3, .7), rng.uniform(.25, .5)), rng.uniform(.06, .15), rng, 30)
    for _ in range(5): g.bent((rng.uniform(-1, 1), rng.uniform(-.4, .4), .9), (rng.uniform(-1, 1), rng.uniform(-1, 1), 1), 1.1, rng, .01, .3)


def build(g):
    g.mat("flats_net", "#66705f", "cloth", 1.4); g.mat("kiln_red", "#7d4a3c", "plaster", 2)
    scaffold(g); crane(g); concrete(g); frame(g); stores(g); enclosure(g)

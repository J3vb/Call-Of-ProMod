"""City tram of our own design, its rails, a wire pole and a stop."""
from math import cos, pi, radians, sin, tau
from random import Random

import masonry as m
import snow
import street

GAUGE = 1.524
flat = lambda x, d, z: (x, d, z)


def rail(g, a, b, mat="steel"):
    """Grooved street rail, its head level with the setts."""
    f = m.Face(g, ((a[0]+b[0])/2, (a[1]+b[1])/2), unit2(a, b))
    long = ((b[0]-a[0])**2+(b[1]-a[1])**2)**.5
    f.box(mat, 0, .035, .125, long, .07, .1)
    f.box(mat, 0, -.05, .12, long, .03, .09)
    f.box("iron", 0, 0, .085, long, .1, .06)


def unit2(a, b):
    s = ((b[0]-a[0])**2+(b[1]-a[1])**2)**.5
    return (b[0]-a[0])/s, (b[1]-a[1])/s


def bedding(g, x0, x1, keep=lambda x, y: True, high=.14):
    """Setts around the rails as rows of blocks, so a hole in the street gets a stepped edge."""
    step = .4
    n = round((x1-x0)/step)
    lanes = [(-1.4, -GAUGE/2-.075), (-GAUGE/2+.075, GAUGE/2-.075), (GAUGE/2+.075, 1.4)]
    for lo, hi in lanes:
        k = max(1, round((hi-lo)/.34))
        for j in range(k):
            a, b = lo+(hi-lo)*j/k, lo+(hi-lo)*(j+1)/k
            start = None
            for i in range(n+1):
                ok = i < n and keep(x0+(i+.5)*step, (a+b)/2)
                if ok and start is None:
                    start = i
                if not ok and start is not None:
                    u, v = x0+start*step, x0+i*step
                    g.box("setts", ((u+v)/2, (a+b)/2, high/2), (v-u, b-a, high+.004*(j % 2)))
                    start = None


def rails(g):
    bedding(g, -4, 4)
    for s in (-1, 1):
        rail(g, (-4, s*GAUGE/2), (4, s*GAUGE/2))
    snow.dusting(g, lambda x, y: .142-.1*(abs(abs(y)-GAUGE/2) < .13), -3.95, 3.95, -1.36, 1.36, .42, .035, 3)
    for s in (-1, 1):
        g.box("curb", (0, s*1.46, .07), (8, .12, .15))
    g.collider((0, 0, .07), (8, 3.04, .14))


def rails_broken(g):
    """Same length as the straight piece. A shell tore the street open and bent one rail up."""
    r = Random(5)
    hole = lambda x, y: ((x-.3)**2+(y+.45)**2*1.5)**.5*(1+.25*snow.rough(x, y, 4)) > 1.65
    bedding(g, -4, 4, hole)
    rail(g, (-4, GAUGE/2), (4, GAUGE/2))
    rail(g, (-4, -GAUGE/2), (-1.45, -GAUGE/2))
    rail(g, (2.2, -GAUGE/2), (4, -GAUGE/2))
    path = [(-1.45, -.76, .1), (-.9, -.78, .16), (-.3, -.86, .4), (.2, -1.0, .8), (.55, -1.2, 1.3), (.7, -1.4, 1.7)]
    for a, b in zip(path, path[1:]):
        long = sum((q-p)**2 for p, q in zip(a, b))**.5
        from math import asin, atan2, degrees
        turn = (0, -degrees(asin((b[2]-a[2])/long)), degrees(atan2(b[1]-a[1], b[0]-a[0])))
        mid = [(p+q)/2 for p, q in zip(a, b)]
        m.chunk(g, "steel", mid, (long+.03, .06, .13), turn)
        m.chunk(g, "iron", (mid[0], mid[1], mid[2]-.06), (long+.02, .13, .02), turn)
    for s in (-1, 1):
        g.box("curb", (0 if s > 0 else -2.6, s*1.46, .07), (8 if s > 0 else 2.8, .12, .15))
    g.box("curb", (3.1, -1.46, .07), (1.8, .12, .15))
    snow.heap(g, (.3, -.45, -.02), 2, 1.5, .1, 6, "gravel", 7, 30)
    for i in range(3):
        m.chunk(g, "wood_dark", (-.7+i*.85, -.3, .12), (.2, 2.0, .15), (r.uniform(-6, 6), r.uniform(-8, 8), r.uniform(-14, 14)))
    for _ in range(75):
        a, q = r.uniform(0, tau), r.gauss(1.75, .45)
        x, y = .3+q*cos(a), -.45+q*.85*sin(a)
        m.chunk(g, "curb", (x, y, .19 if hole(x, y) and abs(y) < 1.4 else .07), (.19, .15, .13),
                (r.gauss(0, 24), r.gauss(0, 24), r.uniform(0, 180)))
    snow.dusting(g, lambda x, y: .142 if hole(x, y) else .06, -3.95, 3.95, -1.36, 1.36, .45, .04, 7)
    g.collider((-2.9, 0, .07), (2.2, 3.04, .14))
    g.collider((3.0, 0, .07), (2.0, 3.04, .14))
    g.collider((.05, 1.1, .07), (3.9, .84, .14))


def pole(g):
    """Wire pole with a bracket arm and a snapped contact wire."""
    street.lathe(g, "iron", [(.24, 0), (.24, .1), (.16, .16), (.15, .9), (.17, .95), (.11, 1.05), (.075, 6.6), (.09, 6.64), (.09, 6.72), (.02, 6.9)], n=14)
    g.cyl("iron", (0, 0, 6.05), (0, -2.9, 6.05), .035, 8)
    g.tube("iron", [(0, 0, 5.0), (0, -.6, 5.35), (0, -1.3, 5.85), (0, -1.6, 6.04)], .022, 7)
    g.cyl("iron", (0, 0, 6.6), (0, -2.75, 6.08), .012, 5)
    for i in range(3):
        g.cyl("enamel_white", (0, -2.35-.07*i, 6.05), (0, -2.38-.07*i, 6.05), .07, 10)
    g.cyl("iron", (0, -2.55, 6.03), (0, -2.55, 5.8), .02, 6)
    wire = [(0, -2.55, 5.8), (.5, -2.5, 5.0), (.85, -2.4, 3.5), (.95, -2.3, 1.7), (1.05, -2.2, .35), (1.5, -2.05, .04), (2.3, -2.2, .03), (2.9, -1.9, .05)]
    smooth = []
    for i in range(len(wire)-1):
        p = [wire[max(0, i-1)], wire[i], wire[i+1], wire[min(len(wire)-1, i+2)]]
        for k in range(6):
            t = k/6
            smooth.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3) for a, b, c, d in zip(*p)))
    g.tube("iron", smooth+[wire[-1]], .009, 5)
    g.box("enamel_blue", (0, -.13, 2.6), (.34, .02, .46))
    g.box("cream", (0, -.142, 2.6), (.22, .012, .1))
    snow.cap(g, m.Face(g, (0, 0), (0, 1)).point, -2.3, -.1, -.035, .035, 6.08, .05, 3, over=0)
    snow.heap(g, (0, 0, .05), .5, .46, .2, 6, rings=5, segments=20)
    g.collider((0, 0, 3.4), (.26, .26, 6.8))


def stop(g):
    """Shelter with a timber back and a bent tin roof."""
    g.box("curb", (0, 0, .09), (4.4, 1.9, .18))
    g.collider((0, 0, .09), (4.4, 1.9, .18))
    for x in (-1.9, 0, 1.9):
        for y in (-.62, .62):
            if (x, y) != (1.9, -.62):
                g.cyl("iron", (x, y, .18), (x, y, 2.5+.16*(y < 0)), .045, 8)
                g.cyl("iron", (x, y, .18), (x, y, .3), .075, 8)
    g.cyl("iron", (1.9, -.62, .18), (1.96, -.68, 1.0), .045, 8)
    g.cyl("iron", (1.96, -.68, 1.0), (2.2, -.5, 2.0), .045, 8)
    for i in range(10):
        if i in (6, 7):
            continue
        g.box("enamel_green", (0, .62, .42+i*.19), (3.76, .035, .175))
    for i in (6, 7):
        g.box("enamel_green", (-1.1 if i == 6 else -.85, .62, .42+i*.19), (1.56 if i == 6 else 2.06, .035, .175))
    for s in (-1, 1):
        g.box("wood_dark", (s*1.9, .2, .95), (.05, .8, 1.3))
        g.collider((s*1.9, .2, .95), (.1, .85, 1.5))
    g.collider((0, .62, 1.3), (3.8, .12, 2.2))
    n = 26
    def roof(x, y):
        sag = .75*max(0, x-.7)**1.7/2.4*max(0, .35-y)
        return 2.68-.13*(y+.95)-sag
    for i in range(n):
        x, u = -2.2+4.4*i/n, -2.2+4.4*(i+1)/n
        for a, b in ((-.95, -.3), (-.3, .35), (.35, .85)):
            rib = .028
            zs = lambda p, q, k: roof(p, q)+(rib if k % 2 else 0)
            g.face("rusty", [(x, a, zs(x, a, i)), (u, a, zs(u, a, i+1)), (u, b, zs(u, b, i+1)), (x, b, zs(x, b, i))])
    snow.dusting(g, lambda x, y: roof(x, y)+.03, -2.15, 2.15, -.9, .8, .72, .1, 8)
    g.collider((-.7, 0, 2.62), (3, 1.7, .1))
    for i in range(4):
        g.box("boards", (0, .28+i*.075-.1, .6), (2.9, .065, .035))
    for x in (-1.2, 0, 1.2):
        g.box("iron", (x, .3, .39), (.05, .3, .4))
    g.collider((0, .28, .4), (2.9, .36, .45))
    g.cyl("iron", (-2.05, -.8, .1), (-2.05, -.8, 3.1), .03, 8)
    g.cyl("enamel_white", (-2.05, -.83, 2.75), (-2.05, -.86, 2.75), .27, 24)
    g.cyl("tram_red", (-2.05, -.861, 2.75), (-2.05, -.87, 2.75), .22, 24)
    # A little tram in outline marks the stop, no writing.
    g.box("cream", (-2.05, -.875, 2.76), (.24, .012, .12))
    for x in (-.08, 0, .08):
        g.box("tram_red", (-2.05+x, -.884, 2.785), (.05, .01, .045))
    snow.cap(g, flat, -1.4, 1.4, .14, .42, .62, .08, 4, over=0)
    snow.icicles(g, flat, -2.1, .9, -.94, 2.66, 9, .32, .11)
    snow.drift(g, m.Face(g, (0, .66), (-1, 0)).point, -2, 2, .8, .6, 12)


def tram(g):
    """Two-axle car, shot up and burnt at one end. It is open and can be crossed on foot."""
    r = Random(71)
    L, W = 9.6, 2.3
    floor, belt, head, roof = .86, 1.72, 2.62, 2.86
    hw = W/2
    g.piece("Body")
    burnt = lambda x: x > 1.8+.5*snow.bump(x*2, 1, 3)
    red = lambda x: "tram_burnt" if burnt(x) else "tram_red"
    cream = lambda x: "tram_burnt" if burnt(x) else "tram_cream"
    # Sides: posts every 1.16 m, a door bay at both ends of each side.
    posts = [-3.48+1.16*i for i in range(7)]
    for s in (-1, 1):
        f = m.Face(g, (0, s*hw), (1, 0) if s < 0 else (-1, 0))
        for a, b in zip(posts, posts[1:]):
            c = (a+b)/2
            u = -s*c
            gone = s < 0 and a > 1 and b < 2.6
            f.box(red(c), u, -.03, (floor+belt)/2-.12, b-a, .06, belt-floor+.24)
            f.box("tram_cream" if not burnt(c) else "tram_burnt", u, .004, belt-.17, b-a, .024, .05)
            f.box(cream(c), u, -.02, belt+.035, b-a, .1, .07)
            f.box(cream(c), u, -.03, (head+roof)/2, b-a, .06, roof-head)
            if not gone:
                for q in (-.5, .5):
                    f.box("wood_dark", u+q*(b-a-.12), -.05, (belt+head)/2, .04, .04, head-belt)
                f.box("wood_dark", u, -.05, belt+(head-belt)*.72, b-a-.1, .04, .035)
                if not burnt(c) and r.random() < .75:
                    shards(f, r, u, belt+.08, b-a-.18, head-belt-.12)
                if snow.hashed(round(c*7), s, 5) > -.4:
                    snow.cap(g, f.point, u-.5, u+.5, -.06, .03, belt+.07, .045, round(c*9)+s, over=0)
            for _ in range(3):
                x, z = u+r.uniform(-.45, .45), r.uniform(floor, belt-.1)
                f.g.cyl("iron", f.point(x, .001, z), f.point(x, .012, z), r.uniform(.016, .034), 7)
        for x in posts:
            f.box(cream(x), -s*x, -.03, (belt+head)/2+.02, .1, .08, head-belt+.12)
            f.box(red(x), -s*x, -.025, (floor+belt)/2-.12, .06, .085, belt-floor+.24)
        # Doorways next to the driver's stands, one folding door left.
        for e in (-1, 1):
            x = e*4.02
            f.box(cream(x), -s*x, -.03, (head+roof)/2, 1.08, .06, roof-head)
            f.box("iron", -s*x, .12, .42, .9, .3, .04)
            f.bar("iron", (-s*(x-.42), .12, .42), (-s*(x-.42), -.02, floor), .015)
            f.bar("iron", (-s*(x+.42), .12, .42), (-s*(x+.42), -.02, floor), .015)
            for q in (-.46, .46):
                f.bar("brass", (-s*x+q, .05, 1.0), (-s*x+q, .05, 2.1), .016)
        x = -4.25
        f.box("tram_red", -s*x, -.06, 1.35, .42, .04, .95)
        f.box("tram_red", -s*x, -.06, 2.56, .42, .04, .1)
        for q in (-.18, .18):
            f.box("tram_red", -s*x+q, -.06, 2.16, .06, .04, .7)
    # Rounded ends of five flat panels.
    for e in (-1, 1):
        ring = [(e*4.56, -hw+.02), (e*4.86, -hw+.42), (e*4.98, -.38), (e*4.98, .38), (e*4.86, hw-.42), (e*4.56, hw-.02)]
        if e < 0:
            ring = ring[::-1]
        for k, (a, b) in enumerate(zip(ring, ring[1:])):
            f = m.Face(g, ((a[0]+b[0])/2, (a[1]+b[1])/2), unit2(a, b))
            w = ((a[0]-b[0])**2+(a[1]-b[1])**2)**.5
            f.box(red(e*4.5), 0, -.03, (floor+belt)/2-.12, w+.01, .06, belt-floor+.24)
            f.box(cream(e*4.5), 0, .004, belt-.17, w+.01, .024, .05)
            f.box(cream(e*4.5), 0, -.02, belt+.035, w+.02, .1, .07)
            f.box(cream(e*4.5), 0, -.03, (head+roof)/2, w+.01, .06, roof-head)
            for q in (-1, 1):
                f.box(cream(e*4.5), q*(w/2-.02), -.03, (belt+head)/2, .06, .075, head-belt)
            if e < 0 and k in (0, 2, 4, 3):
                shards(f, r, 0, belt+.08, w-.1, head-belt-.1)
            if k == 2:
                g.cyl("iron", f.point(0, -.02, 1.28), f.point(0, .1, 1.28), .16, 18)
                g.cyl("lampglass" if e < 0 else "black", f.point(0, .1, 1.28), f.point(0, .112, 1.28), .135, 18)
                f.box("iron", 0, .06, 3.08, .62, .1, .3)
                f.box("cream" if e < 0 else "tram_burnt", 0, .118, 3.08, .52, .02, .2)
                f.box("iron", 0, .02, .58, .95, .1, .16)
        g.box("iron", (e*5.12, 0, .6), (.32, .2, .14))
        g.cyl("iron", (e*5.27, 0, .53), (e*5.27, 0, .67), .1, 12)
        f = m.Face(g, (e*4.98, 0), (0, e))
        snow.cap(g, f.point, -.36, .36, -.06, .04, belt+.07, .05, 6+e, over=0)
    # Floor, benches along the sides and a rail for standing passengers.
    g.box("tram_floor", (0, 0, floor-.04), (9.3, W-.12, .08))
    for e in (-1, 1):
        g.box("tram_floor", (e*4.72, 0, floor-.041), (.42, 1.5, .08))
    for s in (-1, 1):
        for a, b, mat in ((-3.4, 1.5, "boards"), (1.6, 3.4, "charred")):
            for k in range(5):
                if mat == "charred" and k in (1, 3):
                    continue
                g.box(mat, ((a+b)/2, s*(hw-.16-k*.085), floor+.44), (b-a, .072, .03))
            for x in (a+.1, (a+b)/2, b-.1):
                g.box("iron", (x, s*(hw-.32), floor+.2), (.04, .4, .42))
        g.cyl("brass" , (-3.5, s*.5, 2.5), (1.6, s*.5, 2.5), .016, 6)
        for i in range(7):
            x = -3.1+i*.75
            g.tube("leather", [(x, s*.5, 2.5), (x-.05, s*.5, 2.28), (x+.05, s*.5, 2.28), (x, s*.5, 2.5)], .009, 4)
    for x in (-3.48, 3.48):
        for s in (-1, 1):
            g.box(cream(x), (x, s*(hw-.33), 1.85), (.05, .6, 1.95))
        g.box(cream(x), (x, 0, 2.72), (.05, W-.1, .24))
    for e in (-1, 1):
        g.cyl("iron", (e*4.45, .42, floor), (e*4.45, .42, floor+.95), .12, 12)
        g.cyl("brass", (e*4.45, .42, floor+.95), (e*4.45, .42, floor+1.0), .15, 14)
        g.cyl("brass", (e*4.45, .42, floor+1.02), (e*4.35, .3, floor+1.02), .016, 6)
    g.piece("Roof")
    # Arched roof with a raised lantern. The burnt end has fallen in.
    arc = [(-hw-.06, 0), (-hw*.86, .12), (-hw*.55, .23), (-hw*.28, .275), (0, .29), (hw*.28, .275), (hw*.55, .23), (hw*.86, .12), (hw+.06, 0)]
    xs = [-5.02, -4.86, -4.5, -3.5, -2.5, -1.5, -.5, .5, 1.2, 1.7]
    pinch = lambda x: 1-.32*max(0, (abs(x)-4.5)/.52)**2
    lip = [1.7+.55*snow.bump(y*2.3, 1, 7)+.25*snow.hashed(i, 1, 3) for i, (y, _) in enumerate(arc)]
    def row(x, i, dz):
        y, z = arc[i]
        x = min(x, lip[i]) if x >= 1.7 else x
        return x if x < 1.69 else lip[i], y*pinch(x), roof+z*(1 if abs(x) < 4.6 else .72)+dz
    faces = []
    for a, b in zip(xs, xs[1:]):
        for i in range(8):
            j = i+1
            faces.append(("tram_roof", (row(a, i, .05), row(b, i, .05), row(b, j, .05), row(a, j, .05))))
            faces.append(("tram_cream", (row(a, j, 0), row(b, j, 0), row(b, i, 0), row(a, i, 0))))
        for i, turn in ((0, 1), (8, -1)):
            faces.append(("tram_roof", (row(a, i, 0), row(b, i, 0), row(b, i, .05), row(a, i, .05))[::turn]))
    for x, turn in ((xs[0], -1), (xs[-1], 1)):
        for i in range(8):
            faces.append(("tram_roof", (row(x, i, 0), row(x, i+1, 0), row(x, i+1, .05), row(x, i, .05))[::turn]))
    g.closed(faces)
    for x in (2.3, 2.9, 3.5, 4.1, 4.6):
        droop = .35*(x-1.7)/2 if x < 4 else .1
        g.tube("rusty", [(x, y*(1 if abs(y) < 1.1 else .97), roof+z-(droop*(1-abs(y)/hw)) ) for y, z in arc], .02, 5)
    for y in (-.55, .15):
        g.cyl("rusty", (1.6, y, roof+.24), (4.6, y, roof+.05), .016, 5)
    for x0, x1 in ((-3.2, 1.0),):
        g.box("tram_cream", ((x0+x1)/2, 0, roof+.4), (x1-x0, .95, .22))
        g.box("tram_roof", ((x0+x1)/2, 0, roof+.54), (x1-x0+.2, 1.15, .06))
        for i in range(7):
            for s in (-1, 1):
                g.box("dustyglass", (x0+.35+i*.58, s*.478, roof+.41), (.44, .02, .12))
    g.cyl("iron", (-1.2, 0, roof+.57), (-1.2, 0, roof+.75), .1, 10)
    g.cyl("iron", (-1.2, 0, roof+.72), (1.9, .5, roof+1.15), .028, 7)
    g.cyl("brass", (1.86, .44, roof+1.15), (1.94, .56, roof+1.15), .06, 10)
    snow.cap(g, flat, -3.3, 1.1, -.56, .56, roof+.57, .17, 5)
    def shell(x, y):
        t = abs(y)/hw
        return roof+.05+.29*(1-t**2.3) if -4.5 < x < 1.55 and t < 1 else -9
    n = 40
    for s in (-1, 1):
        snow_strip(g, shell, -4.45, 1.5, s*.5, s*(hw-.02), s, 13+s)
    g.piece("Truck")
    for x in (-1.35, 1.35):
        for s in (-1, 1):
            c = (x, s*GAUGE/2, .54)
            g.cyl("iron", (x, s*(GAUGE/2-.055), .53), (x, s*(GAUGE/2+.055), .53), .39, 22)
            g.cyl("steel", (x, s*(GAUGE/2-.075), .53), (x, s*(GAUGE/2-.055), .53), .425, 22)
            g.cyl("rusty", (x, s*(GAUGE/2+.055), .53), (x, s*(GAUGE/2+.17), .53), .1, 12)
            g.box("iron", (x, s*(GAUGE/2+.13), .56), (.36, .12, .3))
            for q in (-1, 1):
                g.cyl("rusty", (x+q*.28, s*(GAUGE/2+.13), .5), (x+q*.28, s*(GAUGE/2+.13), .74), .06, 10)
        g.cyl("iron", (x, -.76, .53), (x, .76, .53), .06, 10)
        g.box("iron", (x*.55, 0, .52), (.7, .9, .42))
    for s in (-1, 1):
        g.box("iron", (0, s*(GAUGE/2+.13), .72), (4.4, .07, .12))
        g.box("wood_dark", (0, s*.98, .3), (2.0, .04, .22))
    for e in (-1, 1):
        g.box("iron", (e*3.3, 0, .72), (2.6, .5, .1))
        for k in range(6):
            g.box("wood_dark", (e*4.55, -.75+k*.3, .26), (.04, .26, .16))
    g.piece("Snow")
    m.pile(g, (3.1, 0, floor), 1.1, .8, .28, 81, 24, 0, 2, .6, "tram_burnt", 0)
    snow.dusting(g, lambda x, y: floor+.002, -3.4, 4.4, -.6, .6, .42, .06, 17)
    snow.drift(g, m.Face(g, (0, -hw+.35)).point, -4.4, 1.2, 1.0, .62, 15)
    snow.drift(g, m.Face(g, (0, hw-.35), (-1, 0)).point, -4.0, 3.6, 1.1, .7, 19)
    snow.icicles(g, flat, -4.2, 1.4, -hw-.05, roof+.02, 21, .26, .16)
    g.piece("Body")
    for s in (-1, 1):
        g.collider((0, s*(hw-.03), 1.2), (7, .1, 1.2))
        g.collider((0, s*(hw-.03), 2.76), (9.6, .1, .28))
        g.collider((0, s*(hw-.33), floor+.22), (6.8, .5, .46))
        for x in (-3.48, 3.48):
            g.collider((x, s*(hw-.3), 1.85), (.12, .62, 1.95))
    for e in (-1, 1):
        g.collider((e*4.85, 0, 1.2), (.25, 1.9, 1.2))
    g.collider((0, 0, .64), (9.6, W-.1, .42))
    g.collider((-1.6, 0, roof+.2), (6.6, W-.2, .3))


def snow_strip(g, base, x0, x1, y0, y1, side, seed, nx=34, ny=8):
    grid = []
    for i in range(nx+1):
        x = x0+(x1-x0)*i/nx
        line = []
        for j in range(ny+1):
            t = j/ny
            y = y0+(y1-y0)*t*(1-.1*abs(snow.bump(x*1.4, 3, seed)))
            edge = min(1, min(i, nx-i)/2, (ny-j)/2)
            line.append((x, y, base(x, y)+.13*edge*(1+.4*snow.bump(x*1.3, y*2, seed))-.01))
        grid.append(line)
    for a, b in zip(grid, grid[1:]):
        for j in range(ny):
            q = (a[j], b[j], b[j+1], a[j+1])
            g.face("snow", q if side > 0 else q[::-1])


def shards(f, r, x, z, w, h):
    """Glass left in a tram window."""
    kind = r.random()
    if kind < .3:
        f.face("dustyglass", (x-w/2, -.05, z), (x+w/2, -.05, z), (x+w/2, -.05, z+h), (x-w/2, -.05, z+h))
        return
    for s in (-1, 1):
        if r.random() < .75:
            pts = [(x+s*w/2, z)]
            for i in range(4):
                pts.append((x+s*w/2-s*w*r.uniform(.12, .5)*(1-i/4), z+h*i/3.4))
            pts.append((x+s*w/2, z+h))
            f.face("dustyglass", *[(a, -.05, b) for a, b in pts])

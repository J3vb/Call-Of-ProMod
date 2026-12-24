"""Lamps, fountain and other things from the pavement."""
from math import cos, pi, radians, sin, tau
from random import Random

import masonry as m
import snow

flat = lambda x, d, z: (x, d, z)


def lathe(g, mat, profile, center=(0, 0), n=20, place=lambda p: p):
    """Turned shape from (radius, height) pairs, bottom to top."""
    x, y = center
    ring = lambda r, z: [place((x+r*cos(tau*i/n), y+r*sin(tau*i/n), z)) for i in range(n)]
    rows = [ring(max(r, .001), z) for r, z in profile]
    faces = [(mat, rows[0][::-1]), (mat, rows[-1])]
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            j = (i+1) % n
            faces.append((mat, (a[i], a[j], b[j], b[i])))
    g.closed(faces)


POST = [(.27, 0), (.27, .12), (.2, .18), (.2, .5), (.23, .56), (.15, .66), (.115, .9), (.095, 1.0), (.12, 1.05), (.12, 1.1),
        (.08, 1.16), (.062, 3.5), (.085, 3.55), (.085, 3.62), (.055, 3.68), (.05, 4.1)]


def lantern(g, place, x, z, broken):
    """Six-sided lantern that hangs from an arm."""
    n = 6
    ring = lambda r, h: [place((x+r*cos(tau*i/n), r*sin(tau*i/n), z+h)) for i in range(n)]
    lathe(g, "iron", [(.05, .1), (.2, .02), (.215, -.02)], (x, 0), n, lambda p: place((p[0], p[1], p[2]+z)))
    a, b = ring(.19, -.03), ring(.12, -.45)
    for i in range(n):
        j = (i+1) % n
        g.cyl("iron", a[i], b[i], .012, 5)
        g.cyl("iron", b[i], b[j], .012, 5)
        if i not in broken:
            g.face("lampglass", (b[i], b[j], a[j], a[i]))
    lathe(g, "iron", [(.02, -.55), (.05, -.5), (.13, -.46), (.13, -.44)], (x, 0), n, lambda p: place((p[0], p[1], p[2]+z)))


def lamp(g, place, broken=((), (2, 3)), arms=2):
    lathe(g, "iron", POST, (0, 0), 14, place)
    for i in range(8):
        a = tau*i/8
        g.cyl("iron", place((.205*cos(a), .205*sin(a), .2)), place((.205*cos(a), .205*sin(a), .48)), .014, 5)
    for k in range(arms):
        s = 1-2*k
        curve = [(0, 3.62), (.22, 3.78), (.48, 4.0), (.74, 4.05), (.92, 3.95), (.92, 3.82)]
        g.tube("iron", [place((s*x, 0, z)) for x, z in curve], .024, 7)
        scroll = [(.07, 3.3), (.3, 3.36), (.44, 3.55), (.4, 3.74), (.27, 3.74), (.25, 3.62)]
        g.tube("iron", [place((s*x, 0, z)) for x, z in scroll], .014, 6)
        lantern(g, place, s*.92, 3.72, broken[k])
    lathe(g, "iron", [(.05, 4.08), (.09, 4.14), (.07, 4.24), (.02, 4.42), (.004, 4.6)], (0, 0), 10, place)


def lamp_standing(g):
    lamp(g, lambda p: p)
    for s in (-1, 1):
        snow.heap(g, (s*.92, 0, 3.8), .2, .2, .09, 4+s, rings=4, segments=14)
    snow.heap(g, (0, 0, .1), .5, .45, .2, 6, rings=5, segments=20)
    g.collider((0, 0, 2.1), (.26, .26, 4.2))


def lamp_bent(g):
    """Folded over by a blast, one arm on the ground."""
    fold, a = 1.25, radians(68)
    def bend(p):
        x, y, z = p
        if z <= fold:
            return p
        t = min(1, (z-fold)/.5)
        turn = a*t
        # The first half metre curves, the rest runs straight on.
        if t < 1:
            r = .5/a
            return r*(1-cos(turn))+x*cos(turn), y, fold+r*sin(turn)-x*sin(turn)
        r, rest = .5/a, z-fold-.5
        return r*(1-cos(a))+rest*sin(a)+x*cos(a), y, fold+r*sin(a)+rest*cos(a)-x*sin(a)
    fine = []
    for (r0, z0), (r1, z1) in zip(POST, POST[1:]):
        n = 14 if z1-z0 > 1 else 1
        fine += [(r0+(r1-r0)*i/n, z0+(z1-z0)*i/n) for i in range(n)]
    keep, POST[:] = list(POST), fine+[POST[-1]]
    lamp(g, bend, ((1, 2, 4), (0, 2, 3, 5)))
    POST[:] = keep
    along = lambda x, d, z: bend((-.07+z, d, x))
    snow.cap(g, along, 1.85, 3.4, -.055, .055, 0, .07, 5, over=0)
    snow.heap(g, (0, 0, .08), .5, .45, .2, 6, rings=5, segments=20)
    g.collider((0, 0, .65), (.3, .3, 1.3))
    g.collider((1.5, 0, 1.6), (2.4, .3, 1.1))


def fountain(g):
    """Eight-sided basin with two bowls, frozen while it ran. No figure on top, but a stone pine cone."""
    n = 8
    def octagon(mat, r0, r1, z0, z1):
        for k in range(n):
            a, b = tau*(k+.5)/n, tau*(k+1.5)/n
            q = [(r*cos(t), r*sin(t), z) for z in (z0, z1) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
            g.closed([(mat, [q[i] for i in f]) for f in
                      ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))])
    octagon("stone", 0.01, 3.75, 0, .16)
    octagon("stone", 2.72, 3.1, .16, .74)
    octagon("curb", 2.62, 3.22, .74, .88)
    for k in range(n):
        a = tau*(k+.5)/n
        g.box("curb", (3.02*cos(a), 3.02*sin(a), .5), (.42, .42, .9), a*360/tau)
        g.collider((2.72*cos(tau*k/n), 2.72*sin(tau*k/n), .44), (.5, 2.4, .88), 360*k/n)
    pts = [(2.72*cos(tau*(k+.5)/n), 2.72*sin(tau*(k+.5)/n), .6) for k in range(n)]
    g.face("ice", pts)
    lathe(g, "stone", [(.62, .16), (.62, .5), (.5, .6), (.32, .74), (.28, 1.15), (.36, 1.28), (.62, 1.4)], n=24)
    lathe(g, "stone", [(.5, 1.36), (1.1, 1.52), (1.42, 1.72), (1.48, 1.86), (1.42, 1.9), (1.3, 1.82), (.3, 1.74)], n=32)
    lathe(g, "stone", [(.3, 1.7), (.24, 1.85), (.17, 2.05), (.16, 2.4), (.22, 2.5), (.38, 2.58)], n=20)
    lathe(g, "stone", [(.32, 2.55), (.64, 2.66), (.8, 2.8), (.83, 2.9), (.78, 2.93), (.2, 2.84)], n=28)
    lathe(g, "stone", [(.2, 2.8), (.14, 2.95), (.12, 3.05), (.2, 3.12), (.26, 3.25), (.25, 3.42), (.17, 3.6), (.06, 3.74), (.01, 3.78)], n=14)
    for row in range(5):
        for k in range(8):
            a = tau*(k+.5*(row % 2))/8
            q = (.25, .265, .245, .2, .13)[row]
            g.ball("curb", (q*cos(a), q*sin(a), 3.17+row*.115), (.06, .06, .05), 6)
    g.collider((0, 0, 1.5), (.7, .7, 3))
    g.collider((0, 0, 1.7), (2.2, 2.2, .35), 45)
    r = Random(3)
    # Frozen curtains: icicles that run into each other below the rims.
    for radius, z, drop, count, floor in ((1.47, 1.88, 1.25, 120, .6), (.82, 2.9, .95, 62, 1.82)):
        for i in range(count):
            a = tau*(i+r.uniform(-.4, .4))/count
            wave = .5+.5*snow.bump(cos(a)*2.6+5, sin(a)*2.6+5, count)
            if wave < .3:
                continue
            long = min(z-floor, drop*wave*r.uniform(.75, 1.35))
            x, y = radius*cos(a), radius*sin(a)
            w = .028+.034*wave
            reach = long >= z-floor-.02
            g.cyl("ice", (x, y, z+.02), (x*.985, y*.985, z-long*.5), w, 6, w*.85)
            g.cyl("ice", (x*.985, y*.985, z-long*.5), (x*.975, y*.975, z-long), w*.85, 6, w*1.5 if reach else .004)
    def shelf(radius, z, h, seed):
        snow.heap(g, (0, 0, z), radius, radius, h, seed, rings=6, segments=30, ragged=.05, flat=2.4)
    shelf(1.4, 1.82, .22, 3)
    shelf(.76, 2.86, .16, 4)
    for k in range(n):
        a, b = tau*(k+.5)/n, tau*(k+1.5)/n
        if k == 9:
            continue
        p, q = (2.92*cos(a), 2.92*sin(a)), (2.92*cos(b), 2.92*sin(b))
        mid = ((p[0]+q[0])/2, (p[1]+q[1])/2)
        long = ((q[0]-p[0])**2+(q[1]-p[1])**2)**.5
        f = m.Face(g, mid, ((q[0]-p[0])/long, (q[1]-p[1])/long))
        snow.cap(g, f.point, -long/2, long/2, -.27, .27, .88, .12, k)
        out = m.Face(g, (mid[0]*3.1/2.92, mid[1]*3.1/2.92), f.axis)
        snow.drift(g, out.point, -long/2, long/2, .75, .3+.12*snow.bump(k, 1, 2), 30+k)
    snow.dusting(g, lambda x, y: .6, -1.75, 1.75, -1.75, 1.75, .5, .09, 12)
    # A shell took a bite out of the rim.
    for i in range(16):
        q = r.uniform(.12, .34)
        m.chunk(g, "stone", (2.3+r.gauss(0, .4), -2.6+r.gauss(0, .4), q*.4+.02), (q*1.5, q, q*.8),
                (r.gauss(0, 25), r.gauss(0, 25), r.uniform(0, 180)))


def bench(g):
    for s in (-1, 1):
        x = s*.72
        g.tube("iron", [(x, -.28, 0), (x, -.24, .3), (x, -.26, .43), (x, .2, .4), (x, .32, .9)], .026, 7)
        g.tube("iron", [(x, .3, 0), (x, .16, .22), (x, .2, .4)], .026, 7)
        g.tube("iron", [(x, -.26, .43), (x, -.3, .64), (x, .0, .66), (x, .25, .66)], .02, 6)
    for i in range(5):
        if i != 3:
            g.box("enamel_green", (0, -.23+i*.098, .455-i*.005), (1.8, .08, .035))
    for i in range(3):
        m.chunk(g, "enamel_green", (0 if i else -.22, .235+i*.045, .56+i*.13), (1.8 if i else 1.34, .035, .095), (-20, 0, 0))
    snow.cap(g, flat, -.88, .88, -.27, .2, .475, .13, 3)
    snow.cap(g, flat, -.86, .86, .29, .37, .89, .05, 4, over=0)
    g.collider((0, 0, .24), (1.8, .56, .48))
    g.collider((0, .27, .68), (1.8, .16, .46))


def advert(g):
    """Round advertising column with torn posters. Every poster is just colour and stripes."""
    lathe(g, "curb", [(.72, 0), (.72, .22), (.66, .3), (.62, .42)], n=28)
    lathe(g, "render_grey", [(.6, .4), (.6, 2.75)], n=28)
    lathe(g, "enamel_green", [(.62, 2.7), (.74, 2.78), (.76, 2.9), (.7, 2.98), (.5, 3.16), (.24, 3.34), (.08, 3.42), (.05, 3.6), (.004, 3.72)], n=28)
    r = Random(9)
    def poster(a, z, w, h, mat, bands):
        n = 8
        torn = [r.uniform(0, .3)*h if r.random() < .5 else 0 for _ in range(n+1)]
        for i in range(n):
            p, q = a+w*(i/n-.5)/.6, a+w*((i+1)/n-.5)/.6
            g.face(mat, [(.612*cos(p), .612*sin(p), z+torn[i]), (.612*cos(q), .612*sin(q), z+torn[i+1]),
                         (.612*cos(q), .612*sin(q), z+h), (.612*cos(p), .612*sin(p), z+h)])
            for lo, hi, m2 in bands:
                if z+h*lo > z+max(torn[i], torn[i+1]):
                    g.face(m2, [(.618*cos(p), .618*sin(p), z+h*lo), (.618*cos(q), .618*sin(q), z+h*lo),
                                (.618*cos(q), .618*sin(q), z+h*hi), (.618*cos(p), .618*sin(p), z+h*hi)])
    for a, z, w, h, mat, bands in (
            (-1.6, 1.2, .72, 1.05, "cream", ((.62, .9, "tram_red"), (.4, .46, "iron"), (.28, .34, "iron"))),
            (-.4, 1.05, .62, .9, "enamel_blue", ((.5, .85, "cream"),)),
            (-2.75, .8, .66, .95, "tram_cream", ((.35, .8, "enamel_green"), (.86, .93, "iron"))),
            (.7, 1.4, .7, 1.0, "paper", ((.55, .9, "enamel_blue"), (.3, .36, "iron"))),
            (2.0, 1.0, .74, 1.1, "tram_red", ((.4, .75, "cream"),))):
        poster(a, z, w, h, mat, bands)
    snow.heap(g, (0, 0, 2.94), .72, .72, .5, 4, rings=7, segments=28, ragged=.05, flat=.8)
    f = m.Face(g, (0, -.62))
    snow.drift(g, f.point, -1, .9, .7, .35, 4)
    g.collider((0, 0, 1.6), (1.12, 1.12, 3.2))
    g.collider((0, 0, 1.6), (1.12, 1.12, 3.2), 45)


def tree(g, seed, height, broken):
    """Bare street tree in an iron grid."""
    r = Random(seed)
    def limb(p, d, long, rad, depth):
        pts = [p]
        for i in range(4):
            d = [d[0]+r.gauss(0, .11 if depth else .045), d[1]+r.gauss(0, .11 if depth else .045), d[2]+r.gauss(.03, .06)]
            s = sum(q*q for q in d)**.5
            d = [q/s for q in d]
            pts.append(tuple(pts[-1][k]+d[k]*long/4 for k in range(3)))
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            g.cyl("bark_dark", a, b, rad*(1-.13*i), 9 if depth == 0 else 6 if depth < 3 else 4, rad*(1-.13*(i+1)))
            if depth and rad > .02 and abs(d[2]) < .8:
                q = lambda x, e, z, a=a, b=b: tuple(a[k]+(b[k]-a[k])*x for k in range(2))+(a[2]+(b[2]-a[2])*x+z,)
                w = rad*.8
                for j in range(1):
                    g.closed(tent(a, b, w, rad*.85))
        if depth >= 4 or rad < .006:
            return
        for _ in range(r.choice((3, 4)) if depth else 8):
            a = r.uniform(0, tau)
            i = r.choice((3, 4)) if depth else r.choice((2, 3, 4))
            tilt = r.uniform(.5, .95)
            e = [d[0]*(1-tilt*.4)+cos(a)*tilt, d[1]*(1-tilt*.4)+sin(a)*tilt, d[2]*(1-tilt*.4)+.15]
            limb(pts[i], e, long*r.uniform(.5, .72), rad*(1-.13*i)*r.uniform(.5, .68), depth+1)
    def tent(a, b, w, lift):
        dx, dy = b[0]-a[0], b[1]-a[1]
        s = max(1e-6, (dx*dx+dy*dy)**.5)
        n = (-dy/s*w, dx/s*w)
        q = []
        for p in (a, b):
            q += [(p[0]-n[0], p[1]-n[1], p[2]+lift*.55), (p[0]+n[0], p[1]+n[1], p[2]+lift*.55), (p[0], p[1], p[2]+lift+.035)]
        return [("snow", (q[0], q[2], q[1])), ("snow", (q[3], q[4], q[5])), ("snow", (q[0], q[1], q[4], q[3])),
                ("snow", (q[1], q[2], q[5], q[4])), ("snow", (q[2], q[0], q[3], q[5]))]
    trunk = 2.1 if broken else height*.45
    if broken:
        g.cyl("bark_dark", (0, 0, 0), (.05, .03, 1.2), .24, 11, .19)
        g.cyl("bark_dark", (.05, .03, 1.2), (.12, .02, 2.0), .19, 11, .17)
        for i in range(13):
            a, q = tau*i/13, r.uniform(.03, .15)
            x, y = .12+q*cos(a), .02+q*sin(a)
            g.cyl("silt", (x, y, 1.9), (x+.05*cos(a), y+.05*sin(a), 2+r.uniform(.15, .75)), .035, 4, .004)
        for i in range(3):
            limb((.05, .03, .95+i*.3), [cos(i*2.2), sin(i*2.2), .5], 1.1, .05, 3)
        s = .3
        limb((.35, -.2, .3), [.93, -.32, .06], 3.2, .17, 1)
    else:
        limb((0, 0, 0), [.02, .01, 1], trunk*1.25, .2, 0)
    for i in range(-3, 4):
        for s in (0, 1):
            a, b = (i*.17, -.6), (i*.17, .6)
            if s:
                a, b = a[::-1], b[::-1]
            if abs(i) > 1:
                g.cyl("iron", (*a, .035), (*b, .035), .016, 4)
    for x, y, w, d in ((0, -.66, 1.4, .08), (0, .66, 1.4, .08), (-.66, 0, .08, 1.24), (.66, 0, .08, 1.24)):
        g.box("curb", (x, y, .04), (w, d, .1))
    snow.heap(g, (0, 0, 0), .62, .6, .2, seed, rings=5, segments=20)
    g.collider((.03, 0, 1.0 if broken else 2), (.4, .4, 2.0 if broken else 4))
    if broken:
        g.collider((1.6, -.6, .3), (2.8, .5, .6), -19)


def tree_bare(g):
    tree(g, 5, 7, False)


def tree_broken(g):
    tree(g, 8, 7, True)


def kiosk(g):
    """Wooden newspaper stand, one shutter torn down."""
    w, d, h = 2.4, 1.8, 2.45
    g.box("curb", (0, 0, .08), (w+.2, d+.2, .16))
    for x in (-1, 1):
        for y in (-1, 1):
            g.box("wood_dark", (x*(w/2-.06), y*(d/2-.06), h/2+.1), (.12, .12, h))
    def boards(x0, x1, y, z0, z1, yaw=0):
        n = max(1, round((x1-x0)/.14))
        for i in range(n):
            u = x0+(i+.5)*(x1-x0)/n
            p = (u, y) if not yaw else (y, u)
            g.box("enamel_green", (*p, (z0+z1)/2), ((x1-x0)/n-.012, .035, z1-z0), yaw)
    boards(-1.08, 1.08, -d/2+.05, .16, 1.05)
    boards(-1.08, .1, d/2-.05, .16, h)
    boards(.95, 1.08, d/2-.05, .16, h)
    for s in (-1, 1):
        boards(-.78, .78, s*(w/2-.05), .16, h if s < 0 else 1.05, 90)
    g.box("enamel_green", (0, -d/2+.04, 2.4), (w-.1, .05, .34))
    g.box("cream", (0, -d/2+.01, 2.4), (1.7, .02, .2))
    for i in range(9):
        if i != 4:
            g.box("iron", (-.74+i*.185, -d/2-.003, 2.4), (.1, .012, .1 if i % 3 else .13))
    g.box("boards", (0, -d/2-.1, 1.08), (w+.05, .5, .05))
    m.chunk(g, "enamel_green", (-.62, -d/2-.33, 1.98), (1.05, .04, .8), (62, 0, 0))
    for x in (-1.05, -.2):
        g.cyl("iron", (x, -d/2+.02, 1.6), (x, -d/2-.62, 1.85), .012, 5)
    m.chunk(g, "enamel_green", (.75, -d/2-.5, .42), (1.05, .04, .82), (-28, 14, 8))
    # Hipped tin roof.
    e, t = [(-1.5, -1.2), (1.5, -1.2), (1.5, 1.2), (-1.5, 1.2)], 3.25
    base, crown = [(*p, h+.12) for p in e], [(-.35, 0, t), (.35, 0, t)]
    low = [(*p, h+.05) for p in e]
    g.closed([("rusty", (base[0], base[1], crown[1], crown[0])), ("rusty", (base[1], base[2], crown[1])),
              ("rusty", (base[2], base[3], crown[0], crown[1])), ("rusty", (base[3], base[0], crown[0]))]
             + [("rusty", (low[i], low[(i+1) % 4], base[(i+1) % 4], base[i])) for i in range(4)]+[("rusty", low[::-1])])
    def roof(x, y):
        return h+.13+(t-h-.12)*max(0, min((1.2-abs(y))/1.2, (1.5-abs(x))/1.15))
    snow.dusting(g, roof, -1.45, 1.45, -1.15, 1.15, .78, .1, 5)
    snow.icicles(g, flat, -1.4, 1.4, -1.19, h+.06, 3, .3, .12)
    for i in range(7):
        m.chunk(g, "paper", (-.7+i*.2, -.35, .2+.02*i), (.3, .22, .02), (0, 4, i*37))
    for z in (.9, 1.5, 2.0):
        g.box("boards", (-.45, d/2-.24, z), (1.1, .3, .03))
    snow.cap(g, flat, -1.1, 1.15, -d/2-.33, -d/2+.02, 1.105, .08, 6, over=0)
    snow.drift(g, m.Face(g, (-w/2, 0), (0, -1)).point, -1, 1, .7, .5, 7)
    for y in (-1, 1):
        g.collider((0 if y < 0 else -.45, y*(d/2-.05), .62 if y < 0 else 1.25), (w if y < 0 else 1.4, .12, 1.0 if y < 0 else 2.4))
    g.collider((-w/2+.05, 0, 1.25), (.12, d, 2.4))
    g.collider((w/2-.05, 0, .62), (.12, d, 1.0))
    g.collider((0, 0, h+.35), (2.7, 2.1, .6))


def drift_wall(g):
    """Loose drift to lay against any wall. The wall is on the +Y side."""
    f = m.Face(g, (0, 0))
    snow.drift(g, f.point, -2.5, 2.5, 1.5, .85, 21)
    g.collider((0, -.3, .2), (3.6, .6, .4))


def bank(g):
    """Shovelled snow along a street, with dirt from the setts in it."""
    top = snow.heap(g, (0, 0, 0), 2.7, .85, .75, 25, "trodden", 12, 56, .14, .55, 1.25)
    snow.heap(g, (-.75, .12, .05), 1.6, .62, .62, 28, "snow", 10, 44, .2, .5, 1.3)
    r = Random(4)
    for _ in range(60):
        x, y = r.uniform(-2.5, 2.5), r.uniform(-.8, .8)
        if top(x, y) > .02:
            q = r.uniform(.07, .19)
            m.chunk(g, r.choice(("snow", "trodden", "snow")), (x, y, top(x, y)+q*.25), (q*1.3, q, q*.8),
                    (r.uniform(0, 90), r.uniform(0, 90), r.uniform(0, 90)))
    g.collider((0, 0, .27), (4, .95, .54))

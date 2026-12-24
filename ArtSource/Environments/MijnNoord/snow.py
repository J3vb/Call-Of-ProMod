"""Loose snow, ground pieces and winter trees."""
from math import cos, hypot, pi, sin, tau
from random import Random

from kit import Ripple, lerp


def smooth(t):
    t = min(1, max(0, t))
    return t*t*(3-2*t)


def tile(g, name, mat, w, d, height, step=.6, floor=-.4):
    g.asset(name, "Snow")
    g.field(mat, -w/2, w/2, -d/2, d/2, height, round(w/step), round(d/step), floor)
    g.collider((0, 0, floor/2), (w, d, -floor))


def ground(g):
    r, q = Ripple(2, 5), Ripple(9, .9)

    def rim(x, y, w, d, soft=3.):
        return min(1, (w/2-abs(x))/soft, (d/2-abs(y))/soft)
    tile(g, "SnowField", "snow", 24, 24, lambda x, y: .07*rim(x, y, 24, 24)*r(x, y))
    tile(g, "TroddenYard", "trodden", 12, 12, lambda x, y: .03+rim(x, y, 12, 12, 1.5)*(.02*r(x, y)+.012*q(x, y)), .4)

    def road(x, y):
        ruts = sum(-.075*max(0, 1-((y-s)/.27)**2) for s in (-.85, .85))
        side = .2*smooth((abs(y)-1.7)/.5)*(1-smooth((abs(y)-2.35)/.65))
        k = min(1, (4-abs(x))/.6)
        return .06*(1-smooth((abs(y)-2.3)/.65))+ruts+side*(1+.4*q(x, y)*k)+.012*q(x, y)*k
    tile(g, "SnowRoad_8m", "trodden", 8, 6, road, .2)


def heaps(g):
    for name, rx, ry, h, seed in (("SnowHeap_Small", 1.1, .9, .6, 4), ("SnowHeap_Medium", 1.9, 1.5, 1.15, 5), ("SnowHeap_Large", 3.2, 2.5, 2., 6)):
        g.asset(name, "Snow")
        height = g.mound("snow", rx, ry, h, seed, .17, 1.1, max(.16, rx/11))
        # Shovelled lumps around the foot.
        r = Random(seed)
        for i in range(round(9*rx)):
            a = r.uniform(0, tau)
            d = r.uniform(.78, .98)
            s = r.uniform(.05, .15)*(1+rx*.15)
            x, y = cos(a)*rx*d, sin(a)*ry*d
            g.ball("snow", (x, y, max(0, height(x, y))+s*.3), (s, s*r.uniform(.7, 1), s*.75), 7)
    for name, seed in (("SnowBank_4m", 7), ("SnowBank_4m_B", 8)):
        g.asset(name, "Snow")
        q = Ripple(seed, 1.2)

        def bank(x, y):
            k = smooth((2.15-abs(x))/.5)
            return .95*k*max(0, 1-(y/(.95+.12*q(x, 3)))**2)**1.1*(1+.17*q(x, y))-.05
        g.field("snow", -2.15, 2.15, -1.1, 1.1, bank, 24, 13)
        g.collider((0, 0, .22), (3.9, 1.5, .5))
        g.collider((0, 0, .6), (3.6, .9, .36))
        r = Random(seed)
        for i in range(16):
            s = r.uniform(.06, .17)
            x, y = r.uniform(-1.9, 1.9), r.choice((-1, 1))*r.uniform(.75, 1.05)
            g.ball("snow", (x, y, s*.35), (s, s*.8, s*.7), 7)
    g.asset("SnowDrift_4m", "Snow")
    q = Ripple(11, 1.3)
    # Lies against a wall along its rear side (+Y = 0).
    g.field("snow", -2.1, 2.1, -1.5, 0, lambda x, y: .85*smooth((2.1-abs(x))/.9)*(1+y/1.5)**1.6*(1+.3*q(x, 1))-.05, 20, 9)
    g.collider((0, -.3, .2), (3.4, .6, .4))
    g.asset("SnowDrift_Corner", "Snow")
    g.field("snow", -2.2, 0, -2.2, 0, lambda x, y: 1.15*max((1+x/2.2)**1.8*smooth((2.2+y)/1.5), (1+y/2.2)**1.8*smooth((2.2+x)/1.5))*(1+.2*q(x, y))-.05, 14, 14)
    g.collider((-.6, -.6, .3), (1.2, 1.2, .6))
    g.asset("Icicles_2m", "Snow")
    g.icicles((-1, 0, 0), (1, 0, 0), 26, .75, 3)


def spruce(g, name, h, seed):
    """Layers of drooping branches, each with snow on its back."""
    g.asset(name, "Nature")
    r = Random(seed)
    g.cyl("bark", (0, 0, -.1), (0, 0, h*.97), .035*h**.75, 9, .02)
    layers = round(h*2.3)
    for k in range(layers):
        t = k/layers
        z = h*(.14+.84*t)
        reach = h*.27*(1-t)**.85+.12
        n = max(5, round(12*(1-t)+4))
        off = r.uniform(0, tau)
        for i in range(n):
            a = off+tau*i/n+r.uniform(-.16, .16)
            l = reach*r.uniform(.82, 1.12)
            c, s = cos(a), sin(a)
            droop = l*r.uniform(.3, .42)

            def p(d, side, lift):
                w = side*l*.24
                return c*d-s*w, s*d+c*w, z+lift
            root, mid, tip = (.02, 0, .05), (l*.55, 1, -droop*.45), (l, 0, -droop)
            ridge = p(l*.55, 0, -droop*.28)
            for side in (-1, 1):
                q = [p(*root), p(l*.55, side, -droop*.62), p(*tip), ridge]
                g.face("needle", q if side < 0 else q[::-1])
                g.face("needle", [(x, y, v-.012) for x, y, v in (q[::-1] if side < 0 else q)])
                # Ragged twigs hang from the rim.
                for m in range(3):
                    b = lerp(q[1], q[2], .1+m*.3) if m else q[1]
                    e = lerp(q[1], q[2], .35+m*.3)
                    f = lerp(b, e, .5)
                    drop = (f[0]+c*l*.05, f[1]+s*l*.05, f[2]-l*r.uniform(.12, .2))
                    g.face("needle", (b, drop, e))
                    g.face("needle", (e, drop, b))
            if r.random() < .82:
                g.solid_flag(False)
                up = .05+l*.05
                top = p(l*.5, 0, -droop*.24+up)
                rim = [p(l*.12, .25, .03), p(l*.55, .62, -droop*.42), p(l*.93, .12, -droop*.9), p(l*.93, -.12, -droop*.9), p(l*.55, -.62, -droop*.42), p(l*.12, -.25, .03)]
                for m in range(6):
                    g.face("snow", (rim[m-1], rim[m], top))
    g.cyl("snow", (0, 0, h*.9), (0, 0, h*1.0), .1, 7, .01)
    g.collider((0, 0, h*.25), (.4, .4, h*.5))
    g.mound("snow", .9, .9, .25, seed, step=.25, boxes=False)


def bare_tree(g, name, h, seed):
    g.asset(name, "Nature")
    r = Random(seed)

    def grow(p, d, length, radius, depth):
        end = tuple(a+b*length for a, b in zip(p, d))
        g.cyl("twig" if depth < 3 else "bark", p, end, radius, 8 if depth > 3 else 5 if depth > 1 else 4, radius*.68)
        slope = hypot(d[0], d[1])
        if depth <= 4 and radius > .008 and slope > .3:
            # A line of snow on the upper side of flat branches.
            lift = radius*.75
            g.cyl("snow", (p[0], p[1], p[2]+lift), (end[0], end[1], end[2]+lift*.7), radius*.7, 5, radius*.45)
        if depth == 0:
            return
        for i in range(3 if depth > 2 else 2+(r.random() < .5)):
            a, k = r.uniform(0, tau), r.uniform(.35, .8)
            v = (d[0]+k*cos(a), d[1]+k*sin(a), d[2]*.92+r.uniform(-.1, .2))
            n = hypot(*v)
            at = lerp(p, end, 1 if i == 0 else r.uniform(.6, 1))
            grow(at, tuple(q/n for q in v), length*r.uniform(.62, .84), radius*(.68 if i == 0 else .5), depth-1)
    grow((0, 0, -.1), (.04, .02, .998), h*.3, h*.026, 5)
    g.collider((0, 0, h*.17), (h*.05, h*.05, h*.34))
    g.mound("snow", .7, .7, .2, seed, step=.25, boxes=False)


def bush(g):
    g.asset("Bush", "Nature")
    r = Random(5)
    for i in range(46):
        a, t = r.uniform(0, tau), r.uniform(.25, 1.05)
        x, y = r.gauss(0, .16), r.gauss(0, .16)
        mid = (x+cos(a)*t*.32, y+sin(a)*t*.32, .55*(1.3-t*.6))
        end = (x+cos(a)*t*.75, y+sin(a)*t*.75, 1.2*(1.25-t*.75)*r.uniform(.8, 1.1))
        g.tube("twig", [(x, y, 0), mid, end], .009, 4)
        for _ in range(3):
            q = lerp(mid, end, r.uniform(.2, .9))
            g.cyl("twig", q, (q[0]+r.uniform(-.17, .17), q[1]+r.uniform(-.17, .17), q[2]+r.uniform(.08, .25)), .006, 3)
        if i % 2 == 0:
            q = lerp(mid, end, .75)
            g.ball("snow", (q[0], q[1], q[2]+.02), (r.uniform(.07, .14), r.uniform(.06, .12), .045), 7)
    g.mound("snow", .85, .8, .24, 9, step=.2, boxes=False)


def build(g):
    ground(g)
    heaps(g)
    spruce(g, "Spruce_Tall", 9.5, 3)
    spruce(g, "Spruce_Small", 4.4, 6)
    bare_tree(g, "BareTree", 7.5, 5)
    bush(g)

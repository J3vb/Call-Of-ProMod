"""Barns, sheds, greenhouses and silos."""
from random import Random

from kit import *


def barn(g):
    """Drive-through timber barn, 14 x 9 m, with a hayloft over the rear half."""
    w, d, h, up, t = 14, 9, 3.9, 4.0, .16
    x, y, base = w/2, d/2, .7
    rng = Random(41)
    red = ("redwood", "redwood", "redwood", "oldwood")
    g.asset("BarnTimber_Walls", "Barns")
    big = (d/2, 3.5, 0, 3.45)
    front = [(3.0, 1.05, 0, 2.1), (7.0, 1.0, 1.5, 2.3), (11.0, 1.0, 1.5, 2.3)]
    back = [(3.0, 1.0, 1.5, 2.3), (7.0, 1.0, 1.5, 2.3), (11.0, 1.0, 1.5, 2.3)]
    loft = (d/2, 1.5, 4.5, 6.1)
    F = wall(g, (-x, -y), (x, -y), 0, h, t, "darkwood", "oldwood", front)
    B = wall(g, (x, y), (-x, y), 0, h, t, "darkwood", "oldwood", back)
    top = [(0, h+.14), (d/2-t, h+up), (d-2*t, h+.14)]
    L = wall(g, (-x, y-t), (-x, -y+t), 0, top, t, "darkwood", "oldwood", [(u-t, *r) for u, *r in (big, loft)])
    R = wall(g, (x, -y+t), (x, y-t), 0, top, t, "darkwood", "oldwood", [(u-t, *r) for u, *r in (big, loft)])
    slope = lambda u: h+.14+(up-.14)*(1-abs(u-(d/2-t))/(d/2-t))
    boards(F, red, w, h, rng, cuts=front, rise=base-.04, pitch=.21, miss=.015)
    boards(B, red, w, h, rng, cuts=back, rise=base-.04, pitch=.21, miss=.03)
    for f in (L, R):
        boards(f, red, d-2*t, h, rng, cuts=[(big[0]-t, *big[1:]), (loft[0]-t, *loft[1:])], top=slope, rise=base-.04, pitch=.21, miss=.015)
    for a, b, cuts in (((-x-.12, -y-.1), (x+.12, -y-.1), [(3.12, 1.05, 0, base)]), ((x+.12, y+.1), (-x-.12, y+.1), []),
                       ((-x-.12, y+.1), (-x-.12, -y-.1), [(d/2+.1, 3.5, 0, base)]), ((x+.12, -y-.1), (x+.12, y+.1), [(d/2+.1, 3.5, 0, base)])):
        wall(g, a, b, 0, base, .3, "fieldstone", cuts=cuts, edge="concrete")
    for f, size, cuts in ((F, w, front), (B, w, back)):
        for u in (0, size):
            f.box("whitewood", u, h/2+.3, .045, .2, h-.6, .06)
        for c, cw, lo, hi in cuts:
            for s in (-1, 1):
                f.box("whitewood", c+s*(cw/2+.05), (lo+hi)/2, .045, .11, hi-lo+.2, .05)
            for v in ((hi+.06,) if lo == 0 else (lo-.06, hi+.06)):
                f.box("whitewood", c, v, .045, cw+.2, .12, .05)
            if lo:
                f.box("whitewood", c, (lo+hi)/2, -.06, .05, hi-lo, .05)
                f.box("whitewood", c, (lo+hi)/2, -.06, cw, .05, .05)
                for s in (-1, 1):
                    if rng.random() < .6:
                        f.box("pane", c+s*cw/4, (lo+hi)/2-.2, -.06, cw/2-.05, .34, .008)
    frame_door(F, 3.0, 0, 1.05, 2.1, t, "oldwood", "darkwood", 118)
    for f, opening in ((L, (100, 172)), (R, (175, 128))):
        c = d/2-t
        for u in (c-1.83, c+1.83):
            f.box("whitewood", u, 1.75, .05, .16, 3.6, .07)
        f.box("whitewood", c, 3.56, .05, 3.9, .2, .07)
        for s, angle in zip((-1, 1), opening):
            leaf = f.swing(c+s*1.75, .06, .1, angle if s < 0 else -angle)
            for i in range(8):
                leaf.box(rng.choice(red), -s*(.11+i*.215), 1.68, 0, .205, 3.3, .03)
            for k in (-.035, .035):
                for v in (.12, 1.68, 3.24):
                    leaf.box("whitewood", -s*.865, v, k, 1.73, .17, .03)
                for u in (.09, 1.64):
                    leaf.box("whitewood", -s*u, 1.68, k, .17, 3.3, .032)
                for low in (.2, 1.77):
                    q = leaf.turn(-s*.865, low+.7, k*.94, -s*degrees(atan2(1.38, 1.5)))
                    q.box("whitewood", 0, 0, 0, 2.0, .15, .028)
                for v in (.5, 2.85):
                    leaf.box("steel", -s*.36, v, k*1.66, .74, .06, .012)
            p = leaf.p(-s*.865, 1.68, 0)
            g.collider(p, (1.73, .1, 3.3), degrees(atan2(leaf.u[1], leaf.u[0])))
        # Loft hatch and hoist
        for u in (c-.82, c+.82):
            f.box("whitewood", u, 5.3, .05, .13, 1.8, .06)
        for v in (4.43, 6.17):
            f.box("whitewood", c, v, .05, 1.8, .14, .06)
        f.box("darkwood", c, 7.0, .55, .16, .2, 1.5)
        f.bar("steel", (c, 6.95, 1.15), (c, 6.6, 1.15), .012)
        g.ring("steel", f.p(c, 6.5, 1.15), f.u, .1, .02, 12, 6)

    g.asset("BarnTimber_Loft", "Barns")
    slab(g, "concrete", -x+t, -y+t, x-t, y-t, .04, .2)
    for px in (-3.5, 0, 3.5):
        for s in (-1, 1):
            g.solid_box("darkwood", (px, s*2.35, 2.72), (.24, .24, 5.44))
            g.box("concrete", (px, s*2.35, .14), (.42, .42, .28))
            f = Frame(g, (px, s*2.35, 2.55), (0, 1, 0))
            for k in (-1, 1):
                f.turn(k*.42, .42, 0, k*45).box("darkwood", 0, 0, 0, 1.15, .14, .14)
        g.box("darkwood", (px, 0, h-.12), (.2, d-2*t, .26))
        g.box("darkwood", (px, 0, 5.1), (.18, 5.2, .2))
    for s in (-1, 1):
        g.box("darkwood", (0, s*2.35, 5.5), (w-2*t, .2, .22))
    level = 3.55
    hole = (3.05, -2.28, 6.0, -1.02)
    slab(g, "darkwood", 0, -y+t, x-t, y-t, level-.022, .13, [hole], "oldwood")
    floorboards(g, "oldwood", 0, -y+t, x-t, y-t, level-.022, rng, .21, [hole])
    for i in range(8):
        bx = .4+i*.88
        for a, b in ((-y+t, hole[1]), (hole[3], y-t)) if hole[0] < bx < hole[2] else ((-y+t, y-t),):
            g.box("darkwood", (bx, (a+b)/2, level-.24), (.12, b-a, .2))
    stairs(g, 1.7, -1.65, .04, 1.05, 4.3, level-.04, (1, 0), "oldwood", rail=(-1, 1))
    for a, b in (((.06, -y+t+.1), (.06, y-t-.1)), ((3.05, -.97), (5.95, -.97)), ((3.05, -2.33), (5.95, -2.33)), ((3.0, -2.3), (3.0, -1.0))):
        n = max(2, round(hypot(b[0]-a[0], b[1]-a[1])/1.1))
        for i in range(n+1):
            g.box("oldwood", (a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n, level+.5), (.08, .08, 1.0))
        c = ((a[0]+b[0])/2, (a[1]+b[1])/2)
        size = (max(.05, b[0]-a[0]), max(.05, b[1]-a[1]))
        for v in (.5, .98):
            g.box("oldwood", (*c, level+v), (*size, .1))
        g.collider((*c, level+.5), (*size, 1))
    for i in range(700):
        px, py = rng.uniform(.3, x-.4), rng.uniform(-3, y-.4)
        a = rng.uniform(0, tau)
        blade(g, "hay", px, py, level+.005+rng.uniform(0, .02), .03, .012, rng.uniform(5, 9), a)

    g.asset("BarnTimber_Roof", "Barns")
    gable(g, -x, x, -y, y, h+.02, h+up+.14, "corrugated", rng, over=.55, side=.5, deck="oldwood", mats=("zinc_dull", "zinc", "zinc_dull", "rusty"),
          holes=(((4.1, 3.3, .8),), ()), miss=.012)


def shelter(g):
    """Open hay shelter, 9 x 5.5 m."""
    rng = Random(43)
    x, y = 4.5, 2.75
    g.asset("HayShelter", "Barns")
    for px in (-x+.2, 0, x-.2):
        for s in (-1, 1):
            g.cyl("darkwood", (px, s*(y-.2), -.1), (px, s*(y-.2), 3.35), .12, 9, .1)
            g.collider((px, s*(y-.2), 1.6), (.22, .22, 3.3))
            f = Frame(g, (px, s*(y-.2), 2.75), (0, 1, 0))
            f.turn(-s*.42, .3, 0, -s*45).box("darkwood", 0, 0, 0, 1.1, .1, .1)
        g.box("darkwood", (px, 0, 3.4), (.16, 2*y+.2, .2))
        g.box("darkwood", (px, 0, 4.0), (.14, .14, 1.2))
    for s in (-1, 1):
        g.box("darkwood", (0, s*(y-.2), 3.42), (2*x+.4, .16, .2))
    gable(g, -x, x, -y, y, 3.45, 4.95, "corrugated", rng, over=.45, side=.35, thick=.05, mats=("rusty", "zinc_dull", "rusty", "zinc"), miss=.05)
    f = wall(g, (x, y-.12), (-x, y-.12), 0, 1.4, .1, "darkwood")
    boards(f, ("oldwood", "darkwood"), 2*x, 1.5, rng, miss=.08)


def workshop(g):
    """Brick machine shed with a sliding door and a single sheet roof, 9 x 6 m."""
    rng = Random(47)
    x, y, t = 4.5, 3, .28
    g.asset("Workshop_Walls", "Barns")
    front = [(2.7, 3.3, 0, 2.75), (7.2, 1.7, 1.15, 2.2)]
    F = wall(g, (-x, -y), (x, -y), 0, 3.7, t, "pale_brick", "inner_wall", front)
    back = [(2.0, 1.5, 1.35, 2.1), (6.2, 1.02, 0, 2.08)]
    B = wall(g, (x, y), (-x, y), 0, 2.85, t, "pale_brick", "inner_wall", back)
    L = wall(g, (-x, y-t), (-x, -y+t), 0, [(0, 2.9), (2*y-2*t, 3.66)], t, "pale_brick", "inner_wall", [(2.7, 1.4, 1.25, 2.1)])
    R = wall(g, (x, -y+t), (x, y-t), 0, [(0, 3.66), (2*y-2*t, 2.9)], t, "pale_brick", "inner_wall")
    for f, c, cw, lo, hi in ((F, *front[1]), (B, *back[0]), (L, 2.7, 1.4, 1.25, 2.1)):
        for k in range(5):
            f.box("steel", c-cw/2+cw*k/4, (lo+hi)/2, -.12, .035, hi-lo, .045)
        for k in range(4):
            f.box("steel", c, lo+(hi-lo)*k/3, -.12, cw, .035, .045)
        for a in range(4):
            for b in range(3):
                if rng.random() < .68:
                    f.box("chalkglass" if rng.random() < .4 else "pane", c-cw/2+cw*(a+.5)/4, lo+(hi-lo)*(b+.5)/3, -.12, cw/4-.03, (hi-lo)/3-.03, .008)
        f.box("concrete", c, lo-.05, .02, cw+.2, .1, .14)
        f.box("concrete", c, hi+.1, .006, cw+.4, .2, .03)
    F.box("steel", 2.7, 2.86, .012, 3.9, .22, .05)
    F.box("steel", 4.1, 2.98, .1, 6.4, .07, .09)
    door = Frame(g, F.p(4.75, 0, .11), F.u, F.v)
    for i in range(int(3.3/.08)):
        u = i*.08
        a, b = (.0, .022) if i % 2 else (.022, .0)
        door.face("t_green", (u, .06, a), (u+.08, .06, b), (u+.08, 2.9, b), (u, 2.9, a))
        door.face("rusty", (u, .06, a-.012), (u, 2.9, a-.012), (u+.08, 2.9, b-.012), (u+.08, .06, b-.012))
    for v in (.08, 1.45, 2.88):
        door.box("steel", 1.62, v, .03, 3.28, .07, .035)
    for u in (.05, 3.2):
        door.box("steel", u, 1.48, .03, .07, 2.86, .035)
    g.collider(door.p(1.62, 1.48, 0), (3.28, .08, 2.86))
    frame_door(B, 6.2, 0, 1.02, 2.08, t, "t_grey", "steel", 60)
    for f, size, cuts in ((F, 9, [(2.7, 3.3)]), (B, 9, [(6.2, 1.02)]), (L, 6-2*t, ()), (R, 6-2*t, ())):
        grime(f, size, rng, "algae", height=.6, cuts=cuts)
        f.box("concrete", size/2, .06, .03, size+.1, .12, .06) if not cuts else None
    for c in (1.6, 4.2):
        R.box("pale_brick", c, 1.55, .06, .4, 3.1, .12)
    g.box("concrete", (-1.8, -y-.55, -.03), (3.7, 1.2, .1))

    g.asset("Workshop_Roof", "Barns")
    slab(g, "concrete", -x+t, -y+t, x-t, y-t, .03, .2)
    f = Frame(g, (-x-.3, -y-.45, 3.82), (1, 0, 0), (0, 2*y+.9, -.98))
    run = hypot(2*y+.9, .98)
    f.box("darkwood", 4.8, run/2, -.06, 9.6, run, .1)
    g.hull([f.p(a, b, c) for a in (0, 9.6) for b in (0, run) for c in (-.11, .05)])
    for i in range(7):
        f.box("darkwood", .3+i*1.5, run/2, -.19, .09, run, .17)
    f2 = Frame(g, f.p(9.6, run, 0), (-1, 0, 0), sub(f.p(0, 0), f.p(0, run)))
    corrugated(f2, 9.6, run, rng, ("zinc_dull", "zinc_dull", "zinc", "rusty"))
    gutter(g, "zinc_dull", (x+.3, y+.52, 2.82), (-x-.3, y+.52, 2.82))
    g.cyl("rusty", (3, 1.2, 2.9), (3, 1.2, 4.7), .11, 12)
    g.cyl("rusty", (3, 1.2, 4.75), (3, 1.2, 4.95), .22, 12, .02)


def leanto(g):
    """Firewood shed, 3.6 x 1.8 m, filled with split logs."""
    rng = Random(53)
    g.asset("WoodShed", "Barns")
    for px in (-1.75, 0, 1.75):
        g.box("darkwood", (px, -.85, 1.1), (.11, .11, 2.2))
        g.box("darkwood", (px, .85, .92), (.11, .11, 1.84))
    f = wall(g, (1.8, .9), (-1.8, .9), 0, 1.85, .04, "darkwood", solid=False)
    boards(f, ("oldwood", "darkwood"), 3.6, 1.85, rng, miss=.05)
    for s in (-1, 1):
        f = Frame(g, (s*1.8, .9 if s < 0 else -.9, 0), (0, -1, 0) if s < 0 else (0, 1, 0))
        boards(f, ("oldwood", "darkwood"), 1.8, 1.95, rng, pitch=.22, miss=.12)
    f = Frame(g, (-2.0, -1.15, 2.28), (1, 0, 0), (0, 2.3, -.46))
    f.box("darkwood", 2, 1.17, -.03, 4, 2.34, .04)
    corrugated(Frame(g, f.p(4, 2.35, 0), (-1, 0, 0), (0, -2.3, .46)), 4, 2.35, rng, ("rusty", "zinc_dull"))
    logs(g, rng, -1.68, 1.68, -.55, .1, 1.45)
    logs(g, rng, -1.68, 1.68, .08, .1, 1.5)
    g.collider((0, 0, .95), (3.6, 1.8, 1.9))
    g.hull([f.p(a, b, c) for a in (0, 4) for b in (0, 2.35) for c in (-.05, .05)])


def logs(g, rng, x0, x1, y, z, height, size=.62):
    """Stacked split firewood, ends towards -Y."""
    r = .085
    row = 0
    v = z
    while v < z+height:
        u = x0+r*(1+row % 2)
        while u < x1-r*.5:
            q = r*rng.uniform(.8, 1.12)
            dy = rng.uniform(-.05, .05)
            n = rng.choice((3, 4, 5, 8, 8))
            a = rng.uniform(0, tau)
            ring = [(u+q*cos(a+tau*i/n), v+q*sin(a+tau*i/n)*.95) for i in range(n)]
            lo, hi = [(p, y+dy-size/2, s) for p, s in ring], [(p, y+dy+size/2, s) for p, s in ring]
            for i in range(n):
                j = (i+1) % n
                uv = [(i*.12, 0), (i*.12+.12, 0), (i*.12+.12, size/1.3), (i*.12, size/1.3)]
                g.face("bark_oak" if n == 8 or i % 2 else "cut", [lo[i], lo[j], hi[j], hi[i]], uv)
            g.face("cut", lo[::-1])
            g.face("cut", hi)
            u += 2*r*.96
        v += r*1.68
        row += 1


def greenhouse(g):
    """Glasshouse on a brick base, 12 x 4.4 m. Whitewashed panes, many of them gone."""
    rng = Random(59)
    x, y, base, eave, ridge = 6, 2.2, .75, 2.15, 3.35
    g.asset("GreenhouseGlass", "Greenhouses")
    for a, b, cuts in (((-x, -y), (x, -y), ()), ((x, y), (-x, y), ()), ((-x, y-.2), (-x, -y+.2), [(y-.2, 1.1, 0, base)]), ((x, -y+.2), (x, y-.2), [(y-.2, 1.1, 0, base)])):
        f = wall(g, a, b, 0, base, .2, "red_brick", cuts=cuts, edge="concrete")
        size = hypot(b[0]-a[0], b[1]-a[1])
        grime(f, size, rng, "algae", height=.35, cuts=[(c, q) for c, q, *_ in cuts])
        if not cuts:
            f.box("concrete", size/2, base+.03, -.1, size+.06, .06, .28)
    def glaze(f, w, h, nu, nv, top=None, gone=.2, skip=None):
        """Steel bars with panes between them."""
        for i in range(nu+1):
            u = w*i/nu
            f.box("t_grey", u, (top(u) if top else h)/2, 0, .035, top(u) if top else h, .05)
        for j in range(nv+1):
            v = h*j/nv
            if top is None:
                f.box("t_grey", w/2, v, 0, w, .03, .04)
        for i in range(nu):
            for j in range(nv):
                a, b, c, d = w*i/nu+.018, w*(i+1)/nu-.018, h*j/nv+.015, h*(j+1)/nv-.015
                if skip and skip((a+b)/2, (c+d)/2):
                    continue
                if top:
                    d0, d1 = min(d, top(a)-.02), min(d, top(b)-.02)
                    if min(d0, d1) <= c+.02:
                        if max(d0, d1) > c+.05 and rng.random() > gone:
                            f.face("chalkglass", *([(a, c, 0), (b, c, 0), (b, d1, 0)] if d1 > d0 else [(a, c, 0), (b, c, 0), (a, d0, 0)]))
                        continue
                else:
                    d0 = d1 = d
                k = rng.random()
                if k < gone:
                    continue
                if k < gone+.13:
                    q, r = rng.uniform(.2, .8), rng.uniform(.2, .8)
                    f.face("chalkglass", (a, c, 0), (b, c, 0), (b, c+(d1-c)*q, 0), (a+(b-a)*rng.uniform(.3, .7), c+(d1-c)*rng.uniform(.05, .3), 0), (a, c+(d0-c)*r, 0))
                else:
                    f.face("chalkglass", (a, c, 0), (b, c, 0), (b, d1, 0), (a, d0, 0))
    h = eave-base-.06
    glaze(Frame(g, (-x, -y+.05, base+.06), (1, 0, 0)), 2*x, h, 16, 2, gone=.22)
    glaze(Frame(g, (x, y-.05, base+.06), (-1, 0, 0)), 2*x, h, 16, 2, gone=.12)
    run = hypot(y+.08, ridge-eave)
    for s in (-1, 1):
        f = Frame(g, (s*x, s*(y+.03), eave), (-s, 0, 0), (0, -s*(y+.03), ridge-eave))
        glaze(f, 2*x, run-.03, 16, 3, gone=.24 if s < 0 else .16)
        g.box("t_grey", (0, s*(y-.03), eave), (2*x+.1, .08, .1))
        gutter(g, "zinc_dull", (-x, s*(y+.1), eave), (x, s*(y+.1), eave), .05)
        # One vent propped open
        q = Frame(g, f.p(4.4, run*.62, .03), f.u, add(mul(f.v, .8), mul(f.n, .62)))
        q.box("t_grey", .75, .3, 0, 1.55, .04, .04)
        q.box("t_grey", .75, .0, 0, 1.55, .04, .04)
        for u in (0, .75, 1.5):
            q.box("t_grey", u, .3, 0, .035, .62, .04)
        g.face("chalkglass", [q.p(0, 0), q.p(1.5, 0), q.p(1.5, .6), q.p(0, .6)])
    g.box("t_grey", (0, 0, ridge+.02), (2*x+.1, .12, .08))
    top = lambda u: (ridge-eave)*(1-abs(u-y)/y)+eave-base-.06
    for s in (-1, 1):
        f = Frame(g, (s*(x-.03), s*-y, base+.06), (0, s, 0))
        glaze(f, 2*y, ridge-base-.06, 8, 4, top, .2, lambda u, v: abs(u-y) < .55 and v < 1.45)
        for k in (-1, 1):
            g.box("t_grey", (s*(x-.03), k*.57, 1.1), (.07, .06, 2.2))
        g.box("t_grey", (s*(x-.03), 0, 2.2), (.07, 1.2, .07))
    for px in (-4, -1.33, 1.33, 4):
        g.box("t_grey", (px, 0, eave+.02), (.05, 2*y-.1, .05))
        g.box("t_grey", (px, 0, (eave+ridge)/2), (.04, .04, ridge-eave))
    leaf = Frame(g, (-x+.03, .55, 0), (-.94, .34, 0))
    for v in (.08, .8, 1.45, 2.1):
        leaf.box("t_grey", .53, v, 0, 1.06, .06, .04)
    for u in (.03, 1.03):
        leaf.box("t_grey", u, 1.09, 0, .06, 2.08, .04)
    leaf.box("t_grey", .53, .44, 0, 1.0, .68, .015)
    leaf.face("chalkglass", (.06, .83, 0), (1, .83, 0), (1, 1.42, 0), (.06, 1.42, 0))
    # Low hulls keep the empty bars passable for shots
    for s in (-1, 1):
        g.collider((0, s*(y-.05), eave), (2*x, .1, .1))
    # Beds and staging
    slab(g, "gravel", -x+.2, -.55, x-.2, .55, .03, .1)
    for s in (-1, 1):
        for a, b in ((-x+.35, -.4), (.4, x-.35)):
            c = (a+b)/2
            g.solid_box("oldwood", (c, s*.62, .24), (b-a, .05, .48))
            g.box("soil", (c, s*1.3, .2), (b-a, 1.34, .42))
            g.collider((c, s*1.3, .2), (b-a, 1.34, .42))
            for i in range(int((b-a)/.42)):
                px, py = a+.3+i*.42, s*(1.05+.45*(i % 2))
                size = rng.uniform(.5, 1.25)
                g.cyl("oldwood", (px, py, .4), (px+rng.uniform(-.05, .05), py, .5+size), .012, 5)
                foliage(g, ("leaf_a", "leaf_b", "leaf_dry", "grass_b"), (px, py, .42+size*.55), (.17, .17, size*.45), int(70*size), .1, rng)
                for _ in range(rng.randrange(4)):
                    g.ball("apple", (px+rng.uniform(-.14, .14), py+rng.uniform(-.14, .14), .5+size*rng.uniform(.3, .8)), (.033, .033, .031), 7)


def tunnel(g):
    """Foil tunnel on steel hoops, 9 x 4 m, torn on one side."""
    rng = Random(61)
    g.asset("GreenhouseTunnel", "Greenhouses")
    x, r, side = 4.5, 1.95, .55
    n = 16
    def arch(i, k=0):
        t = pi*i/n
        return -(r+k)*cos(t), side+(r+k)*sin(t)*.86
    pts = [(-r, 0)]+[arch(i) for i in range(n+1)]+[(r, 0)]
    for j in range(7):
        px = -x+j*1.5
        g.tube("zinc_dull", [(px, a, b) for a, b in pts], .024, 6)
    for i in (3, 8, 13):
        a, b = arch(i)
        g.cyl("zinc_dull", (-x, a, b), (x, a, b), .018, 6)
    skin = [(-r-.03, 0), (-r-.03, .3)]+[arch(i, .03) for i in range(n+1)]+[(r+.03, .3), (r+.03, 0)]
    cols = 54
    torn = [(1.3, 4, .85), (-2.6, 15, .5), (3.2, 12, .7)]
    for c in range(cols):
        for i in range(len(skin)-1):
            a0, a1 = -x+2*x*c/cols, -x+2*x*(c+1)/cols
            m = (a0+a1)/2
            if any(hypot(m-u, (i-v)*.38) < q*rng.uniform(.8, 1.15) for u, v, q in torn):
                continue
            def sag(u):
                return -.055*abs(sin(pi*(u+x)/1.5))**.8 if 1 < i < len(skin)-2 else 0
            def pt(u, k):
                a, b = skin[k]
                s = sag(u)
                q = a/(r+.03)
                return u, a+s*q, b+s*(1-abs(q)*.5)*(1 if 1 < k < len(skin)-2 else 0)
            g.face("film", [pt(a0, i), pt(a1, i), pt(a1, i+1), pt(a0, i+1)])
    for s in (-1, 1):
        for k in range(11):
            g.box("oldwood", (-x+.4+k*.82, s*(r+.05), .06), (.8, .05, .12))
        for i in range(n):
            (a, b), (c, d) = arch(i), arch(i+1)
            if abs((a+c)/2) < .72:
                g.face("film", [(s*x, a, b), (s*x, c, d), (s*x, c, 2.05), (s*x, a, 2.05)])
            else:
                g.face("film", [(s*x, a, b), (s*x, c, d), (s*x, c, 0), (s*x, a, 0)])
        for k in (-1, 1):
            g.box("oldwood", (s*x, k*.72, 1.05), (.07, .07, 2.1))
            g.collider((s*x, k*1.32, 1.0), (.08, 1.2, 2.0))
        g.box("oldwood", (s*x, 0, 2.08), (.07, 1.5, .07))
        g.collider((0, s*(r+.02), .5), (2*x, .1, 1.0))
    for s in (-1, 1):
        g.box("soil", (0, s*1.05, .06), (8.6, 1.0, .16))
        for i in range(19):
            for k in (-.25, .25):
                px, py = -4.1+i*.45, s*1.05+k
                for q in range(9):
                    a = tau*q/9+i
                    leaf(g, rng.choice(("cabbage", "leaf_b")), (px, py, .14), (cos(a), sin(a), rng.uniform(.5, 1.4)), rng.uniform(.16, .28), rng, .55)


def ladder(g, x, y, z0, z1, out=(0, -1), width=.42, mat="steel", cage=False):
    u = (-out[1], out[0])
    for s in (-1, 1):
        a = (x+u[0]*s*width/2, y+u[1]*s*width/2)
        g.cyl(mat, (*a, z0), (*a, z1), .02, 6)
    for i in range(int((z1-z0)/.3)):
        v = z0+.2+i*.3
        g.cyl(mat, (x+u[0]*width/2, y+u[1]*width/2, v), (x-u[0]*width/2, y-u[1]*width/2, v), .014, 5)
    if cage:
        v = z0+2.4
        while v < z1:
            pts = [(x+u[0]*.36*cos(pi*i/8)+out[0]*.68*sin(pi*i/8), y+u[1]*.36*cos(pi*i/8)+out[1]*.68*sin(pi*i/8), v) for i in range(9)]
            g.tube(mat, pts, .014, 5)
            v += .9
        for i in (2, 4, 6):
            px, py = x+u[0]*.36*cos(pi*i/8)+out[0]*.68*sin(pi*i/8), y+u[1]*.36*cos(pi*i/8)+out[1]*.68*sin(pi*i/8)
            g.cyl(mat, (px, py, z0+2.4), (px, py, z1), .012, 5)


def round_hulls(g, r, z0, z1, x=0, y=0):
    """An octagonal column of collision."""
    k = r/cos(pi/8)*.985
    g.hull([(x+k*cos(tau*(i+.5)/8), y+k*sin(tau*(i+.5)/8), z) for i in range(8) for z in (z0, z1)])


def silos(g):
    rng = Random(67)
    g.asset("SiloSteel", "Silos")
    r, h = 2.3, 6.6
    g.cyl("concrete", (0, 0, -.1), (0, 0, .28), r+.3, 32)
    sheets = 6
    for k in range(sheets):
        rows = [(r+.018*sin(tau*i/4), .28+h*(k+i/36)/sheets) for i in range(37)]
        g.lathe(("zinc", "zinc_dull", "zinc", "zinc_dull", "zinc", "zinc")[k], (0, 0, 0), rows, 40)
        for i in range(8):
            a = tau*(i+.5*(k % 2))/8
            f = Frame(g, (r*cos(a), r*sin(a), .28+h*k/sheets), (-sin(a), cos(a), 0))
            f.box("zinc_dull", 0, h/sheets/2, .02, .09, h/sheets, .012)
    g.lathe("zinc_dull", (0, 0, .28+h), [(r+.12, -.06), (r+.12, 0), (.42, 1.25), (.42, 1.4), (0, 1.52)], 40)
    for i in range(20):
        a = tau*i/20
        g.cyl("zinc", ((r+.1)*cos(a), (r+.1)*sin(a), .31+h), (.42*cos(a), .42*sin(a), 1.55+h), .022, 5)
    ladder(g, 0, -r-.17, .4, h+.9, cage=True)
    for v in (1.2, 3.2, 5.2):
        for s in (-1, 1):
            g.cyl("steel", (s*.21, -r-.17, v), (s*.21, -r+.05, v), .014, 5)
    f = Frame(g, (r*cos(.6), r*sin(.6), .75), (-sin(.6), cos(.6), 0))
    f.box("t_grey", 0, .6, .05, .82, 1.25, .1)
    f.box("steel", 0, .6, .11, .7, 1.12, .03)
    f.bar("steel", (.2, .6, .13), (.2, .6, .2), .015)
    f.box("steel", .2, .6, .2, .05, .3, .02)
    round_hulls(g, r+.3, 0, .28)
    round_hulls(g, r, .28, .28+h)
    g.hull([((r+.1)*cos(tau*i/8), (r+.1)*sin(tau*i/8), .28+h) for i in range(8)]+[(0, 0, 1.8+h)])

    g.asset("SiloConcrete", "Silos")
    r, h = 1.75, 10.4
    staves = 30
    for k in range(14):
        for i in range(staves):
            a0, a1 = tau*i/staves, tau*(i+1)/staves
            m = (a0+a1)/2
            lift = (k*.76+(.38 if i % 2 else 0))
            top = min(h, lift+.75)
            if lift >= h:
                continue
            f = Frame(g, (r*cos(m), r*sin(m), lift), (-sin(m), cos(m), 0))
            wide = 2*r*sin(pi/staves)
            mat = "algae" if rng.random() < .12 and k < 5 else "concrete"
            f.box(mat, 0, (top-lift)/2, -.05+rng.uniform(-.004, .004), wide-.006, top-lift-.008, .1)
    g.cyl("concrete", (0, 0, -.1), (0, 0, .39), r-.02, 30)
    for i in range(13):
        g.ring("rusty", (0, 0, .5+i*.78), (0, 0, 1), r+.012, .014, 36, 5)
        a = 1.1+.9*(i % 2)
        f = Frame(g, ((r+.02)*cos(a), (r+.02)*sin(a), .5+i*.78), (-sin(a), cos(a), 0))
        f.box("rusty", 0, 0, .01, .2, .05, .05)
    g.lathe("zinc_dull", (0, 0, h), [(r+.09, -.08), (r+.09, 0), (r*.92, .52), (r*.68, .95), (r*.36, 1.24), (.18, 1.34), (.18, 1.55), (0, 1.6)], 30)
    f = Frame(g, (0, -r, 0), (1, 0, 0))
    # Chute with hatches up the side
    for s in (-1, 1):
        f.box("zinc_dull", s*.42, 5.6, .32, .03, 9.4, .68)
    f.box("zinc_dull", 0, 5.6, .66, .87, 9.4, .03)
    for i in range(9):
        f.box("rusty", 0, 1.4+i, .69, .9, .05, .03)
    g.collider((0, -r-.33, 5.6), (.88, .7, 9.4))
    round_hulls(g, r, 0, h)
    round_hulls(g, r*.7, h, h+.95)

    g.asset("FeedHopper", "Silos")
    r = 1.05
    for i in range(4):
        a = tau*(i+.5)/4
        p, q = (1.0*cos(a), 1.0*sin(a)), (1.16*cos(a), 1.16*sin(a))
        g.cyl("steel", (*q, 0), (*p, 4.1), .05, 8)
        g.box("concrete", (*q, .03), (.36, .36, .14))
        b = tau*(i+1.5)/4
        g.cyl("steel", (1.14*cos(a), 1.14*sin(a), .5), (1.05*cos(b), 1.05*sin(b), 2.1), .022, 6)
        g.cyl("steel", (1.14*cos(b), 1.14*sin(b), .5), (1.05*cos(a), 1.05*sin(a), 2.1), .022, 6)
        g.cyl("steel", (1.06*cos(a), 1.06*sin(a), 2.15), (1.06*cos(b), 1.06*sin(b), 2.15), .03, 6)
        g.collider((*q, 1.2), (.14, .14, 2.4))
    g.lathe("t_cream", (0, 0, 0), [(.16, .95), (.16, 1.15), (r, 2.35), (r, 4.7), (.3, 5.35), (.3, 5.45), (0, 5.5)], 28)
    for v in (2.36, 3.15, 3.95, 4.69):
        g.ring("t_cream", (0, 0, v), (0, 0, 1), r+.01, .02, 28, 5)
    g.cyl("steel", (0, 0, .8), (0, 0, .97), .2, 12)
    g.tube("zinc_dull", [(0, 0, .86), (1.7, .4, 1.0), (3.1, .73, 2.4)], .075, 9)
    ladder(g, 0, -r-.12, .5, 5.0)
    round_hulls(g, r, 2.3, 4.7)
    g.hull([(r*cos(tau*i/8), r*sin(tau*i/8), 2.35) for i in range(8)]+[(0, 0, .9)])


def small(g):
    rng = Random(71)
    g.asset("ChickenCoop", "Barns")
    f = wall(g, (-1.2, -.8), (1.2, -.8), .55, 1.75, .05, "darkwood", cuts=[(.6, .42, .1, .62), (1.7, .6, .45, .85)])
    boards(f, ("greenwood", "greenwood", "oldwood"), 2.4, 1.2, rng, pitch=.15, cuts=[(.6, .42, .1, .62), (1.7, .6, .45, .85)])
    b = wall(g, (1.2, .8), (-1.2, .8), .55, 1.45, .05, "darkwood")
    boards(b, ("greenwood", "oldwood"), 2.4, .9, rng, pitch=.15)
    for a, c, z0, z1 in (((-1.2, .75), (-1.2, -.75), 1.45, 1.75), ((1.2, -.75), (1.2, .75), 1.75, 1.45)):
        s = wall(g, a, c, .55, [(0, z0), (1.5, z1)], .05, "darkwood")
        boards(s, ("greenwood", "greenwood", "oldwood"), 1.5, 1, rng, pitch=.15, top=lambda u, p=z0, q=z1: p-.55+(q-p)*u/1.5)
    g.box("oldwood", (0, 0, .55), (2.4, 1.6, .06))
    for px in (-1.1, 1.1):
        for py in (-.7, .7):
            g.box("darkwood", (px, py, .28), (.1, .1, .56))
    r = Frame(g, (1.4, 1.0, 1.44), (-1, 0, 0), (0, -2.0, .42))
    r.box("darkwood", 1.4, 1.02, -.02, 2.8, 2.04, .04)
    corrugated(r, 2.8, 2.04, rng, ("rusty", "zinc_dull"), sheet=.7, length=2.1)
    q = Frame(g, (-.6, -.82, .6), (1, 0, 0), (0, -.9, -.6))
    q.box("oldwood", 0, .52, 0, .32, 1.08, .025)
    for i in range(6):
        q.box("oldwood", 0, .12+i*.17, .02, .3, .025, .02)
    for k in range(5):
        g.cyl("steel", (.32+k*.12, -.82, .98), (.32+k*.12, -.82, 1.42), .006, 4)
    g.collider((0, 0, .95), (2.4, 1.6, 1.9))

    g.asset("Outhouse", "Barns")
    for a, c, z0, z1, cuts in (((-.6, -.6), (.6, -.6), 2.3, 2.3, [(.6, .82, .1, 2.0)]), ((.6, .6), (-.6, .6), 2.05, 2.05, ()),
                               ((-.6, .55), (-.6, -.55), 2.05, 2.3, ()), ((.6, -.55), (.6, .55), 2.3, 2.05, ())):
        size = hypot(c[0]-a[0], c[1]-a[1])
        f = wall(g, a, c, 0, [(0, z0), (size, z1)], .05, "darkwood", "oldwood", cuts)
        boards(f, ("oldwood", "oldwood", "darkwood"), size, 2, rng, pitch=.14, cuts=cuts, top=lambda u, p=z0, q=z1, s=size: p+(q-p)*u/s)
        if cuts:
            leaf_f = f.swing(.2, .1, .04, 62)
            for i in range(5):
                leaf_f.box("greenwood", .08+i*.16, .94, 0, .152, 1.86, .025)
            for v in (.35, 1.5):
                leaf_f.box("greenwood", .4, v, -.022, .76, .1, .02)
            g.collider(leaf_f.p(.4, .94), (.8, .05, 1.86), 62)
    r = Frame(g, (.78, .8, 2.02), (-1, 0, 0), (0, -1.6, .36))
    r.box("darkwood", .78, .82, 0, 1.56, 1.64, .04)
    corrugated(r, 1.56, 1.64, rng, ("rusty",), d=.02)
    g.box("oldwood", (0, .3, .25), (1.1, .55, .5))
    g.cyl("dark", (0, .28, .5), (0, .28, .506), .15, 16)
    g.collider((0, .3, .25), (1.1, .55, .5))

    g.asset("RootCellar", "Barns")
    f = wall(g, (-1.5, -2.2), (1.5, -2.2), 0, [(0, 1.0), (.55, 2.35), (1.5, 2.75), (2.45, 2.35), (3, 1.0)], .4, "fieldstone", cuts=[(1.5, 1.02, 0, 2.05)])
    frame_door(f, 1.5, 0, 1.02, 2.05, .4, "oldwood", "darkwood", None)
    leaf_f = f.swing(1.0, 0, .06, 105)
    for i in range(5):
        leaf_f.box("oldwood", .09+i*.17, 1.0, 0, .165, 1.92, .04)
    for v in (.35, 1.65):
        leaf_f.box("darkwood", .43, v, .03, .8, .11, .025)
    g.collider(leaf_f.p(.43, 1.0), (.86, .06, 1.92), 105)
    rings = []
    for k, (py, s) in enumerate(((-1.85, 1), (-.6, 1.12), (.8, 1.08), (2.0, .75), (2.9, .06))):
        rings.append([(2.45*s*cos(pi*i/14)*(1+.04*sin(i*2+k)), py+.12*sin(i), 2.98*s*sin(pi*i/14)**.8*(1+.05*sin(i*3+k*2))-.02) for i in range(15)])
    def face(x):
        pts = [(-1.5, 1.0), (-.95, 2.35), (0, 2.75), (.95, 2.35), (1.5, 1.0)]
        return next(p+(q-p)*(x-a)/(b-a) for (a, p), (b, q) in zip(pts, pts[1:]) if x <= b+1e-6)
    lip = []
    for i in range(15):
        px = 1.48*cos(pi*i/14)
        lip.append((px, -2.0, 0 if i in (0, 14) else face(px)-.04))
    for a, b in zip([lip]+rings, rings):
        for i in range(14):
            g.face("meadow", [a[i], a[i+1], b[i+1], b[i]])
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4)):
        for side in ((0, 1, 2, 3, 4, 5), (4, 5, 6, 7, 8, 9, 10), (9, 10, 11, 12, 13, 14)):
            if side[0] == 4 and a == 0:
                g.hull([p for r in (rings[a], rings[b]) for i in side for p in (r[i], (r[i][0], r[i][1], r[i][2]-.3))])
            else:
                g.hull([p for r in (rings[a], rings[b]) for i in side for p in (r[i], (r[i][0]*.8, r[i][1], 0))])
    for s in (-1, 1):
        g.box("fieldstone", (s*.72, -.8, 1.08), (.25, 2.5, 2.16))
    g.box("fieldstone", (0, .5, 1.08), (1.6, .25, 2.16))
    g.box("darkwood", (0, -.8, 2.2), (1.6, 2.6, .1))
    for i in range(650):
        t, q = rng.uniform(.1, .9), rng.uniform(-1.8, 2.4)
        s = 1.08 if q < 1.2 else 1.08-.5*(q-1.2)
        blade(g, rng.choice(("grass_a", "grass_b", "grass_dry")), 2.45*s*cos(pi*t), q, 2.96*s*sin(pi*t)**.8-.03, rng.uniform(.15, .42), .02, rng.uniform(.2, .8), rng.uniform(0, tau))
    g.cyl("rusty", (.5, .3, 2.6), (.5, .3, 3.4), .07, 10)
    g.cyl("rusty", (.5, .3, 3.43), (.5, .3, 3.53), .13, 10, .02)


def build(g):
    barn(g)
    shelter(g)
    workshop(g)
    leanto(g)
    greenhouse(g)
    tunnel(g)
    silos(g)
    small(g)

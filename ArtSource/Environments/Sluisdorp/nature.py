"""Trees along the canal, hedges and low growth of a Flemish autumn."""
from math import cos, pi, radians, sin, tau
from random import Random

import masonry as m

V = m.Vector


def leaf(g, mat, p, size, r, droop=.0):
    """Folded four-point leaf cluster, visible from both sides through a two-sided material."""
    a, b = r.uniform(0, tau), r.uniform(-.6, .8)
    u = V((cos(a)*cos(b), sin(a)*cos(b), sin(b)-droop))*size
    w = V((-sin(a), cos(a), r.uniform(-.5, .5)))*size*.42
    p = V(p)
    g.face(mat, (tuple(p-u*.1), tuple(p+u*.5-w), tuple(p+u), tuple(p+u*.5+w+V((0, 0, size*.12)))))


def limb(g, points, r0, r1, n=8, mat="bark"):
    k = len(points)-1
    for i, (a, b) in enumerate(zip(points, points[1:])):
        g.cyl(mat, tuple(a), tuple(b), r0+(r1-r0)*i/k, n, r0+(r1-r0)*(i+1)/k)


def foliage(g, r, centre, radii, count, size, mats, droop=0., hollow=.55):
    for _ in range(count):
        a, h = r.uniform(0, tau), r.uniform(-1, 1)
        q = (hollow+(1-hollow)*r.random())
        s = (1-h*h)**.5
        p = [c+k*q*d for c, k, d in zip(centre, radii, (s*cos(a), s*sin(a), h))]
        leaf(g, r.choice(mats), p, size*r.uniform(.7, 1.3), r, droop)


def poplar(g):
    """Tall canal-side poplar leaning with the west wind."""
    for name, seed, h, lean in (("Tree_Poplar", 3, 15.5, 1.5), ("Tree_PoplarYoung", 5, 10, .7)):
        g.asset(name)
        r = Random(seed)

        def trunk(t):
            return V((lean*t*t, .12*sin(t*5), h*t))
        limb(g, [trunk(i/12) for i in range(12)], .24*h/15, .05, 10)
        for i in range(int(h*4.4)):
            t = .26+.72*(i/(h*4.4))
            a = i*2.4
            q = h*.165*(1-abs(t-.55)*1.25)*r.uniform(.75, 1.2)
            p = trunk(t)
            tip = p+V((cos(a)*q, sin(a)*q, q*1.5))
            limb(g, [p, p+(tip-p)*.5+V((0, 0, -.1)), tip], .04*(1.2-t), .012, 5)
            for k in (.55, .8, 1):
                c = p+(tip-p)*k
                foliage(g, r, c, (.55, .55, .6), 34, .27, ("hedge", "olive_leaf", "willow", "autumn"), .1, .1)
        for i in range(3):
            c = trunk((i+.5)/10)
            g.collider(tuple(c), (.44, .44, h/10+.02))


def willow(g):
    """Pollard willow: thick knotted trunk with thin upright shoots."""
    for name, seed, full in (("Tree_PollardWillow", 8, True), ("Tree_PollardWillowBare", 9, False)):
        g.asset(name)
        r = Random(seed)
        n = 14
        rows = []
        for z, q in ((-.1, .52), (.15, .42), (.6, .34), (1.2, .33), (1.7, .4), (2.05, .56), (2.35, .5), (2.5, .22)):
            rows.append([(q*r.uniform(.82, 1.16)*cos(tau*i/n)+.05*z, q*r.uniform(.82, 1.16)*sin(tau*i/n), z+r.uniform(-.04, .04)) for i in range(n)])
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                g.face("bark", (a[i-1], a[i], b[i]))
                g.face("bark", (a[i-1], b[i], b[i-1]))
        g.face("bark", rows[-1])
        for i in range(9):
            a = r.uniform(0, tau)
            g.ball("bark", (.12+.42*cos(a), .42*sin(a), r.uniform(1.95, 2.35)), (.17, .17, .15), 7)
        for i in range(64):
            a, q = r.uniform(0, tau), r.uniform(.1, .46)
            p = V((.12+q*cos(a), q*sin(a), 2.25))
            out = r.uniform(.5, 1.5)*(q/.46)
            L = r.uniform(1.3, 2.4)
            pts = [p, p+V((cos(a)*out*.5, sin(a)*out*.5, L*.6)), p+V((cos(a)*out, sin(a)*out, L))]
            limb(g, pts, .022, .006, 4, "bark")
            for k in range(22 if full else 3):
                t = r.uniform(.25, 1)
                b = pts[0]+(pts[1]-pts[0])*(t*2) if t < .5 else pts[1]+(pts[2]-pts[1])*(t*2-1)
                leaf(g, r.choice(("willow", "olive_leaf", "autumn")), b, r.uniform(.14, .24), r, .3)
        g.collider((.06, 0, 1.15), (.72, .72, 2.4))


def orchard(g):
    g.asset("Tree_Apple")
    r = Random(14)
    trunk = [V((0, 0, -.1)), V((.08, .03, .8)), V((-.02, .08, 1.6))]
    limb(g, trunk, .18, .14, 10)
    for i in range(7):
        a = i*tau/7+r.uniform(-.3, .3)
        q = r.uniform(1.2, 1.8)
        p = trunk[-1]
        b = p+V((cos(a)*q*.5, sin(a)*q*.5, .6))
        c = p+V((cos(a)*q, sin(a)*q, r.uniform(.8, 1.6)))
        limb(g, [p, b, c], .09, .025, 6)
        for d in range(3):
            e = c+V((r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(-.1, .7)))
            limb(g, [b+(c-b)*(.4+.2*d), e], .03, .008, 5)
            foliage(g, r, e, (.6, .6, .45), 105, .2, ("hedge", "olive_leaf", "hedge", "autumn"), .1, .2)
        if i % 2:
            g.ball("red", tuple(c+V((.2, .1, -.25))), (.045, .045, .045), 7)
    g.collider((.03, .03, .8), (.36, .36, 1.7))
    g.asset("Tree_Shattered")
    # Trunk snapped by shell fire, with the crown on the ground.
    limb(g, [V((0, 0, -.1)), V((.05, 0, 1.2)), V((.12, .05, 2.6))], .3, .23, 12)
    for i in range(11):
        a = tau*i/11
        g.cyl("wood", (.12+.16*cos(a), .05+.16*sin(a), 2.5), (.12+.19*cos(a), .05+.19*sin(a), 2.7+r.uniform(.1, .8)), .06, 5, 0)
    fall = [V((.35, .1, 2.3)), V((1.8, .3, 1.25)), V((3.4, .4, .42)), V((5.2, .7, .3))]
    limb(g, fall, .21, .08, 10)
    for i in range(16):
        p = fall[2]+(fall[3]-fall[2])*r.random()
        a = r.uniform(-1.3, 1.3)
        q = V((cos(a)*1.2, sin(a)*1.4*r.choice((-1, 1)), r.uniform(-.1, 1.1)))
        limb(g, [p, p+q*.6, p+q], .035, .008, 5)
        foliage(g, r, p+q*.8, (.4, .4, .3), 14, .2, ("autumn", "dry_leaf"), .1, .2)
    g.collider((.06, 0, 1.3), (.56, .56, 2.8))
    g.collider((2.6, .35, .7), (3.6, .5, .6))


def low(g):
    r = Random(21)
    g.asset("Hedge_4m")
    # Clipped field hedge. Dense enough to hide behind, not solid for bullets.
    g.box("hedge_core", (0, 0, .78), (3.9, .5, 1.45))
    for _ in range(3400):
        side = r.random()
        x = r.uniform(-2, 2)
        if side < .74:
            y, z = r.choice((-1, 1))*r.uniform(.26, .42), r.uniform(.02, 1.6)
        else:
            y, z = r.uniform(-.38, .38), r.uniform(1.48, 1.68)
        leaf(g, r.choice(("hedge", "hedge", "olive_leaf", "frond")), (x, y, z), r.uniform(.1, .19), r)
    g.collider((0, 0, .8), (4, .7, 1.6))
    g.asset("Hedge_End")
    g.box("hedge_core", (0, 0, .75), (.8, .5, 1.4))
    for _ in range(1000):
        a = r.uniform(0, tau)
        q = r.uniform(.8, 1.05)
        leaf(g, r.choice(("hedge", "hedge", "olive_leaf")), (.5*q*cos(a), .4*q*sin(a), r.uniform(.02, 1.62)), r.uniform(.1, .19), r)
    g.collider((0, 0, .8), (.95, .7, 1.6))
    g.asset("Bush")
    for _ in range(9):
        a = r.uniform(0, tau)
        limb(g, [V((0, 0, 0)), V((cos(a)*.5, sin(a)*.5, r.uniform(.6, 1.1)))], .025, .008, 5)
    foliage(g, r, (0, 0, .62), (.85, .8, .62), 900, .18, ("hedge", "olive_leaf", "autumn", "hedge"), 0, .35)
    g.asset("Reeds")
    for _ in range(190):
        x, y = r.gauss(0, .55), r.gauss(0, .22)
        h = r.uniform(.9, 2.0)
        d = V((r.uniform(-.16, .16), r.uniform(-.12, .12), h))
        b = V((x, y, -.35))
        s = V((.012, .004, 0))
        g.face("reed", (tuple(b-s), tuple(b+s), tuple(b+d*.7+s*.7), tuple(b+d*.7-s*.7)))
        g.face("reed", (tuple(b+d*.7-s*.7), tuple(b+d*.7+s*.7), tuple(b+d+V((.08, 0, -.05)))))
        for k in range(2):
            q = b+d*r.uniform(.3, .7)
            a = r.uniform(0, tau)
            e = V((cos(a)*.3, sin(a)*.3, .32))
            g.face("reed", (tuple(q-s), tuple(q+s), tuple(q+e)))
        if r.random() < .3:
            g.cyl("bark", tuple(b+d*.96), tuple(b+d*1.06), .022, 6)
    g.asset("TallGrass")
    for _ in range(420):
        x, y = r.gauss(0, .5), r.gauss(0, .5)
        h = r.uniform(.18, .62)
        a = r.uniform(0, tau)
        b, s = V((x, y, -.02)), V((cos(a+1.5)*.011, sin(a+1.5)*.011, 0))
        d = V((cos(a)*h*.4, sin(a)*h*.4, h))
        g.face(r.choice(("willow", "olive_leaf", "dry_leaf", "frond")), (tuple(b-s), tuple(b+s), tuple(b+d*.6+V((0, 0, h*.1))+s*.6), tuple(b+d)))
    g.asset("Ivy_Wall")
    # Climber for a wall face on y = 0.
    for i in range(7):
        x = -.8+i*.27
        pts = [V((x+.18*sin(k*1.3+i), -.02, k*.42)) for k in range(r.randint(4, 8))]
        limb(g, pts, .02, .006, 5)
    for _ in range(1500):
        z = r.random()**1.3*3.1
        x = r.gauss(0, .55*(1.25-z/4.2))
        leaf(g, r.choice(("hedge", "olive_leaf", "hedge", "autumn")), (x, -r.uniform(.03, .13), z), r.uniform(.09, .16), r, .4)
    g.asset("LeafLitter")
    for _ in range(260):
        x, y = r.gauss(0, .8), r.gauss(0, .8)
        a, s = r.uniform(0, tau), r.uniform(.03, .06)
        p = [(x+s*cos(a+k*pi/2)*(1 if k % 2 else .6), y+s*sin(a+k*pi/2)*(1 if k % 2 else .6), .008+.012*r.random()) for k in range(4)]
        g.face(r.choice(("autumn", "dry_leaf", "autumn", "olive_leaf")), p)


def build(g):
    g.group = "Nature"
    g.mat("olive_leaf", "#676b3c", "cloth", 1)
    g.mat("autumn", "#8b7138", "cloth", 1)
    g.mat("reed", "#a08f5e", "cloth", 1)
    g.mat("hedge_core", "#2f3524", "cloth", 1)
    poplar(g)
    willow(g)
    orchard(g)
    low(g)

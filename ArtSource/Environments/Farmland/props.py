"""Fences, hay, yard clutter and simple furniture."""
from random import Random

from barns import logs
from kit import *


def fences(g):
    rng = Random(107)
    for name, gone in (("FencePlank", ()), ("FencePlankBroken", ((0, 1), (1, 1), (1, 2)))):
        g.asset(name, "Fences")
        for i, x in enumerate((-1.5, 0, 1.5)):
            lean = rng.uniform(-.03, .03)*(3 if gone else 1)
            f = Frame(g, (x, .05, -.2), (1, 0, 0), (lean, lean*.7, 1))
            f.box("oldwood", 0, .75, 0, .12, 1.5, .11)
        for k, z in enumerate((.32, .68, 1.04)):
            for j, x in enumerate((-.75, .75)):
                if (j, k) in gone:
                    if (j, k) == (1, 1):
                        f = Frame(g, (.05, -.05, .72), (1, -.1, -.45))
                        f.box("oldwood", .72, 0, 0, 1.46, .16, .03)
                    continue
                f = Frame(g, (x, -.025, z+rng.uniform(-.02, .02)), (1, 0, rng.uniform(-.015, .015)))
                f.box(rng.choice(("oldwood", "oldwood", "darkwood")), 0, 0, 0, 1.56, .16, .03)
                for s in (-1, 1):
                    f.bar("rusty", (s*.7, .03, .015), (s*.7, .03, .021), .009, 6)
        if gone:
            g.collider((-.75, 0, .6), (1.6, .14, 1.2))
        else:
            g.collider((0, 0, .6), (3.1, .14, 1.2))
    g.asset("FencePicket", "Fences")
    for x in (-1.18, 0, 1.18):
        g.box("whitewood", (x, .05, .48), (.09, .09, .96))
    for z in (.28, .74):
        g.box("whitewood", (0, .0, z), (2.5, .035, .07))
    for i in range(17):
        if i == 11:
            continue
        x = -1.2+i*.15
        f = Frame(g, (x, -.03, .06), (1, 0, 0), (rng.uniform(-.02, .02), 0, 1))
        h = .92
        mat = "whitewood" if rng.random() < .85 else "oldwood"
        f.box(mat, 0, h/2, 0, .085, h, .02)
        pts = [(-.0425, h), (.0425, h), (0, h+.07)]
        g.solid = True
        f.face(mat, *[(a, b, .01) for a, b in pts])
        f.face(mat, *[(a, b, -.01) for a, b in pts[::-1]])
        for (a, b), (c, d) in ((pts[1], pts[2]), (pts[2], pts[0])):
            f.face(mat, (a, b, .01), (a, b, -.01), (c, d, -.01), (c, d, .01))
        g.solid = False
    g.collider((0, 0, .5), (2.5, .12, 1.0))
    g.asset("FenceWire", "Fences")
    tops = []
    for x in (-2, 0, 2):
        a, b = rng.uniform(-.05, .05), rng.uniform(-.05, .05)
        g.cyl("bark_oak", (x, 0, -.2), (x+a, b, 1.3), .065, 9, .055)
        g.cyl("cut", (x+a, b, 1.3), (x+a, b, 1.305), .054, 9)
        tops.append((x, a, b))
    for z in (.35, .7, 1.05, 1.22):
        for (x, a, b), (u, c, d) in zip(tops, tops[1:]):
            pts = []
            for i in range(9):
                t = i/8
                k = z/1.3
                pts.append((x+a*k+(u+c*k-x-a*k)*t, (b+(d-b)*t)*k-.06, z-.05*sin(pi*t)))
            g.tube("steel", pts, .0045, 4)
            if z > 1.1:
                for i in range(12):
                    t = (i+.5)/12
                    p = (x+(u-x)*t, (b+(d-b)*t)*.94-.06, z-.05*sin(pi*t))
                    for s in (-1, 1):
                        g.cyl("steel", add(p, (-.012, -s*.012, -.03)), add(p, (.012, s*.012, .03)), .0035, 3)
    g.collider((0, 0, .62), (4.0, .1, 1.24))
    for name, angle in (("GateClosed", 0), ("GateOpen", 78)):
        g.asset(name, "Fences")
        for s in (-1, 1):
            g.solid_box("darkwood", (s*1.95, 0, .75), (.2, .2, 1.5))
            g.box("zinc_dull", (s*1.95, 0, 1.515), (.24, .24, .03))
        a = radians(angle)
        f = Frame(g, (-1.83, 0, .18), (cos(a), sin(a), 0))
        for z in (0, .22, .44, .68, .98):
            f.bar("zinc_dull", (0, z, 0), (3.6, z, 0), .021 if 0 < z < .98 else .028, 9)
        for u in (0, 1.8, 3.6):
            f.bar("zinc_dull", (u, 0, 0), (u, .98, 0), .028, 9)
        f.bar("zinc_dull", (.02, .02, .0), (1.78, .96, .0), .018, 8)
        f.bar("zinc_dull", (3.58, .02, .0), (1.82, .96, .0), .018, 8)
        f.box("rusty", 3.58, .62, 0, .16, .05, .06)
        g.collider(f.p(1.8, .49), (3.6, .08, 1.02), angle)


def stone_walls(g):
    """Dry stone walling, every stone separate."""
    def run(seed, x0, x1, height, thick=.46):
        rng = Random(seed)
        z = 0
        while True:
            h = rng.uniform(.13, .2)
            x = x0-rng.uniform(0, .1)
            any_left = False
            while x < x1-.04:
                w = rng.uniform(.18, .44)
                if x+w > x1:
                    w = max(.14, x1-x)
                top = height(x+w/2)
                if z+h*.6 < top:
                    any_left = True
                    width = thick*(1-.22*z/1.2)
                    for s in (-1, 1):
                        d = width*rng.uniform(.48, .6)
                        rock(g, rng.choice(("rock", "rock_warm", "rock")), (x+w/2, s*(width-d)/2+rng.uniform(-.015, .015), z+h/2), (w*1.04, d, h*1.12), rng, .42, 8)
                x += w
            z += h*.94
            if not any_left:
                break
    g.asset("StoneWall", "Fences")
    r = Random(3)
    wave = [r.uniform(-.05, .05) for _ in range(9)]
    run(11, -1.5, 1.5, lambda x: 1.1+wave[int((x+1.6)*2.5) % 9])
    g.box("soil", (0, 0, .5), (2.9, .12, .95))
    g.collider((0, 0, .55), (3.0, .44, 1.12))
    g.asset("StoneWallBroken", "Fences")
    run(12, -1.5, 1.5, lambda x: 1.1 if x < -.7 else max(.18, 1.1-(x+.7)*1.0) if x < .55 else .22+.35*max(0, x-.9))
    rng = Random(13)
    for i in range(26):
        s = rng.uniform(.14, .34)
        rock(g, "rock", (rng.gauss(.7, .5), rng.choice((-1, 1))*rng.uniform(.3, .85), s*.25), (s*1.3, s, s*.65), rng, .5, 8)
    g.collider((-1.08, 0, .55), (.86, .44, 1.1))
    g.collider((-.35, 0, .38), (.6, .44, .76))
    g.collider((.7, 0, .13), (1.6, .46, .28))
    g.asset("StonePillar", "Fences")
    run(14, -.36, .36, lambda x: 1.45, .74)
    g.box("fieldstone", (0, 0, 1.5), (.86, .86, .12))
    g.box("soil", (0, 0, .7), (.5, .3, 1.4))
    g.collider((0, 0, .78), (.76, .76, 1.56))


def bale(g, c, axes, rng, size=(1.0, .46, .4)):
    """Small rectangular bale with loose stalks and two strings."""
    u, v, n = axes
    g.obox("hay", c, axes, size, {"u+": "hay_dark", "u-": "hay_dark"})
    a, b, d = (s/2 for s in size)
    for s in (-1, 1):
        for q in ((v, n, b, d), (n, v, d, b)):
            for t in (-1, 1):
                p = add(c, mul(u, s*a*.45), mul(q[0], t*(q[2]+.003)))
                g.obox("twine", p, (u, q[1], cross(u, q[1])), (.012, 2*q[3], .006))
    for _ in range(90):
        k = rng.randrange(3)
        t = [rng.uniform(-1, 1)*a, rng.uniform(-1, 1)*b, rng.uniform(-1, 1)*d]
        s = rng.choice((-1, 1))
        t[k] = s*(a, b, d)[k]
        p = add(c, mul(u, t[0]), mul(v, t[1]), mul(n, t[2]))
        out = mul((u, v, n)[k], s)
        e = unit(add(mul(out, rng.uniform(.2, .8)), mul(u, rng.uniform(-1, 1)), mul(v, rng.uniform(-1, 1)), mul(n, rng.uniform(-1, 1))))
        w = unit(cross(e, add(out, (.01, .02, .03))))
        L = rng.uniform(.05, .13)
        g.face(rng.choice(("hay", "hay_dark")), [add(p, mul(w, -.004)), add(p, mul(w, .004)), add(p, mul(e, L))])


def hay(g):
    ident = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    rng = Random(109)
    def turned(a):
        t = radians(a)
        u = (cos(t), sin(t), 0)
        v = (-sin(t), cos(t), 0)
        return u, v, (0, 0, 1)
    g.asset("HayBale", "Hay")
    bale(g, (0, 0, .2), ident, rng)
    g.collider((0, 0, .2), (1.0, .46, .4))
    g.asset("HayBaleStack", "Hay")
    for k, row in enumerate(((3, 3), (3, 2), (2, 2))):
        for i in range(row[0]):
            for j in range(row[1]):
                if k % 2:
                    c, a = ((i-(row[0]-1)/2)*1.02, (j-(row[1]-1)/2)*.5+rng.uniform(-.03, .03)-.1, .2+.4*k), 0
                else:
                    c, a = ((i-(row[0]-1)/2)*1.03, (j-(row[1]-1)/2)*.49, .2+.4*k), 0
                bale(g, c, turned(a+rng.uniform(-3, 3)), rng)
    bale(g, (-1.9, -.75, .2), turned(35), rng)
    g.collider((0, 0, .2), (3.1, 1.46, .4))
    g.collider((0, -.1, .6), (3.06, 1.0, .4))
    g.collider((0, 0, 1.0), (2.06, .98, .4))
    g.collider((-1.9, -.75, .2), (1.0, .46, .4), 35)
    g.asset("HayRoundBale", "Hay")
    r, w = .68, 1.25
    n = 40
    prof = [(r-.05, -w/2), (r, -w/2+.06)]+[(r+.012*(i % 2), -w/2+.06+(w-.12)*i/14) for i in range(1, 14)]+[(r, w/2-.06), (r-.05, w/2)]
    g.lathe("hay", (0, 0, r), prof, n, (0, 1, 0))
    for s in (-1, 1):
        # Rolled layers on both ends
        for k in range(9):
            a, b = (r-.05)*(1-k/9), (r-.05)*(1-(k+1)/9)
            lo, hi = s*(w/2+.018*(k % 2)), s*(w/2+.018*((k+1) % 2))
            g.lathe("hay_dark" if k % 3 == 1 else "hay", (0, 0, r), [(a, lo), (b, hi)] if b > .001 else [(a, lo), (0, hi)], 28, (0, 1, 0))
        g.ring("twine", (0, s*.32, r), (0, 1, 0), r+.013, .007, 36, 4)
        g.ring("twine", (0, s*.12, r), (0, 1, 0), r+.013, .007, 36, 4)
    for _ in range(420):
        t, y = rng.uniform(0, tau), rng.uniform(-w/2, w/2)
        p = (r*cos(t), y, r+r*sin(t))
        e = unit((cos(t)*.5+rng.uniform(-.6, .6), rng.uniform(-.8, .8), sin(t)*.5+rng.uniform(-.6, .6)))
        q = unit(cross(e, (cos(t), .1, sin(t))))
        g.face("hay", [add(p, mul(q, -.004)), add(p, mul(q, .004)), add(p, mul(e, rng.uniform(.06, .16)))])
    g.hull([(1.03*r*cos(tau*(i+.5)/8), y, r+1.03*r*sin(tau*(i+.5)/8)) for i in range(8) for y in (-w/2, w/2)])
    g.asset("HayPile", "Hay")
    prof = [(1.55, 0), (1.5, .28), (1.25, .7), (.85, 1.12), (.4, 1.4), (0, 1.5)]
    g.lathe("hay", (0, 0, 0), prof, 22)
    for _ in range(3600):
        t, k = rng.uniform(0, tau), rng.uniform(0, 1)**.7*(len(prof)-1.01)
        i = int(k)
        a, b = prof[i], prof[i+1]
        q = a[0]+(b[0]-a[0])*(k-i)
        z = a[1]+(b[1]-a[1])*(k-i)
        p = (q*cos(t), q*sin(t), z)
        e = unit((cos(t)*.7+rng.uniform(-.8, .8), sin(t)*.7+rng.uniform(-.8, .8), rng.uniform(-.7, .5)))
        w = unit(cross(e, (cos(t), sin(t), .4)))
        g.face(rng.choice(("hay", "hay", "hay_dark")), [add(p, mul(w, -.007)), add(p, mul(w, .007)), add(p, mul(e, rng.uniform(.14, .34)))])
    g.hull([(q*cos(tau*i/8), q*sin(tau*i/8), z) for i in range(8) for q, z in ((1.5, 0), (1.35, .55), (.6, 1.25))]+[(0, 0, 1.45)])
    g.cyl("oldwood", (.95, -.9, .35), (1.45, -1.35, 1.65), .018, 8)
    for s in (-1, 0, 1):
        g.cyl("steel", (.95+s*.05, -.9+s*.05, .4), (.82+s*.06, -.78+s*.06, .1), .007, 5)


def sack(g, c, yaw, rng, size=(.72, .44, .2)):
    t = radians(yaw)
    n, m = 14, 8
    rows = []
    for j in range(m+1):
        s = pi*(j/m-.5)
        row = []
        for i in range(n):
            a = tau*i/n
            cx, cy = abs(cos(a))**.6*(1 if cos(a) > 0 else -1), abs(sin(a))**.75*(1 if sin(a) > 0 else -1)
            k = cos(s)**.45 if abs(s) < pi/2-.01 else 0
            x, y, z = cx*k*size[0]/2, cy*k*size[1]/2*(1-.12*abs(cx)), sin(s)*size[2]/2*(1-.25*abs(cx)*k)
            z += .008*sin(a*5+c[0]*7)*k
            row.append((c[0]+x*cos(t)-y*sin(t), c[1]+x*sin(t)+y*cos(t), c[2]+z))
        rows.append(row)
    g.solid = True
    for lo, hi in zip(rows, rows[1:]):
        for i in range(n):
            q = [lo[i], lo[(i+1) % n], hi[(i+1) % n], hi[i]]
            if lo[0] == lo[1]:
                q = [q[0], q[2], q[3]]
            elif hi[0] == hi[1]:
                q = q[:3]
            g.face("sack", q)
    g.solid = False
    f = Frame(g, c, (cos(t), sin(t), 0), (-sin(t), cos(t), 0))
    f.box("sack", size[0]/2+.03, 0, -.01, .1, size[1]*.5, .02)


def yard(g):
    rng = Random(113)
    g.asset("Trough", "Yard")
    for y in (-.36, .36):
        g.box("concrete", (0, y, .32), (2.2, .1, .5))
    for x in (-1.05, 1.05):
        g.box("concrete", (x, 0, .32), (.1, .62, .5))
    g.box("concrete", (0, 0, .13), (2.2, .82, .12))
    for x in (-.8, .8):
        g.box("concrete", (x, 0, .04), (.25, .74, .1))
    g.box("water", (0, 0, .47), (2.0, .62, .01))
    g.collider((0, 0, .29), (2.2, .82, .58))
    g.asset("MilkCans", "Yard")
    for x, y, tip in ((-.35, 0, 0), (.12, .16, 0), (.42, -.35, 1)):
        prof = [(0, 0), (.165, 0), (.17, .03), (.17, .44), (.16, .49), (.1, .57), (.095, .63), (.125, .66)]
        lid = [(.125, .66), (.13, .69), (.08, .71), (0, .715)]
        base, axis = ((x, y, 0), (0, 0, 1)) if not tip else ((x, y, .17), (.8, -.6, 0))
        g.lathe("zinc", base, prof+([] if tip else lid[1:]), 20, axis)
        if not tip:
            for s in (-1, 1):
                g.tube("zinc_dull", [(x+s*.155, y, .46), (x+s*.21, y, .5), (x+s*.2, y, .57), (x+s*.11, y, .59)], .012, 6)
            g.collider((x, y, .35), (.32, .32, .7))
        else:
            g.ring("zinc_dull", add(base, mul(axis, .04)), axis, .17, .01, 18, 5)
    g.asset("Sacks", "Yard")
    for c, a in (((-.36, 0, .1), 4), ((.38, .02, .1), -5), ((0, .42, .1), 92), ((-.3, .06, .28), 12), ((.35, .1, .28), 84), ((.05, .1, .46), -8)):
        sack(g, c, a, rng)
    sack(g, (.95, -.3, .1), 60, rng)
    g.collider((0, .1, .19), (1.45, .7, .38))
    g.collider((.05, .1, .46), (.7, .42, .2))
    g.asset("BarrelPlastic", "Yard")
    g.lathe("plastic_blue", (0, 0, 0), [(0, 0), (.26, 0), (.285, .04), (.285, .3), (.295, .32), (.295, .36), (.285, .38), (.285, .56), (.295, .58), (.295, .62), (.285, .64), (.285, .86), (.24, .92), (.24, .945), (0, .945)], 26)
    for s in (-1, 1):
        g.cyl("dark", (s*.13, 0, .94), (s*.13, 0, .965), .035, 10)
    g.collider((0, 0, .47), (.54, .54, .94))
    g.asset("RainBarrel", "Yard")
    prof = [(0, .02), (.29, .02), (.31, 0), (.345, .22), (.36, .45), (.345, .68), (.31, .9), (.28, .9), (.3, .78), (0, .78)]
    g.lathe("oldwood", (0, 0, 0), prof[:-2], 20)
    g.cyl("water", (0, 0, .77), (0, 0, .78), .31, 20)
    for z, r in ((.1, .333), (.28, .354), (.62, .354), (.8, .333)):
        g.lathe("rusty", (0, 0, z), [(r+.004, -.022), (r+.006, .022)], 20)
    g.collider((0, 0, .45), (.66, .66, .9))
    def crate(x, y, z, yaw, fill=None):
        t = radians(yaw)
        f = Frame(g, (x, y, z), (cos(t), sin(t), 0))
        for s in (-1, 1):
            for k in range(3):
                f.box("plank", 0, .06+k*.1, s*.19, .6, .085, .012)
                f.box("plank", s*.294, .06+k*.1, 0, .012, .085, .368)
            for e in (-1, 1):
                f.box("oldwood", s*.275, .16, e*.17, .03, .3, .03)
        for k in range(4):
            f.box("plank", 0, .014, -.14+k*.093, .58, .012, .085)
        if fill:
            for i in range(7):
                for j in range(4):
                    p = f.p(-.24+i*.08+rng.uniform(-.015, .015), .24+rng.uniform(-.02, .04), -.13+j*.087)
                    g.ball(fill, p, (.04, .04, .037), 8)
            f.box("dark", 0, .2, 0, .56, .02, .36)
        g.collider(f.p(0, .16, 0), (.6, .39, .32), yaw)
    g.asset("FruitCrate", "Yard")
    crate(0, 0, 0, 0)
    g.asset("FruitCrates", "Yard")
    crate(-.32, 0, 0, 3, "apple")
    crate(.32, .02, 0, -4)
    crate(-.28, .02, .32, 9)
    crate(.36, 0, .32, -2, "apple")
    crate(-.2, .0, .64, -6, "pumpkin")
    crate(.95, -.4, 0, 38)
    g.asset("WoodPile", "Yard")
    logs(g, Random(5), -1.2, 1.2, 0, .02, 1.0)
    for s in (-1, 1):
        g.box("darkwood", (s*1.24, 0, .6), (.08, .12, 1.2))
    g.collider((0, 0, .55), (2.5, .62, 1.1))
    g.asset("ChoppingBlock", "Yard")
    g.cyl("bark_oak", (0, 0, 0), (0, 0, .48), .3, 16, .27)
    g.cyl("cut", (0, 0, .48), (0, 0, .485), .26, 16)
    f = Frame(g, (.05, 0, .47), (1, 0, 0), (-.42, .1, 1))
    f.box("plank", 0, .4, 0, .045, .78, .03)
    f.box("steel", .06, .06, 0, .2, .15, .032)
    for i in range(7):
        a = rng.uniform(0, tau)
        d = rng.uniform(.45, .85)
        q = rng.uniform(0, tau)
        g.obox("cut", (d*cos(a), d*sin(a), .06), ((cos(q), sin(q), 0), (-sin(q), cos(q), 0), (0, 0, 1)), (.36, .13, .11), {"n+": "bark_oak"})
    g.collider((0, 0, .24), (.54, .54, .48))
    g.asset("TyreStack", "Yard")
    for i in range(4):
        x, y = rng.uniform(-.04, .04), rng.uniform(-.04, .04)
        g.lathe("tyre", (x, y, .1+i*.19), [(.19, -.06), (.24, -.095), (.31, -.095), (.335, -.06), (.335, .06), (.31, .095), (.24, .095), (.19, .06), (.2, -.0), (.19, -.06)], 26)
    g.lathe("tyre", (.62, -.2, .31), [(.19, -.06), (.24, -.095), (.31, -.095), (.335, -.06), (.335, .06), (.31, .095), (.24, .095), (.19, .06)], 26, (.8, .5, .28))
    g.collider((0, 0, .39), (.64, .64, .78))
    g.asset("Beehives", "Yard")
    for x, mat, n in ((-.75, "greenwood", 2), (0, "whitewood", 3), (.75, "bluewood", 2)):
        for sx in (-1, 1):
            g.box("oldwood", (x+sx*.18, 0, .12), (.06, .46, .24))
        g.box("oldwood", (x, 0, .26), (.52, .56, .04))
        for i in range(n):
            g.box(mat, (x, 0, .39+i*.23), (.46, .5, .22))
            g.box("dark", (x, -.252, .43+i*.23), (.12, .006, .03))
        g.box("dark", (x, -.252, .3), (.3, .006, .02))
        g.box("oldwood", (x, -.3, .285), (.4, .1, .015))
        g.box("zinc_dull", (x, 0, .3+n*.23), (.53, .57, .06))
        g.collider((x, 0, .16+n*.115), (.52, .56, .32+n*.23))
    g.asset("Scarecrow", "Yard")
    g.box("oldwood", (0, 0, .95), (.06, .06, 1.9))
    g.box("oldwood", (0, 0, 1.42), (1.5, .05, .05))
    g.loft("blue_cloth", [[(a*w*.5*cos(t), .16*w*sin(t), z) for t in (tau*i/14 for i in range(14))] for a, w, z in ((1, .62, .72), (1, .52, 1.0), (1, .56, 1.3), (1, .5, 1.47), (1, .18, 1.55))])
    for s in (-1, 1):
        g.cyl("blue_cloth", (s*.16, 0, 1.42), (s*.6, 0, 1.38), .085, 12, .075)
        for i in range(12):
            a = tau*i/12
            g.face("hay", [(s*.6, .05*cos(a), 1.38+.05*sin(a)), (s*.6, .05*cos(a+.4), 1.38+.05*sin(a+.4)), (s*(.76+.04*(i % 3)), .09*cos(a), 1.36+.09*sin(a))])
    g.ball("sack", (0, 0, 1.7), (.13, .125, .155), 14)
    g.lathe("hay_dark", (0, 0, 1.78), [(.3, -.03), (.14, .02), (.12, .15), (0, .18)], 18, (.08, -.06, 1))
    g.collider((0, 0, .95), (.4, .3, 1.9))
    g.asset("DogHouse", "Yard")
    f = wall(g, (-.42, -.5), (.42, -.5), 0, [(0, .6), (.42, .92), (.84, .6)], .03, "redwood", cuts=[(.42, .36, .06, .52)], solid=False)
    wall(g, (.42, .5), (-.42, .5), 0, [(0, .6), (.42, .92), (.84, .6)], .03, "redwood", solid=False)
    for s in (-1, 1):
        g.box("redwood", (s*.41, 0, .3), (.03, 1.0, .6))
        q = Frame(g, (s*.52, -.62, .55), (0, 1, 0), (-s*.52, 0, .4))
        for k in range(4):
            q.box("oldwood", .62, .08+k*.165, .01*(k % 2), 1.24, .17, .02)
    g.collider((0, 0, .42), (.95, 1.15, .84))
    g.asset("Well", "Yard")
    for k in range(5):
        for i in range(13):
            a = tau*(i+.5*(k % 2))/13
            f = Frame(g, (.72*cos(a), .72*sin(a), .085+k*.165), (-sin(a), cos(a), 0))
            f.box("fieldstone", 0, 0, 0, .335*rng.uniform(.94, 1.0), .158, .22*rng.uniform(.95, 1.1))
    g.lathe("fieldstone", (0, 0, .83), [(.6, -.01), (.6, .06), (.86, .06), (.86, -.01)], 26)
    g.lathe("grime", (0, 0, 0), [(.66, 0), (.66, .86)], 26)
    g.cyl("dark", (0, 0, .2), (0, 0, .21), .65, 20)
    for s in (-1, 1):
        g.box("darkwood", (s*.76, 0, 1.35), (.11, .11, 1.3))
        g.box("darkwood", (s*.76, 0, 2.02), (.08, 1.2, .08))
    g.cyl("oldwood", (-.72, 0, 1.5), (.72, 0, 1.5), .08, 12)
    for i in range(9):
        g.ring("sack", (-.16+i*.036, 0, 1.5), (1, 0, 0), .09, .015, 14, 5)
    g.tube("steel", [(.8, 0, 1.5), (.95, 0, 1.5), (.95, 0, 1.25), (1.1, 0, 1.25)], .013, 6)
    g.cyl("sack", (0, -.09, 1.5), (0, -.09, 1.12), .012, 6)
    g.lathe("zinc_dull", (0, -.09, .8), [(0, 0), (.1, 0), (.14, .24)], 16)
    g.tube("steel", [(-.14, -.09, 1.04), (0, -.09, 1.13), (.14, -.09, 1.04)], .007, 5)
    gable(g, -.72, .72, -.5, .5, 2.05, 2.55, "boards", rng, over=.14, side=.16, thick=.03, rafters=None, pitch=.14)
    g.current["hulls"].clear()
    g.hull([(x, y, z) for x in (-.9, .9) for y, z in ((-.65, 1.9), (.65, 1.9), (0, 2.6))])
    g.collider((0, 0, .44), (1.55, 1.55, .9))
    for s in (-1, 1):
        g.collider((s*.76, 0, 1.4), (.11, .11, 1.2))
    g.asset("HandPump", "Yard")
    g.cyl("concrete", (0, 0, 0), (0, 0, .08), .45, 18)
    g.lathe("t_green", (0, 0, .08), [(.13, 0), (.13, .03), (.065, .05), (.065, .62), (.09, .66), (.09, .98), (.1, 1.0), (.1, 1.03), (.04, 1.1), (0, 1.1)], 16)
    g.tube("t_green", [(-.08, 0, .82), (-.3, 0, .84), (-.38, 0, .72)], .04, 10)
    g.tube("t_green", [(0, 0, 1.17), (.0, 0, 1.22), (.12, 0, 1.24), (.34, 0, 1.05), (.52, 0, .7)], .02, 8)
    g.collider((0, 0, .6), (.24, .24, 1.2))
    g.asset("Ladder", "Yard")
    for s in (-1, 1):
        g.box("oldwood", (s*.2, 0, 1.6), (.045, .07, 3.2))
    for i in range(10):
        g.cyl("oldwood", (-.2, 0, .25+i*.3), (.2, 0, .25+i*.3), .018, 7)
    g.collider((0, 0, 1.6), (.46, .08, 3.2))
    g.asset("GardenTools", "Yard")
    for i, (x, tool) in enumerate(((-.4, "rake"), (-.13, "fork"), (.14, "spade"), (.42, "scythe"))):
        f = Frame(g, (x, -.36, 0), (1, 0, 0), (rng.uniform(-.05, .05), .27, 1))
        f.bar("plank", (0, .22, 0), (0, 1.55, 0), .016, 8)
        if tool == "rake":
            f.box("oldwood", 0, .2, 0, .5, .04, .04)
            for k in range(9):
                f.bar("oldwood", (-.22+k*.055, .2, 0), (-.22+k*.055, .12, .06), .007, 5)
        elif tool == "fork":
            f.box("steel", 0, .3, 0, .18, .025, .02)
            for k in (-1, 0, 1):
                f.bar("steel", (k*.08, .3, 0), (k*.085, .0, .03), .007, 5)
        elif tool == "spade":
            f.box("steel", 0, .14, 0, .19, .28, .008)
            f.box("plank", 0, 1.56, 0, .13, .03, .03)
        else:
            f.box("plank", .07, 1.0, 0, .16, .03, .03)
            pts = [(0, .2, 0), (-.22, .27, .04), (-.45, .27, .06), (-.68, .2, .06)]
            for (a, b, c), (d, e, h) in zip(pts, pts[1:]):
                k = .07*(1+d)
                f.face("steel", (a, b, c), (d, e, h), (d, e-k, h), (a, b-.07, c))
    g.asset("Clothesline", "Yard")
    for s in (-1, 1):
        g.box("oldwood", (s*2.4, 0, 1.05), (.09, .09, 2.1))
        g.box("oldwood", (s*2.4, 0, 2.05), (.07, 1.0, .07))
        g.collider((s*2.4, 0, 1.05), (.1, .1, 2.1))
    for y in (-.4, .4):
        g.tube("white_cloth", [(-2.4+4.8*i/12, y, 2.08-.13*sin(pi*i/12)) for i in range(13)], .005, 4)
    def cloth(x0, w, h, y, mat):
        n, m = 14, 8
        def pt(i, j):
            u = i/n
            x = x0+w*u
            return x, y+.055*sin(u*17+x0)*(j/m)+.12*(j/m)**2*sin(x0*3+u*2), 2.075-.13*sin(pi*(x+2.4)/4.8)-h*j/m
        for i in range(n):
            for j in range(m):
                g.face(mat, [pt(i, j+1), pt(i+1, j+1), pt(i+1, j), pt(i, j)])
    cloth(-2.0, 1.5, 1.45, -.4, "white_cloth")
    cloth(-.2, .7, .9, -.4, "red_cloth")
    cloth(.8, 1.1, 1.3, -.4, "white_cloth")
    cloth(-1.2, .9, .8, .4, "blue_cloth")
    cloth(.3, 1.4, 1.4, .4, "white_cloth")
    g.asset("PowerPole", "Yard")
    g.cyl("bark_oak", (0, 0, -.2), (0, 0, 8.2), .15, 12, .1)
    g.box("darkwood", (0, -.13, 7.6), (1.7, .1, .12))
    for x in (-.75, -.3, .3, .75):
        g.lathe("enamel", (x, -.13, 7.66), [(.05, 0), (.055, .06), (.035, .08), (.05, .11), (.03, .16), (0, .17)], 10)
    for s in (-1, 1):
        g.cyl("steel", (s*.55, -.13, 7.58), (0, -.1, 7.05), .016, 6)
    g.box("t_grey", (0, -.26, 5.4), (.4, .28, .6))
    g.collider((0, 0, 4), (.27, .27, 8))
    g.asset("SignPost", "Yard")
    g.box("oldwood", (0, 0, .95), (.1, .1, 1.9))
    for z, s, a in ((1.68, 1, 4), (1.42, -1, -3)):
        f = Frame(g, (0, -.065, z), (cos(radians(a)), 0, sin(radians(a))))
        f.box("whitewood", s*.28, 0, 0, .8, .19, .025)
        pts = [(s*.68, -.095), (s*.82, 0), (s*.68, .095)][::s]
        f.face("whitewood", *[(p, r, .0125) for p, r in pts])
        f.face("whitewood", *[(p, r, -.0125) for p, r in pts[::-1]])
    g.collider((0, 0, .95), (.12, .12, 1.9))
    g.asset("CompostHeap", "Yard")
    for s in (-1, 1):
        for k in range(4):
            g.box("oldwood", (s*.95, 0, .14+k*.24), (.05, 1.6, .16))
        g.box("darkwood", (s*.95, -.8, .5), (.09, .09, 1.0))
        g.box("darkwood", (s*.95, .8, .5), (.09, .09, 1.0))
    for k in range(4):
        g.box("oldwood", (0, .8, .14+k*.24), (1.9, .05, .16))
    g.lathe("soil", (0, .05, 0), [(1.1, 0), (.95, .4), (.6, .75), (.25, .92), (0, .95)], 18)
    foliage(g, ("leaf_dry", "grass_b", "cabbage", "hay"), (0, 0, .5), (.8, .7, .45), 380, .13, rng, 0)
    g.collider((0, 0, .45), (1.95, 1.65, .9))


def furniture(g):
    rng = Random(127)
    g.asset("Stove", "Interior")
    g.box("enamel", (0, 0, .46), (.85, .6, .68))
    g.box("steel", (0, 0, .82), (.9, .64, .04))
    g.box("dark", (0, .02, .06), (.75, .5, .12))
    for x in (-.2, .2):
        g.cyl("grease", (x, 0, .84), (x, 0, .848), .12, 18)
        g.ring("steel", (x, 0, .845), (0, 0, 1), .08, .006, 18, 4)
    for x, z, w, h in ((-.2, .6, .34, .22), (-.2, .3, .34, .24), (.2, .45, .34, .52)):
        g.box("enamel", (x, -.306, z), (w, .02, h))
        g.cyl("brass", (x-w*.3, -.335, z+h*.35), (x+w*.3, -.335, z+h*.35), .01, 7)
    g.tube("grease", [(.3, .18, .84), (.3, .18, 2.0), (.3, .5, 2.15)], .06, 12)
    g.collider((0, 0, .42), (.9, .64, .84))
    g.asset("Table", "Interior")
    for i in range(6):
        g.box("plank", (0, -.375+i*.15, .75), (1.7, .145, .035))
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box("oldwood", (sx*.75, sy*.35, .37), (.075, .075, .74))
        g.box("oldwood", (sx*.75, 0, .67), (.035, .66, .1))
    for sy in (-1, 1):
        g.box("oldwood", (0, sy*.35, .67), (1.45, .035, .1))
    g.collider((0, 0, .72), (1.7, .9, .1))
    for sx in (-1, 1):
        g.collider((sx*.75, 0, .33), (.1, .8, .66))
    g.asset("Chair", "Interior")
    for sx in (-1, 1):
        g.box("oldwood", (sx*.19, -.18, .23), (.04, .04, .46))
        g.box("oldwood", (sx*.19, .19, .48), (.04, .035, .96))
        g.box("oldwood", (sx*.19, 0, .2), (.022, .36, .025))
    g.box("plank", (0, 0, .465), (.43, .43, .025))
    for z in (.62, .77, .91):
        g.box("plank", (0, .19, z), (.36, .02, .08))
    g.collider((0, 0, .24), (.43, .43, .48))
    g.collider((0, .19, .7), (.43, .05, .5))
    g.asset("Bed", "Interior")
    for s, h in ((-1, .7), (1, 1.05)):
        g.tube("t_grey", [(-.47, s*.98, 0), (-.47, s*.98, h-.1), (-.38, s*.98, h), (.38, s*.98, h), (.47, s*.98, h-.1), (.47, s*.98, 0)], .02, 8)
        for i in range(6):
            x = -.32+i*.128
            g.cyl("t_grey", (x, s*.98, .36), (x, s*.98, h), .008, 6)
        g.cyl("t_grey", (-.47, s*.98, .36), (.47, s*.98, .36), .014, 6)
    for s in (-1, 1):
        g.box("steel", (s*.45, 0, .33), (.035, 1.95, .05))
    def soft(x, y, z, a, b, c, mat, seed):
        r = Random(seed)
        n, m = 10, 18
        h = [[r.uniform(-.013, .013) for _ in range(m+1)] for _ in range(n+1)]
        def pt(i, j, top):
            u, v = i/n*2-1, j/m*2-1
            k = (1-abs(u)**8)*(1-abs(v)**10)
            return x+u*a/2, y+v*b/2, z+(c*(.55+.45*k)+h[i][j]*k if top else 0)
        for i in range(n):
            for j in range(m):
                g.face(mat, [pt(i, j, 1), pt(i+1, j, 1), pt(i+1, j+1, 1), pt(i, j+1, 1)])
        rim = [pt(i, 0, 1) for i in range(n+1)]+[pt(n, j, 1) for j in range(1, m+1)]+[pt(i, m, 1) for i in range(n-1, -1, -1)]+[pt(0, j, 1) for j in range(m-1, 0, -1)]
        for p, q in zip(rim, rim[1:]+rim[:1]):
            g.face(mat, [(p[0], p[1], z), (q[0], q[1], z), q, p])
    soft(0, 0, .36, .9, 1.92, .16, "white_cloth", 1)
    soft(0, .72, .5, .62, .38, .12, "white_cloth", 2)
    soft(.03, -.35, .47, .96, 1.2, .085, "red_cloth", 3)
    g.collider((0, 0, .27), (.95, 1.98, .54))
    g.asset("Dresser", "Interior")
    g.box("plank", (0, .12, .46), (1.25, .5, .88))
    g.box("oldwood", (0, .1, .92), (1.32, .56, .04))
    for x in (-.31, .31):
        g.box("oldwood", (x, -.14, .76), (.58, .02, .18))
        g.box("oldwood", (x, -.14, .36), (.58, .02, .56))
        g.box("plank", (x, -.152, .36), (.42, .012, .4))
        for z in (.76, .52):
            g.ball("brass", (x if z > .6 else x-.22*(1 if x > 0 else -1), -.165, z), (.018, .018, .018), 8)
    for x in (-.6, .6):
        g.box("plank", (x, .22, 1.5), (.035, .28, 1.12))
    g.box("plank", (0, .35, 1.5), (1.2, .02, 1.12))
    for z in (1.3, 1.65):
        g.box("plank", (0, .22, z), (1.18, .26, .025))
    g.box("oldwood", (0, .2, 2.08), (1.34, .36, .05))
    for i in range(6):
        x = -.46+i*.18
        g.lathe("enamel", (x, .25, 1.45), [(0, -.012), (.075, 0), (.08, .004)], 16, (0, -1, .25))
        g.lathe("clay" if i % 2 else "enamel", (x, .2, 1.663), [(0, 0), (.035, 0), (.05, .06), (.04, .12), (.03, .13)], 12)
    g.collider((0, .12, .47), (1.3, .54, .94))
    g.collider((0, .22, 1.52), (1.24, .3, 1.16))
    g.asset("ShelfJars", "Interior")
    for z in (.15, .6, 1.05, 1.5):
        g.box("oldwood", (0, 0, z), (1.3, .3, .03))
        for i in range(8):
            if rng.random() < .7 and z < 1.4:
                x = -.55+i*.157
                g.lathe(rng.choice(("clay", "enamel", "pumpkin", "cabbage", "apple")), (x, rng.uniform(-.04, .04), z+.015), [(0, 0), (.05, 0), (.055, .02), (.055, .15), (.04, .18)], 12)
                g.cyl("steel", (x, 0, z+.195), (x, 0, z+.215), .043, 12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box("oldwood", (sx*.63, sy*.13, .8), (.04, .04, 1.6))
    g.collider((0, 0, .8), (1.32, .32, 1.6))
    g.asset("Workbench", "Interior")
    for i in range(4):
        g.box("oldwood", (0, -.27+i*.18, .87), (2.2, .175, .06))
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.box("darkwood", (sx*.98, sy*.26, .42), (.1, .1, .84))
    g.box("darkwood", (0, .0, .22), (2.0, .55, .035))
    g.box("t_blue", (-.72, -.22, .97), (.12, .28, .13))
    g.box("steel", (-.72, -.42, .99), (.14, .06, .1))
    g.cyl("steel", (-.72, -.36, .93), (-.72, -.58, .93), .013, 7)
    g.cyl("steel", (-.82, -.56, .93), (-.62, -.56, .93), .009, 6)
    g.box("t_red", (.45, .05, 1.0), (.5, .24, .2))
    g.cyl("steel", (.3, .05, 1.14), (.6, .05, 1.14), .012, 6)
    for i in range(4):
        g.cyl("t_yellow" if i % 2 else "t_grey", (-.2+i*.13, .22, .9), (-.2+i*.13, .22, 1.03), .05, 12)
    g.collider((0, 0, .45), (2.2, .72, .9))


def build(g):
    fences(g)
    stone_walls(g)
    hay(g)
    yard(g)
    furniture(g)

"""Carts, lamps, water pump, café terrace, graveyard and ground pieces."""
from math import cos, pi, radians, sin, tau
from random import Random

import masonry as m


def wheel(g, x, y, z, r, spokes=12, axis="y", tilt=0.):
    """Spoked wooden cart wheel with an iron tyre, turning on Y."""
    n = 28

    def at(a, q, d):
        return x+q*cos(a), y+d+tilt*q*sin(a), z+q*sin(a)
    for lo, hi, w, mat in ((r-.09, r-.018, .07, "wood_dark"), (r-.018, r, .08, "iron")):
        for i in range(n):
            a, b = tau*i/n, tau*(i+1)/n
            g.face(mat, (at(a, hi, -w/2), at(a, hi, w/2), at(b, hi, w/2), at(b, hi, -w/2))[::-1])
            g.face(mat, (at(a, lo, -w/2), at(b, lo, -w/2), at(b, lo, w/2), at(a, lo, w/2))[::-1])
            g.face(mat, (at(a, lo, -w/2), at(a, hi, -w/2), at(b, hi, -w/2), at(b, lo, -w/2)))
            g.face(mat, (at(a, lo, w/2), at(b, lo, w/2), at(b, hi, w/2), at(a, hi, w/2)))
    for i in range(spokes):
        a = tau*(i+.5)/spokes
        m.beam(g, "wood_dark", at(a, .06, 0), at(a, r-.08, 0), .045, .045)
    g.cyl("wood_dark", at(0, 0, -.13), at(0, 0, .13), .09, 12)
    g.cyl("iron", at(0, 0, -.16), at(0, 0, .16), .045, 10)


def barrel(g, x, y, z, r=.29, h=.86, mat="wood", lie=None):
    """Bulged staves with iron hoops. lie is the yaw of a barrel on its side."""
    prof = [(0, .84), (.12, .92), (.3, .985), (.5, 1), (.7, .985), (.88, .92), (1, .84)]

    def at(t, q):
        if lie is None:
            return x, y, z+t*h
        a = radians(lie)
        return x+(t-.5)*h*cos(a), y+(t-.5)*h*sin(a), z+r
    for (a, p), (b, q) in zip(prof, prof[1:]):
        g.cyl(mat, at(a, 0), at(b, 0), r*p, 18, r*q)
    for t, q in ((.06, .895), (.27, .985), (.71, .99), (.92, .9)):
        g.cyl("iron", at(t-.025, 0), at(t+.025, 0), r*q+.006, 18)
    if lie is None:
        g.cyl("wood_dark", at(.965, 0), at(1.002, 0), r*.76, 18)


def carts(g):
    g.group = "Street"
    g.asset("FarmCart")
    for x in (-.95, 1.05):
        for s in (-1, 1):
            wheel(g, x, s*.86, .55 if x < 0 else .45, .55 if x < 0 else .45)
        g.box("wood_dark", (x, 0, .55 if x < 0 else .45), (.1, 1.6, .12))
        g.box("wood_dark", (x, 0, .7), (.14, 1.1, .3 if x < 0 else .45))
    for y in (-.45, .45):
        g.box("wood_dark", (0, y, .87), (3.1, .1, .12))
    m.boards(g, -1.6, 1.6, -.62, .62, .98, 5, solid=False)
    for s in (-1, 1):
        for x in (-1.5, -.5, .5, 1.5):
            m.beam(g, "wood_dark", (x, s*.62, .86), (x, s*.86, 1.55), .06, .06)
        for k in range(3):
            m.beam(g, "silt", (-1.65, s*(.68+.075*k), 1.1+.2*k), (1.65, s*(.68+.075*k), 1.1+.2*k), .025, .16)
    for k in range(3):
        g.box("silt", (-1.6-.02*k, 0, 1.1+.2*k), (.03, 1.32+.14*k, .16))
    m.beam(g, "wood_dark", (1.1, 0, .55), (3.4, 0, .18), .1, .1)
    g.box("wood_dark", (3.1, 0, .23), (.08, 1.1, .07), 4)
    g.collider((0, 0, .8), (3.3, 1.8, 1.6))
    g.asset("FarmCartHay")
    # Load for the farm cart, on the same pivot.
    r = Random(3)
    for x, y, z, q in ((-.7, 0, 1.2, .95), (.6, .1, 1.2, .95), (-.1, 0, 1.55, 1.0), (-.8, -.05, 1.6, .7), (.75, .05, 1.55, .72)):
        m.pillow(g, "straw", (x, y, z), (q, .78, .42), r.uniform(-9, 9), 12, 6, .75)
    wisps(g, r, 0, 0, 1.55, 1.55, .82, .42, 260)
    g.collider((0, 0, 1.75), (3.0, 1.6, .7))
    g.asset("HandCart")
    wheel(g, 0, -.52, .48, .48, 10)
    wheel(g, 0, .52, .48, .48, 10)
    g.cyl("iron", (0, -.6, .48), (0, .6, .48), .03, 8)
    m.boards(g, -.75, .8, -.4, .4, .68, 2, solid=False)
    for s in (-1, 1):
        m.beam(g, "wood_dark", (-.8, s*.34, .6), (1.75, s*.3, .62), .06, .08)
        g.box("silt", (0, s*.41, .82), (1.55, .03, .24))
        g.box("wood_dark", (-.7, s*.34, .3), (.06, .06, .6))
    g.box("silt", (-.76, 0, .82), (.03, .8, .24))
    g.cyl("wood", (1.68, -.34, .62), (1.68, .34, .62), .02, 7)
    g.collider((0, 0, .5), (1.7, 1.15, .95))
    g.asset("CartWreck")
    # Overturned: the bed stands on its side as chest-high cover.
    for i in range(6):
        g.box("silt" if i % 2 else "wood", (0, .05+.01*(i % 2), .12+i*.205), (2.9-.25*(i == 3), .045, .19), 1)
    for x in (-1.2, -.3, .7, 1.3):
        g.box("wood_dark", (x, .13, .62), (.08, .1, 1.25))
    for k in range(3):
        g.box("silt", (0, -.18-.2*k, .05+.01*k), (2.9, .17, .03), 1)
    for x in (-.9, .95):
        g.cyl("wood_dark", (x, .2, .6), (x, 1.1, .6), .05, 8)
    wheel(g, -.9, .55, .6, .5)
    wheel(g, .95, .55, .6, .44)
    g.collider((0, .1, .64), (2.95, .3, 1.28))
    g.collider((0, .5, .6), (2.6, .5, 1.0))


def wisps(g, r, x, y, z, a, b, c, count, mat="straw", size=.3):
    """Loose blades standing off a rounded shape."""
    for _ in range(count):
        t, h = r.uniform(0, tau), r.uniform(-.9, 1)
        q = max(0, 1-h*h)**.35
        p = m.Vector((x+a*q*cos(t), y+b*q*sin(t), z+c*h))
        d = m.Vector((cos(t)*.4+r.uniform(-1, 1), sin(t)*.4+r.uniform(-1, 1), r.uniform(-.5, .8))).normalized()*size*r.uniform(.4, 1)
        s = d.cross(m.Vector((r.uniform(-1, 1), r.uniform(-1, 1), 1))).normalized()*.011
        g.face(mat, (tuple(p-s), tuple(p+s), tuple(p+d)))
        g.face(mat, (tuple(p+s), tuple(p-s), tuple(p+d)))


def farmyard(g):
    g.group = "Street"
    r = Random(12)
    g.asset("HayStack")
    n, rows = 26, []
    for z, a in ((0, 1.45), (.5, 1.55), (1.0, 1.66), (1.35, 1.7), (1.5, 1.55), (1.9, 1.3), (2.35, .95), (2.8, .5), (3.05, .12)):
        rows.append([(a*r.uniform(.95, 1.05)*cos(tau*i/n), a*r.uniform(.95, 1.05)*sin(tau*i/n), z+(r.uniform(-.05, .05) if z else 0)) for i in range(n)])
    s = g.materials["straw"][2]
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            k = (i+1) % n
            uv = [(i*.4/s, j*.4/s), ((i+1)*.4/s, j*.4/s), ((i+1)*.4/s, (j+1)*.4/s), (i*.4/s, (j+1)*.4/s)]
            g.face("straw", (a[i], a[k], b[k]), uv[:3])
            g.face("straw", (a[i], b[k], b[i]), [uv[0], uv[2], uv[3]])
    g.face("straw", rows[-1])
    for z, a in ((.5, 1.55), (1.3, 1.7), (1.6, 1.5), (2.1, 1.15), (2.6, .75)):
        wisps(g, r, 0, 0, z, a, a, .3, 260)
    g.cyl("wood", (0, 0, 2.4), (.05, 0, 3.6), .04, 7)
    g.collider((0, 0, .9), (2.6, 2.6, 1.8))
    g.collider((0, 0, 2.2), (1.5, 1.5, .9))
    g.asset("HayBale")
    g.box("straw", (0, 0, .24), (1.0, .5, .47))
    for x in (-.24, .24):
        for y in (-.253, .253):
            g.box("jute", (x, y, .24), (.018, .008, .48))
        g.box("jute", (x, 0, .478), (.018, .51, .008))
    wisps(g, r, 0, 0, .24, .52, .28, .25, 120, size=.12)
    g.collider((0, 0, .24), (1.0, .5, .48))
    g.asset("HayBales")
    for x, y, z, yaw in ((-.52, 0, 0, 2), (.52, .02, 0, -2), (0, .56, 0, 3), (-.5, .03, .48, -5), (.45, .3, .48, 82), (-.1, .1, .96, 12)):
        g.box("straw", (x, y, z+.24), (1.0, .5, .47), yaw)
        a = radians(yaw)
        for t in (-.24, .24):
            g.box("jute", (x+t*cos(a), y+t*sin(a), z+.24), (.018, .512, .485), yaw)
        wisps(g, r, x, y, z+.24, .52, .3, .25, 60, size=.12)
    g.collider((0, 0, .24), (2.05, .55, .48))
    g.collider((0, .56, .24), (1.0, .5, .48))
    g.collider((-.05, .15, .72), (1.9, .7, .48))
    g.collider((-.1, .1, 1.2), (1.0, .55, .48))
    g.asset("Barrel")
    barrel(g, 0, 0, 0)
    g.collider((0, 0, .43), (.5, .5, .86))
    g.asset("BarrelStack")
    for i in range(3):
        barrel(g, -.6+i*.6, 0, 0, lie=90)
    for i in range(2):
        barrel(g, -.3+i*.6, .02, .52, lie=90)
    barrel(g, 1.35, .1, 0)
    for x in (-.95, .95):
        g.box("wood_dark", (x, 0, .07), (.12, .8, .14))
    g.collider((0, 0, .29), (1.8, .86, .58))
    g.collider((0, 0, .8), (1.2, .86, .56))
    g.collider((1.35, .1, .43), (.5, .5, .86))
    g.asset("MilkChurns")
    for x, y, tip in ((0, 0, 0), (.4, .1, 0), (.15, .42, 0)):
        for a, b, p, q in ((0, .04, .17, .18), (.04, .44, .165, .165), (.44, .56, .165, .1), (.56, .66, .1, .11), (.66, .71, .125, .125)):
            g.cyl("zinc", (x, y, a), (x, y, b), p, 16, q)
        for s in (-1, 1):
            g.tube("zinc", [(x+s*.12, y, .5), (x+s*.2, y, .54), (x+s*.17, y, .44)], .012, 5)
    g.collider((.18, .15, .35), (.75, .7, .7))
    g.asset("WoodPile")
    for row in range(6):
        for i in range(13):
            if row == 5 and r.random() < .4:
                continue
            q = r.uniform(.075, .1)
            x, z = -1.1+i*.183+.09*(row % 2), .1+row*.165
            y = r.uniform(-.03, .03)
            g.cyl("bark", (x, y-.26, z), (x, y+.26, z), q, 7)
            for s in (-1, 1):
                g.cyl("wood", (x, y+s*.26, z), (x, y+s*.264, z), q*.88, 7)
    for x in (-1.25, 1.35):
        g.box("wood_dark", (x, 0, .6), (.08, .08, 1.2))
    g.collider((.05, 0, .55), (2.6, .56, 1.1))
    g.asset("Ladder")
    for s in (-1, 1):
        g.box("wood", (s*.22, 0, 2), (.05, .07, 4))
    for i in range(13):
        g.cyl("wood", (-.22, 0, .25+i*.29), (.22, 0, .25+i*.29), .018, 6)
    g.asset("Wheel_Loose")
    wheel(g, 0, 0, .5, .5, tilt=0)
    g.collider((0, 0, .5), (.9, .14, 1))


def water(g):
    g.group = "Street"
    g.asset("VillagePump")
    # Square stone pump on a round step, with a trough.
    n = 20
    g.cyl("bluestone", (0, 0, 0), (0, 0, .16), 1.25, n)
    g.box("bluestone", (0, .3, 1.0), (.56, .56, 1.7))
    g.box("bluestone", (0, .3, .28), (.74, .74, .26))
    g.box("bluestone", (0, .3, 1.88), (.74, .74, .14))
    f = [(-.32, -.02), (.32, -.02), (.32, .62), (-.32, .62)]
    for i in range(4):
        a, b = f[i], f[(i+1) % 4]
        g.face("bluestone", ((*a, 1.95), (*b, 1.95), (0, .3, 2.4)))
    g.ball("bluestone", (0, .3, 2.44), (.1, .1, .1), 12)
    g.tube("iron", [(0, .04, 1.35), (0, -.3, 1.33), (0, -.36, 1.2)], .035, 10)
    g.tube("iron", [(.28, .3, 1.55), (.42, .3, 1.55), (.46, .1, 1.3), (.46, -.12, .72)], .022, 8)
    g.ball("iron", (.46, -.12, .7), (.04, .04, .05), 10)
    for x, y, w, d in ((0, -.72, .9, .08), (0, -.24, .9, .08), (-.41, -.48, .08, .40), (.41, -.48, .08, .40)):
        g.box("bluestone", (x, y, .36), (w, d, .42))
    g.box("canalwater", (0, -.48, .45), (.78, .44, .02))
    g.collider((0, 0, .08), (2.2, 2.2, .16))
    g.collider((0, .3, 1.1), (.7, .7, 2))
    g.collider((0, -.48, .36), (.92, .58, .44))
    g.asset("Well")
    r0, r1, n = .62, .86, 18
    for i in range(n):
        a, b = tau*i/n, tau*(i+1)/n
        p = [(cos(a), sin(a)), (cos(b), sin(b))]
        s = g.materials["fieldstone"][2]
        for q, k in ((r1, 1), (r0, -1)):
            pts = [(q*p[0][0], q*p[0][1], 0), (q*p[1][0], q*p[1][1], 0), (q*p[1][0], q*p[1][1], .9), (q*p[0][0], q*p[0][1], .9)]
            uv = [(i*.3/s, 0), ((i+1)*.3/s, 0), ((i+1)*.3/s, .9/s), (i*.3/s, .9/s)]
            g.face("fieldstone", pts[::k], uv[::k])
        top = [(q*x, q*y, .98) for q, (x, y) in ((r0-.03, p[0]), (r1+.05, p[0]), (r1+.05, p[1]), (r0-.03, p[1]))]
        low = [(x, y, .88) for x, y, _ in top]
        g.closed([("bluestone", top), ("bluestone", low[::-1])]+[("bluestone", (low[k-1], low[k], top[k], top[k-1])) for k in range(4)])
    g.cyl("black", (0, 0, .02), (0, 0, .04), r0, n)
    for s in (-1, 1):
        g.box("wood_dark", (s*.95, 0, 1.15), (.12, .12, 2.3))
    g.cyl("wood", (-.95, 0, 1.75), (1.08, 0, 1.75), .09, 10)
    g.tube("iron", [(1.05, 0, 1.75), (1.12, 0, 1.75), (1.12, .22, 1.62), (1.3, .22, 1.62)], .018, 6)
    g.cyl("jute", (.1, -.09, 1.75), (.1, -.09, 1.2), .012, 6)
    g.cyl("wood", (.1, -.09, .95), (.1, -.09, 1.2), .11, 12, .13)
    m.roof(g, 2.1, 1.7, 2.2, 42, "x", "pantile", over=.08, verge=.1, rafters=False, gutter=False, solid=False)
    g.collider((0, 0, .49), (1.6, 1.6, .98))
    g.asset("Trough")
    for y in (-.3, .3):
        g.box("bluestone", (0, y, .3), (1.8, .1, .56))
    for x in (-.85, .85):
        g.box("bluestone", (x, 0, .3), (.1, .5, .559))
    g.box("bluestone", (0, 0, .1), (1.7, .52, .2))
    g.box("canalwater", (0, 0, .44), (1.6, .5, .02))
    g.collider((0, 0, .29), (1.8, .7, .58))


def furniture(g):
    g.group = "Street"
    r = Random(41)
    g.asset("GasLamp")
    for a, b, p, q in ((0, .12, .2, .2), (.12, .55, .15, .11), (.55, .6, .14, .14), (.6, 3.2, .06, .042), (3.2, 3.26, .08, .08)):
        g.cyl("iron", (0, 0, a), (0, 0, b), p, 14, q)
    g.cyl("iron", (-.32, 0, 2.98), (.32, 0, 2.98), .018, 7)
    lo, hi = [(.12*x, .12*y, 3.3) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(.2*x, .2*y, 3.78) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        j = (i+1) % 4
        g.cyl("iron", lo[i], hi[i], .014, 5)
        g.cyl("iron", hi[i], hi[j], .016, 5)
        g.cyl("iron", lo[i], lo[j], .016, 5)
        if i != 1:
            g.face("glass", (lo[i], lo[j], hi[j], hi[i]))
            g.face("glass", (lo[i], hi[i], hi[j], lo[j]))
        a, b = [(x*1.2, y*1.2, z) for x, y, z in (hi[i], hi[j])]
        g.face("iron", (a, b, (0, 0, 4.0)))
        g.face("iron", (b, a, (0, 0, 3.97)))
    g.cyl("iron", (0, 0, 3.96), (0, 0, 4.14), .05, 8, .02)
    g.cyl("cream", (0, 0, 3.3), (0, 0, 3.55), .03, 8)
    g.collider((0, 0, .3), (.3, .3, .6))
    g.collider((0, 0, 2.1), (.14, .14, 3))
    g.asset("SignPost")
    g.cyl("cream_paint", (0, 0, 0), (0, 0, 2.7), .06, 10, .05)
    for i in range(3):
        g.cyl("black", (0, 0, .2+i*.9), (0, 0, .5+i*.9), .062, 10)
    for text, z, yaw, k in (("SLUIS", 2.45, 20, 1), ("KERK", 2.2, 105, 1), ("MOLEN", 1.95, -70, 1)):
        a = radians(yaw)
        f = m.Frame((0, 0, z), (cos(a), sin(a), 0))
        m.plate(g, f, [(.05, -.1), (.92, -.1), (1.05, 0), (.92, .1), (.05, .1)], (), .03, "cream_paint", n=.015)
        m.lettering(g, f, text, .5, -.05, .15, "black", .019, .004)
        back = m.Frame((0, 0, z), (-cos(a), -sin(a), 0))
        m.lettering(g, back, text, -.5, -.05, .15, "black", .019, .004)
    g.collider((0, 0, 1.35), (.14, .14, 2.7))
    g.asset("PosterColumn")
    g.cyl("bluestone", (0, 0, 0), (0, 0, .3), .72, 24)
    g.cyl("limeplaster", (0, 0, .3), (0, 0, 2.7), .62, 24)
    g.cyl("bottle", (0, 0, 2.7), (0, 0, 2.85), .76, 24)
    g.cyl("bottle", (0, 0, 2.85), (0, 0, 3.35), .7, 24, .12)
    g.ball("bottle", (0, 0, 3.42), (.12, .12, .14), 12)
    for a, z, w, h, mat in ((-90, 1.6, .7, 1.1, "cream"), (-20, 1.45, .6, .9, "ochre"), (50, 1.7, .75, 1.0, "red"), (130, 1.5, .8, 1.2, "cream"), (205, 1.75, .6, .8, "dovegrey")):
        n = 6
        for i in range(n):
            p, q = (radians(a)+w/.62*(t/n-.5) for t in (i, i+1))
            torn = r.uniform(0, .18) if i > 3 else 0
            g.face(mat, ((.626*cos(p), .626*sin(p), z-h/2+torn), (.626*cos(q), .626*sin(q), z-h/2+torn), (.626*cos(q), .626*sin(q), z+h/2), (.626*cos(p), .626*sin(p), z+h/2)))
        f = m.Frame((0, 0, z), (-sin(radians(a)), cos(radians(a)), 0))
        g.box("black", f.at(0, h*.25, .645), (w*.5, .012, .07), f.yaw)
        for k in range(3):
            g.box("black", f.at(0, -.05-k*.12, .645), (w*(.45-.1*(k % 2)), .012, .025), f.yaw)
    g.collider((0, 0, 1.6), (1.15, 1.15, 3.2))
    g.asset("TelegraphPole")
    g.cyl("wood_dark", (0, 0, -.5), (.04, 0, 7.2), .13, 10, .09)
    for z in (6.4, 6.9):
        g.box("wood_dark", (.03, 0, z), (1.5, .09, .1))
        for x in (-.65, -.3, .35, .7):
            g.cyl("iron", (x, 0, z+.05), (x, 0, z+.15), .012, 6)
            g.cyl("cream_paint", (x, 0, z+.13), (x, 0, z+.24), .04, 8, .028)
    g.collider((.02, 0, 3.6), (.26, .26, 7.2))
    g.asset("Bench")
    for x in (-.8, .8):
        g.box("iron", (x, 0, .22), (.05, .46, .05))
        for y in (-.2, .2):
            g.box("iron", (x, y, .22), (.05, .04, .44))
        m.beam(g, "iron", (x, .2, .42), (x, .3, .95), .05, .04)
    for y in (-.18, -.05, .08):
        g.box("silt", (0, y, .455), (1.9, .11, .035))
    for z, y in ((.62, .225), (.8, .26)):
        g.box("silt", (0, y, z), (1.9, .03, .12))
    g.collider((0, .02, .25), (1.9, .5, .5))
    g.collider((0, .26, .7), (1.9, .1, .5))
    g.asset("CafeTable")
    g.cyl("marble", (0, 0, .72), (0, 0, .75), .36, 24)
    g.cyl("iron", (0, 0, .08), (0, 0, .72), .025, 8)
    for k in range(3):
        a = tau*k/3
        g.tube("iron", [(0, 0, .16), (.18*cos(a), .18*sin(a), .1), (.28*cos(a), .28*sin(a), 0)], .016, 6)
    g.cyl("bottle", (.1, .05, .75), (.1, .05, .95), .034, 10)
    g.cyl("bottle", (.1, .05, .95), (.1, .05, 1.05), .034, 10, .012)
    g.collider((0, 0, .37), (.6, .6, .75))
    g.asset("Chair")
    chair(g, 0, 0, 0)
    g.collider((0, 0, .24), (.42, .42, .48))
    g.asset("ChairFallen")
    chair(g, 0, 0, 0, True)
    g.asset("Table")
    for k in range(5):
        g.box("silt" if k % 2 else "wood", (0, -.32+k*.16, .75), (1.7, .152, .04))
    for x in (-.74, .74):
        for y in (-.32, .32):
            g.box("wood_dark", (x, y, .365), (.08, .08, .73))
        g.box("wood_dark", (x, 0, .67), (.05, .6, .1))
    for y in (-.32, .32):
        g.box("wood_dark", (0, y, .67), (1.45, .04, .1))
    g.collider((0, 0, .38), (1.7, .8, .77))
    g.asset("Stove")
    g.box("iron", (0, 0, .5), (.7, .52, .66))
    g.box("iron", (0, 0, .85), (.8, .6, .05))
    for x in (-.27, .27):
        for y in (-.18, .18):
            g.cyl("iron", (x, y, 0), (x, y, .2), .025, 7)
        g.box("black", (x*.6, -.263, .52), (.26, .012, .34))
        g.box("brass", (x*.6, -.28, .7), (.18, .03, .02))
    for x in (-.18, .18):
        g.cyl("black", (x, 0, .876), (x, 0, .885), .12, 16)
    g.tube("iron", [(0, .16, .87), (0, .16, 2.4), (0, .5, 2.55)], .07, 12)
    g.collider((0, 0, .44), (.8, .6, .88))
    g.asset("Cupboard")
    g.box("wood_dark", (0, 0, 1.0), (1.2, .5, 1.86))
    g.box("wood", (0, 0, 1.97), (1.3, .58, .08))
    g.box("wood", (0, 0, .06), (1.26, .54, .12))
    for s in (-1, 1):
        g.box("wood", (s*.29, -.256, 1.0), (.55, .02, 1.7))
        for z in (.6, 1.4):
            g.box("wood_dark", (s*.29, -.27, z), (.38, .015, .62))
        g.ball("brass", (s*.05, -.285, 1.05), (.018, .018, .018), 8)
    g.collider((0, 0, 1), (1.3, .56, 2))
    g.asset("Bed")
    for x, h in ((-1, 1.1), (1, .75)):
        for y in (-.42, .42):
            g.cyl("iron", (x, y, 0), (x, y, h), .022, 8)
            g.ball("brass", (x, y, h), (.035, .035, .035), 8)
        g.cyl("iron", (x, -.42, h-.08), (x, .42, h-.08), .018, 7)
        for k in range(5):
            g.cyl("iron", (x, -.3+k*.15, .35), (x, -.3+k*.15, h-.08), .009, 5)
    for y in (-.42, .42):
        g.box("iron", (0, y, .34), (2, .03, .05))
    m.pillow(g, "cream", (0, 0, .46), (.98, .42, .12), 0, 14, 6, .35)
    m.pillow(g, "jute_dark", (.25, 0, .52), (.72, .46, .09), 0, 14, 6, .3)
    m.pillow(g, "cream", (-.72, 0, .62), (.2, .33, .08), 0, 12, 6, .5)
    g.collider((0, 0, .32), (2, .9, .64))
    g.asset("Bicycle")
    for x in (-.53, .53):
        ring = [(x+.33*cos(tau*i/24), 0, .345+.33*sin(tau*i/24)) for i in range(25)]
        g.tube("black", ring, .017, 6)
        for i in range(14):
            a = tau*i/14
            g.cyl("zinc", (x, .02*(-1)**i, .345), (x+.31*cos(a), 0, .345+.31*sin(a)), .0025, 3)
        g.cyl("zinc", (x, -.05, .345), (x, .05, .345), .02, 8)
    head, seat, crank, rear, front = (.36, 0, .86), (-.16, 0, .82), (-.06, 0, .3), (-.53, 0, .345), (.53, 0, .345)
    for a, b in ((head, seat), ((.39, 0, .7), crank), (seat, crank), (rear, crank), (rear, seat), (head, (.42, 0, .62)), ((.42, 0, .62), front)):
        g.cyl("black", a, b, .016, 8)
    g.cyl("zinc", seat, (-.19, 0, .96), .013, 8)
    m.pillow(g, "wood_dark", (-.2, 0, .985), (.13, .08, .035), 0, 10, 4, .8)
    g.tube("zinc", [(.35, 0, .86), (.33, 0, 1.02), (.3, -.16, 1.06), (.14, -.25, 1.02)], .012, 7)
    g.tube("zinc", [(.33, 0, 1.02), (.3, .16, 1.06), (.14, .25, 1.02)], .012, 7)
    g.cyl("iron", (-.06, -.03, .3), (-.06, -.04, .3), .09, 16)
    for s in (-1, 1):
        g.cyl("zinc", (-.06, s*.06, .3), (-.06+s*.12, s*.07, .3-s*.11), .01, 6)
        g.box("black", (-.06+s*.12, s*.12, .3-s*.11), (.08, .09, .02))
    g.box("iron", (-.56, 0, .72), (.36, .14, .012))


def chair(g, x, y, yaw, fallen=False):
    def at(u, v, w):
        return (u, w-.22, .2-v) if fallen else (u, v, w)

    def bar(mat, a, b, w=.04, h=.04):
        m.beam(g, mat, at(*a), at(*b), w, h)
    for u in (-.18, .18):
        bar("wood_dark", (u, -.18, 0), (u, -.18, .45))
        bar("wood_dark", (u, .18, 0), (u, .24, .92))
        bar("wood_dark", (u, -.18, .22), (u, .19, .22), .025, .025)
    for w in (.55, .72, .88):
        bar("wood_dark", (-.18, .2+(w-.45)*.09, w), (.18, .2+(w-.45)*.09, w), .02, .07)
    for k in range(5):
        bar("silt", (-.21, -.17+k*.085, .46), (.21, -.17+k*.085, .46), .08, .03)
    bar("wood_dark", (-.18, -.18, .3), (.18, -.18, .3), .025, .025)


def graves(g):
    g.group = "Church"
    g.asset("Grave_Round")
    f = m.Frame((0, -.07, 0), (1, 0, 0))
    m.plate(g, f, m.arched(0, 0, .62, 1.05), (), .14, "bluestone")
    m.plate(g, f, m.arched(0, .3, .44, .62), (), .012, "marble", n=.012)
    g.box("bluestone", (0, 0, .06), (.8, .3, .12))
    for k in range(4):
        g.box("wire", (0, -.086, .72-k*.09), (.28-.06*(k % 2), .006, .02))
    g.collider((0, 0, .52), (.64, .2, 1.04))
    g.asset("Grave_Cross")
    g.box("bluestone", (0, 0, .15), (.7, .4, .3))
    g.box("bluestone", (0, 0, .36), (.5, .3, .14))
    g.box("bluestone", (0, 0, .95), (.16, .14, 1.1))
    g.box("bluestone", (0, 0, 1.15), (.62, .138, .16))
    g.collider((0, 0, .75), (.5, .3, 1.5))
    g.asset("Grave_Leaning")
    f = m.Frame((0, 0, -.05), (.995, 0, .1), (-.1, .12, .99))
    m.plate(g, f, m.arched(0, 0, .56, .95, .14), (), .12, "fieldstone")
    g.collider((0, .05, .42), (.6, .24, .85))
    g.asset("Grave_Tomb")
    g.box("bluestone", (0, 0, .1), (1.2, 2.2, .2))
    g.box("fieldstone", (0, 0, .5), (.95, 1.9, .62))
    g.box("bluestone", (0, 0, .87), (1.14, 2.12, .13))
    g.box("bluestone", (0, .1, .945), (.12, 1.2, .03))
    g.box("bluestone", (0, .4, .945), (.55, .12, .029))
    g.collider((0, 0, .47), (1.16, 2.16, .94))


def ground(g):
    """Flat pieces on a 4 m grid."""
    g.group = "Ground"

    def tile(name, mat, w, d, z=0.):
        g.asset(name)
        nx, ny = max(1, round(w/4)), max(1, round(d/4))
        for i in range(nx):
            for j in range(ny):
                a, b, c, e = -w/2+w*i/nx, -w/2+w*(i+1)/nx, -d/2+d*j/ny, -d/2+d*(j+1)/ny
                g.face(mat, ((a, c, z), (b, c, z), (b, e, z), (a, e, z)))
        g.collider((0, 0, z-.25), (w, d, .5))
    tile("Ground_Setts8m", "setts", 8, 8)
    tile("Ground_Setts4m", "setts", 4, 4)
    tile("Ground_Grass8m", "turf", 8, 8)
    tile("Ground_Mud8m", "mud", 8, 8)
    g.asset("Pavement")
    # 4 m of raised brick walk with a stone kerb on the -Y side.
    g.box("terracotta_floor", (0, .1, .04), (4, 1.4, .12))
    for i in range(4):
        g.box("bluestone", (-1.5+i, -.7, .03), (.988, .2, .16))
    g.collider((0, 0, 0), (4, 1.6, .2))
    g.asset("PavementCorner")
    n = 10
    for i in range(n):
        a, b = pi/2*i/n, pi/2*(i+1)/n
        g.face("terracotta_floor", ((0, 0, .1), (1.4*cos(a), 1.4*sin(a), .1), (1.4*cos(b), 1.4*sin(b), .1)))
        q = [(p*cos(t), p*sin(t)) for p, t in ((1.4, a), (1.6, a), (1.6, b), (1.4, b))]
        g.closed([("bluestone", [(*p, .11) for p in q]), ("bluestone", [(*p, -.05) for p in q[::-1]])]
                 + [("bluestone", ((*q[k-1], -.05), (*q[k], -.05), (*q[k], .11), (*q[k-1], .11))) for k in range(4)])
    g.face("bluestone", ((0, 0, -.05), (1.4, 0, -.05), (1.4, 0, .1), (0, 0, .1)))
    g.face("bluestone", ((0, 1.4, -.05), (0, 0, -.05), (0, 0, .1), (0, 1.4, .1)))
    g.collider((.6, .6, 0), (1.2, 1.2, .2))
    g.asset("DirtTrack")
    # 8 m of cart track, wheel ruts and grass in the middle.
    r = Random(3)
    prof = [(-1.7, .0), (-1.25, .05), (-.95, .015), (-.7, .012), (-.45, .07), (0, .1), (.45, .07), (.7, .012), (.95, .015), (1.25, .05), (1.7, 0)]
    rows = [[(x+.04*sin(j), -4+j*.5, z*r.uniform(.8, 1.2) if 0 < j < 16 else z) for x, z in prof] for j in range(17)]
    for a, b in zip(rows, rows[1:]):
        for k in range(10):
            g.face("turf" if k in (4, 5) else "mud", (a[k], a[k+1], b[k+1], b[k]))


def build(g):
    carts(g)
    farmyard(g)
    water(g)
    furniture(g)
    graves(g)
    ground(g)

"""Field works and rubble. Sandbags at 1.05 m can be shot over standing and give full cover crouched."""
from math import cos, pi, radians, sin, tau
from random import Random

import masonry as m
from houses import heap


def course(g, r, path, z, k, mat=("jute", "jute", "jute_dark"), skip=0.):
    """One layer of sacks laid along a list of points."""
    lengths = [((c-a)**2+(d-b)**2)**.5 for (a, b), (c, d) in zip(path, path[1:])]
    total = sum(lengths)
    n = max(1, round(total/.56))
    for i in range(n):
        s = total*(i+.5+(.5 if k % 2 else 0))/n
        if s > total or r.random() < skip:
            continue
        for (a, b), (c, d), q in zip(path, path[1:], lengths):
            if s <= q:
                x, y = a+(c-a)*s/q, b+(d-b)*s/q
                yaw = m.degrees(m.atan2(d-b, c-a))
                break
            s -= q
        m.pillow(g, r.choice(mat), (x+r.uniform(-.02, .02), y+r.uniform(-.025, .025), z+.085+r.uniform(-.006, .012)),
                 (.31, .19+r.uniform(-.01, .015), .105), yaw+r.uniform(-5, 5), 12, 6, .62, r.uniform(-.05, .05))


def bags(g, name, path, layers, seed, ragged=0., thick=2):
    g.group = "Defences"
    g.asset(name)
    r = Random(seed)
    for k in range(layers):
        for row in range(thick if k < layers-1 else 1):
            off = (row-(thick-1)/2)*.34 if thick > 1 and k < layers-1 else 0
            moved = []
            for i, (x, y) in enumerate(path):
                a, b = path[max(0, i-1)], path[min(len(path)-1, i+1)]
                u, v = b[0]-a[0], b[1]-a[1]
                q = (u*u+v*v)**.5
                moved.append((x-v/q*off, y+u/q*off))
            course(g, r, moved, k*.172, k+row, skip=ragged if k > layers-3 else 0)
    top = (layers-.5)*.172+.1
    for (a, b), (c, d) in zip(path, path[1:]):
        q = ((c-a)**2+(d-b)**2)**.5
        g.collider(((a+c)/2, (b+d)/2, top/2), (q+.1, .68, top), m.degrees(m.atan2(d-b, c-a)))


def sandbags(g):
    bags(g, "Sandbags_Wall2m", [(-1, 0), (1, 0)], 6, 1)
    bags(g, "Sandbags_Wall4m", [(-2, 0), (2, 0)], 6, 2)
    bags(g, "Sandbags_Low", [(-1, 0), (1, 0)], 3, 3)
    bags(g, "Sandbags_Torn", [(-1.5, 0), (1.5, 0)], 6, 4, .45)
    bags(g, "Sandbags_Corner", [(-1.4, 0), (-.15, 0), (0, .15), (0, 1.4)], 6, 5)
    arc = [(1.7*cos(pi*(.0+i/8)), -1.7*sin(pi*(i/8))) for i in range(9)]
    bags(g, "Sandbags_Nest", arc, 6, 6)
    r = Random(9)
    g.asset("Sandbags_Loose")
    for x, y, yaw in ((0, 0, 10), (.62, .2, -35), (-.5, .35, 70), (.1, .52, 100)):
        m.pillow(g, "jute", (x, y, .085), (.31, .19, .1), yaw, 12, 6, .62)
    m.pillow(g, "jute_dark", (.15, .22, .25), (.31, .19, .1), 40, 12, 6, .62)
    # A split sack with its sand.
    n = 14
    ring = [(.95+.34*cos(tau*i/n)*r.uniform(.8, 1.2), -.35+.26*sin(tau*i/n)*r.uniform(.8, 1.2), .004) for i in range(n)]
    for i in range(n):
        g.face("sand", (ring[i-1], ring[i], (.95, -.35, .11)))


def obstacles(g):
    g.group = "Defences"
    g.asset("Hedgehog")
    # Three crossed steel angles.
    for a in range(3):
        t = tau*a/3
        d = m.Vector((cos(t)*.72, sin(t)*.72, .69)).normalized()
        c = m.Vector((0, 0, .62))
        p, q = c-d*.92, c+d*.92
        m.beam(g, "burnt", p, q, .15, .022)
        side = d.cross(m.Vector((0, 0, 1))).normalized()*.065
        m.beam(g, "burnt", p+side, q+side, .022, .15)
        m.beam(g, "burnt", p-side, q-side, .022, .15)
    g.box("burnt", (0, 0, .62), (.3, .3, .24), 20)
    g.collider((0, 0, .6), (.9, .9, 1.2))

    g.asset("BarbedWire")
    r = Random(4)
    for x in (-1.9, 0, 1.9):
        for s in (-1, 1):
            m.beam(g, "wood_dark", (x, -.42*s, 0), (x, .3*s, 1.05), .07, .07)
    m.beam(g, "wood_dark", (-2, 0, .62), (2, 0, .62), .06, .06)
    for coil in range(2):
        pts = []
        for i in range(23*12+1):
            t = i/12
            q = .46+.05*sin(t*1.7+coil)
            pts.append((-2+4*t/23, q*cos(tau*t+coil*2)+.04*sin(t), .5+q*sin(tau*t+coil*2)))
        g.tube("rust" if coil else "iron", pts, .0055, 4)
        for i in range(0, len(pts), 5):
            x, y, z = pts[i]
            for k in range(2):
                a = r.uniform(0, tau)
                g.cyl("iron", (x-.022, y-.022*cos(a), z-.022*sin(a)), (x+.022, y+.022*cos(a), z+.022*sin(a)), .003, 3)
    g.collider((0, 0, .5), (4, .8, 1))

    g.asset("WireFence")
    for i, x in enumerate((-2, 0, 2)):
        g.cyl("wood_dark", (x, 0, -.3), (x+.05*(i-1), .03, 1.4), .055, 7, .045)
    for z in (.3, .65, 1.0, 1.32):
        pts = [(-2+4*i/10, .06*(z > .6), z-.05*sin(pi*((i/5) % 1))) for i in range(11)]
        g.tube("iron", pts, .006, 4)
        for i in range(24):
            x = -1.95+i*.165
            g.cyl("iron", (x-.02, .06*(z > .6)-.02, z-.03), (x+.02, .06*(z > .6)+.02, z+.01), .003, 3)
    g.collider((0, 0, .7), (4, .1, 1.4))

    g.asset("LogBarrier")
    for i, (y, z, q) in enumerate(((-.36, .19, .19), (0, .2, .2), (.37, .18, .18), (-.17, .51, .18), (.2, .52, .19), (0, .83, .17))):
        g.cyl("bark", (-1.9+.1*(i % 3), y, z), (1.85+.08*(i % 2), y+.02, z), q, 14, q*.92)
        for x in (-1.9+.1*(i % 3), 1.85+.08*(i % 2)):
            s = -1 if x < 0 else 1
            g.cyl("wood", (x, y+(.02 if s > 0 else 0), z), (x+s*.012, y+(.02 if s > 0 else 0), z), q*(.86 if s < 0 else .8), 14)
    for x in (-1.4, 1.4):
        for y in (-.62, .62):
            g.cyl("wood_dark", (x, y*1.0, -.1), (x, y*.72, 1.3), .06, 8, .05)
    g.collider((0, 0, .5), (3.9, 1.0, 1.0))

    g.asset("RoadBlock")
    for x in (-1.6, 1.6):
        m.beam(g, "wood_dark", (x, -.45, 0), (x, .02, 1.12), .1, .1)
        m.beam(g, "wood_dark", (x, .45, 0), (x, -.02, 1.12), .1, .1)
    for k in range(9):
        g.box("cream_paint" if k % 2 else "oxblood", (-1.96+k*.49, 0, 1.0), (.488, .09, .17))
    g.collider((0, 0, .58), (4.3, .4, 1.16))


def crate(g, x, y, z, yaw=0, size=(.92, .42, .34), text=True):
    """Slatted ammunition case with rope handles and battens."""
    w, d, h = size
    a = radians(yaw)
    f = m.Frame((x, y, z), (cos(a), sin(a), 0), (0, 0, 1))
    # n of this frame points to the front.

    def b(mat, u, n, v, s):
        g.box(mat, f.at(u, v, n), s, yaw)
    b("silt", 0, 0, h/2, (w-.03, d-.03, h-.03))
    for s in (-1, 1):
        for k in range(2):
            b("army", 0, s*(d/2-.01), h*(.27+.46*k), (w, .02, h*.44))
        b("army", s*(w/2-.01), 0, h/2, (.02, d, h-.02))
        for q in (-1, 1):
            b("wood", q*w*.36, s*(d/2+.01), h/2, (.07, .02, h))
        b("jute", s*(w/2+.03), 0, h*.66, (.03, d*.4, .03))
    for k in range(3):
        b("army", 0, (k-1)*d/3, h, (w+.01, d/3-.01, .02))
    if text:
        m.lettering(g, f, "7 92", 0, h*.42, .13, "cream_paint", d/2+.004, .004)


def stores(g):
    g.group = "Defences"
    g.asset("AmmoCrate")
    crate(g, 0, 0, 0)
    g.collider((0, 0, .18), (.94, .46, .36))
    g.asset("AmmoStack")
    for x, y, z, yaw in ((-.5, 0, 0, 2), (.5, .03, 0, -3), (-.45, .02, .355, -4), (.48, 0, .355, 3), (0, .02, .71, 8), (.1, .62, 0, 95)):
        crate(g, x, y, z, yaw)
    g.collider((0, 0, .355), (2, .5, .71))
    g.collider((0, .02, .88), (.96, .5, .35))
    g.collider((.1, .62, .18), (.5, .96, .36))
    g.asset("WoodCrate")
    for s in (-1, 1):
        for k in range(5):
            z = .1+k*.2
            g.box("silt" if k % 2 else "wood", (0, s*.48, z), (1.0, .03, .185))
            g.box("wood" if k % 2 else "silt", (s*.48, 0, z), (.03, .94, .185))
            g.box("wood", (-.4+k*.2, 0, .985), (.185, .98, .03))
        for q in (-1, 1):
            g.box("wood_dark", (s*.45, q*.505, .5), (.09, .025, 1))
            g.box("wood_dark", (q*.505, s*.45, .5), (.025, .09, 1))
        m.beam(g, "wood_dark", (-.4, s*.505, .06), (.4, s*.505, .94), .09, .024)
        m.beam(g, "wood_dark", (s*.505, -.4, .06), (s*.505, .4, .94), .024, .09)
    g.collider((0, 0, .5), (1.03, 1.03, 1))
    g.asset("CrateStack")
    for x, y, z, yaw, s in ((-.55, 0, 0, 4, 1), (.56, .06, 0, -6, 1), (-.1, .02, .82, 14, .9), (.4, -.95, 0, 25, .8)):
        a = radians(yaw)
        w = 1.02*s
        g.box("silt", (x, y, z+.41*s), (w-.05, w-.05, .8*s), yaw)
        for k in range(4):
            for t in range(4):
                b = a+t*pi/2
                g.box("wood" if (k+t) % 2 else "silt", (x+sin(b)*w*.49, y-cos(b)*w*.49, z+(.1+.2*k)*s), (w, .03, .185*s), m.degrees(b))
        for t in range(4):
            b = a+t*pi/2
            for q in (-1, 1):
                g.box("wood_dark", (x+sin(b)*w*.51+cos(b)*q*w*.45, y-cos(b)*w*.51+sin(b)*q*w*.45, z+.41*s), (.08, .025, .82*s), m.degrees(b))
        for k in range(5):
            u = (-.4+.2*k)*w
            g.box("wood", (x+cos(a)*u, y+sin(a)*u, z+.815*s), (.19*w, w, .025), yaw)
        g.collider((x, y, z+.41*s), (w, w, .83*s), yaw)
    g.asset("JerryCans")
    for x, y, yaw, lie in ((0, 0, 6, 0), (.22, .03, -4, 0), (.55, -.25, 40, 1)):
        a = radians(yaw)
        if lie:
            g.box("army", (x, y, .085), (.46, .34, .16), yaw)
            continue
        g.box("army", (x, y, .22), (.165, .34, .44), yaw)
        for s in (-1, 1):
            u = m.Vector((cos(a), sin(a), 0))*(s*.084)
            v = m.Vector((-sin(a), cos(a), 0))
            for p, q in (((-.12, .06), (.12, .38)), ((.12, .06), (-.12, .38))):
                m.beam(g, "army", m.Vector((x, y, p[1]))+u+v*p[0], m.Vector((x, y, q[1]))+u+v*q[0], .03, .02)
        for t in (-.04, 0, .04):
            g.box("army", (x+cos(a)*t, y+sin(a)*t, .485), (.018, .2, .025), yaw)
        for t in (-.09, .09):
            g.box("army", (x-sin(a)*t, y+cos(a)*t, .455), (.11, .02, .06), yaw)
        g.cyl("iron", (x+sin(a)*.13, y-cos(a)*.13, .43), (x+sin(a)*.15, y-cos(a)*.15, .5), .034, 9)
    g.collider((.1, 0, .24), (.42, .36, .48))


def rubble(g):
    g.group = "Rubble"
    r = Random(31)
    g.asset("Rubble_Small")
    heap(g, r, 0, 0, .95, .38, 45)
    g.asset("Rubble_Large")
    heap(g, r, 0, 0, 2.3, 1.05, 170)
    for a, b in (((-1.8, -.7, .2), (.9, .4, 1.55)), ((-.3, 1.8, .15), (1.7, -.6, .9)), ((.9, 1.5, .1), (-1.9, 1.0, .55))):
        m.beam(g, "wood_dark", a, b, .12, .16)
    for i in range(14):
        a = r.uniform(0, tau)
        q = r.uniform(.8, 2.1)
        g.box("pantile", (q*cos(a), q*sin(a), 1.05*(1-q/2.4)+.08), (.24, .34, .02), r.uniform(0, 180))
    g.asset("Rubble_Bricks")
    m.loose_bricks(g, r, 0, 0, 1.6, 70)
    for _ in range(26):
        m.chunk(g, r, r.choice(("redbrick", "cement", "rubblemix")), r.gauss(0, .7), r.gauss(0, .7), .02, r.uniform(.04, .12))
    g.asset("Rubble_WallSlab")
    # Fallen piece of facade, still bonded, with a window gap.
    out, kept = m.broken_top(2.8, [(-1.4, 1.2), (-.4, 2.0), (.7, 1.7), (1.4, .8)], 8, ())
    f = m.Frame((0, 0, .32), (1, 0, 0), (.0, .94, .34))
    m.plate(g, f, [(x, y-.7) for x, y in out], [m.rect(-.2, -.1, .7, .8)], .3, "redbrick", "limeplaster", "redbrick")
    m.loose_bricks(g, r, 0, -.2, 1.9, 40)
    g.collider((0, .1, .25), (2.6, 1.7, .5))
    g.asset("Crater")
    # Shallow bowl with a raised lip. Place on open ground.
    n, rows = 26, []
    for q, z in ((0, -.02), (.5, .0), (.95, .14), (1.3, .4), (1.6, .32), (2.1, .05), (2.6, -.02)):
        rows.append([(q*cos(tau*i/n)*r.uniform(.93, 1.07), q*sin(tau*i/n)*r.uniform(.93, 1.07), z*r.uniform(.75, 1.25)) for i in range(n)] if q else [(0, 0, z)]*n)
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            g.face("mud", (a[i-1], b[i-1], b[i]))
            g.face("mud", (a[i-1], b[i], a[i]))
    for _ in range(60):
        a, q = r.uniform(0, tau), r.uniform(.8, 2.7)
        m.chunk(g, r, r.choice(("mud", "bluestone", "mud")), q*cos(a), q*sin(a), .12 if q < 1.9 else .02, r.uniform(.03, .13))


def truck(g):
    """Burnt-out open lorry of no particular make: cover for two."""
    g.group = "Defences"
    g.asset("BurntLorry")
    r = Random(5)
    for y in (-.42, .42):
        m.beam(g, "burnt", (-2.9, y, .72), (2.7, y, .72), .09, .17)
    for x in (-2.6, -1.2, .4, 1.8):
        g.box("burnt", (x, 0, .7), (.1, .9, .12))
    for x, tyre in ((2.0, True), (-1.7, False)):
        h = .42 if tyre else .3
        g.cyl("iron", (x, -.86, h), (x, .86, h), .06, 8)
        g.box("burnt", (x, 0, (h+.7)/2), (.16, .9, .7-h))
        for s in (-1, 1):
            g.cyl("burnt", (x, s*.78, h), (x, s*.96, h), .3, 18)
            g.cyl("black", (x, s*.955, h), (x, s*.965, h), .2, 14)
            for k in range(6):
                g.cyl("burnt", (x+.12*cos(k), s*.96, h+.12*sin(k)), (x+.12*cos(k), s*.985, h+.12*sin(k)), .02, 6)
            if tyre and s < 0:
                for k in range(18):
                    if k in (3, 4, 5, 6):
                        continue
                    a = tau*k/18
                    g.box("black", (x+.38*cos(a), s*.87, h+.38*sin(a)), (.15, .2, .13), 0)
    # Bonnet, radiator and engine.
    for s in (-1, 1):
        g.box("burnt", (2.35, s*.42, 1.18), (1.25, .03, .5))
        pts = [(2.6, s*.98, .86), (1.42, s*.98, .8), (1.42, s*.5, .8), (2.6, s*.5, .86)]
        for k in range(8):
            a, b = pi*k/8, pi*(k+1)/8
            q = [(2.0+.6*cos(t), y, .46+.5*sin(t)) for t, y in ((a, s*.6), (b, s*.6), (b, s*1.02), (a, s*1.02))]
            g.face("burnt", q)
            g.face("burnt", q[::-1])
    g.box("burnt", (2.38, 0, 1.44), (1.2, .5, .03), 2)
    g.box("iron", (2.3, 0, 1.0), (.8, .34, .42))
    g.box("burnt", (3.0, 0, 1.12), (.08, .82, .72))
    for k in range(9):
        g.box("black", (3.045, -.32+k*.08, 1.12), (.02, .04, .6))
    for s in (-1, 1):
        g.cyl("burnt", (2.95, s*.62, 1.12), (3.12, s*.62, 1.12), .06, 14, .13)
    g.box("burnt", (3.2, 0, .68), (.1, 1.9, .18))
    # Cab shell.
    g.box("burnt", (1.68, 0, 1.2), (.06, 1.7, .9))
    for s in (-1, 1):
        g.box("burnt", (1.1, s*.84, 1.12), (1.1, .04, .75))
        m.beam(g, "burnt", (1.66, s*.84, 1.6), (1.45, s*.8, 2.2), .06, .06)
        m.beam(g, "burnt", (.55, s*.84, .8), (.55, s*.8, 2.2), .06, .06)
    g.box("burnt", (.53, 0, 1.35), (.04, 1.7, 1.3))
    g.box("burnt", (1.0, 0, 2.22), (1.0, 1.7, .04), 1)
    g.box("iron", (1.0, 0, 1.05), (.5, 1.4, .1))
    ring = [(1.42+.05*sin(tau*i/16), -.4+.19*cos(tau*i/16), 1.52+.19*sin(tau*i/16)) for i in range(17)]
    g.tube("iron", ring, .013, 6)
    m.beam(g, "iron", (1.42, -.4, 1.52), (1.66, -.4, 1.2), .03, .03)
    # Load bed with charred boards and bare hoops.
    for i in range(9):
        if i in (5,):
            continue
        g.box("wood_dark" if i % 3 else "black", (-1.3+r.uniform(-.06, .06), -.88+i*.22, .87), (3.3+r.uniform(-.2, .1), .2, .05))
    for s in (-1, 1):
        for x in (-2.85, -1.9, -.9, .2):
            g.box("burnt", (x, s*1.0, 1.2), (.06, .05, .7))
        for k in range(3):
            if s > 0 and k == 2:
                continue
            g.box("wood_dark", (-1.3, s*.97, 1.0+k*.2), (3.2-(k == 1)*.7, .03, .17))
    for x in (-2.8, -1.3, .15):
        pts = [(x+.1*(x > 0), 1.0*cos(pi*i/12), 1.5+1.0*sin(pi*i/12)**.7) for i in range(13)]
        g.tube("burnt", pts if x != -1.3 else pts[:8], .022, 6)
    g.collider((2.35, 0, .9), (1.5, 1.9, 1.15))
    g.collider((1.1, 0, 1.15), (1.2, 1.75, 1.7))
    g.collider((-1.3, 0, .85), (3.4, 2.05, .3))
    for s in (-1, 1):
        g.collider((-1.3, s*.99, 1.25), (3.3, .1, .65))


def walls(g):
    """Garden and boundary walls in 4 m steps, 2 m high unless noted."""
    g.group = "Walls"

    def wall(name, out, holes=(), skin="redbrick", cap=()):
        g.asset(name)
        f = m.Side(g, (0, -.15), (1, 0), 4, .3)
        f.wall(out, holes, skin, skin, "redbrick")
        for a, b, z in cap:
            n = max(1, round((b-a)/.5))
            for i in range(n):
                f.box("bluestone", a+(b-a)*(i+.5)/n, -.15, z+.04, (b-a)/n-.012, .42, .09)
        return f
    box = [(-2, 0), (2, 0), (2, 2), (-2, 2)]
    for skin, tag in (("redbrick", ""), ("whitebrick", "White")):
        f = wall("GardenWall"+tag, box, (), skin, [(-2, 2, 2)])
        for s in (-1, 1):
            f.box(skin, s*1.86, -.15, 1.02, .26, .38, 2.02)
        wall("GardenWall"+tag+"_Hole", box, [m.shellhole(.2, 1.0, 1.5, 1.5, 5)], skin, [(-2, 2, 2)])
        out, _ = m.broken_top(4, [(-2, 2), (-.9, 2), (-.2, 1.5), (.5, .8), (1.3, .5), (2, .2)], 6, ())
        wall("GardenWall"+tag+"_End", out, (), skin, [(-2, -.95, 2)])
        r = Random(4)
        m.loose_bricks(g, r, 1.1, -.5, 1.0, 26)
        m.loose_bricks(g, r, 1.1, .5, 1.0, 26)
        out, _ = m.broken_top(4, [(-2, 2), (-1.4, 1.9), (-.8, 1.0), (.4, .7), (1.2, 1.2), (1.7, 2), (2, 2)], 7, ())
        wall("GardenWall"+tag+"_Dip", out, (), skin, ())
        m.loose_bricks(g, r, 0, .5, 1.1, 30)
        m.loose_bricks(g, r, 0, -.55, 1.1, 24)
    wall("LowWall", [(-2, 0), (2, 0), (2, 1), (-2, 1)], (), "redbrick", [(-2, 2, 1)])
    wall("StoneWall", [(-2, 0), (2, 0), (2, 1.25), (-2, 1.25)], (), "fieldstone")
    r = Random(8)
    for i in range(9):
        x = -1.78+i*.445
        g.box("fieldstone", (x, 0, 1.33), (.43, .36, r.uniform(.14, .22)), r.uniform(-2, 2))
    g.asset("GatePillar")
    g.box("redbrick", (0, 0, 1.15), (.6, .6, 2.3))
    g.box("bluestone", (0, 0, .16), (.7, .7, .32))
    g.box("bluestone", (0, 0, 2.36), (.78, .78, .12))
    g.ball("bluestone", (0, 0, 2.62), (.22, .22, .22), 16)
    g.cyl("bluestone", (0, 0, 2.4), (0, 0, 2.48), .16, 14)
    g.collider((0, 0, 1.2), (.7, .7, 2.4))
    for name, w, h in (("IronGate", 1.5, 2.1), ("IronFence", 3.9, 1.4)):
        g.asset(name)
        n = round(w/.15)
        for i in range(n+1):
            x = -w/2+w*i/n
            z = h+(.25*sin(pi*(x/w+.5)) if name == "IronGate" else 0)
            g.cyl("iron", (x, 0, .06), (x, 0, z), .011, 6)
            g.cyl("iron", (x, 0, z), (x, 0, z+.12), .024, 6, 0)
        for z in (.18, h*.55, h-.14):
            g.box("iron", (0, 0, z), (w, .03, .045))
        for x in (-w/2, w/2):
            g.box("iron", (x, 0, h/2), (.045, .045, h))
        g.collider((0, 0, h/2), (w, .08, h))
    g.asset("PicketFence")
    for x in (-1.4, 0, 1.4):
        g.box("wood_dark", (x, .05, .5), (.09, .09, 1.1))
    for z in (.3, .82):
        g.box("silt", (0, .0, z), (2.9, .03, .08))
    for i in range(18):
        if i in (6, 13):
            continue
        x = -1.38+i*.163
        f = m.Frame((x, -.0175, .05+.01*(i % 3)), (1, 0, 0))
        m.plate(g, f, [(-.045, 0), (.045, 0), (.045, 1.0), (0, 1.09), (-.045, 1.0)], (), .025, "cream_paint")
    g.collider((0, 0, .55), (2.9, .12, 1.1))


def build(g):
    sandbags(g)
    obstacles(g)
    stores(g)
    rubble(g)
    truck(g)
    walls(g)

"""Canal in 4 m steps: quays, lock, three bridges and boats. The bank is at zero, the water at -1.3 m."""
from math import cos, pi, radians, sin, tau
from random import Random

import masonry as m

BED, WATER, DEPTH = -2.6, -1.3, 2.6


def coping(g, x0, x1, y, z=0., along="x", seed=1):
    r = Random(seed)
    n = max(1, round((x1-x0)/.98))
    for i in range(n):
        c, q = x0+(x1-x0)*(i+.5)/n, (x1-x0)/n-.012
        pos, size = ((c, y), (q, .56)) if along == "x" else ((y, c), (.56, q))
        g.box("bluestone", (*pos, z-.09+r.uniform(-.008, .008)), (*size, .2))


def quays(g):
    """The quay face looks to -Y and stands on y = 0, land lies behind it."""
    g.group = "Canal"
    g.asset("Quay_Straight")
    f = m.Side(g, (0, 0), (1, 0), 4, .6)
    f.wall([(-2, BED), (2, BED), (2, -.19), (-2, -.19)], (), "redbrick", "redbrick")
    coping(g, -2, 2, .26, .01)
    g.collider((0, .26, -.09), (4, .56, .2))
    f.box("bluestone", 0, .01, BED+1.0, 4, .06, .3)
    f.box("wire", 0, .012, WATER+.12, 4, .012, .24)
    g.cyl("iron", (1.2, .3, 0), (1.2, .3, .02), .16, 16)
    ring = [(1.2+.11*cos(tau*i/14), -.05, -.62+.11*sin(tau*i/14)) for i in range(15)]
    g.tube("iron", ring, .016, 6)
    g.asset("Quay_Stairs")
    f = m.Side(g, (0, .95), (1, 0), 4, .6)
    f.wall([(-2, BED), (2, BED), (2, -.19), (-2, -.19)], (), "redbrick", "redbrick")
    coping(g, -2, 2, 1.21, .01)
    g.collider((0, 1.21, -.09), (4, .56, .2))
    n = 9
    for i in range(n):
        x, z = -1.45+i*.32, -.16*(i+1)
        g.box("bluestone", (x+.16, .475, (z+BED)/2), (.32, .95, z-BED))
        g.collider((x+.16, .475, (z+BED)/2), (.32, .95, z-BED))
    for x0, x1 in ((-2, -1.45), (1.43, 2)):
        g.box("redbrick", ((x0+x1)/2, .475, (BED-.19)/2), (x1-x0, .95, -.19-BED))
        g.box("bluestone", ((x0+x1)/2, .475, -.09), (x1-x0, .95, .2))
        g.collider(((x0+x1)/2, .475, (BED+.01)/2), (x1-x0, .95, -BED))
    g.cyl("iron", (-1.7, .8, .01), (-1.7, .8, .95), .025, 8)
    g.tube("iron", [(-1.7, .82, .92), (-1.2, .82, .9), (1.3, .82, -.62)], .022, 8)
    g.cyl("iron", (1.3, .82, -1.6), (1.3, .82, -.6), .025, 8)
    for inner in (True, False):
        # Corner blocks of 1 by 1 m. The inner one turns towards the water.
        g.asset("Quay_CornerIn" if inner else "Quay_CornerOut")
        if inner:
            for origin, axis, a, b in (((0, 0), (1, 0), 0, 2), ((0, 0), (0, 1), -2, 0)):
                s = m.Side(g, origin, axis, 2, .6)
                s.wall([(a, BED), (b, BED), (b, -.19), (a, -.19)], (), "redbrick", "redbrick")
            coping(g, 0, 2, .26, .012)
            coping(g, -2, 0, -.26+.0, .008, "y")
            g.collider((1, .26, -.09), (2, .56, .2))
            g.collider((-.26, -1, -.09), (.56, 2, .2))
            g.box("bluestone", (-.27, .27, -.085), (.56, .56, .21))
        else:
            for origin, axis, a, b in (((0, 0), (1, 0), -2, -.6), ((0, 0), (0, 1), 0, 2)):
                s = m.Side(g, origin, axis, 2, .6)
                s.wall([(a, BED), (b, BED), (b, -.19), (a, -.19)], (), "redbrick", "redbrick")
            coping(g, -2, -.56, .28, .012)
            coping(g, .56, 2, -.28, .008, "y")
            g.box("bluestone", (-.27, .27, -.085), (.58, .58, .21))
            g.collider((-1, .28, -.09), (2, .56, .2))
            g.collider((-.28, 1, -.09), (.56, 2, .2))
    g.asset("CanalWater")
    n = 6
    for i in range(n):
        for j in range(n):
            x, y = -4+8*i/n, -4+8*j/n
            q = 8/n
            g.face("canalwater", ((x, y, WATER), (x+q, y, WATER), (x+q, y+q, WATER), (x, y+q, WATER)))
    g.asset("CanalBed")
    g.box("mud", (0, 0, BED-.1), (8, 8, .2))
    g.collider((0, 0, BED-.1), (8, 8, .2))


def lock(g):
    """Lock head for a canal of 6 m: two abutments and a pair of mitre gates."""
    g.group = "Canal"
    g.asset("Lock_Head")
    for s in (-1, 1):
        # Bank side pier with a recess for the open gate.
        for (x, y, w, d) in ((s*3.8, 0, 1.6, 8), (s*3.05, -3.49, .3, 1), (s*3.05, 3.49, .3, 1)):
            g.box("redbrick", (x, y, (BED-.2)/2-(.01 if w < 1 else 0)), (w, d, -.2-BED))
            g.box("bluestone", (x, y, -.1+(.006 if w < 1 else 0)), (w+.04, d+.04, .22))
            g.collider((x, y, (BED+.01)/2), (w, d, .01-BED))
        for y in (-3.5, 3.5):
            for k in range(6):
                g.box("bluestone", (s*2.9, y, BED+.25+k*.42), (.1, 1.06, .2 if k % 2 else .3))
        g.cyl("iron", (s*3.7, -2.9, .01), (s*3.7, -2.9, .42), .13, 14, .1)
        g.cyl("iron", (s*3.7, -2.9, .42), (s*3.7, -2.9, .5), .19, 14, .16)
        g.collider((s*3.7, -2.9, .25), (.34, .34, .5))
        # Hand winch for the paddles.
        g.box("iron", (s*3.65, 2.6, .5), (.34, .3, 1.0))
        g.cyl("iron", (s*3.35, 2.6, .82), (s*3.95, 2.6, .82), .05, 10)
        for k in range(10):
            a = tau*k/10
            g.box("iron", (s*3.44, 2.6+.24*cos(a), .82+.24*sin(a)), (.05, .06, .06))
        g.cyl("iron", (s*3.42, 2.6, .82), (s*3.46, 2.6, .82), .235, 20)
        g.tube("iron", [(s*3.95, 2.6, .82), (s*3.95, 2.6, 1.14), (s*4.12, 2.6, 1.14)], .02, 6)
        g.collider((s*3.65, 2.6, .55), (.5, .5, 1.1))
    g.box("bluestone", (0, .6, BED+.12), (6, .9, .24))
    for name, s in (("Lock_GateLeft", -1), ("Lock_GateRight", 1)):
        # Pivot on the heel post. The leaf runs to the middle, slightly against the water.
        g.asset(name)
        a = radians(18)
        u = m.Vector((-s*cos(a), sin(a), 0))
        f = m.Frame((0, 0, 0), u)
        L = 3.0/cos(a)

        def part(mat, x, z, n, size):
            g.box(mat, f.at(x, z, n), size, f.yaw)
        for x in (.12, L-.12):
            part("wood_dark", x, (BED+.2+1.0)/2, 0, (.26, .28, 3.4))
        for z in (-2.3, -1.65, -1.0, -.4, .1):
            part("wood_dark", L/2, z, 0, (L-.3, .22, .2))
        for i in range(12):
            part("silt", .27+(L-.5)*(i+.5)/12, -1.05, -.13, ((L-.5)/12-.012, .05, 2.6))
        for sgn in (1,):
            m.beam(g, "iron", f.at(.25, -.35, .13), f.at(L-.25, -2.3, .13), .02, .1)
        for z in (-2.3, -1.0, .1):
            part("iron", .4, z, .12, (.8, .02, .08))
            part("iron", L-.4, z, .12, (.8, .02, .08))
        # Walkway plank and rail make the closed gate a crossing.
        part("wood", L/2+.05, .24, .32, (L-.1, .62, .06))
        for x in (.3, L/2, L-.2):
            m.beam(g, "iron", f.at(x, 0, .1), f.at(x, .22, .58), .04, .05)
            g.cyl("iron", f.at(x, .2, .6), f.at(x, 1.22, .6), .02, 8)
        for z in (.72, 1.22):
            g.cyl("iron", f.at(.3, z, .6), f.at(L-.2, z, .6), .018, 8)
        g.collider(f.at(L/2+.05, .2, .2), (L, .86, .14), f.yaw)
        g.collider(f.at(L/2, -1.2, 0), (L, .28, 2.7), f.yaw)
        # Long balance beam over the bank.
        m.beam(g, "wood_dark", f.at(L*.75, .78, 0), f.at(-3.6, .98, 0), .26, .3)
        m.beam(g, "cream_paint", f.at(-3.6, .98, 0), f.at(-3.72, .985, 0), .265, .305)
        g.collider(f.at(-1.9, .92, 0), (3.6, .3, .36), f.yaw)


def drawbridge(g):
    """Timber lift bridge over 6 m of water, in the lowered position. Runs along Y."""
    g.group = "Canal"
    g.asset("DrawBridge")
    for y in (-3.6, 3.6):
        g.box("redbrick", (0, y+(-.5 if y < 0 else .5), (BED-.06)/2), (4.6, 1.6, -.06-BED))
        g.box("bluestone", (0, y+(-.5 if y < 0 else .5), -.03), (4.7, 1.66, .12))
        g.collider((0, y+(-.5 if y < 0 else .5), (BED+.03)/2), (4.6, 1.6, .03-BED))
    r = Random(2)
    n = 40
    for i in range(n):
        y = -3.5+7*(i+.5)/n
        g.box(r.choice(("wood", "silt", "wood")), (r.uniform(-.03, .03), y, .09), (3.5+r.uniform(-.05, .05), 7/n-.014, .07))
    for x in (-1.6, -.55, .55, 1.6):
        g.box("wood_dark", (x, 0, -.07), (.2, 7.1, .24))
    g.collider((0, 0, .02), (3.5, 7.2, .21))
    for x in (-1.9, 1.9):
        # Portal, balance beams and hanging chains.
        g.box("wood_dark", (x, 3.8, 2.4), (.28, .3, 4.8))
        g.collider((x, 3.8, 2.4), (.3, .32, 4.8))
        m.beam(g, "wood_dark", (x, 5.4, .1), (x, 3.9, 2.6), .18, .2)
        m.beam(g, "wood_dark", (x*.95, -2.6, 5.1), (x*.95, 8.4, 4.75), .2, .28)
        g.tube("iron", [(x*.95, -2.5, 5.0), (x, -2.9, .1)], .022, 6)
        for k in range(18):
            t = k/18
            g.box("iron", (x*.95+(x*.05)*t, -2.5-.4*t, 5.0-4.9*t), (.07, .03, .13), 90*(k % 2))
        for y in (-3.3, -1.65, 0, 1.65, 3.3):
            g.box("cream_paint", (x*.88, y, .6), (.09, .09, 1.0))
        for z in (.62, 1.08):
            g.box("cream_paint", (x*.88, 0, z), (.06, 6.9, .08))
        g.collider((x*.88, 0, .62), (.1, 6.9, 1.02))
    g.box("wood_dark", (0, 3.8, 4.7), (4.4, .28, .3))
    g.box("wood_dark", (0, 7.4, 4.75), (3.7, .2, .22))
    for s in (-1, 1):
        m.beam(g, "wood_dark", (s*1.85, 3.8, 3.7), (s*1.0, 3.8, 4.6), .14, .16)
        g.box("bluestone", (s*1.1, 7.9, 4.5), (.9, .8, .6))
    g.tube("iron", [(1.0, 8.0, 4.4), (1.02, 8.02, 1.6)], .012, 5)


def stonebridge(g):
    """Hump of one brick arch over 6 m. Walkable 3.4 m wide, runs along Y."""
    g.group = "Canal"
    g.asset("ArchBridge")

    def deck(y):
        return 1.15*(.5+.5*cos(pi*min(1, abs(y)/6.6)))
    n = 28
    ys = [-6.6+13.2*i/n for i in range(n+1)]
    arch = [(3*cos(pi*i/18), WATER-.4+2.05*sin(pi*i/18)) for i in range(19)]
    for x, s in ((-2.05, -1), (2.05, 1)):
        side = m.Side(g, (x, 0), (0, s), 13.2, .35)
        under = [(a, b) for a, b in arch]
        top = [(y, deck(y)-.02) for y in ys]
        out = [(-6.6, BED), (-3, BED)]+under[::-1]+[(3, BED), (6.6, BED)]+[(y, z) for y, z in top[::-1]]
        side.wall(out, (), "redbrick", "redbrick", solid=False)
        # Parapet follows the hump, with a coping and one shell hit.
        for k in range(n):
            a, b = ys[k], ys[k+1]
            hit = s > 0 and 9 <= k <= 11
            h = .95 if not hit else (.4, .15, .55)[k-9]
            pts = [(a, deck(a)-.04), (b, deck(b)-.04), (b, deck(b)+h), (a, deck(a)+h)]
            pts = pts if s > 0 else [(-y, z) for y, z in pts[::-1]]
            m.plate(g, side.f, pts, (), .35, "redbrick")
            mid = (a+b)/2
            if not hit:
                m.beam(g, "bluestone", (x-s*.175, a, deck(a)+h+.03), (x-s*.175, b, deck(b)+h+.03), .46, .12)
            g.collider((x-s*.175, mid, deck(mid)+h/2), (.36, b-a, h))
        for i in range(18):
            a, b = pi*i/18+.012, pi*(i+1)/18-.012
            q = [(p*cos(t), WATER-.4+r*sin(t)) for p, r, t in ((3, 2.05, a), (3.32, 2.37, a), (3.32, 2.37, b), (3, 2.05, b))]
            m.plate(g, side.f, q, (), .08, "bluestone", n=.05)
    for (a, za), (b, zb) in zip(arch, arch[1:]):
        g.face("redbrick", ((-1.75, b, zb), (1.75, b, zb), (1.75, a, za), (-1.75, a, za))[::-1])
        g.face("redbrick", ((-1.75, b, zb), (1.75, b, zb), (1.75, a, za), (-1.75, a, za)))
    s = g.materials["setts"][2]
    for a, b in zip(ys, ys[1:]):
        g.face("setts", ((-1.72, a, deck(a)), (1.72, a, deck(a)), (1.72, b, deck(b)), (-1.72, b, deck(b))),
               [(-1.72/s, a/s), (1.72/s, a/s), (1.72/s, b/s), (-1.72/s, b/s)])
        # Short floor boxes stay below the step height of a player.
        for k in range(2):
            y0, y1 = a+(b-a)*k/2, a+(b-a)*(k+1)/2
            z = min(deck(y0), deck(y1))
            g.collider((0, (y0+y1)/2, z-.2), (3.5, y1-y0, .4))
    for y in (-3.55, 3.55):
        g.collider((0, y, -1.5), (4.1, .9, 2.2))


def footbridge(g):
    g.group = "Canal"
    g.asset("FootBridge")
    r = Random(4)
    for x in (-.62, .62):
        m.beam(g, "wood_dark", (x, -3.6, .06), (x, 3.6, .06), .16, .24)
        for y in (-3.2, -1.6, 0, 1.6, 3.2):
            g.box("wood_dark", (x*1.12, y, .62), (.08, .08, 1.1))
        if x < 0:
            m.beam(g, "wood", (x*1.12, -3.4, 1.14), (x*1.12, 3.4, 1.14), .07, .08)
        else:
            m.beam(g, "wood", (x*1.12, -3.4, 1.14), (x*1.12, .3, 1.14), .07, .08)
            m.beam(g, "wood", (x*1.12, .3, 1.14), (x*1.3, 2.2, .3), .07, .08)
        m.beam(g, "wood_dark", (x, -2.9, -1.5), (x, -1.4, -.04), .12, .14)
        m.beam(g, "wood_dark", (x, 2.9, -1.5), (x, 1.4, -.04), .12, .14)
        g.collider((x*1.12, 0, .68), (.08, 6.8, 1))
    for i in range(34):
        if i in (21, 26):
            continue
        g.box(r.choice(("wood", "silt")), (r.uniform(-.03, .03), -3.55+i*.215, .205), (1.4, .195, .05), r.uniform(-1.5, 1.5))
    g.collider((0, 0, .12), (1.45, 7.2, .23))


def boats(g):
    g.group = "Canal"
    g.asset("Barge")
    # Flat-bottomed freight barge of 15 m, keel at -.5, deck 1 m above the pivot at the waterline.
    L, B = 7.5, 1.9

    def half(x):
        t = abs(x)/L
        return B*(1 if t < .72 else max(.08, 1-((t-.72)/.28)**2.2))

    def sheer(x):
        return .95+.5*(abs(x)/L)**3
    n = 30
    xs = [-L+2*L*i/n for i in range(n+1)]
    s = g.materials["iron"][2]
    for a, b in zip(xs, xs[1:]):
        for sg in (-1, 1):
            rows = ((-.5, .8, "oxblood"), (.18, .97, "tar"), (.72, 1.0, "tar"), (1.0, 1.0, "cream_paint"))
            for (z0, k0, mat), (z1, k1, _) in zip(rows, rows[1:]):
                p = [(x, sg*half(x)*k, z*sheer(x) if z > 0 else z) for x, k, z in ((a, k0, z0), (b, k0, z0), (b, k1, z1), (a, k1, z1))]
                g.face(mat, p if sg < 0 else p[::-1])
            # Side deck and bulwark inside.
            w = min(.42, half(a)*.9), min(.42, half(b)*.9)
            p = [(a, sg*half(a), sheer(a)), (b, sg*half(b), sheer(b)), (b, sg*(half(b)-w[1]), sheer(b)), (a, sg*(half(a)-w[0]), sheer(a))]
            g.face("wood_dark", p if sg < 0 else p[::-1])
            q = [(a, sg*(half(a)-w[0]), sheer(a)), (b, sg*(half(b)-w[1]), sheer(b)), (b, sg*(half(b)-w[1]), .0), (a, sg*(half(a)-w[0]), .0)]
            g.face("rust", q if sg < 0 else q[::-1])
        if abs((a+b)/2) > 4.6:
            g.face("wood_dark", ((a, -half(a), sheer(a)-.01), (b, -half(b), sheer(b)-.01), (b, half(b), sheer(b)-.01), (a, half(a), sheer(a)-.01)))
    for x in (-L, L):
        ends = [[(x, s*half(x)*k, z*sheer(x) if z > 0 else z) for k, z in ((.8, -.5), (.97, .18), (1, .72), (1, 1))] for s in (-1, 1)]
        for i, mat in enumerate(("oxblood", "tar", "cream_paint")):
            q = (ends[0][i], ends[1][i], ends[1][i+1], ends[0][i+1])
            g.face(mat, q if x > 0 else q[::-1])
    g.box("wood", (0, 0, .0), (9.4, 2.96, .06))
    g.collider((0, 0, -.1), (9.4, 3, .26))
    for sg in (-1, 1):
        g.collider((0, sg*1.7, .45), (10.6, .42, 1.06))
        g.box("wood_dark", (0, sg*1.46, 1.2), (9.4, .08, .44))
        g.collider((sg*4.72, 0, .7), (.14, 3, 1.3))
        g.box("wood_dark", (sg*4.7, 0, .72), (.08, 2.98, 1.36))
        g.collider((sg*6.0, 0, .5), (2.6, 2.6, 1.02))
    # Hatch boards over half the hold, coal and sacks in the rest.
    for i in range(9):
        g.box("silt", (-4.4+i*.5, 0, 1.47+.02*(i % 2)), (.48, 3.06, .05))
    g.collider((-2.4, 0, 1.45), (4.6, 3.0, .1))
    r = Random(9)
    for _ in range(230):
        x, y = r.uniform(.6, 4.3), r.uniform(-1.3, 1.3)
        z = .06+.75*max(0, 1-((x-2.8)/2)**2)*max(0, 1-(y/1.7)**2)
        m.chunk(g, r, "black", x, y, z, r.uniform(.08, .2))
    # Wheelhouse.
    g.box("bottle", (-5.9, 0, 1.75), (1.7, 1.9, 1.2))
    g.box("cream_paint", (-5.9, 0, 2.36), (1.76, 1.96, .06))
    g.box("cream_paint", (-5.9, 0, 3.12), (2.1, 2.3, .08))
    for x in (-6.7, -5.9, -5.1):
        for y in (-.9, .9):
            g.box("bottle", (x, y, 2.74), (.08, .08, .72))
    for y in (-.9, .9):
        for x in (-6.3, -5.5):
            g.box("dustyglass", (x, y, 2.74), (.72, .015, .7))
    for x in (-6.7, -5.1):
        g.box("dustyglass", (x, 0, 2.74), (.015, 1.7, .7))
    g.collider((-5.9, 0, 2.1), (1.8, 2, 2.1))
    g.cyl("iron", (-6.95, .5, 1.2), (-6.95, .5, 2.7), .07, 10)
    g.cyl("iron", (6.2, 0, 1.2), (6.2, 0, 1.55), .12, 12)
    g.cyl("iron", (5.9, -.3, 1.4), (6.5, .3, 1.4), .04, 8)
    g.cyl("wood_dark", (4.9, 0, 1.0), (4.9, 0, 6.2), .1, 10, .06)
    g.tube("wire", [(4.9, 0, 6.1), (7.2, 0, 1.45)], .012, 5)
    g.asset("RowBoat")
    sect = [(-1.9, .30, .52), (-1.1, .58, .42), (0, .68, .38), (1.1, .55, .42), (2.0, .04, .62)]
    rows = []
    for x, w, h in sect:
        rows.append([(x*(1-.06*(k in (2, 3))), w*q, -.12+(h+.12)*z) for k, (q, z) in enumerate(((-1, 1), (-.82, .45), (-.45, 0), (.45, 0), (.82, .45), (1, 1)))])
    for a, b in zip(rows, rows[1:]):
        for k in range(5):
            g.face("bottle", (a[k], a[k+1], b[k+1], b[k])[::-1])
            up = [(x*.985, y*.94, z+.03) for x, y, z in (a[k], a[k+1], b[k+1], b[k])]
            g.face("wood", up)
        for k in (0, 5):
            m.beam(g, "wood_dark", a[k], b[k], .06, .05)
    g.face("wood_dark", rows[0])
    g.face("wood_dark", rows[0][::-1])
    for x, w in ((-1.0, 1.05), (.2, 1.2), (1.1, .95)):
        g.box("silt", (x, 0, .28), (.26, w, .04))
    for y in (-.2, .25):
        g.cyl("wood", (-1.3, y, .34), (1.2, y*1.6, .36), .022, 7)
        g.box("wood", (1.45, y*1.65, .365), (.6, .13, .02), 3)
    g.collider((0, 0, .15), (3.6, 1.2, .55))
    g.asset("Bollard")
    g.cyl("iron", (0, 0, 0), (0, 0, .5), .12, 14, .1)
    g.cyl("iron", (0, 0, .5), (0, 0, .6), .17, 14, .13)
    g.cyl("iron", (0, 0, 0), (0, 0, .05), .2, 14)
    g.collider((0, 0, .3), (.3, .3, .6))
    g.asset("MooringPost")
    g.cyl("wood_dark", (0, 0, -2.6), (.04, 0, .9), .16, 10, .14)
    g.cyl("iron", (.02, 0, .55), (.03, 0, .66), .165, 10)
    for k in range(4):
        g.tube("jute", [(.02+.18*cos(tau*i/10), .18*sin(tau*i/10), .2+k*.05+.005*i) for i in range(11)], .024, 5)
    g.collider((0, 0, -.8), (.32, .32, 3.4))


def build(g):
    quays(g)
    lock(g)
    drawbridge(g)
    stonebridge(g)
    footbridge(g)
    boats(g)

"""Water's edge: quay walls, moorings, rails, a tug and the slewing quay crane. Water lies towards -Y."""
from math import cos, pi, sin, tau

DEPTH = 3.4  # The wall goes this far below the ground.


def tyre(g, x, y, z, axis="y", r=.46):
    s = r/.46
    g.lathe("black", [(.24*s, -.11), (.4*s, -.12), (.46*s, -.07), (.46*s, .07), (.4*s, .12), (.24*s, .11), (.28*s, 0), (.24*s, -.11)],
            (x, y, z), axis, 26)


def wall(g, length):
    """Concrete capping beam above weathered sheet piles."""
    L = length/2
    g.mass("quay", (0, .75, -.25), (length, 1.5, .5))
    g.box("cement", (0, -.03, -.05), (length, .1, .1))
    g.box("galv", (0, .012, -.006), (length, .16, .03))
    g.ribbed("box_rust", lambda u, d, z: (u, .28-d, z), -L, L, -DEPTH, -.48, .75, .26)
    g.box("oxblood", (0, .02, -1.15), (length, .14, .2))
    g.collider((0, .7, -DEPTH/2-.25), (length, 1.2, DEPTH-.5))
    for i in range(int(length/1.5)):
        g.cyl("rust", (-L+.75+i*1.5, -.05, -1.15), (-L+.75+i*1.5, -.09, -1.15), .06, 8)


def edge(g):
    g.asset("Quay_6m", "Quay")
    wall(g, 6)
    for x in (-1.5, 1.5):
        for z in (-.75, -1.75):
            tyre(g, x, -.18, z)
        g.tube("wire", [(x-.2, .02, -.12), (x-.2, -.06, -.35), (x-.18, -.17, -.5)], .017, 6)
        g.tube("wire", [(x+.2, .02, -.12), (x+.2, -.06, -.35), (x+.18, -.17, -.5)], .017, 6)
        g.cyl("wire", (x, -.17, -1.1), (x, -.17, -1.4), .017, 6)
    g.asset("Quay_6m_Ladder")
    wall(g, 6)
    g.ladder(0, -.16, -DEPTH, .02)
    for s in (-1, 1):
        g.hose("safety", [(s*.23, -.16, .0), (s*.23, -.12, .55), (s*.23, .02, .72), (s*.23, .3, .72), (s*.23, .42, .55), (s*.23, .42, 0)], .024, 8)
        g.box("wood_dark", (s*.55, -.12, -1.3), (.22, .24, 2.3))
    g.asset("Quay_Corner")
    # Outer corner: water on -X and -Y.
    g.mass("quay", (.75, .75, -.25), (1.5, 1.5, .5))
    for k in (0, 1):
        def p(u, d, z, k=k):
            return (d, u, z) if k else (u, d, z)
        g.ribbed("box_rust", lambda u, d, z: p(u, .28-d, z), .2, 1.5, -DEPTH, -.48, .65, .24)
        c = p(.75, .012, -.006)
        g.box("galv", c, (.16, 1.5, .03) if k else (1.5, .16, .03))
        c = p(.75, .02, -1.15)
        g.box("oxblood", c, (.14, 1.5, .2) if k else (1.5, .14, .2))
    g.cyl("box_rust", (.2, .2, -DEPTH), (.2, .2, -.45), .24, 20)
    g.collider((.75, .75, -DEPTH/2-.25), (1.4, 1.4, DEPTH-.5))
    g.asset("Quay_Steps")
    # Stairs cut into the quay, going down along the wall towards +X.
    for i in range(12):
        z = -.2*(i+1)
        g.mass("quay", (-2.7+i*.36, .75, (z-DEPTH)/2), (.36, 1.5, z+DEPTH))
        g.box("cement", (-2.86+i*.36, .75, z+.004), (.05, 1.5, .012))
    g.mass("quay", (2.22, .75, (-2.6-DEPTH)/2), (1.56, 1.5, DEPTH-2.6))
    g.mass("quay", (0, 1.65, -DEPTH/2), (6, .3, DEPTH))
    for i in range(4):
        x = -2.4+i*1.4
        g.box("galv", (x, 1.46, -.2*((x+2.88)/.36)+.75), (.04, .1, .04))
    g.cyl("galv", (-2.8, 1.42, .75), (1.8, 1.42, -1.75), .025, 10)
    g.asset("Quay_Apron")
    # Paving between the edge and the yard, flush with the ground.
    g.mass("quay", (0, 1.5, -.15), (6, 3, .3))
    for x in (-2.995, 0):
        g.box("wire", (x, 1.5, .001), (.02, 3, .003))
    g.box("safety", (0, .45, .002), (6, .12, .004))


def fittings(g):
    g.asset("Bollard", "Quay")
    g.box("wire", (0, 0, .02), (.6, .6, .04))
    g.lathe("oxblood", [(.23, .04), (.19, .1), (.165, .3), (.2, .4), (.3, .46), (.31, .53), (.24, .6), (0, .63)], n=26)
    for i in range(4):
        a = tau*(i+.5)/4
        g.cyl("rust", (.34*cos(a), .34*sin(a), .04), (.34*cos(a), .34*sin(a), .075), .035, 6)
    for k in range(3):
        g.hose("rope", [((.225+.01*k)*cos(tau*i/24), (.225+.01*k)*sin(tau*i/24), .17+k*.062) for i in range(24)], .032, 8, True)
    g.hose("rope", [(.2, -.13, .2), (.18, -.5, .14), (.1, -.9, .06), (.02, -1.35, .035)], .032, 8)
    g.collider((0, 0, .32), (.5, .5, .64))
    g.asset("Cleat")
    g.box("wire", (0, 0, .015), (.5, .2, .03))
    for s in (-1, 1):
        g.cyl("galv", (s*.12, 0, .03), (s*.12, 0, .17), .05, 12)
        g.cyl("galv", (0, 0, .19), (s*.4, 0, .23), .05, 12, .025)
    g.asset("LifeRing")
    g.box("oxblood", (0, .06, .85), (.09, .09, 1.7))
    g.box("chalk", (0, .0, 1.32), (.86, .05, .9))
    g.box("oxblood", (0, .02, 1.8), (.96, .3, .05))
    ring = [(.29*cos(tau*i/32), 1.3+.29*sin(tau*i/32)) for i in range(32)]
    g.hose("poly", [(x, -.08, z) for x, z in ring], .062, 10, True)
    for a in range(4):
        t = pi/4+a*pi/2
        g.hose("red", [(.29*cos(t+d), -.08, 1.3+.29*sin(t+d)) for d in (-.17, 0, .17)], .066, 10)
    g.collider((0, .03, .9), (.86, .1, 1.8))
    g.asset("CraneRail_6m")
    g.box("cement", (0, 0, .003), (6, .5, .006))
    track(g, 6, 0)
    g.asset("Track_6m")
    g.box("cement", (0, 0, .002), (6, 2.4, .004))
    for i in range(10):
        g.box("wood_dark", (-2.7+i*.6, 0, .02), (.24, 2.3, .05))
    for s in (-1, 1):
        track(g, 6, s*.75, .045)
    g.asset("BufferStop")
    for s in (-1, 1):
        g.ibeam("oxblood", (0, s*.75, .05), (0, s*.75, 1.2), .2, .2)
        g.strut("oxblood", (1.3, s*.75, .08), (.05, s*.75, 1.0), .14)
        g.strut("oxblood", (-.6, s*.75, .08), (1.4, s*.75, .08), .14)
        g.cyl("wire", (-.35, s*.75, 1.0), (-.1, s*.75, 1.0), .17, 18)
    g.box("oxblood", (-.02, 0, 1.0), (.2, 2.3, .36))
    for i in range(6):
        g.face("chalk", [(-.1225, -1.1+i*.38, .84), (-.1225, -.92+i*.38, .84), (-.1225, -.76+i*.38, 1.16), (-.1225, -.94+i*.38, 1.16)][::-1])
    g.collider((.1, 0, .62), (.7, 2.3, 1.24))
    g.asset("Buoy")
    g.lathe(["wire", "box_green", "box_green", "chalk", "box_green", "box_green", "box_green"],
            [(0, 0), (.5, .05), (.75, .3), (.75, .55), (.75, .75), (.68, .92), (.3, 1.0), (0, 1.0)], n=28)
    for i in range(4):
        a = tau*(i+.5)/4
        g.cyl("box_green", (.42*cos(a), .42*sin(a), .95), (.12*cos(a), .12*sin(a), 2.5), .03, 8)
    g.lathe("box_green", [(0, 2.45), (.2, 2.45), (.2, 2.5), (.09, 2.52), (.09, 2.72), (0, 2.76)], n=16)
    g.collider((0, 0, .5), (1.2, 1.2, 1.0))
    g.collider((0, 0, 1.8), (.4, .4, 1.6))
    g.asset("Jetty_6m")
    for i in range(30):
        g.box("silt" if i % 4 else "wood", (-2.9+i*.2, 0, -.04), (.185, 2.6, .07))
    for y in (-1.1, 0, 1.1):
        g.box("wood_dark", (0, y, -.19), (6, .16, .22))
    for x in (-2.2, 2.2):
        g.box("wood_dark", (x, 0, -.41), (.22, 2.8, .22))
        for s in (-1, 1):
            g.cyl("wood_dark", (x, s*1.38, -DEPTH), (x, s*1.38, .55), .16, 14)
            g.cyl("wire", (x, s*1.38, .5), (x, s*1.38, .57), .17, 14)
            g.strut("wood_dark", (x, s*1.3, -2.4), (x, -s*.2, -.5), .09)
            g.collider((x, s*1.38, -.2), (.3, .3, 1.5))
    g.collider((0, 0, -.15), (6, 2.6, .3))


def track(g, length, y, z=0):
    g.box("wire", (0, y, z+.012), (length, .15, .024))
    g.box("rust", (0, y, z+.07), (length, .03, .1))
    g.box("galv", (0, y, z+.125), (length, .07, .035))


def tug(g):
    """Small harbour tug. Zero is the water line, the bow points to -X."""
    g.asset("Tug", "Quay")
    n = 16
    def section(t):
        x = -6+12*t
        full = min(1, 1-(1-t/.45)**2.4 if t < .45 else 1)*(1-.12*max(0, (t-.75)/.25)**2)
        b = max(.04, 2.05*full)
        sheer = 1.0+.75*max(0, 1-t/.55)**2+.1*t
        keel = -1.1+.55*max(0, 1-t/.25)
        x -= .35*(sheer-1)*max(0, 1-t/.3)
        return x, [(0, keel), (.55*b, keel+.12), (.88*b, -.45), (.97*b, .12), (b, .16), (b*1.03, sheer-.24), (b*1.03, sheer)]
    rows = [section(i/n) for i in range(n+1)]
    mats = ("oxblood", "oxblood", "oxblood", "chalk", "wire", "wire")
    for (x, p), (u, q) in zip(rows, rows[1:]):
        for j, mat in enumerate(mats):
            (y0, z0), (y1, z1), (v0, w0), (v1, w1) = p[j], p[j+1], q[j], q[j+1]
            g.face(mat, [(x, -y0, z0), (u, -v0, w0), (u, -v1, w1), (x, -y1, z1)])
            g.face(mat, [(u, v0, w0), (x, y0, z0), (x, y1, z1), (u, v1, w1)])
        a, b = p[-1], q[-1]
        for s in (-1, 1):
            g.face("wire", [(x, s*(a[0]-.07), a[1]), (u, s*(b[0]-.07), b[1]), (u, s*(b[0]-.07), .52), (x, s*(max(.02, a[0]-.07)), .52)][::s])
            g.strut("wood_dark", (x, s*a[0], a[1]+.02), (u, s*b[0], b[1]+.02), .2, .07)
            g.cyl("black", (x, s*(a[0]+.03), a[1]-.2), (u, s*(b[0]+.03), b[1]-.2), .08, 8)
        g.face("box_green", [(x, -a[0]+.07, .52), (u, -b[0]+.07, .52), (u, b[0]-.07, .52), (x, a[0]-.07, .52)])
    x, p = rows[-1]
    g.face("wire", [(x, -y, z) for y, z in p]+[(x, y, z) for y, z in p[::-1]])
    g.box("wood_dark", (x-.03, 0, 1.12), (.12, 3.6, .07))
    # Deckhouse and wheelhouse with raked windows.
    g.prism("truck_white", [(-3.1, .5), (-3.1, 1.75), (1.6, 1.75), (1.6, .5)], 1.25, .06)
    g.prism("oxblood", [(-3.25, 1.72), (-3.25, 1.8), (1.75, 1.8), (1.75, 1.72)], 1.38, .02)
    g.prism("truck_white", [(-2.7, 1.8), (-2.7, 2.65), (-2.92, 3.55), (-.55, 3.55), (-.55, 1.8)], 1.05, .05)
    g.prism("oxblood", [(-3.1, 3.53), (-3.05, 3.63), (-.4, 3.63), (-.4, 3.53)], 1.2, .03)
    for y in (-.68, 0, .68):
        g.face("autoglass", [(-2.725, y+.29, 2.7), (-2.725, y-.29, 2.7), (-2.915, y-.29, 3.44), (-2.915, y+.29, 3.44)])
    for s in (-1, 1):
        for a, b in ((-2.6, -1.85), (-1.7, -1.05)):
            g.face("autoglass", [(a, s*1.056, 2.7), (b, s*1.056, 2.7), (b, s*1.056, 3.4), (a-.06, s*1.056, 3.4)][::-s])
        g.box("wood_dark", (-.8, s*1.055, 2.65), (.02, .012, 1.6))
        for x in (-2.4, -1.4, -.4, .6):
            g.lathe("galv", [(.13, 0), (.2, 0), (.2, .03), (.13, .03)], (x, s*1.25-(.03 if s < 0 else 0), 1.25), "y", 20)
            g.cyl("autoglass", (x, s*1.25, 1.25), (x, s*1.262, 1.25), .14, 20)
        g.box("tinplate", (1.61, s*.5, 1.1), (.01, .6, 1.1))
        for x in (-3.6, -1.9, -.2, 1.5, 3.2):
            t = (x+6)/12
            _, q = section(t)
            tyre(g, x, s*(q[-1][0]+.16), .72, r=.4)
            g.cyl("rope", (x, s*(q[-1][0]+.1), 1.05), (x, s*(q[-1][0]+.02), 1.2), .02, 6)
        g.box("box_red" if s < 0 else "box_green", (-1.6, s*1.17, 3.75), (.4, .06, .22))
    g.box("wood_dark", (1.615, 0, 1.12), (.02, .75, 1.2))
    g.lathe(["safety", "safety", "wire", "wire"], [(.36, 0), (.36, 1.1), (.36, 1.11), (.36, 1.55), (.3, 1.6)], (.55, 0, 1.8), n=26)
    g.cyl("wire", (.55, 0, 3.4), (.55, 0, 3.7), .09, 12)
    g.cyl("truck_white", (-1.6, 0, 3.6), (-1.6, 0, 5.4), .05, 10, .03)
    g.box("truck_white", (-1.6, 0, 4.7), (.05, 1.3, .05))
    g.box("chalk", (-1.75, 0, 4.25), (.12, 1.1, .09))
    g.cyl("wire", (3.0, 0, .5), (3.0, 0, 1.15), .16, 18)
    for s in (-1, 1):
        g.cyl("wire", (3.0, 0, 1.0), (3.0, s*.5, 1.0), .06, 10)
        g.cyl("wire", (-4.3, s*.3, .5), (-4.3, s*.3, 1.05), .1, 12)
    g.text("wire", "HAVEN 3", lambda u, v: (-.7+u, -1.257, .82+v), .22)
    g.collider((.6, 0, -.3), (10.8, 3.9, 1.64))
    for s in (-1, 1):
        g.collider((1.3, s*2.02, .85), (9.4, .18, .8))
    g.collider((-4.9, 0, .85), (1.4, 2.4, .8))
    g.collider((5.95, 0, .8), (.15, 3.6, .7))
    g.collider((-.75, 0, 1.15), (4.8, 2.6, 1.3))
    g.collider((-1.65, 0, 2.7), (2.2, 2.1, 1.85))
    g.collider((.55, 0, 2.6), (.7, .7, 1.7))


def crane(g):
    """Slewing quay crane in four parts, so a map can turn the boom. All parts share one origin."""
    c = "crane"
    g.asset("Crane_Portal", "Crane")
    for x in (-1, 1):
        for y in (-1, 1):
            g.strut(c, (x*3.6, y*3.2, .95), (x*2.2, y*2.0, 9.0), .55)
            g.collider((x*3.35, y*2.98, 1.6), (.75, .75, 3.2))
            g.collider((x*2.8, y*2.5, 5.6), (.9, .9, 5.0))
            # Travelling bogies.
            g.prism("wire", [(x*3.6-1.0, .3), (x*3.6-.8, .85), (x*3.6+.8, .85), (x*3.6+1.0, .3)], .24, .03, y*3.2)
            for d in (-.6, .6):
                g.cyl("galv", (x*3.6+d, y*3.2-.12, .3), (x*3.6+d, y*3.2+.12, .3), .3, 24)
            g.box("safety", (x*(3.6+1.06), y*3.2, .5), (.1, .5, .3))
            g.collider((x*3.6, y*3.2, .5), (2.2, .6, 1.0))
        g.strut(c, (x*3.35, -2.95, 2.75), (x*3.35, 2.95, 2.75), .32)
        g.strut(c, (x*3.3, -2.9, 2.9), (x*2.35, 1.95, 8.3), .16)
    for y in (-1, 1):
        g.strut(c, (-2.35, y*2.1, 8.3), (2.35, y*2.1, 8.3), .3, .4)
        g.strut(c, (-3.05, y*2.7, 4.4), (0, y*2.15, 8.2), .16)
        g.strut(c, (3.05, y*2.7, 4.4), (0, y*2.15, 8.2), .16)
    g.box(c, (0, 0, 9.15), (5.6, 5.2, .3))
    g.collider((0, 0, 9.15), (5.6, 5.2, .3))
    g.lathe([c, "wire", "wire", c], [(0, 9.3), (1.5, 9.3), (1.5, 9.8), (1.62, 9.8), (0, 9.85)], n=36)
    g.collider((0, 0, 9.6), (2.6, 2.6, .5))
    g.rail([(2.7, -2.5, 9.3), (-2.7, -2.5, 9.3), (-2.7, 2.5, 9.3), (2.7, 2.5, 9.3)])
    g.rail([(2.7, 2.5, 9.3), (2.7, .5, 9.3)])
    g.rail([(2.7, -.5, 9.3), (2.7, -2.5, 9.3)])
    g.flight(-3.1, -4.35, 0, 14, .8, .25, .33)
    g.mass("galv", (2.25, -4.1, 3.48), (1.5, 1.3, .06))
    g.rail([(1.52, -4.75, 3.5), (3.0, -4.75, 3.5), (3.0, -3.45, 3.5)])
    for x in (1.6, 2.9):
        g.strut(c, (x, -4.6, 3.45), (x*.98, -2.75, 2.7), .1)
    g.ladder(2.25, -3.42, 3.5, 9.4, cage=True, facing=-1)
    for z in (4.6, 6.4, 8.2):
        g.strut(c, (2.25, -3.4, z), (2.45, -2.6+.1*(z-5), z), .06)
    g.text("chalk", "HAVEN 2", lambda u, v: (u, -2.255, 8.14+v), .32)

    g.asset("Crane_House")
    z = 9.85
    g.prism(c, [(-2.8, z+.1), (-2.8, z+2.3), (-2.4, z+2.6), (1.0, z+2.6), (1.6, z+1.9), (1.6, z+.1)], 1.35, .06)
    g.box("wire", (-.6, 0, z+.06), (4.8, 2.9, .12))
    g.box("quay", (-2.95, 0, z+.73), (.9, 2.8, 1.3))
    for s in (-1, 1):
        for i in range(8):
            g.box("wire", (-1.7, s*1.36, z+.8+i*.13), (1.3, .03, .06))
        g.box("wire", (.55, s*1.355, z+1.1), (.8, .02, 1.75))
        g.box("chalk", (-.6, s*1.353, z+2.25), (3.6, .01, .16))
    # Driver's cabin.
    g.prism("box_ochre", [(1.5, z-.35), (1.5, z+1.75), (3.1, z+1.75), (3.35, z+.9), (3.05, z-.35)], .62, .05, -.95)
    g.face("autoglass", [(3.07, -1.5, z-.2), (3.07, -.42, z-.2), (3.355, -.42, z+.85), (3.355, -1.5, z+.85)])
    g.face("autoglass", [(3.35, -1.5, z+.98), (3.35, -.42, z+.98), (3.15, -.42, z+1.65), (3.15, -1.5, z+1.65)])
    for y, k in ((-1.576, 1), (-.324, -1)):
        g.face("autoglass", [(1.75, y, z+.55), (3.12, y, z+.55), (3.18, y, z+.9), (3.0, y, z+1.6), (1.75, y, z+1.6)][::k])
    # Gantry behind the boom, with its pendant ropes.
    for s in (-1, 1):
        g.strut(c, (.9, s*.9, z+2.5), (-.6, s*.35, z+8.5), .22)
        g.strut(c, (-2.4, s*.9, z+2.5), (-.7, s*.35, z+8.5), .2)
        g.cyl("wire", (-.65, s*.3, z+8.6), (17.2, s*.35, z+16.3), .03, 6)
        g.strut(c, (1.2, s*1.0, z+1.0), (1.9, s*.9, z+1.05), .3)
        g.lathe("wire", [(0, s*.18), (.36, s*.18), (.36, s*.3), (0, s*.3)], (-.65, 0, z+8.6), "y", 24)
    g.box(c, (-.65, 0, z+8.4), (.5, .9, .3))
    for t in (.3, .62):
        g.box(c, (.9-1.5*t, 0, z+2.5+6*t), (.14, 1.5-.8*t, .14))
    g.collider((-.75, 0, z+1.3), (4.9, 2.8, 2.6))
    g.collider((2.4, -.95, z+.7), (1.8, 1.25, 2.1))

    g.asset("Crane_Boom")
    a, b = (1.9, 0, z+1.05), (24.5, 0, z+17.2)
    boom(g, c, a, b)
    for s in (-1, 1):
        g.lathe("wire", [(0, s*.08), (.42, s*.08), (.42, s*.2), (0, s*.2)], (24.6, 0, z+17.3), "y", 24)
        g.cyl("wire", (.4, s*.16, z+2.7), (24.6, s*.14, z+17.75), .02, 6)
    g.cyl("indicator", (24.5, 0, z+17.7), (24.5, 0, z+18.0), .09, 10)

    g.asset("Crane_Hook")
    # Hangs from the boom head; move it up or down for another working height.
    x, low = 25.0, 7.6
    for s in (-1, 1):
        g.cyl("wire", (x, s*.14, low+1.4), (x, s*.14, z+17.3), .022, 6)
        g.prism("safety", [(x-.42, low+.75), (x-.3, low+1.45), (x+.3, low+1.45), (x+.42, low+.75), (x+.2, low+.5), (x-.2, low+.5)], .03, .008, s*.2)
        g.lathe("wire", [(0, s*.04), (.33, s*.04), (.33, s*.14), (0, s*.14)], (x, 0, low+1.05), "y", 22)
    g.cyl("wire", (x, 0, low+.1), (x, 0, low+.6), .08, 12)
    g.hose("wire", [(x+.02+.24*sin(t), 0, low-.12+.24*cos(t)) for t in (i*pi/9-.1 for i in range(13))], .062, 10)
    g.collider((x, 0, low+.8), (.8, .5, 1.6))


def boom(g, mat, a, b):
    """Four-chord lattice that swells in the middle and narrows at both ends."""
    dx, dz = b[0]-a[0], b[2]-a[2]
    size = (dx*dx+dz*dz)**.5
    ux, uz = dx/size, dz/size
    n = 15
    def node(k, i, j):
        t = k/n
        w = .45+.65*min(1, t*4, (1-t)*2.6)
        return a[0]+dx*t-uz*j*w*.62, i*w*.62, a[2]+dz*t+ux*j*w*.62
    ring = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for k in range(n):
        for m in range(4):
            p, q = (ring[m-1], ring[m])[::1 if k % 2 else -1]
            g.strut(mat, node(k, *ring[m]), node(k+1, *ring[m]), .13)
            g.cyl(mat, node(k, *p), node(k+1, *q), .04, 6)
            g.cyl(mat, node(k, *p), node(k, *q), .04, 6)
        g.collider(((node(k, 0, 0)[0]+node(k+1, 0, 0)[0])/2, 0, (node(k, 0, 0)[2]+node(k+1, 0, 0)[2])/2), (dx/n, 1.1, dz/n+.7))
    for m in range(4):
        g.cyl(mat, node(n, *ring[m-1]), node(n, *ring[m]), .06, 6)
    g.box(mat, (b[0], 0, b[2]+.05), (.5, .5, .4))


def build(g):
    edge(g)
    fittings(g)
    tug(g)
    crane(g)

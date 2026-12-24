"""Harbour buildings. Walls, floors and roofs of enterable houses are separate models with one origin."""
from math import cos, sin, tau
from random import Random

from architecture import Wall
import blocks

BASE = .08


def sides(w, d):
    """Front, back, left and right wall of a rectangle, outward positive."""
    return (Wall(None, (0, -d/2), (1, 0)), Wall(None, (0, d/2), (-1, 0)),
            Wall(None, (-w/2, 0), (0, -1)), Wall(None, (w/2, 0), (0, 1)))


def window(w, x, sill, width, height, thick=.3, cols=3, rows=2, seed=None, mat="wire"):
    """Steel sash in a cut opening. A seed leaves some panes out."""
    r = Random(seed)
    d = -thick*.45
    for s in (-1, 1):
        w.box(mat, x+s*(width/2-.03), d, sill+height/2, .06, .08, height)
        w.box(mat, x, d, sill+height/2+s*(height/2-.03), width, .08, .06)
    for i in range(1, cols):
        w.box(mat, x-width/2+width*i/cols, d, sill+height/2, .035, .05, height)
    for j in range(1, rows):
        w.box(mat, x, d, sill+height*j/rows, width, .05, .035)
    for i in range(cols):
        for j in range(rows):
            if seed is not None and r.random() < .4:
                if r.random() < .6:  # Splinters left in the putty.
                    a, b = x-width/2+width*i/cols, sill+height*j/rows
                    w.face("autoglass", (a, d, b), (a+width/cols*.8, d, b), (a+.1, d, b+height/rows*.3), (a, d, b+height/rows*.7))
                continue
            w.box("autoglass", x-width/2+width*(i+.5)/cols, d, sill+height*(j+.5)/rows, width/cols-.02, .012, height/rows-.02)
    w.box("cement", x, .02, sill-.05, width+.24, .2, .1)
    w.box("cement", x, .012, sill+height+.09, width+.3, .06, .2)


def frame(w, x, width, height, thick=.3, mat="wire", base=BASE):
    for s in (-1, 1):
        w.box(mat, x+s*(width/2+.05), -thick/2+.02, base+height/2, .1, thick+.07, height)
    w.box(mat, x, -thick/2+.02, base+height+.05, width+.2, thick+.07, .1)


def shutter(g, w, x, width, height, low, thick=.3):
    """Roller door. Low is the height of its bottom edge."""
    frame(w, x, width, height, thick, "galv")
    w.box("galv", x, -thick-.2, BASE+height+.22, width+.2, .4, .42)
    n = max(1, round((BASE+height-low)/.1))
    for i in range(n):
        w.box("sheet", x, -thick+.02-.012*(i % 2), low+(i+.5)*(BASE+height-low)/n, width, .04, (BASE+height-low)/n)
    w.box("safety", x, -thick+.02, low+.04, width, .06, .08)
    g.collider(w.point(x, -thick+.02, (low+BASE+height)/2), (width, .06, BASE+height-low), w.yaw)


def warehouse(g):
    W, D, H, TOP = 18, 12, 5, 7.5
    g.asset("Warehouse_Walls", "Buildings")
    walls = sides(W, D)
    big = [(-5.4, BASE, 3.6, 3.6), (4.6, BASE, 3.6, 3.6)]
    glass = [[(-8, 2.5, 1.0, 1.6), (-2.2, 2.5, 1.6, 1.6), (1.2, 2.5, 1.6, 1.6), (7.8, 2.5, 1.2, 1.6)],
             [(-7.2, 2.5, 1.6, 1.6), (-.2, 2.5, 1.6, 1.6), (3.0, 2.5, 1.6, 1.6), (6.4, 2.5, 1.6, 1.6)],
             [(-1, 2.5, 1.6, 1.6), (2.2, 2.5, 1.6, 1.6), (4.8, 2.5, 1.2, 1.6)],
             [(-4.4, 2.5, 1.6, 1.6), (-1.4, 2.5, 1.6, 1.6), (1.6, 2.5, 1.6, 1.6)]]
    doors = [[*big, (-.5, BASE, 1.2, 2.3)], [(-3.6, BASE, 3.6, 3.6)], [(-3.8, BASE, 1.2, 2.3)], [(4.2, BASE, 1.2, 2.3)]]
    for k, w in enumerate(walls):
        w.g = g
        L = (W if k < 2 else D-.6)/2
        g.wall(w, "kiln", -L, L, 0, H, [*glass[k], *doors[k]])
        # Concrete plinth and band are cut by the doors.
        marks = sorted((x-a/2, x+a/2) for x, _, a, _ in doors[k])
        cursor = -L
        for a, b in (*marks, (L, L)):
            if a-cursor > .05:
                w.box("cement", (a+cursor)/2, .01, .25, a-cursor, .08, .5)
            cursor = b
        w.box("cement", 0, .02, 4.55, 2*L+(.1 if k < 2 else 0), .1, .26)
        for i, (x, s, a, h) in enumerate(glass[k]):
            window(w, x, s, a, h, seed=k*10+i)
        n = 5 if k < 2 else 3
        for i in range(n+1):
            x = -L+.2+(2*L-.4)*i/n
            if all(abs(x-c) > a/2+.32 for c, _, a, _ in (*doors[k], *glass[k])):
                w.box("kiln", x, .06, H/2, .4, .14, H)
    for x in (-5.4, 4.6):
        for s in (-1, 1):
            g.box("safety", (x+s*2.15, -6.35, .5), (.14, .14, 1.0))
            g.collider((x+s*2.15, -6.35, .5), (.14, .14, 1))
    shutter(g, walls[0], -5.4, 3.6, 3.6, 1.45)
    shutter(g, walls[0], 4.6, 3.6, 3.6, 3.5)
    shutter(g, walls[1], -3.6, 3.6, 3.6, 3.4)
    for w, x in ((walls[0], -.5), (walls[2], -3.8), (walls[3], 4.2)):
        frame(w, x, 1.2, 2.3)
        # The leaf stands open against the inner wall.
        w.box("teal", x+.63+.55, -.36, BASE+1.13, 1.12, .05, 2.24)
        w.box("galv", x+1.6, -.4, 1.1, .12, .05, .03)
        w.box("cement", x, .06, .06, 1.5, .5, .1)
    # Gable ends.
    for s in (-1, 1):
        a = [(s*9, y, z) for y, z in ((-6, H), (6, H), (0, TOP-.04))]
        b = [(s*8.7, *p[1:]) for p in a]
        g.closed([("kiln", a), ("kiln", b[::-1])]+[("kiln", (a[i-1], a[i], b[i], b[i-1])) for i in range(3)])
        for i in range(5):
            z = H+(i+.5)*.5
            g.collider((s*8.85, 0, z), (.3, 12*(1-(i+.5)/5), .5))
        g.lathe("cement", [(0, -.04), (.62, -.04), (.62, .04), (0, .04)], (s*9.0, 0, 5.95), "x", 28)
        for i in range(-4, 5):
            g.box("wire", (s*9.05, 0, 5.95+i*.11), (.03, 2*(.53**2-(i*.11)**2)**.5, .05))
    g.box("drumblue", (-.45, -6.09, 4.0), (3.2, .05, .7))
    g.text("chalk", "LOODS 12", lambda u, v: (-.45+u, -6.122, 3.82+v), .36)

    g.asset("Warehouse_Floor")
    g.mass("quay", (0, 0, 0), (W-.02, D-.02, 2*BASE))
    for x in (-4.5, 0, 4.5):
        g.box("wire", (x, 0, BASE+.001), (.02, D-.7, .002))
    for y in (-1.6, 1.6):
        g.box("safety", (0, y, BASE+.002), (W-1.5, .1, .003))

    g.asset("Warehouse_Roof")
    r = Random(21)
    slope = (6.45**2+(TOP-H+.19)**2)**.5
    for s in (-1, 1):
        def on(u, d, t, s=s):
            y = 6.45*(1-t/slope)
            return s*u, -s*y, H-.19+(TOP-H+.19)*t/slope+.1+d
        for x0, x1, mat in ((-9.3, -6.4, "box_rust"), (-6.4, -5.2, "dustyglass"), (-5.2, -.6, "sheet"), (-.6, .6, "dustyglass"), (.6, 5.2, "box_rust"), (5.2, 6.4, "dustyglass"), (6.4, 9.3, "sheet")):
            if mat != "dustyglass":
                g.ribbed(mat, on, x0, x1, 0, slope, .3, .045)
                continue
            # Roof lights in frames. The missing panes let daylight in.
            g.ribbed("sheet", on, x0, x1, 0, .9, .3, .045)
            g.ribbed("sheet", on, x0, x1, slope-.7, slope, .3, .045)
            for j in range(4):
                t0, t1 = .9+j*(slope-1.6)/4, .9+(j+1)*(slope-1.6)/4
                if r.random() < .5:
                    g.face("dustyglass", [on(x0, .02, t0), on(x1, .02, t0), on(x1, .02, t1), on(x0, .02, t1)])
                g.strut("galv", on(x0, .03, t0), on(x1, .03, t0), .06)
            for x in (x0, (x0+x1)/2, x1):
                g.strut("galv", on(x, .03, .9), on(x, .03, slope-.7), .05)
        for i in range(5):
            t = .25+i*(slope-.4)/4
            p = on(0, -.07, t)
            g.box("wood_dark", (0, p[1], p[2]), (17.4, .09, .12))
        for i in range(9):
            t = (i+.5)*slope/9
            p = on(0, 0, t)
            g.collider((0, p[1], p[2]-.06), (18.6, 6.45/9+.02, .28))
        g.hose("galv", [(-9.35, s*6.5, H-.12), (9.35, s*6.5, H-.16)], .08, 10)
        for x in (-8.75, 8.75):
            g.hose("galv", [(x, s*6.5, H-.2), (x, s*6.35, H-.5), (x, s*6.17, H-.7), (x, s*6.17, .1)], .055, 10)
    g.box("galv", (0, 0, TOP+.14), (18.6, .5, .05))
    for x in (-6, -2, 2, 6):
        for s in (-1, 1):
            g.strut("teal", (x, s*5.8, H), (x, 0, TOP-.18), .14, .16)
            for a, b in ((4, 0), (2, 0)):
                z = H+(TOP-.2-H)*(1-a/5.8)
                g.strut("teal", (x, s*a, H-.1), (x, s*a, z), .07)
                g.strut("teal", (x, s*(a-2 if a > 2 else 0), H-.1), (x, s*a, z), .07)
        g.strut("teal", (x, -5.75, H-.1), (x, 5.75, H-.1), .14, .16)
        g.strut("teal", (x, 0, H-.1), (x, 0, TOP-.25), .08)
        g.collider((x, 0, H-.1), (.14, 11.4, .18))
    for x in (-4, 4):
        g.cyl("wire", (x, 0, H-.1), (x, 0, H-.55), .012, 6)
        g.lathe(["wire", "wire", "wire", "lampglass"], [(0, 0), (.08, 0), (.12, -.1), (.34, -.28), (0, -.24)], (x, 0, H-.5), n=22)


def shed(g):
    W, D, F, B = 12, 8, 4.7, 4.0
    g.asset("Shed_Walls", "Buildings")
    top = lambda y: B+(F-B)*(D/2-y)/D
    for x in (-6, -2, 2, 6):
        for y in (-3.9, 3.9):
            g.ibeam("oxblood", (x*.985, y, .1), (x*.985, y, top(y)-.1), .18, .18)
            g.box("quay", (x*.985, y, .08), (.4, .4, .16))
        g.collider((x*.985, -3.9, 2.3), (.2, .2, 4.6))
    for s in (-1, 1):
        for z in (1.2, 2.4, 3.6):
            g.box("oxblood", (s*5.88, 0, z), (.08, 7.7, .1))
        n = 26
        for i in range(n):
            y0, y1 = -4+i*8/n, -4+(i+1)*8/n
            pts = [(y0, 0), (y0+.11, 0), (y0+.15, .04), (y1-.04, .04), (y1, 0)]
            for (a, d), (b, e) in zip(pts, pts[1:]):
                g.face("box_green", [(s*(6+d), a, .12), (s*(6+e), b, .12), (s*(6+e), b, top(b)), (s*(6+d), a, top(a))][::s])
        g.collider((s*6, 0, 2.2), (.1, 8, 4.4))
    back = Wall(g, (0, 4), (-1, 0))
    for a, b, z0 in ((-6, 2.4, .12), (2.4, 3.7, 2.4), (3.7, 6, .12)):
        g.ribbed("box_green", back.point, a, b, z0, B, .3, .04)
        g.collider(back.point((a+b)/2, 0, (z0+B)/2), (b-a, .1, B-z0))
    frame(back, 3.05, 1.2, 2.3, .1)
    for z in (1.2, 2.4, 3.6):
        g.box("oxblood", (2 if z < 2 else 0, 3.9, z), (7.8 if z < 2 else 11.7, .1, .08))
    g.asset("Shed_Floor")
    g.mass("tar", (0, 0, 0), (12, 8, 2*BASE))
    g.asset("Shed_Roof")
    point = lambda u, d, t: (u, t, top(t)+.04+d)
    for a, b, m in ((-6.3, -3.3, "sheet"), (-3.3, -2.1, "dustyglass"), (-2.1, 2.1, "sheet"), (2.1, 3.3, "dustyglass"), (3.3, 6.3, "sheet")):
        g.ribbed(m, point, a, b, -4.6, 4.3, .3, .045)
    for x in (-6, -2, 2, 6):
        g.ibeam("oxblood", (x*.985, -4.4, top(-4.4)-.13), (x*.985, 4.1, top(4.1)-.13), .16, .24)
    for i in range(5):
        y = -4.2+i*2
        g.box("oxblood", (0, y, top(y)-.02), (12.4, .08, .08))
    g.box("safety", (0, -4.58, top(-4.58)-.06), (12.6, .05, .3))
    for i in range(6):
        y = -4.6+(i+.5)*8.9/6
        g.collider((0, y, top(y)-.04), (12.6, 8.9/6, .22))


def office(g):
    W, D, UP, TOP, T = 10, 8, 3.3, 6.5, .28
    g.asset("Office_Walls", "Buildings")
    walls = sides(W, D)
    doors = [[(-3.2, 1.8)], [(3.8, 1.2)], [], [(-2.6, 1.2)]]
    low = [[(-.6, 2.0), (2.6, 2.6)], [(-3.4, 1.6)], [(-1.6, 1.8), (1.6, 1.8)], [(1.0, 2.0)]]
    high = [[(-3.2, 2.2), (-.2, 2.2), (2.9, 2.2)], [(3.4, 1.8), (-3.6, 1.6)], [(-1.6, 1.8), (1.6, 1.8)], [(-2.2, 1.8), (1.0, 2.0)]]
    for k, w in enumerate(walls):
        w.g = g
        L = (W if k < 2 else D-2*T)/2
        cuts = [(x, BASE, a, 2.35) for x, a in doors[k]]+[(x, BASE+1, a, 1.4) for x, a in low[k]]+[(x, UP+1, a, 1.4) for x, a in high[k]]
        g.wall(w, "chalk", -L, L, 0, TOP, cuts, T, "plaster")
        for x, a in low[k]:
            window(w, x, BASE+1, a, 1.4, T, 2, 1, mat="box_grey")
        for i, (x, a) in enumerate(high[k]):
            window(w, x, UP+1, a, 1.4, T, 2, 1, seed=30+k*4+i, mat="box_grey")
            w.box("teal", x, .012, UP+.52, a, .05, .74)
        for x, a in doors[k]:
            frame(w, x, a, 2.35, T, "teal")
            w.box("cement", x, .2, .05, a+.3, .5, .09)
            if a > 1.5:
                w.box("cement", x, .6, 2.72, a+1.0, 1.3, .14)
                g.collider(w.point(x, .6, 2.72), (a+1.0, 1.3, .14), w.yaw)
            w.box("autoglass", x+a/2+.5, -T-.07, BASE+1.15, .86, .02, 2.0)
            for s in (-1, 1):
                w.box("teal", x+a/2+.5+s*.45, -T-.07, BASE+1.15, .09, .05, 2.28)
                w.box("teal", x+a/2+.5, -T-.07, BASE+1.15+s*1.1, .9, .05, .1)
        ext = L if k < 2 else D/2
        w.box("cement", 0, .02, UP-.02, 2*ext+.08, .1, .2)
        w.box("cement", 0, .015, TOP-.05, 2*ext+.06, .08, .14)
    g.box("drumblue", (2.6, -4.04, 2.93), (3.2, .05, .5))
    g.text("chalk", "KANTOOR", lambda u, v: (2.6+u, -4.074, 2.8+v), .27)
    wall = blocks.Elevation(g, (5, 0), (0, 1))
    wall.width = D
    wall.drain(3.6, TOP)
    front = blocks.Elevation(g, (0, -4), (1, 0))
    front.width = W
    front.chips(-4.6, 1.5, 4)
    front.chips(1.05, 5.0, 7)
    # Partition with a doorway on both floors.
    for z, top in ((BASE, UP-.25), (UP, TOP-.02)):
        p = Wall(g, (.9, 0), (0, 1))
        g.wall(p, "plaster", -3.72, 2.5, z, top, [(-1.2, z, 1.1, 2.3)], .14)
        frame(p, -1.2, 1.1, 2.3, .14, "wood_dark", z)

    g.asset("Office_Floor")
    g.mass("quay", (0, 0, 0), (W-.02, D-.02, 2*BASE))
    g.box("tar", (0, 0, BASE+.001), (W-.6, D-.6, .004))
    g.asset("Office_Upper")
    # The stairwell stays open from X -1.9 to 2.48.
    for x0, x1, y0, y1 in ((-4.72, 4.72, -3.72, 2.55), (-4.72, -1.9, 2.55, 3.72), (2.48, 4.72, 2.55, 3.72)):
        g.mass("cement", ((x0+x1)/2, (y0+y1)/2, UP-.12), (x1-x0, y1-y0, .24))
        g.box("tar", ((x0+x1)/2, (y0+y1)/2, UP+.001), (x1-x0, y1-y0, .003))
    g.rail([(2.48, 2.6, UP), (-1.85, 2.6, UP), (-1.85, 3.68, UP)], "wire")
    for x, y in ((-2.6, -1.8), (3, -1.8), (-2.6, 1.4), (3, 1.4)):
        g.box("lampglass", (x, y, UP-.26), (1.2, .2, .04))
    g.asset("Office_Stairs")
    g.flight(-2.0, 3.15, BASE, 16, 1.0, (UP-BASE)/16, .28, "galv", rails=(-1,))
    g.asset("Office_Roof")
    g.mass("cement", (0, 0, TOP+.1), (W+.1, D+.1, .2))
    g.box("tar", (0, 0, TOP+.202), (W-.3, D-.3, .006))
    for x, y, a, b in ((0, -3.97, W+.12, .16), (0, 3.97, W+.12, .16), (-4.97, 0, .16, D-.2), (4.97, 0, .16, D-.2)):
        g.mass("chalk", (x, y, TOP+.42), (a, b, .46))
        g.box("galv", (x, y, TOP+.67), (a+.06, b+.06, .04))
    for x, y in ((-2.6, -1.8), (3, -1.8), (-2.6, 1.4), (3, 1.4)):
        g.box("lampglass", (x, y, TOP-.02), (1.2, .2, .04))
    g.box("box_grey", (-2.8, 1.2, TOP+.75), (1.7, 1.2, 1.0))
    for i in range(8):
        g.box("wire", (-2.8, .59, TOP+.42+i*.09), (1.4, .02, .05))
    g.collider((-2.8, 1.2, TOP+.75), (1.7, 1.2, 1.0))
    g.box("teal", (3.4, 2.8, TOP+.4), (1.1, 1.1, .4))
    g.collider((3.4, 2.8, TOP+.4), (1.1, 1.1, .4))
    g.cyl("galv", (3.9, -3.2, TOP+.2), (3.9, -3.2, TOP+3.4), .03, 8)
    for i in range(5):
        g.cyl("galv", (3.9-.45+.06*i, -3.2, TOP+2.3+i*.22), (3.9+.45-.06*i, -3.2, TOP+2.3+i*.22), .01, 5)


def cabin(g):
    g.asset("SiteCabin", "Buildings")
    W, D, F, H = 6, 2.5, .26, 2.75
    for x in (-2.6, 0, 2.6):
        for y in (-.95, .95):
            g.box("quay", (x, y, .05), (.4, .4, .1))
    g.mass("box_grey", (0, 0, .18), (W, D, .16))
    g.box("silt", (0, 0, F+.001), (W-.16, D-.16, .004))
    g.mass("box_grey", (0, 0, H+.07), (W+.08, D+.08, .14))
    walls = sides(W, D)
    cuts = [[(-1.9, F, .95, 2.1), (.4, 1.15, 1.4, 1.05), (2.1, 1.15, 1.0, 1.05)], [(-1.4, 1.15, 1.4, 1.05), (1.4, 1.15, 1.4, 1.05)], [], [(0, 1.15, 1.0, 1.05)]]
    for k, w in enumerate(walls):
        w.g = g
        L = W/2 if k < 2 else D/2-.08
        g.wall(w, "truck_white", -L, L, F, H, cuts[k], .08, "chalk")
        n = round(2*L/.5)
        for i in range(n+1):
            x = -L+2*L*i/n
            if all(abs(x-c) > a/2+.1 for c, _, a, _ in cuts[k]):
                w.box("box_grey", x, .012, (F+H)/2, .05, .024, H-F)
        for x, s, a, h in cuts[k]:
            if s > 1:
                window(w, x, s, a, h, .08, 2, 1, mat="box_grey")
            else:
                frame(w, x, a, h, .08, "drumblue", F)
        w.box("drumblue", 0, .004, H-.12, 2*L, .04, .2)
    # Door folded outwards.
    g.box("drumblue", (-2.4, -1.72, F+1.05), (.045, .92, 2.06))
    g.box("galv", (-2.43, -2.05, 1.3), (.05, .12, .03))
    g.collider((-2.4, -1.72, F+1.05), (.05, .92, 2.06))
    g.mass("galv", (-1.9, -1.5, .07), (1.0, .5, .14))
    g.box("box_grey", (2.3, .98, 2.2), (.8, .3, .3))
    g.box("silt", (1.6, .75, .98), (2.4, .7, .05))
    for x in (.5, 2.7):
        g.box("wire", (x, .75, .62), (.04, .6, .7))
    g.collider((1.6, .75, .64), (2.4, .7, .74))


def small(g):
    g.asset("GateHouse", "Buildings")
    S, T = 2.6, .16
    g.mass("quay", (0, 0, BASE/2), (3.0, 3.0, BASE))
    walls = sides(S, S)
    cuts = [[(0, 1.1, 2.0, 1.2)], [(-.55, BASE, .95, 2.25), (.65, 1.1, .9, 1.2)], [(0, 1.1, 1.9, 1.2)], [(0, 1.1, 1.9, 1.2)]]
    for k, w in enumerate(walls):
        w.g = g
        L = S/2 if k < 2 else S/2-T
        g.wall(w, "chalk", -L, L, BASE, 2.7, cuts[k], T, "plaster")
        for x, s, a, h in cuts[k]:
            if s > 1:
                window(w, x, s, a, h, T, 2 if a > 1 else 1, 1, mat="teal")
                w.box("kiln", x, .012, .62, a+.2, .06, .82)
            else:
                frame(w, x, a, h, T, "teal")
    g.mass("cement", (0, 0, 2.79), (3.3, 3.3, .18))
    g.box("teal", (0, 0, 2.79), (3.34, 3.34, .08))
    g.box("silt", (0, -.88, 1.0), (2.2, .5, .05))
    g.collider((0, -.88, .98), (2.2, .5, .09))
    g.box("lampglass", (0, 0, 2.69), (.9, .18, .03))

    g.asset("PumpHouse")
    # Closed: cover, no interior.
    g.mass("kiln", (0, 0, 1.6), (5, 4, 3.2))
    g.box("cement", (0, 0, .2), (5.1, 4.1, .4))
    g.mass("cement", (0, 0, 3.3), (5.5, 4.5, .2))
    for w, spots in zip(sides(5, 4), ([("door", -1.2), ("vent", 1.2)], [("vent", -1.2), ("vent", 1.2)], [("vent", 0)], [("door", 0)])):
        w.g = g
        for kind, x in spots:
            if kind == "door":
                w.box("wire", x, .05, 1.27, 1.7, .08, 2.3)
                for s in (-1, 1):
                    w.box("teal", x+s*.39, .09, 1.25, .76, .05, 2.2)
                    for i in range(6):
                        w.box("teal", x+s*.39, .125, 1.7+i*.08, .5, .03, .05)
                w.box("wire", x+.1, .13, 1.2, .05, .05, .2)
                w.box("safety", x-.39, .119, 1.35, .22, .006, .2)
            else:
                w.box("cement", x, .03, 2.2, 1.3, .1, 1.0)
                w.box("black", x, .07, 2.2, 1.12, .04, .82)
                for i in range(8):
                    w.box("galv", x, .1, 1.84+i*.1, 1.12, .05, .055)
    e = blocks.Elevation(g, (-2.5, 0), (0, -1))
    e.width = 4
    e.chips(1.2, 1.3, 12)

    g.asset("Canopy")
    # Drive-through roof.
    for x in (-3.6, 3.6):
        for y in (-2.4, 2.4):
            g.ibeam("teal", (x, y, .1), (x, y, 4.4), .2, .2)
            g.box("quay", (x, y, .35), (.5, .5, .7))
            g.collider((x, y, 2.3), (.22, .22, 4.4))
            g.collider((x, y, .35), (.5, .5, .7))
            g.strut("teal", (x, y, 3.6), (x*.77, y, 4.35), .09)
        g.ibeam("teal", (x, -3, 4.52), (x, 3, 4.52), .16, .24)
    for y in (-2.4, 0, 2.4):
        g.ibeam("teal", (-4, y, 4.72), (4, y, 4.72), .12, .16)
    g.ribbed("sheet", lambda u, d, t: (u, t, 4.82+d), -4.1, 4.1, -3.1, 3.1, .3, .045)
    for y in (-3.1, 3.1):
        g.box("box_ochre", (0, y, 4.78), (8.2, .06, .34))
    for x in (-4.1, 4.1):
        g.box("box_ochre", (x, 0, 4.78), (.06, 6.2, .34))
    g.collider((0, 0, 4.78), (8.2, 6.2, .24))

    g.asset("LoadingDock")
    # Lorry height, steps at the left.
    g.mass("quay", (.6, 0, .55), (6, 2.6, 1.1))
    g.box("galv", (.6, -1.29, 1.05), (6, .06, .12))
    for i in range(6):
        g.box("safety" if i % 2 else "wire", (-1.9+i, -1.303, .82), (1, .012, .16))
    for x in (-1.2, .6, 2.4):
        g.box("black", (x, -1.36, .62), (.3, .16, .46))
    for i in range(5):
        g.mass("quay", (-2.4-.3*(5-i)+.15, .5, (i+1)*.0917), (.3, 1.4, (i+1)*.1833))
    g.rail([(-2.35, 1.2, 1.1), (3.55, 1.2, 1.1)])


def furniture(g):
    g.asset("Desk", "Interior")
    g.box("silt", (0, 0, .74), (1.6, .75, .04))
    for s in (-1, 1):
        g.box("box_grey", (s*.56, .02, .37), (.42, .66, .7))
        for i in range(3):
            g.box("box_grey", (s*.56, -.32, .15+i*.23), (.39, .02, .21))
            g.box("wire", (s*.56, -.34, .2+i*.23), (.14, .02, .02))
    g.box("wire", (.1, .12, 1.0), (.52, .05, .34))
    g.box("autoglass", (.1, .09, 1.0), (.47, .012, .29))
    g.box("wire", (.1, .15, .82), (.06, .05, .16))
    g.box("wire", (.1, .13, .765), (.24, .18, .015))
    g.box("wire", (.08, -.16, .772), (.42, .14, .02))
    for i in range(4):
        g.box("lampglass", (-.5+.01*i, -.08, .765+i*.004), (.21, .3, .003), i*5)
    g.collider((0, 0, .38), (1.6, .75, .76))
    g.asset("Chair")
    g.box("teal", (0, 0, .47), (.46, .45, .07))
    g.box("teal", (0, .22, .8), (.42, .06, .42))
    g.strut("wire", (0, .2, .45), (0, .24, .7), .06, .03)
    g.cyl("wire", (0, 0, .1), (0, 0, .45), .03, 10)
    for i in range(5):
        a = tau*i/5
        g.strut("wire", (0, 0, .12), (.28*cos(a), .28*sin(a), .08), .04)
        g.ball("black", (.28*cos(a), .28*sin(a), .035), (.035, .035, .035), 8)
    g.asset("FilingCabinet")
    g.box("box_grey", (0, 0, .67), (.48, .6, 1.32))
    for i in range(4):
        g.box("box_grey", (0, -.305, .18+i*.325), (.44, .02, .305))
        g.box("wire", (0, -.325, .24+i*.325), (.14, .02, .02))
        g.box("lampglass", (0, -.318, .3+i*.325), (.09, .006, .04))
    g.collider((0, 0, .67), (.48, .62, 1.34))
    g.asset("Lockers")
    g.box("teal", (0, 0, 1.0), (1.2, .5, 1.8))
    for i in range(4):
        x = -.45+i*.3
        g.box("teal", (x, -.255, 1.0), (.28, .02, 1.74))
        g.box("wire", (x+.09, -.27, 1.0), (.025, .02, .1))
        for k in range(4):
            for z in (.3, 1.66):
                g.box("wire", (x, -.267, z+k*.035), (.15, .006, .012))
        g.box("wire", (x, 0, .05), (.04, .4, .1))
    g.collider((0, 0, .95), (1.2, .52, 1.9))


def build(g):
    warehouse(g)
    shed(g)
    office(g)
    cabin(g)
    small(g)
    furniture(g)

"""Playground between the blocks. Pivot on the ground."""
from math import cos, pi, sin, sqrt, tau
from random import Random

GROUP = "Playground"


def chain(g, a, b, r=.008):
    g.cyl("flats_rust", a, b, r, 5)


def build(g):
    rng = Random(11)
    g.new("Swings", GROUP, "Schommels")
    for s in (-1, 1):
        for y in (-.75, .75): g.cyl("flats_yellow", (s*1.75, y, 0), (s*1.6, 0, 2.3), .035, 10)
        g.cyl("flats_yellow", (s*1.71, -.52, .7), (s*1.71, .52, .7), .024, 8); g.collider((s*1.68, 0, 1.15), (.1, .8, 2.3))
    g.cyl("flats_signal", (-1.68, 0, 2.3), (1.68, 0, 2.3), .04, 12); g.collider((0, 0, 2.3), (3.3, .1, .1))
    for x in (-1.05, -.6): chain(g, (x, 0, 2.27), (x, -.18, .52))
    g.block("flats_ply", (-.825, -.18, .5), (.5, .2, .035), c=.008)
    chain(g, (.45, 0, 2.27), (.47, .05, .3)); chain(g, (.9, 0, 2.27), (.9, .02, 1.1))
    with g.at((.5, .08, .2), (0, 62, 10)): g.block("flats_ply", (.1, 0, 0), (.5, .2, .035), c=.008)
    g.new("Slide", GROUP, "Glijbaan")
    top, y0, y1 = 1.9, .9, -2.1
    for s in (-1, 1):
        g.cyl("flats_signal", (s*.27, 1.9, 0), (s*.27, y0+.1, top), .024, 10)
        g.tube("flats_signal", [(s*.27, 1.55, .75), (s*.3, y0+.05, top+.6), (s*.3, y0-.35, top+.55), (s*.29, y0-.7, top-.1)], .02, 8)
        g.cyl("flats_signal", (s*.27, .2, 0), (s*.27, .5, top-.12), .024, 10)
    for i in range(8): t = (i+.6)/8; g.block("flats_rust", (0, 1.9-t*(1.0-.1), top*t), (.54, .09, .025), c=.004)
    g.block("flats_rust", (0, y0-.12, top), (.56, .5, .04), c=.006)
    path = [(y0-.35, top+.02), (y0-.55, top-.06), (-1.35, .45), (-1.75, .3), (y1-.05, .28)]
    for (a, b), (c, d) in zip(path, path[1:]):
        for z in (0, -.012): g.face("flats_galv", [(-.24, c, d+z), (.24, c, d+z), (.24, a, b+z), (-.24, a, b+z)][::1 if z == 0 else -1])
        for s in (-1, 1): g.hull("flats_steelblue", [(s*(.24+e), y, z+h) for e in (0, .025) for y, z in ((a, b), (c, d)) for h in (-.03, .13)])
    g.cyl("flats_signal", (0, -1.6, 0), (0, -1.6, .33), .025, 8)
    for i in range(9): t = (i+.5)/9; g.collider((0, .5-t*2.0, .3+(top-.3)*(1-t)-.1), (.54, 2.0/9, .3))
    for i in range(6): t = (i+.5)/6; g.collider((0, 1.9-t*.9, top*t), (.54, .16, .12))
    g.collider((0, y0-.12, top), (.56, .5, .06))
    g.new("ClimbDome", GROUP, "Klimkoepel")
    R, n, levels = 1.5, 10, 4
    def node(j, i): a, e = tau*(i+.5*(j % 2))/n, pi/2*j/levels; return (R*cos(a)*cos(e), R*sin(a)*cos(e), R*sin(e))
    for j in range(levels):
        for i in range(n):
            mat = ("flats_yellow", "flats_signal", "flats_steelblue", "flats_yellow")[j]
            if j and (j, i) != (2, 7): g.cyl(mat, node(j, i), node(j, i+1), .018, 7)
            k = i if j % 2 == 0 else i+1
            if j+1 < levels:
                g.cyl(mat, node(j, i), node(j+1, k), .018, 7)
                if (j, i) != (1, 3): g.cyl(mat, node(j, i), node(j+1, k-1), .018, 7)
            else: g.cyl(mat, node(j, i), (0, 0, R), .018, 7)
    for a in range(5):
        t = tau*a/5+.3; g.collider((R*.86*cos(t), R*.86*sin(t), .6), (.1, .9, 1.2), t*180/pi)
    g.collider((0, 0, 1.4), (1.3, 1.3, .16))
    g.new("Seesaw", GROUP, "Wip")
    with g.at((0, 0, .5), (0, 11, 0)):
        g.block("flats_doorred", (0, 0, 0), (3.1, .22, .05), c=.01)
        for s in (-1, 1): g.tube("flats_galv", [(s*1.05, -.1, 0), (s*1.05, -.1, .22), (s*1.05, .1, .22), (s*1.05, .1, 0)], .014, 8); g.block("flats_ply", (s*1.35, 0, .035), (.32, .28, .03), c=.008)
        g.collider((0, 0, 0), (3.1, .22, .06))
    for s in (-1, 1): g.cyl("flats_steelblue", (s*.24, 0, 0), (0, 0, .48), .03, 10)
    g.cyl("flats_steelblue", (0, -.18, .47), (0, .18, .47), .035, 12)
    g.new("Roundabout", GROUP, "Draaimolen")
    with g.at((0, 0, .02), (3, 2, 20)):
        g.lathe("flats_rust", [(1.05, .16), (1.08, .2), (1.05, .23)], 28); g.lathe("flats_ply", [(1.0, .232), (1.0, .24)], 28)
        g.cyl("flats_steelblue", (0, 0, 0), (0, 0, .95), .055, 14); g.lathe("flats_signal", [(.26, .92), (.27, .94), (.26, .96)], 20)
        for i in range(6):
            a = tau*i/6
            if i != 4: g.tube(("flats_yellow", "flats_signal")[i % 2], [(.05*cos(a), .05*sin(a), .78), (.8*cos(a), .8*sin(a), .84), (.98*cos(a), .98*sin(a), .72), (.98*cos(a), .98*sin(a), .23)], .018, 8)
    g.collider((0, 0, .13), (1.8, 1.8, .26)); g.collider((0, 0, .5), (.35, .35, 1.0))
    g.new("Turtle", GROUP, "Betonnen schildpad")
    def dome(mat, c, r, n=20, low=0):
        rows = [[(c[0]+r[0]*cos(tau*i/n)*cos(e), c[1]+r[1]*sin(tau*i/n)*cos(e), c[2]+r[2]*sin(e)) for i in range(n)] for e in (low, .3, .62, .95, 1.25)]
        for a, b in zip(rows, rows[1:]):
            for i in range(n): g.face(mat, (a[i-1], a[i], b[i], b[i-1]))
        g.face(mat, rows[-1])
    dome("flats_teal", (0, 0, .22), (.95, .75, .72)); g.lathe("flats_concrete", [(.86, 0), (.9, .14), (.84, .26)], 20)
    g.ball("flats_concrete", (-1.17, 0, .5), (.27, .2, .2), 16); g.hull("flats_concrete", [(-.75, -.14, .1), (-.75, .14, .1), (-.75, -.14, .4), (-.75, .14, .4), (-1.15, -.13, .32), (-1.15, .13, .32), (-1.15, -.13, .6), (-1.15, .13, .6)])
    for s in (-1, 1):
        g.ball("black", (-1.33, s*.135, .57), (.045, .045, .045), 8)
        for x in (-.62, .62): g.ball("flats_concrete", (x, s*.74, .06), (.27, .2, .17), 12)
        g.collider((0, s*.45, .3), (1.5, .5, .6))
    def on(a, e, lift=.004): return ((.95+lift)*cos(a)*cos(e), (.75+lift)*sin(a)*cos(e), .22+(.72+lift)*sin(e))
    ring = [on(tau*i/6, .98) for i in range(7)]; g.tube("flats_concrete", ring, .024, 6)   # cast scute pattern
    for i in range(6): g.tube("flats_concrete", [on(tau*i/6, .98-.11*k) for k in range(8)], .024, 6)
    g.cyl("flats_concrete", (.9, 0, .16), (1.18, 0, .1), .09, 8, .02); g.collider((0, 0, .45), (1.5, 1.0, .9)); g.collider((-1.2, 0, .4), (.55, .45, .75))
    g.new("Sandbox", GROUP, "Zandbak")
    for s in (-1, 1): g.block("flats_doorblue", (0, s*1.4, .14), (3, .2, .28), c=.02, hit=True); g.block("flats_doorblue", (s*1.4, 0, .14), (.2, 2.6, .28), c=.02, hit=True);
    for a in (-1, 1):
        for b in (-1, 1): g.block("flats_ply", (a*1.2, b*1.2, .3), (.6, .6, .03), c=.008)
    def h(i, j): return .1+.05*sin(i*1.7+j)+.05*cos(j*1.3-i*.6)
    for i in range(8):
        for j in range(8): g.face("flats_sand", [(-1.3+(i+p)*.325, -1.3+(j+q)*.325, h(i+p, j+q)) for p, q in ((0, 0), (1, 0), (1, 1), (0, 1))])
    g.lathe("flats_signal", [(.07, .2), (.1, .36), (.09, .36), (.065, .22)], 12, center=(.4, -.3)); g.collider((0, 0, .06), (2.7, 2.7, .12))
    g.new("PingPong", GROUP, "Betonnen tafeltennistafel")
    g.block("flats_screed", (0, 0, .73), (2.74, 1.52, .08), c=.015, hit=True); g.block("flats_teal", (0, 0, .772), (2.6, 1.4, .006), c=.002); g.box("flats_enamel", (0, 0, .777), (2.6, .02, .004))
    for s in (-1, 1): g.hull("flats_concrete", [(s*x, y, z) for x in (.7, .85) for y, z in ((-.35, 0), (.35, 0), (-.55, .69), (.55, .69))]); g.collider((s*.78, 0, .35), (.16, .9, .69))
    g.block("flats_grey", (0, 0, .85), (.012, 1.6, .15), c=.003)
    g.new("CarpetRack", GROUP, "Kloprek")
    for x in (-1.1, 1.1): g.cyl("flats_green", (x, 0, 0), (x, 0, 1.9), .035, 10); g.cyl("flats_green", (x, -.35, 1.35), (x, .35, 1.35), .022, 8)
    for y, z in ((0, 1.9), (-.35, 1.35), (.35, 1.35)): g.cyl("flats_green", (-1.25, y, z), (1.25, y, z), .024, 8)
    g.collider((0, 0, 1.6), (2.4, .1, .6))
    for x in (-1.1, 1.1): g.collider((x, 0, .7), (.09, .09, 1.4))
    # A rug that never came back in
    rug = [(-.42, .55), (-.4, 1.0), (-.38, 1.35), (-.35, 1.38), (-.31, 1.35), (-.28, .95), (-.3, .7)]
    for (a, b), (c, d) in zip(rug, rug[1:]):
        for i in range(8):
            x0, x1 = -.75+i*.16, -.59+i*.16; w = lambda x: .025*sin(x*17)
            g.face("red" if i not in (0, 7) else "flats_cloth", [(x0, a+w(x0), b), (x1, a+w(x1), b), (x1, c+w(x1), d), (x0, c+w(x0), d)])
    g.new("Bench", GROUP, "Bankje")
    for s in (-1, 1): g.hull("flats_concrete", [(s*x, y, z) for x in (.62, .74) for y, z in ((-.24, 0), (.26, 0), (-.24, .4), (.18, .4))]); g.hull("flats_concrete", [(s*x, y, z) for x in (.62, .74) for y, z in ((.16, .35), (.27, 0), (.28, .86), (.35, .86))]); g.collider((s*.68, 0, .3), (.12, .5, .6))
    for i, y in enumerate((-.19, -.06, .07)): g.block("flats_doorblue", (0 if i != 1 else -.15, y, .42), (1.8 if i != 1 else 1.4, .11, .04), c=.008)
    with g.at((0, .235, .68), (10, 0, 0)):
        g.block("flats_doorblue", (0, 0, .1), (1.8, .035, .12), c=.008)
    g.collider((0, 0, .41), (1.8, .42, .07)); g.collider((0, .26, .72), (1.8, .06, .3))

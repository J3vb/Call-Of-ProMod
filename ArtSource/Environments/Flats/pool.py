"""Open-air pool, drained. The water line rim lies at z = 0, basins go down.

Wall pieces: the basin is on the -Y side. The shallow end is 1.4 m deep, the deep end 2.8 m.
"""
from math import cos, pi, sin, tau
from random import Random

from core import breach, gravel, ragged
from interior import deck

GROUP = "Pool"
SHALLOW, DEEP = 1.4, 2.8


def coping(g, x0, x1, chipped=None):
    for k in range(round((x1-x0)/.5)):
        x = x0+.25+k*.5
        if chipped and k in chipped:
            continue
        g.block("flats_screed", (x, .16, -.03), (.49, .4, .1), c=.02)
    g.block("flats_poolblue", ((x0+x1)/2, -.012, -.17), (x1-x0, .03, .15), c=.004)
    g.box("flats_seal", ((x0+x1)/2, -.004, -.262), (x1-x0, .012, .03))


def wall(g, name, label, depth, seed):
    g.new(name, GROUP, label)
    g.box("flats_pooltile", (0, .12, -depth/2-.04), (3, .24, depth-.08)); g.collider((0, .15, -depth/2), (3, .3, depth))
    coping(g, -1.5, 1.5, (Random(seed).randrange(6),))
    for z in ((-.95,) if depth < 2 else (-.95, -1.9)): g.box("flats_poolblue", (0, -.002, z), (3, .008, .075))
    if depth > 2:
        g.cyl("flats_galv", (.9, .01, -2.45), (.9, -.03, -2.45), .13, 16)
        for i in range(5): g.box("black", (.9, -.032, -2.53+i*.04), (.17, .006, .014))


def basin(g):
    wall(g, "PoolWall", "Zwembadwand ondiep", SHALLOW, 3); wall(g, "PoolWallDeep", "Zwembadwand diep", DEEP, 5)
    rng = Random(16)
    g.new("PoolWallBreach", GROUP, "Zwembadwand kapot")
    breach(g, "flats_pooltile", rng, -1.5, 1.5, -SHALLOW, -.08, 0, .24, ragged(rng, .2, -.62, 1.5, .95, 18, .4), "flats_screed")
    coping(g, -1.5, 1.5, (2, 3)); g.box("flats_earth", (.2, .3, -.7), (2.6, .02, 1.25)); g.collider((.2, .3, -.7), (3, .06, 1.4))
    gravel(g, rng, 34, (-.7, 1.1, -.8, -.05), (.06, .22), ("flats_break", "flats_pooltile", "flats_screed"), -SHALLOW)
    g.new("PoolFloor", GROUP, "Zwembadbodem"); deck(g, -1.5, 1.5, -1.5, 1.5, 0, "flats_pooltile"); g.box("flats_poolblue", (0, 0, .001), (.3, 3, .006))
    g.box("flats_earth", (-.95, .7, .002), (.8, 1.3, .005))
    for _ in range(26): g.shard("flats_poolwhite", (rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4), .012), (.12, .1), .012, rng, 8)
    g.new("PoolSlope", GROUP, "Zwembadhelling")
    drop = DEEP-SHALLOW; n = 6.0   # Two bays long, so the basin stays on the grid
    v = [(-1.5, -n/2, 0), (1.5, -n/2, 0), (1.5, n/2, -drop), (-1.5, n/2, -drop)]; w = [(x, y, z-.22) for x, y, z in v]
    g.convex("flats_pooltile", [v, w, *([v[i-1], v[i], w[i], w[i-1]] for i in range(4))])
    g.face("flats_poolblue", [(-.15, -n/2, .004), (.15, -n/2, .004), (.15, n/2, .004-drop), (-.15, n/2, .004-drop)])
    for i in range(18):   # Narrow steps stand in for the ramp, below the 45 cm step limit
        g.collider((0, -n/2+(i+.5)*n/18, -drop*(i+.5)/18-.11), (3, n/18, .22))
    g.new("PoolCorner", GROUP, "Zwembadhoek")
    g.block("flats_screed", (.16, .16, -.03), (.4, .4, .1), c=.02); g.box("flats_pooltile", (.12, .12, -DEEP/2-.04), (.24, .24, DEEP-.08)); g.collider((.15, .15, -DEEP/2), (.3, .3, DEEP))
    g.new("PoolSteps", GROUP, "Zwembadtrap")
    for i in range(7):
        d = .3*(7-i); z = -SHALLOW+.2*i
        g.block("flats_pooltile", (0, -d/2, z+.1), (3, d, .2), c=.01, hit=True); g.block("flats_poolblue", (0, -d+.02, z+.2), (3, .05, .012), c=.003)
    for x in (-.7, .7): g.tube("flats_galv", [(x, .25, 0), (x, .25, .8), (x, .1, .92), (x, -1.7, -.35), (x, -1.9, -.5), (x, -1.9, -1.2)], .022, 10)


def fittings(g):
    g.new("PoolLadder", GROUP, "Zwembadladder")
    for x in (-.25, .25):
        arc = [(x, .42, 0), (x, .42, .55)]+[(x, .15+.27*cos(a), .55+.27*sin(a)) for a in (pi*k/8 for k in range(1, 8))]+[(x, -.12, .55), (x, -.12, -1.25)]
        g.tube("flats_galv", arc, .021, 10); g.lathe("flats_rust", [(.05, 0), (.05, .02), (.024, .035)], 12, center=(x, .42))
        g.cyl("flats_galv", (x, -.12, -.95), (x, 0, -.95), .015, 8)
    for i in range(4): g.block("flats_galv", (0, -.12, -.25-i*.27), (.5, .08, .025), c=.005)
    g.collider((0, -.12, -.35), (.55, .06, 1.8))
    g.new("StartBlock", GROUP, "Startblok")
    g.hull("flats_screed", [(x, y, z) for x in (-.28, .28) for y, z in ((-.12, 0), (.42, 0), (-.3, .55), (-.3, .68), (.42, .76), (.42, .6))])
    with g.at((0, .06, .722), (6.3, 0, 0)): g.block("flats_poolblue", (0, 0, 0), (.5, .64, .02), c=.006)
    g.collider((0, .06, .36), (.56, .7, .72))
    g.new("LifeguardChair", GROUP, "Badmeesterstoel")
    for s in (-1, 1):
        g.cyl("flats_enamel", (s*.5, -.55, 0), (s*.33, -.1, 1.9), .028, 10); g.cyl("flats_enamel", (s*.5, .6, 0), (s*.33, .3, 2.75), .028, 10)
        g.cyl("flats_enamel", (s*.33, -.12, 2.15), (s*.33, .33, 2.15), .02, 8); g.cyl("flats_enamel", (s*.33, -.12, 1.85), (s*.33, -.12, 2.15), .02, 8)
        g.cyl("flats_enamel", (s*.47, -.47, .35), (s*.46, .57, .35), .016, 8)
    for i in range(6): t = .12+i*.145; g.cyl("flats_rust", (-(.5-.17*t), -.55+.45*t, 1.9*t), (.5-.17*t, -.55+.45*t, 1.9*t), .015, 8)
    for i in range(5): g.block("flats_ply", (0, -.12+i*.1, 1.87), (.68, .085, .025), c=.005)
    for i in range(3): g.block("flats_ply", (0, .32, 2.3+i*.17), (.66, .022, .13), c=.005)
    g.collider((0, .1, 1.86), (.7, .55, .08)); g.collider((0, .32, 2.45), (.7, .06, .6)); g.collider((0, 0, .9), (.8, .5, 1.75))
    g.new("ShowerPost", GROUP, "Buitendouche")
    g.block("flats_screed", (0, 0, .04), (1.3, 1.3, .08), c=.02, hit=True); g.lathe("flats_seal", [(.09, .082), (.01, .081)], 12)
    g.block("flats_pooltile", (0, .45, 1.15), (.5, .3, 2.14), c=.01, hit=True); g.block("flats_screed", (0, .45, 2.25), (.6, .4, .07), c=.015)
    for s in (-1, 1): g.tube("flats_galv", [(s*.12, .29, .9), (s*.12, .24, .95), (s*.12, .24, 2.05), (s*.12, .02, 2.12), (s*.12, 0, 2.06)], .014, 8); g.lathe("flats_galv", [(.07, 2.02), (.075, 2.035), (.015, 2.07)], 14, center=(s*.12, 0)); g.cyl("flats_poolblue", (s*.12, .24, 1.1), (s*.12, .18, 1.1), .035, 8)


def tower(g):
    """Leaning concrete blade with a folded stair behind it, the pool's landmark."""
    g.new("DiveTower", GROUP, "Duiktoren")
    P, w = 3.0, .32
    g.hull("flats_concrete", [(s*w/2, y, z) for s in (-1, 1) for y, z in ((.6, -.3), (1.75, -.3), (1.1, 1.3), (.35, 1.3))])
    g.hull("flats_concrete", [(s*w/2, y, z) for s in (-1, 1) for y, z in ((1.1, 1.3), (.35, 1.3), (1.0, P-.2), (-.6, P-.2))])
    g.collider((0, 1.0, .5), (w, 1.0, 1.6)); g.collider((0, .55, 2.05), (w, 1.1, 1.5))
    g.block("flats_screed", (0, -.1, P-.11), (1.9, 3.4, .22), c=.03, hit=True)
    g.block("flats_poolblue", (0, -1.79, P-.11), (1.9, .03, .16), c=.006); g.block("flats_seal", (0, -.6, P+.005), (.75, 2.3, .02), c=.004)
    # Stair with sixteen steps, landing on the back edge of the platform.
    n, run = 16, .27
    for i in range(n-1):
        z, y = (i+1)*P/n, 1.6+(n-1-i-.5)*run
        g.block("flats_screed", (0, y, z-.035), (1.0, run+.05, .07), c=.01); g.collider((0, y, z-.09), (1.0, run, .18))
    y1 = 1.6+(n-1)*run
    g.hull("flats_concrete", [(s*.13, y, z) for s in (-1, 1) for y, z in ((1.6, P-.12), (1.6, P-.42), (y1, .06), (y1, -.2))])
    for s in (-1, 1):
        x = s*.48
        g.tube("flats_steelblue", [(x, y1-.1, 1.05), (x, 1.6, P+1.0), (s*.9, 1.55, P+1.0), (s*.9, -.9, P+1.0), (s*.9, -.9, P)], .022, 10)
        g.tube("flats_steelblue", [(x, y1-.1, .6), (x, 1.6, P+.5), (s*.9, 1.55, P+.5), (s*.9, -.9, P+.5)], .014, 8)
        for i in range(0, n, 3): t = i/(n-1); g.cyl("flats_steelblue", (x, y1-.1-t*(y1-1.7), P*t+.1), (x, y1-.1-t*(y1-1.7), P*t+1.08), .016, 8)
        for y in (-.1, .75, 1.55): g.cyl("flats_steelblue", (s*.9, y, P), (s*.9, y, P+1.0), .018, 8)
        g.collider((s*.9, .33, P+.95), (.05, 2.5, .12)); g.collider((s*.7, 1.55, P+.95), (.42, .05, .12))


def cabins(g):
    rng = Random(9)
    g.new("PoolCabins", GROUP, "Kleedhokjes")
    n, w, d, h = 4, 1.1, 1.3, 2.15
    L = n*w
    g.block("flats_screed", (0, 0, .05), (L+.3, d+.5, .1), c=.02, hit=True)
    for i in range(n+1):
        x = -L/2+i*w; g.block("flats_frame", (x, .05, .1+h/2), (.05, d-.1, h), c=.005, hit=True)
    for i in range(round(L/.14)): g.block("flats_frame", (-L/2+.07+i*.14, d/2, .1+h/2), (.13, .025, h), c=.004)
    g.collider((0, d/2, .1+h/2), (L, .05, h))
    for i in range(n):
        x = -L/2+(i+.5)*w; mat = ("flats_doorblue", "flats_ochre", "flats_doorred", "flats_mint")[i]
        g.block("flats_ply", (x, .4, .55), (w-.06, .3, .035), c=.005)
        with g.at((x-w/2+.04, -d/2+.02, .28), (0, (0, 0, 7, 0)[i], (0, -72, -35, -8)[i])):
            for k in range(7): g.block(mat, (.07+k*.143, 0, .86), (.137, .022, 1.7+(0, 0, 0, -.5, 0, 0, 0)[k]*(i == 1)), c=.004)
            for z in (.3, 1.4): g.block("flats_frame", (.5, .02, z), (.98, .022, .09), c=.004)
            if i in (0, 3): g.collider((.5, 0, .86), (1.0, .05, 1.7))
    with g.at((0, 0, h+.2), (6, 0, 0)):
        g.block("flats_galv", (0, 0, 0), (L+.35, d+.55, .03), c=.004, hit=True)
        for i in range(32): g.box("flats_galv", (-L/2-.12+i*.15, 0, .024), (.05, d+.54, .025))


def build(g):
    basin(g); fittings(g); tower(g); cabins(g)

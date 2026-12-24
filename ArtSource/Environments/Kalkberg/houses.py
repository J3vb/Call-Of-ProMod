"""Buildings of the limewashed hill town. Front is -Y, ground is zero.

Every house to enter is split in walls, floor and roof meshes that share one pivot.
"""
from random import Random

from shape import Clay, Face, boulder, faces, masonry, quoins, steps, taper

BLUE, GREY = "shutter_blue", "shutter_grey"


def openings(clay, w, d, holes, t=.5, arched=()):
    """Cut (x, width, sill, head) holes per side and return nothing. Sides are S, N, W, E."""
    for side, group in zip("SNWE", holes):
        for x, width, lo, hi in group:
            c = {"S": (x, -d/2+t/2), "N": (-x, d/2-t/2), "W": (-w/2+t/2, -x), "E": (w/2-t/2, x)}[side]
            if (side, x) in arched:
                clay.arch("y" if side in "SN" else "x", (*c, lo), width, hi-lo, t+.4)
            else:
                size = (width, t+.4, hi-lo) if side in "SN" else (t+.4, width, hi-lo)
                clay.hollow((*c, (lo+hi)/2), size)


def dome_house(g):
    """One room under a dome, with a lower vaulted store beside it."""
    w, d, t = 6.6, 6, .5
    holes = ([(-1.2, 1.2, 0, 2.2), (1.75, .75, 1.15, 1.95)], [(0, .7, 1.3, 2)], [(0, .8, 1.15, 1.95)], [])
    g.asset("HouseDome_Walls")
    c = Clay((-3.9, -4, -.3), (6.9, 3.6, 4.1), .09, 3)
    c.box((0, 0, 1.6), (w, d, 3.8), .1)
    for x in (-1, 1):
        for y in (-1, 1): c.box((x*3.05, y*2.75, .75), (.9, .9, 2.1), .25, .35)
    c.box((1.55, -3.2, .1), (3, .75, .75), .1, .12)
    c.box((4.75, .5, 1.1), (3.7, 4.4, 2.8), .1, .08)
    c.hollow((0, 0, 1.6), (w-2*t, d-2*t, 3.2)); c.hollow((0, 0, 3.6), (w-.5, d-.5, .9))
    c.arch("y", (4.85, .5, 0), 2.7, 2.35, 3.5); c.arch("y", (4.85, -1.6, 0), 1.2, 1.95, 1)
    openings(c, w, d, holes, t)
    c.arch("x", (-2.8, 1.6, .9), .6, .8, .35); c.arch("x", (-2.8, -1.7, .9), .6, .8, .35)
    c.pour(g, "limewash", .3, [("limewash_worn", .32, lambda p, n: p.z < .32), ("dusty_roof", None, lambda p, n: n.z > .8 and p.z > 2.6)])
    fs = faces(g, w, d)
    for f, h in zip(fs, holes): f.solid(h, 0, 3.45, t)
    g.collider((1.55, -3.2, .24), (3, .75, .48))
    for x in (3.4, 6.35): g.collider((x+.05, .5, 1.25), (.42, 4.4, 2.5))
    g.collider((4.85, 2.5, 1.25), (2.7, .4, 2.5)); g.collider((3.95, -1.5, 1.25), (.75, .4, 2.5)); g.collider((5.8, -1.5, 1.25), (.75, .4, 2.5))
    s, n, west, _ = fs
    s.frame(-1.2, 0, 1.2, 2.2, BLUE); s.leaf(-2.36, .06, 1.02, 2.06, BLUE, .1); s.lattice(1.75, 1.15, .75, .8, BLUE); s.shutters(1.75, 1.15, .75, .8, BLUE)
    n.lattice(0, 1.3, .7, .7, GREY); west.lattice(0, 1.15, .8, .8, BLUE); west.shutters(0, 1.15, .8, .8, BLUE, one=True)
    s.patch(.45, 1.95, 1.1, .75, 5); west.patch(-1.9, 1.5, 1.2, 1.1, 8); west.patch(1.7, .55, 1.1, .8, 12); n.patch(1.8, 1, 1.5, 1, 9)
    for f, x in ((s, 2.7), (west, 1.2), (n, -2)): f.spout(x, 3.02)
    store = Face(g, (4.75, -1.7), (1, 0), 3.7); store.patch(1.4, 1.75, .6, .7, 21)
    side = Face(g, (6.6, .5), (0, 1), 4.4); side.patch(-.8, .9, 1.4, 1, 23); side.spout(1.2, 2.2)
    g.asset("HouseDome_Floor")
    r = Random(4); y = -d/2+t-.02
    g.box("fieldstone_pale", (-1.2, -d/2+t/2, -.03), (1.2, t+.15, .12)); g.box("mortar", (0, 0, -.05), (w-.7, d-.7, .14)); g.collider((0, 0, -.06), (w-.7, d-.7, .16))
    while y < d/2-t:
        h = r.uniform(.42, .6); x = -w/2+t
        while x < w/2-t-.02:
            q = min(r.uniform(.4, .8), w/2-t-x); g.box(r.choice(("fieldstone_pale", "fieldstone")), (x+q/2, min(y+h/2, d/2-t), .025), (q-.02, h-.02, .03+r.uniform(0, .012))); x += q
        y += h
    g.box("mortar", (4.85, .5, -.06), (2.9, 3.7, .14))
    g.asset("HouseDome_Roof")
    c = Clay((-3, -2.7, 2.8), (3, 2.7, 6.1), .09, 5)
    c.box((0, 0, 3.08), (w-.85, d-.85, .36), .04).drum((0, 0, 3.4), 2.42, .7, .12).ball((0, 0, 3.7), (2.3, 2.3, 1.95), .06).ball((0, 0, 5.72), (.2, .2, .22), .08)
    c.hollow_drum((0, 0, 3.2), 2.03, .9).hollow_ball((0, 0, 3.6), (2.05, 2.05, 1.75))
    for a in range(4):
        x, y = ((1, 0), (0, 1), (-1, 0), (0, -1))[a]
        c.arch("x" if x else "y", (x*2.2, y*2.2, 3.36), .42, .62, 1.2)
    c.pour(g, "limewash", .28, [("dusty_roof", None, lambda p, n: n.z > .9 and p.z < 3.4)])
    g.cyl("wire", (0, 0, 5.85), (0, 0, 6.35), .02, 6)
    for z, s in ((3.08, None),):
        for x, y, a, b in ((-2.5, 0, .9, 5.15), (2.5, 0, .9, 5.15), (0, -2.3, 4.1, .55), (0, 2.3, 4.1, .55)): g.collider((x, y, z), (a, b, .36))
    for z, k in ((3.6, 4.3), (4.3, 3.9), (4.9, 3), (5.4, 1.7)):
        if z > 5.2: g.collider((0, 0, z), (k, k, .5))
        else:
            for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)): g.collider((x*k*.46, y*k*.46, z), (.35 if x else k*.75, .35 if y else k*.75, .7))


def flat_roof(g, w, d, z, t=.5, x=0, y=0, beams="y"):
    """Palm beams, reed and a clay deck between the walls."""
    a, b = w-2*t+.1, d-2*t+.1
    g.box("dusty_roof", (x, y, z+.13), (a, b, .2)); g.collider((x, y, z+.13), (a, b, .2)); g.box("reed", (x, y, z+.015), (a, b, .035))
    n = round((a if beams == "y" else b)/.62)
    for i in range(n):
        q = ((i+.5)/n-.5)*(a if beams == "y" else b)
        if beams == "y": g.cyl("wood_dark", (x+q, y-b/2-.1, z-.08), (x+q, y+b/2+.1, z-.08), .085, 8)
        else: g.cyl("wood_dark", (x-a/2-.1, y+q, z-.08), (x+a/2+.1, y+q, z-.08), .085, 8)


def box_window(f, x, z, w=1.7, h=1.7, out=.62):
    """Closed timber bay with lattice, on brackets."""
    f.box(BLUE, x, out/2, z-.04, w+.1, out+.06, .09); f.box(BLUE, x, out/2, z+h, w+.16, out+.1, .08)
    for i in range(3):
        a, b = z+h+.04+i*.07, out+.16-i*.2
        f.box("wood_dark", x, b/2, a+.03, w+.2-i*.22, b, .06)
    f.box("black", x, out/2-.05, z+h/2, w-.12, out-.14, h-.1)
    for s in (-1, 1):
        f.box(BLUE, x+s*(w/2-.04), out-.04, z+h/2, .08, .08, h); f.box(BLUE, x+s*(w/2-.03), out/2, z+.3, .05, out, .6)
        f.bar("wood_dark", (x+s*(w/2-.16), .02, z-.62), (x+s*(w/2-.16), out-.08, z-.08), .055, 6)
        for i in range(6): f.box(BLUE, x+s*(w/2-.03), out*(i+.5)/6, z+h/2+.3, .03, .028, h-.6)
        for i in range(7): f.box(BLUE, x+s*(w/2-.02), out/2, z+.64+i*.15, .03, out, .026)
    f.box(BLUE, x, out-.03, z+.3, w-.1, .05, .6)
    for i in range(3): f.box("shutter_grey", x+(i-1)*w*.31, out+.002, z+.3, w*.25, .02, .42)
    f.box(BLUE, x, out-.02, z+.63, w-.1, .07, .06)
    for i in range(1, 15): f.box(BLUE, x+w*(i/15-.5), out-.04, z+h/2+.31, .028, .028, h-.66)
    for i in range(1, 8): f.box(BLUE, x, out-.055, z+.63+i*(h-.66)/8, w-.1, .028, .026)


def stone_house(g):
    """Field-stone ground floor, limewashed room above, reached by an outside stair."""
    w, d, t, up = 6.2, 7, .5, 3
    low = [(-1.5, 1.2, 0, 2.15), (1.4, .8, 1.2, 2)], [(1, .8, 1.2, 2)], [(-1.2, .8, 1.2, 2)], []
    high = [(-1.6, .85, up+.95, up+1.95), (1.35, 1, up+.7, up+2.1)], [(-1.2, .85, up+.95, up+1.95)], [(1.4, .85, up+.95, up+1.95)], [(2.3, 1.05, up+.12, up+2.2)]
    g.asset("HouseStone_Walls")
    fs = faces(g, w, d)
    for i, (f, h) in enumerate(zip(fs, low)): masonry(g, f, h, -.25, up, t, 30+i)
    quoins(g, w, d, -.25, up, seed=2)
    c = Clay((-3.5, -3.9, up-.45), (3.5, 3.9, up+3.8), .09, 11)
    c.box((0, 0, up+1.6), (w-.05, d-.05, 3.7), .1)
    for a in (-1, 1):
        for b in (-1, 1): c.box((a*(w/2-.24), b*(d/2-.24), up+3.42), (.5, .5, .42), .1, .1)
    c.hollow((0, 0, up+1.6), (w-2*t, d-2*t, 5)); openings(c, w, d, high, t)
    c.pour(g, "limewash", .3, [("dusty_roof", None, lambda p, n: n.z > .9 and p.z > up+3)])
    for f, h in zip(fs, high): f.solid(h, up, up+3.45, t)
    s, n, west, east = fs
    s.frame(-1.5, 0, 1.2, 2.15, GREY); s.leaf(-2.55, .05, 1, 2.05, GREY, .12)
    for f, x, z in ((s, 1.4, 1.2), (n, 1, 1.2), (west, -1.2, 1.2)): f.lattice(x, z, .8, .8, GREY)
    for f, x in ((s, -1.6), (n, -1.2), (west, 1.4)): f.lattice(x, up+.95, .85, 1, BLUE); f.shutters(x, up+.95, .85, 1, BLUE)
    box_window(s, 1.35, up+.62, 1.75, 1.75)
    east.frame(2.3, up+.12, 1.05, 2.08, BLUE); east.leaf(1.28, up+.16, .92, 2, BLUE, .12)
    for f in (s, n): f.beams(up+2.62, 7)
    s.patch(-2.6, up+2.2, .8, .7, 3); west.patch(-1.6, up+.9, 1.8, 1.3, 6); n.patch(1.7, up+1.6, 1.2, 1, 9); east.patch(-1.4, up+1.9, 1.5, .9, 14)
    west.spout(-2.5, up+3); east.spout(-2.4, up+3)
    y, z = steps(g, w/2+.68, -3.3, 0, 1.3, 15, .2, .27, 6, (1,))
    g.box("mortar", (w/2+.68, y+1.28, z/2-.1), (1.22, 2.5, z-.1)); g.collider((w/2+.68, y+1.28, z/2), (1.3, 2.56, z))
    Face(g, (w/2+1.28, y+1.28), (0, 1), 2.56).rubble(-1.28, 1.28, -.1, z-.06, 77); Face(g, (w/2+.68, y+2.51), (-1, 0), 1.24).rubble(-.6, .6, -.1, z-.06, 78)
    r = Random(3)
    for i in range(4): g.box(r.choice(("fieldstone_pale", "fieldstone")), (w/2+.68, y+.32+i*.64, z-.03), (1.34, .62, .1), r.uniform(-.6, .6))
    g.asset("HouseStone_Floor"); g.box("mortar", (0, 0, -.04), (w-.9, d-.9, .14)); g.collider((0, 0, -.04), (w-.9, d-.9, .14))
    g.asset("HouseStone_Upper"); flat_roof(g, w, d, up-.12, t, beams="x")
    g.asset("HouseStone_Roof"); flat_roof(g, w, d, up+2.65, t, beams="y")


def court_house(g):
    """Walled yard with two rooms under one flat roof and a reed shade on posts."""
    w, d, t = 10.5, 9.5, .42
    g.asset("HouseCourt_Walls")
    c = Clay((-5.7, -5.2, -.3), (5.7, 5.2, 4.1), .1, 21)
    c.box((0, 0, 1.1), (w, d, 2.8), .12).hollow((0, 0, 1.4), (w-2*t, d-2*t, 3.4)); c.hollow((0, 0, -.1), (w-2*t, d-2*t, .7))
    c.box((0, 3.05, 1.5), (w, 3.4, 3.7), .12); c.hollow((0, 3.05, 1.5), (w-2*t, 2.6, 4.5))
    c.box((.8, 3.05, 1.4), (.4, 3, 2.9), .05)
    c.box((-2.6, -4.62, 1.5), (2.5, .8, 3.5), .15, .1)
    c.arch("y", (-2.6, -4.5, 0), 1.7, 2.35, 2.4)
    c.box((3.4, -3.8, .2), (2.6, 1, .75), .1)
    front = [(-2.6, 1.7, 0, 2.35)]
    openings(c, w, d, (front, [(-2.5, .7, 1.4, 2.1), (2.8, .7, 1.4, 2.1)], [(-3, .7, 1.4, 2.1)], [(3, .7, 1.4, 2.1)]), .8, {("S", -2.6)})
    for x in (-1.6, 3.2): c.hollow((x, 1.4, 1.05), (1.1, 1, 2.1))
    c.hollow((-3.6, 1.4, 1.5), (.8, 1, .8))
    c.pour(g, "limewash", .28, [("limewash_worn", .3, lambda p, n: p.z < .3)])
    s, n, west, east = faces(g, w, d)
    s.solid(front, 0, 2.5, .5); n.solid([], 0, 3.35, t); west.solid([], 0, 2.5, t); east.solid([], 0, 2.5, t)
    inner = Face(g, (0, 1.35), (1, 0), w); inner.solid([(-1.6, 1.1, 0, 2.1), (3.2, 1.1, 0, 2.1), (-3.6, .8, 1.1, 1.9)], 0, 3.35, t)
    g.collider((.8, 3.05, 1.45), (.4, 2.9, 2.9)); g.collider((3.4, -3.8, .28), (2.6, 1, .56))
    for x in (-3.02, -2.18): s.leaf(x+(-.95 if x < -2.6 else .95), .05, .82, 1.9, BLUE, .2)
    for x in (-1.6, 3.2): inner.frame(x, 0, 1.1, 2.1, BLUE, -.2)
    inner.leaf(-.55, .04, .95, 2, BLUE, .1); inner.lattice(-3.6, 1.1, .8, .8, BLUE); inner.shutters(-3.6, 1.1, .8, .8, BLUE)
    for f, x in ((n, -2.5), (n, 2.8), (west, -3), (east, 3)): f.lattice(x, 1.4, .7, .7, GREY)
    s.patch(2, 1.5, 1.7, 1.1, 41); s.patch(4.4, .7, 1, .8, 42); west.patch(1.5, 1.3, 1.8, 1.1, 43); east.patch(-2, 1.1, 2, 1.3, 44); n.patch(0, 1.5, 1.4, 1, 45)
    for x in (-3.8, 3.8): n.spout(x, 2.95)
    rng = Random(9)
    for x in (-4.5, -2.8, .8, 4.2): g.cyl("wood_dark", (x, -.7, -.2), (x+.04, -.72, 2.5), .075, 8, .06); g.collider((x, -.7, 1.2), (.16, .16, 2.4))
    g.cyl("wood_dark", (-5, -.7, 2.55), (4.6, -.66, 2.52), .07, 8)
    for i in range(16): x = -4.7+i*.56; g.cyl("wood", (x, -1.1+rng.uniform(-.1, .1), 2.62), (x+rng.uniform(-.05, .05), 1.3, 2.86), .032, 6)
    for i in range(74):
        x = -4.75+i*.116; a, b = -1.05+rng.uniform(-.2, .12), 1.2; h = lambda y: 2.665+(y+1.1)*.1
        if 40 < i < 46: a = .3+rng.uniform(-.2, .2)
        g.face("reed", [(x, a, h(a)), (x+.122, a+rng.uniform(-.08, .08), h(a)), (x+.122, b, h(b)+.02), (x, b, h(b)+.02)])
    g.asset("HouseCourt_Floor")
    g.box("mortar", (0, 3.05, -.03), (w-.9, 2.8, .16)); g.collider((0, 3.05, -.03), (w-.9, 2.8, .16)); g.box("dusty_roof", (0, -1.7, -.06), (w-.8, 6.2, .14))
    for i in range(13):
        for j in range(3): g.box(rng.choice(("fieldstone_pale", "fieldstone")), (-4.5+i*.74, -.75+j*.62, .02), (.72, .6, .05), rng.uniform(-1, 1))
    g.asset("HouseCourt_Roof"); flat_roof(g, w, 3.4, 2.82, t, 0, 3.05)


def vault_store(g):
    """Six grain cells in two rows, each under its own barrel vault."""
    cells = [(x, 0, 2.55) for x in (-3.1, 0, 3.1)]+[(x, 2.6, 2.2) for x in (-3.1, 0, 3.1)]
    d, r = 4.6, 1.38
    g.asset("VaultStore")
    c = Clay((-5.2, -3.2, -.3), (5.2, 3, 5.4), .1, 31)
    c.box((0, 0, 1.15), (9.5, d, 2.9), .12)
    for x, z, h in cells: c.tube((x, -d/2+.25, z+h-r+.12), (x, d/2-.25, z+h-r+.12), r+.16, soft=.12)
    for x, z, h in cells[3:]: c.box((x, 0, z+.4), (3.1, d, 1.4), .1, .1)
    c.clip((0, 0, 2.4), (10, d+.1, 5.4))
    for x, z, h in cells: c.arch("y", (x, .1, z+.02 if z else 0), 2.35, h-.12, d-.9)
    for x, z, h in cells: c.arch("y", (x+(.15 if z else 0), -2, z+.08 if z else 0), .95, 1.85 if not z else 1.45, 1.4)
    c.pour(g, "limewash_worn", .28, [("limewash", 2.7, lambda p, n: p.z > 2.7), ("limewash", None, lambda p, n: p.y > -2 and p.z > .1)])
    s = Face(g, (0, -d/2), (1, 0), 9.5)
    s.solid([(x, .95, 0, 1.85) for x, z, _ in cells[:3]], 0, 2.55, .45); s.solid([(x+.15, .95, 2.68, 4.1) for x, z, _ in cells[3:]], 2.55, 4.7, .45)
    Face(g, (0, d/2), (-1, 0), 9.5).solid([], 0, 4.7, .45)
    for x in (-4.5, -1.55, 1.55, 4.5): g.collider((x, 0, 2.3), (.45, d, 4.6))
    g.collider((0, 0, 2.55), (9.2, d, .3)); g.collider((0, 0, 4.85), (9, d, .25)); g.collider((0, 0, -.04), (9.2, d, .1)); g.box("mortar", (0, 0, -.05), (8.9, d-.8, .12))
    for i, x in enumerate((-3.1, 0, 3.1)):
        if i != 1: s.leaf(x-.95, .05, .86, 1.72, GREY, .12)
        if i != 0: s.leaf(x+.15, 2.7, .84, 1.36, "wood", -.2)
        s.bar("wood_dark", (x+.95, -.1, 4.15), (x+.95, .55, 4.2), .05, 7)
        for k in range(5): g.box("fieldstone", (x+1.5-k*.29, -d/2-.12, 1.05+k*.29), (.3, .55, .12), 0)
    s.patch(1.5, .9, 1.2, 1, 51); s.patch(-1.6, 3.2, 1, .8, 52); Face(g, (4.75, 0), (0, 1), d).patch(-.4, 1.3, 2, 1.4, 53); Face(g, (-4.75, 0), (0, -1), d).patch(.6, .9, 1.6, 1, 54)


def watch_tower(g):
    """Leaning square tower with a stone shaft and limewashed lookout."""
    g.asset("WatchTower"); w, top = 4.6, 7.6
    fs = faces(g, w, w)
    for i, f in enumerate(fs):
        f.box("mortar", 0, -.25, top/2-.1, w, .48, top); f.rubble(-w/2+.02, w/2-.02, -.3, top, 60+i, [(0, .95, 0, 2)] if i == 0 else [(.3, .3, 4.3, 5.2)])
        if i == 0:
            f.box("fieldstone_pale", 0, .02, 2.12, 1.5, .2, .24); f.leaf(0, 0, .95, 1.98, BLUE, .02)
            for s in (-1, 1): f.box("fieldstone_pale", s*.58, .02, 1, .22, .16, 2)
        else: f.box("black", .3, .004, 4.75, .3, .03, .9)
        f.box("fieldstone_pale", .3, .03, 4.24, .6, .16, .12) if i else None
    quoins(g, w, w, -.3, top, seed=12)
    for x in (-1.5, 0, 1.5):
        for f in fs: f.box("fieldstone_pale", x, .12, top-.12, .26, .5, .26)
    taper(g, .022)
    k = 1-.022*top; u = w*k+.35
    c = Clay((-2.9, -2.9, top-.3), (2.9, 2.9, 12), .09, 33)
    c.box((0, 0, top+1.35), (u, u, 2.8), .1)
    for i in range(3):
        for a in ((i-1)*(u/2-.36),):
            for x, y in ((a, u/2-.2), (a, -u/2+.2), (u/2-.2, a), (-u/2+.2, a)): c.box((x, y, top+2.95), (.62, .42, .95), .16, .1)
    c.hollow((0, 0, top+2.9), (u-.75, u-.75, .7))
    for a in (-.85, .85): c.arch("y", (a, 0, top+.95), .55, 1.15, u+1); c.arch("x", (0, a, top+.95), .55, 1.15, u+1)
    c.hollow((0, 0, top+1.25), (u-.8, u-.8, 2.1))
    c.pour(g, "limewash", .3, [("dusty_roof", None, lambda p, n: n.z > .9 and p.z < top+2.9)])
    g.cyl("wood_dark", (0, 0, top+2.4), (0, 0, top+5.4), .05, 8)
    Face(g, (0, -u/2), (1, 0), u).patch(-.1, top+2, .7, .55, 65)
    for z, q in ((1.3, 4.6), (3.9, 4.4), (6.4, 4.1)): g.collider((0, 0, z), (q, q, 2.6))
    g.collider((0, 0, top+1.5), (u, u, 3.2))


def ruin(g):
    """Shelled stone house. Two walls stand, the rest is a slope of stones."""
    from math import sin
    g.asset("HouseRuin"); w, d, t = 6.4, 5.6, .48
    s, n, west, east = faces(g, w, d); bump = lambda x, k: .3*sin(x*2.3+k)+.2*sin(x*5+k)+.12*sin(x*11.7+k*2)
    masonry(g, n, [(1.2, .8, 1.2, 2)], -.2, 5.2, t, 71, top=lambda x: 3.1+x*.62+bump(x, 1))
    masonry(g, west, [(.8, .8, 1.2, 2)], -.2, 5.2, t, 72, top=lambda x: 3.3-x*.55+bump(x, 2) if x < 1.6 else 2.2-(x-1.6)*1.1+bump(x, 2))
    masonry(g, s, [(-1.4, 1.2, 0, 2.1)], -.2, 5.2, t, 73, top=lambda x: 1.5-x*.34+bump(x, 3) if x < -2.1 or x > -.7 else 1.2)
    masonry(g, east, [], -.2, 5.2, t, 74, top=lambda x: .5+max(0, x)*.75+bump(x, 4)*.7)
    g.box("mortar", (0, 0, -.05), (w-.9, d-.9, .14)); g.collider((0, 0, -.05), (w-.9, d-.9, .14)); r = Random(75)
    for _ in range(330):
        a = r.gauss(1.7, 1.15); b = r.gauss(-1.5, 1.1); q = max(0, .85-((a-1.7)**2+(b+1.5)**2)*.22); boulder(g, r, (a, b, r.uniform(-.05, q)), r.uniform(.07, .27))
    for _ in range(60): boulder(g, r, (r.uniform(-3.6, 4), r.uniform(-3.6, 3), -.03), r.uniform(.05, .15))
    g.collider((1.7, -1.5, .25), (2.2, 2, .5)); g.collider((1.7, -1.5, .6), (1.2, 1.1, .35))
    for a, b in (((-2.8, 1.2, 2.75), (1.6, .4, .35)), ((-2.4, 2.4, 3), (2.7, -.6, .6)), ((-1.6, 2.5, 2.7), (-.6, -.9, .15))): g.cyl("wood_dark", a, b, .09, 8, .08)
    n.leaf(-1.7, .05, .9, 1.9, BLUE, -t-.1)


def passage(g):
    """Room built across a lane. Walk underneath, 2.6 m wide and 2.7 m high."""
    g.asset("Passage"); w, d, gap = 4.6, 5, 2.6
    for i, x in enumerate((-1.8, 1.8)):
        f = faces(g, 1, d, x)
        for k, q in enumerate(f): q.rubble(-q.width/2+.02, q.width/2-.02, -.25, 2.8, 80+i*4+k)
        g.box("mortar", (x, 0, 1.3), (.98, d-.02, 3)); g.collider((x, 0, 1.4), (1, d, 2.8)); quoins(g, 1, d, -.25, 2.8, x, seed=84+i)
    for i in range(8): y = -d/2+.35+i*.61; g.cyl("wood_dark", (-1.5, y, 2.72), (1.5, y, 2.74), .1, 8)
    g.box("reed", (0, 0, 2.83), (3, d-.1, .04))
    c = Clay((-2.7, -2.9, 2.4), (2.7, 2.9, 6.7), .09, 88)
    c.box((0, 0, 4.36), (w-.04, d-.04, 3.28), .1); c.hollow((0, 0, 5.85), (w-.7, d-.7, .8)); c.hollow((-.9, -2.4, 4.35), (.8, .8, 1)); c.hollow((-.6, 2.4, 4.35), (.8, .8, 1))
    c.pour(g, "limewash", .3, [("dusty_roof", None, lambda p, n: n.z > .9 and p.z < 5.8)]); g.collider((0, 0, 4.4), (w, d, 3.2))
    s, n, _, _ = faces(g, w, d); s.lattice(-.9, 3.85, .8, 1, BLUE); s.shutters(-.9, 3.85, .8, 1, BLUE); n.lattice(.6, 3.85, .8, 1, GREY); box_window(s, 1.05, 3.75, 1.3, 1.6, .5)
    s.beams(3.08, 6, 4); n.beams(3.08, 6, 4); n.patch(-1.1, 4.6, 1.3, 1, 89); s.patch(.1, 5.3, .8, .5, 90)

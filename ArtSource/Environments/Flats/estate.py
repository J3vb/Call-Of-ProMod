"""Streets, bins and greenery between the blocks."""
from math import cos, pi, sin, tau
from random import Random

from core import gravel

GROUP = "Estate"


def tufts(g, rng, x0, x1, y0, y1, n, h=.35):
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        for k in range(6):
            a = rng.uniform(0, tau); l = h*rng.uniform(.5, 1.1); w = .009; d = l*rng.uniform(.2, .6)
            p, q = (x+cos(a)*.02, y+sin(a)*.02), (x+cos(a)*d, y+sin(a)*d); s, c = -sin(a)*w, cos(a)*w
            m = ((p[0]*.6+q[0]*.4), (p[1]*.6+q[1]*.4))
            for f in ([(p[0]-s, p[1]-c, 0), (p[0]+s, p[1]+c, 0), (m[0]+s*.8, m[1]+c*.8, l*.7), (m[0]-s*.8, m[1]-c*.8, l*.7)], [(m[0]-s*.8, m[1]-c*.8, l*.7), (m[0]+s*.8, m[1]+c*.8, l*.7), (q[0], q[1], l*.95)]):
                g.face("flats_grass", f); g.face("flats_grass", f[::-1])


def paving(g):
    rng = Random(70)
    g.new("Path", GROUP, "Stoeptegels 3 x 3 m")
    g.box("flats_earth", (0, 0, -.05), (3, 3, .06))
    for i in range(6):
        for j in range(6):
            if (i, j) in ((4, 1), (5, 1)): continue
            with g.at((-1.25+i*.5, -1.25+j*.5, -.02+rng.uniform(-.008, .008)), (rng.uniform(-1, 1), rng.uniform(-1, 1), 0)): g.offset = (rng.random(), rng.random()); g.block("flats_screed", (0, 0, 0), (.485, .485, .06), c=.008)
    g.offset = (0, 0); tufts(g, rng, .9, 1.45, -1.0, -.55, 9, .2); tufts(g, rng, -1.4, 1.4, -1.4, 1.4, 10, .13); g.collider((0, 0, -.04), (3, 3, .08))
    g.new("Kerb", GROUP, "Stoeprand 3 m")
    for i in range(3): g.block("flats_concrete", (-1+i, rng.uniform(-.01, .01), 0), (.985, .15, .28), rng.uniform(-.8, .8), c=.025)
    g.collider((0, 0, 0), (3, .15, .28))
    g.new("Weeds", GROUP, "Onkruid"); tufts(g, rng, -.8, .8, -.6, .6, 60, .45)
    g.new("ManholeOpen", GROUP, "Put met deksel ernaast")
    g.lathe("flats_screed", [(.5, -.1), (.5, .03), (.34, .03), (.34, -.09)], 24, False); g.lathe("black", [(.34, -.085), (.33, -.084)], 24)
    with g.at((.62, -.25, .05), (0, 4, 0)):
        g.lathe("flats_rust", [(.33, -.025), (.33, .02)], 24)
        for i in range(-3, 4): g.box("flats_rust", (i*.085, 0, .023), (.03, .6*(1-(i/4.5)**2)**.5, .01))


def bins(g):
    rng = Random(71)
    def container(open_lid):
        g.hull("flats_green", [(x*s, y*t, z) for s in (-1, 1) for t in (-1, 1) for x, y, z in ((.6, .42, .16), (.68, .52, 1.1))]) if not open_lid else None
        if open_lid:
            lo, hi = [(-.6, -.42, .16), (.6, -.42, .16), (.6, .42, .16), (-.6, .42, .16)], [(-.68, -.52, 1.1), (.68, -.52, 1.1), (.68, .52, 1.1), (-.68, .52, 1.1)]
            for k in range(4):
                f = [lo[k-1], lo[k], hi[k], hi[k-1]]; g.face("flats_green", f); g.face("flats_rust", [(x*.97, y*.97, z) for x, y, z in f[::-1]])
            g.face("flats_green", lo[::-1]); g.face("black", [(x, y, .5) for x, y in ((-.62, -.44), (.62, -.44), (.62, .44), (-.62, .44))])
            for _ in range(9): g.chunk(rng.choice(("flats_ticking", "black", "flats_cloth")), (rng.uniform(-.42, .42), rng.uniform(-.28, .28), .68+rng.uniform(0, .22)), (.42, .36, .34), rng, 16)
        for t in (-1, 1):
            g.block("flats_green", (0, t*.54, 1.09), (1.42, .05, .07), c=.01)
            for x in (-.4, 0, .4): g.hull("flats_green", [(x+d, t*(y+e), z) for d in (-.03, .03) for e in (0, .03) for y, z in ((.42, .18), (.52, 1.08))])
        for s in (-1, 1):
            g.block("flats_green", (s*.7, 0, 1.09), (.05, 1.1, .07), c=.01); g.cyl("flats_rust", (s*.7, 0, .95), (s*.84, 0, .95), .035, 10)
            for t in (-1, 1): g.cyl("rubber", (s*.48, t*.34-.03, .08), (s*.48, t*.34+.03, .08), .08, 12); g.block("flats_rust", (s*.48, t*.34, .14), (.08, .1, .05), c=.005)
        with g.at((0, .53, 1.13), (0, 0, 0) if not open_lid else (-112, 0, 0)): g.block("flats_grey", (0, -.54, .03), (1.4, 1.1, .035), c=.01); [g.block("flats_grey", (x, -.54, .055), (.05, 1.0, .025), c=.005) for x in (-.4, 0, .4)]
        g.collider((0, 0, .62), (1.4, 1.06, 1.2))
    g.new("BinClosed", GROUP, "Vuilcontainer"); container(False)
    g.new("BinOpen", GROUP, "Vuilcontainer open"); container(True)
    g.new("BinShelter", GROUP, "Containerhok")
    for x, y, w, d in ((0, 1.0, 4.4, .16), (-2.12, 0, .16, 1.84), (2.12, 0, .16, 1.84)): g.block("flats_concrete", (x, y, .8), (w, d, 1.6), c=.02, hit=True); g.block("flats_screed", (x, y, 1.63), (w+.08, d+.08, .07), c=.015)
    g.block("flats_screed", (0, 0, .03), (4.4, 2.1, .06), c=.012, hit=True)
    g.new("LitterBin", GROUP, "Afvalbak")
    g.lathe("flats_screed", [(.24, 0), (.28, .06), (.27, .7), (.24, .74), (.2, .74), (.2, .5), (.02, .5)], 16)
    for i in range(16): a = tau*i/16; g.block("flats_break", (.275*cos(a), .275*sin(a), .38), (.03, .06, .56), a*180/pi, c=.008)
    g.collider((0, 0, .37), (.5, .5, .74))
    g.new("TrashBags", GROUP, "Vuilniszakken")
    for x, y, k in ((-.4, 0, .6), (.15, .15, .7), (.5, -.25, .52), (0, -.35, .5)):
        g.chunk("black", (x, y, k*.36), (k, k*.9, k*.75), rng, 40); g.cyl("black", (x, y, k*.68), (x+.03, y, k*.86), .02, 6, .06)
    g.collider((0, 0, .22), (1.1, .7, .44))


def utilities(g):
    rng = Random(72)
    g.new("LampPost", GROUP, "Lantaarnpaal")
    g.lathe("flats_concrete", [(.14, 0), (.12, .4), (.075, 5.6)], 8); g.block("flats_grey", (0, -.125, .75), (.12, .03, .3), c=.005)
    g.tube("flats_rust", [(0, 0, 5.5), (0, 0, 6.1), (0, -.25, 6.4), (0, -.95, 6.5)], .035, 8)
    with g.at((0, -1.15, 6.48), (8, 0, 0)): g.hull("flats_grey", [(x*s, y, z) for s in (-1, 1) for x, y, z in ((.09, .28, .06), (.13, .1, .1), (.13, -.3, .06), (.15, .2, -.02), (.15, -.33, -.02))]); g.hull("flats_pane", [(x*s, y, z) for s in (-1, 1) for x, y, z in ((.12, .15, -.02), (.12, -.28, -.02), (.07, .08, -.08), (.07, -.2, -.08))])
    g.collider((0, 0, 3), (.24, .24, 6))
    g.new("LampBroken", GROUP, "Lantaarnpaal omgeknikt")
    g.lathe("flats_concrete", [(.14, 0), (.12, .4), (.11, 1.5)], 8); [g.chunk("flats_break", (rng.uniform(-.04, .04), rng.uniform(-.04, .04), 1.55), (.2, .2, .22), rng, 10) for _ in range(3)]
    with g.at((0, -.1, 1.55), (112, 0, 0)): g.lathe("flats_concrete", [(.11, .1), (.075, 3.9)], 8); g.tube("flats_rust", [(0, 0, 3.8), (0, 0, 4.4), (0, .25, 4.55), (.1, .6, 4.4)], .035, 8)
    for i in range(3): g.tube("flats_rust", [(-.04+i*.04, 0, 1.45), (-.04+i*.04, -.08, 1.66), (-.04+i*.04, -.25, 1.5)], .01, 5)
    g.collider((0, 0, .75), (.26, .26, 1.5))
    for i in range(5): t = (i+.5)/5; g.collider((0, -.1-3.6*t, 1.5-1.45*t), (.24, .74, .4))
    g.new("Substation", GROUP, "Trafohuisje")
    g.block("flats_screed", (0, 0, .08), (3.0, 2.4, .16), c=.02, hit=True); g.block("flats_pebble", (0, 0, 1.4), (2.7, 2.1, 2.5), c=.02, hit=True)
    with g.at((0, 0, 2.76), (0, 2, 0)): g.block("flats_concrete", (0, 0, 0), (3.1, 2.5, .18), c=.03, hit=True); g.box("flats_roof", (0, 0, .095), (3.0, 2.4, .012))
    for s in (-1, 1):
        g.block("flats_grey", (s*.46-.3, -1.07, 1.16), (.88, .05, 1.96), c=.008)
        for i in range(7): g.box("flats_seal", (s*.46-.3, -1.098, .5+i*.055), (.6, .006, .02))
    g.box("flats_yellow", (.16, -1.1, 1.55), (.34, .008, .34)); g.hull("black", [(.16+x, -1.107, 1.55+z) for x, z in ((.03, .12), (-.06, -.01), (.0, -.01))]); g.hull("black", [(.16+x, -1.107, 1.55+z) for x, z in ((-.03, -.12), (.06, .01), (.0, .01))])
    for i in range(6): g.box("flats_rust", (1.36, -.3+i*.12, 2.1), (.03, .09, .4))
    g.new("CableBox", GROUP, "Schakelkast"); g.block("flats_screed", (0, 0, .1), (.8, .4, .2), c=.015); g.block("flats_grey", (0, 0, .75), (.74, .34, 1.1), c=.015); g.box("black", (.18, -.172, .78), (.34, .006, .98)); g.block("flats_grey", (0, 0, 1.32), (.82, .42, .05), c=.01)
    with g.at((.36, -.18, .25), (0, 0, -70)): g.block("flats_grey", (-.18, 0, .53), (.36, .02, 1.0), c=.004)
    for i in range(6): g.tube(("flats_signal", "wire", "flats_yellow")[i % 3], [(.04+i*.055, -.176, 1.15), (.05+i*.05, -.2-.03*(i % 2), .8), (.08+i*.03, -.18, .35)], .009, 5)
    g.collider((0, 0, .67), (.8, .4, 1.34))
    g.new("HeatPipes", GROUP, "Warmtebuizen 6 m")
    for y in (-.32, .32):
        g.cyl("flats_insul", (-3, y, .85), (3, y, .85), .22, 16)
        for i in range(7): g.cyl("flats_rust", (-2.8+i*.93, y, .85), (-2.75+i*.93, y, .85), .227, 16)
    g.cyl("flats_rust", (.4, -.32, .85), (1.1, -.32, .85), .15, 14);
    for x in (-2.2, 0, 2.2): g.block("flats_concrete", (x, 0, .3), (.3, 1.2, .62), c=.02, hit=True)
    g.tube("flats_ticking", [(1.2, -.5, .72), (1.0, -.56, .3), (.8, -.6, .02), (.4, -.7, .02)], .05, 6); g.collider((0, 0, .85), (6, 1.06, .44))
    g.new("HeatPipeBend", GROUP, "Warmtebuizen, poort")
    for y in (-.32, .32):
        pts = [(-2.4, y, .85), (-2.0, y, .85), (-1.75, y, 1.1), (-1.75, y, 3.0), (-1.5, y, 3.25), (1.5, y, 3.25), (1.75, y, 3.0), (1.75, y, 1.1), (2.0, y, .85), (2.4, y, .85)]
        g.tube("flats_insul", pts, .22, 14)
        for p in pts[1:-1]: g.ball("flats_insul", p, (.222, .222, .222), 14)
    for s in (-1, 1): g.collider((s*1.75, 0, 1.75), (.46, 1.1, 3.4)); g.collider((s*2.2, 0, .85), (.5, 1.1, .46)); g.block("flats_concrete", (s*1.75, 0, .3), (.4, 1.2, .6), c=.02)
    g.collider((0, 0, 3.25), (3.8, 1.1, .46))


def street(g):
    rng = Random(73)
    g.new("BusStop", GROUP, "Bushalte")
    g.block("flats_screed", (0, 0, .06), (4.2, 1.9, .12), c=.02, hit=True)
    for x, y, w, d in ((0, .8, 4.0, .16), (-1.92, 0, .16, 1.5), (1.92, .35, .16, .8)): g.block("flats_concrete", (x, y, 1.27), (w, d, 2.3), c=.02, hit=True)
    for i in range(16):
        for j in range(4): g.box(("flats_teal", "flats_ochre", "flats_screed", "flats_brickred")[(i*3+j*j+i*j) % 4], (-1.7+i*.227, .714, 1.35+j*.227), (.2, .012, .2))
    with g.at((0, -.15, 2.5), (-4, 0, 0)): g.block("flats_concrete", (0, 0, 0), (4.4, 2.4, .16), c=.03, hit=True); g.block("flats_ochre", (0, -1.21, 0), (4.4, .04, .24), c=.01)
    for x in (-1.0, .1, 1.2): g.block("flats_concrete", (x, .45, .32), (.12, .4, .42), c=.012)
    for i in range(3): g.block("flats_ply", (.1, .32+i*.13, .55), (2.7, .115, .04), c=.006)
    g.collider((.1, .45, .35), (2.7, .4, .45))
    g.new("BusSign", GROUP, "Haltebord"); g.block("flats_screed", (0, 0, .05), (.36, .36, .1), c=.02); g.cyl("flats_grey", (0, 0, .1), (0, 0, 2.6), .028, 10); g.block("flats_yellow", (.24, 0, 2.35), (.44, .02, .44), c=.004); g.block("flats_seal", (.24, 0, 2.4), (.26, .026, .14), c=.004); [g.cyl("flats_seal", (.15+k*.18, -.013, 2.3), (.15+k*.18, .013, 2.3), .03, 10) for k in (0, 1)]; g.block("flats_enamel", (0, -.04, 1.45), (.26, .02, .36), c=.004); g.collider((0, 0, 1.3), (.07, .07, 2.6))
    g.new("BlockNumber", GROUP, "Flatnummer 14")
    g.block("flats_enamel", (0, 0, 0), (1.0, .03, .7), c=.008)
    for x0, segs in ((-.22, (((0, .22), (0, -.22)), ((0, .22), (-.09, .12)))), (.16, (((-.13, .22), (-.13, -.02)), ((-.13, -.02), (.15, -.02)), ((.09, .12), (.09, -.22))))):
        for (a, b), (c, d) in segs: g.cyl("flats_seal", (x0+a, -.022, b), (x0+c, -.022, d), .03, 6)
    g.new("Planter", GROUP, "Betonnen bloembak")
    g.hull("flats_pebble", [(s*x, t*y, z) for s in (-1, 1) for t in (-1, 1) for x, y, z in ((.8, .38, 0), (1.0, .55, .55))]); g.block("flats_concrete", (0, 0, .58), (2.06, 1.16, .08), c=.02); g.box("flats_earth", (0, 0, .625), (1.8, .92, .012))
    with g.at((0, 0, .62)): tufts(g, rng, -.8, .8, -.38, .38, 34, .4)
    g.collider((0, 0, .31), (2.0, 1.1, .62))
    g.new("RoadBlock", GROUP, "Betonblok"); g.block("flats_concrete", (0, 0, .42), (1.2, .6, .84), c=.04, hit=True); [g.tube("flats_rust", [(x-.09, 0, .83), (x-.07, 0, .94), (x+.07, 0, .94), (x+.09, 0, .83)], .014, 6) for x in (-.3, .3)]
    g.new("ConcreteFence", GROUP, "Betonnen tuinmuur 3 m")
    for i in range(6): g.block("flats_concrete", (0, 0, .22+i*.36), (2.84, .07, .345), c=.015)
    # Pressed diamonds in every plank
    for i in range(6):
        for k in range(7): x, z = -1.17+k*.39, .22+i*.36; g.convex("flats_concrete", [[(x-.17, -.034, z), (x, -.034, z-.14), (x, -.075, z)], [(x, -.034, z-.14), (x+.17, -.034, z), (x, -.075, z)], [(x+.17, -.034, z), (x, -.034, z+.14), (x, -.075, z)], [(x, -.034, z+.14), (x-.17, -.034, z), (x, -.075, z)], [(x-.17, -.034, z), (x, -.034, z+.14), (x+.17, -.034, z), (x, -.034, z-.14)]])
    g.block("flats_screed", (-1.5, 0, 1.12), (.17, .19, 2.24), c=.02); g.collider((0, 0, 1.1), (3, .14, 2.2)); g.collider((-1.5, 0, 1.12), (.17, .19, 2.24))
    g.new("TreeBare", GROUP, "Kale boom")
    def limb(p, d, l, r, depth):
        q = tuple(p[k]+d[k]*l for k in range(3)); g.cyl("bark", p, q, r, 8 if depth > 2 else 5, r*.68)
        if depth:
            for _ in range(3 if depth > 1 else 2):
                n = [d[k]+rng.uniform(-.75, .75) for k in range(2)]+[d[2]+rng.uniform(-.25, .45)]; m = sum(c*c for c in n)**.5
                limb(q, [c/m for c in n], l*rng.uniform(.6, .85), r*.64, depth-1)
    limb((0, 0, -.1), (0.03, .02, 1), 2.1, .17, 5); g.collider((0, 0, 1.0), (.32, .32, 2.2))


def far(g):
    """One mesh per tower for the skyline, no collision."""
    for name, label, floors, bays in (("TowerFar", "Torenflat voor de verte", 12, 7), ("SlabFar", "Lange flat voor de verte", 5, 18)):
        rng = Random(name); g.new(name, GROUP, label); W, D, H = bays*3.0, 11.0, floors*3.0+1
        g.box("flats_pebble", (0, 0, H/2), (W, D, H)); g.box("flats_concrete", (0, 0, H+.25), (W+.2, D+.2, .5)); g.box("flats_concrete", (rng.uniform(-3, 3), 0, H+1.7), (5, 4, 2.6))
        for s in (-1, 1):
            y = s*D/2
            for f in range(floors):
                z = 1+f*3
                g.box("flats_concrete", (0, y+s*.02, z), (W, .08, .2))
                for b in range(bays):
                    x = -W/2+1.5+b*3
                    if b % 6 == 3 and floors == 5 or b == bays//2 and floors > 5: g.box("flats_teal", (x, y+s*.05, z+1.5), (1.6, .14, 2.8)); g.box("flats_pane", (x, y+s*.125, z+1.6), (.6, .02, 2.0)); continue
                    gone = rng.random(); g.box("black" if gone < .45 else "flats_pane", (x, y+s*.02, z+1.6), (1.7, .06, 1.4)); g.box("flats_frame", (x+.3, y+s*.055, z+1.6), (.08, .03, 1.4)); g.box("flats_frame", (x, y+s*.055, z+.92), (1.8, .06, .08))
                    if (b+f*0) % 3 == 1: g.box("flats_screed", (x, y+s*.65, z-.02), (2.8, 1.2, .16)); g.box(rng.choice(("flats_teal", "flats_ochre", "flats_teal")), (x, y+s*1.22, z+.55), (2.8, .05, .9)); [g.box("flats_teal", (x+e*1.38, y+s*.62, z+.55), (.05, 1.2, .9)) for e in (-1, 1)]
                    else: g.box("flats_ochre", (x, y+s*.03, z+.5), (1.8, .08, .6))
            for f in range(1, floors): g.box("flats_seal", (s*(W/2+.002), 0, 1+f*3), (.01, D, .06))


def build(g):
    g.mat("flats_insul", "#8d8f8c", "stained", 2)
    if "flats_ticking" not in g.materials: g.mat("flats_ticking", "#a9a08a", "cloth", .9)
    paving(g); bins(g); utilities(g); street(g); far(g)

"""Workers' houses that chain into a street, garden walls and yard buildings."""
from math import cos, pi, sin, tau
from random import Random

from kit import Facade, Ripple, four_walls, gable_ends, gable_roof, lerp, letters, roof_snow
from works import cladding, drift

W, D, FLOOR, RISE = 6., 7.6, 2.9, 2.5
TOP = 2*FLOOR+.25


def stack(g, x, y, z, h, seed):
    """Double chimney with pots."""
    g.box("darkbrick", (x, y, z+h/2), (.95, .55, h))
    g.box("darkbrick", (x, y, z+h-.1), (1.07, .67, .16))
    for s in (-1, 1):
        g.cyl("cement", (x+s*.23, y, z+h-.03), (x+s*.23, y, z+h+.34), .13, 12, .11)
        g.cyl("black", (x+s*.23, y, z+h+.33), (x+s*.23, y, z+h+.345), .085, 12)
    g.cap((x, y, z+h-.02), (.95, .55), depth=.09, seed=seed, step=.15)


def window(wall, x, z, w, h, seed, shutters=None, lit=False, curtain=True):
    """Closed window for a solid house, set in a painted frame."""
    wall.box("black", x, .008, z+h/2, w-.03, .05, h-.03)
    if lit:
        wall.box("glow", x, .036, z+h/2, w-.08, .012, h-.08)
    else:
        wall.box("dustyglass", x, .036, z+h/2, w-.08, .012, h-.08)
        if curtain:
            for s in (-1, 1):
                wall.box("lace", x+s*w*.33, .044, z+h/2, w*.24, .008, h-.12)
    for s in (-1, 1):
        wall.box("windowwhite", x+s*(w/2-.02), .055, z+h/2, .09, .1, h)
    for v in (z+.03, z+h-.03, z+h*.68):
        wall.box("windowwhite", x, .052, v, w-.08, .08, .07)
    wall.box("windowwhite", x, .05, z+h*.34, .06, .07, h*.66)
    wall.box("cement", x, .1, z-.05, w+.3, .25, .1)
    wall.g.cap(wall.point(x, .13, z), (w+.2, .18) if wall.axis[0] else (.18, w+.2), depth=.07, seed=seed, over=.01, step=.18)
    # Brick on edge over the opening.
    n = round((w+.3)/.085)
    for i in range(n):
        wall.box("darkbrick", x+(i+.5-n/2)*.085, .02, z+h+.12, .076, .07, .23)
    if shutters:
        for s in (-1, 1):
            wall.shutter(x+s*(w*.75+.06), z, w*.48, h, shutters)


def step(g, x, y, s=-1):
    g.block("cement", (x, y+s*.35, .09), (1.5, .7, .18))
    g.cap((x+.45, y+s*.38, .18), (.5, .55), depth=.07, seed=3, step=.12)


def trim(g, wall, z, mat="darkbrick", w=W):
    wall.box(mat, 0, .03, z, w+.002, .07, .16)


def row_house(g, name, brick, door, shutters, seed, lit=(), boarded=False, plaster=None):
    """Closed terraced house, 6 m wide. Houses join side to side along X."""
    g.asset(name, "Town", name)
    g.block(brick, (0, 0, TOP/2), (W, D, TOP))
    gable_ends(g, brick, W, D, TOP, RISE)
    front, back, left, right = (Facade(g, o, a, n) for o, a, n in (((0, -D/2), (1, 0), W), ((0, D/2), (-1, 0), W), ((-W/2, 0), (0, -1), D), ((W/2, 0), (0, 1), D)))
    for k, wall in enumerate((front, back)):
        if plaster:
            wall.box(plaster, 0, .006, FLOOR+.35+(TOP-FLOOR-.35)/2, W-.004, .03, TOP-FLOOR-.37)
        wall.box("cement", 0, .02, .24, W-.002, .06, .48)
        trim(g, wall, FLOOR+.26)
        for i in range(14):
            wall.box("darkbrick", (i-6.5)*.43, .05, TOP-.2, .2, .12, .22)
        x = -1.85 if k == 0 else 1.85
        wall.panel_door(x, .18, 1.02, 2.2, door if k == 0 else "doorgreen", d=.04)
        wall.box("cement", x, .05, 2.53, 1.5, .14, .2)
        for i, u in enumerate((-.25, 1.75) if k == 0 else (-1.6,)):
            if boarded:
                window(wall, u, .95, 1.05, 1.5, seed+i, None)
                boards(wall, u, .95, 1.05, 1.5, seed+i)
            else:
                window(wall, u, .95, 1.05, 1.5, seed+i, None if k else shutters if i else None, ("low", i) in lit)
        for i, u in enumerate((-1.85, 0, 1.85)):
            window(wall, u, FLOOR+.85, .95, 1.35, seed+i+4, None, (k, i) in lit)
        wall.bar("iron", (W/2-.14, .1, .15), (W/2-.14, .1, TOP-.1), .05, 8)
        step(g, wall.point(x, 0, 0)[0], (-1, 1)[k]*D/2, (-1, 1)[k])
        drift(g, wall, [x], seed+k, .34, .9, .85)
    for wall in (left, right):
        window(wall, 0, TOP+.35, .7, .9, seed, None)
        wall.box("cement", 0, .02, .24, D, .05, .48)
    # A lamp above the front door.
    front.bar("iron", (-1.1, 0, 2.95), (-1.1, .42, 3.05), .02)
    g.lathe("doorgreen", front.point(-1.1, .42, 2.86), [(.17, 0), (.05, .12), (.03, .2)], 12)
    g.ball("cream", front.point(-1.1, .42, 2.86), (.055, .055, .07), 8)
    faces = gable_roof(g, W, D, TOP, RISE, "slate", .38, 0, .12)
    stack(g, 2.2, .9, TOP+RISE*.6, 1.75, seed)
    g.collider((2.2, .9, TOP+RISE*.8), (.95, .55, 2))
    g.asset(name+"_Snow", bundle=name)
    roof_snow(g, faces, .24, .9, seed)


def boards(wall, x, z, w, h, seed):
    r = Random(seed)
    n = 5
    for i in range(n):
        a = r.uniform(-.05, .05)
        c = z+(i+.5)*h/n
        wall.g.beam(r.choice(("planks", "wood", "silt")), wall.point(x-w/2-.12, .13, c-a), wall.point(x+w/2+.12, .13, c+a), .035, h/n*.72)
    for s in (-1, 1):
        wall.box("planks", x+s*w*.4, .16, z+h/2, .1, .025, h+.1)


def open_house(g):
    """The same house with rooms, stairs and an attic hatch. Walls, floors and roof are separate parts."""
    name = "RowHouse_Open"
    g.asset(name+"_Walls", "Town", name)
    walls = four_walls(g, W, D)
    low = [[dict(x=-1.85, w=1.1, h=2.2), dict(x=.6, w=1.3, h=1.35, sill=.98)],
           [dict(x=1.75, w=1.1, h=2.2), dict(x=-1.3, w=1.3, h=1.35, sill=.98)], [], []]
    high = [[dict(x=-1.7, w=1., h=1.3, sill=.95), dict(x=1.2, w=1.2, h=1.3, sill=.95)],
            [dict(x=-1.5, w=1.2, h=1.3, sill=.95), dict(x=1.4, w=1., h=1.3, sill=.95)], [], []]
    for f, wall in enumerate(walls):
        wall.build("redbrick", 0, FLOOR, low[f], inner="dado")
        wall.build("redbrick", FLOOR, TOP-FLOOR, high[f], inner="greywash")
        full = W if f < 2 else D
        # Plastered inner skin above the painted band.
        for z0, z1, holes in ((1.3, FLOOR, low[f]), (FLOOR+1.3, TOP, high[f])):
            plaster(wall, holes, z0, z1, FLOOR if z0 > FLOOR else 0)
        if f < 2:
            trim(g, wall, FLOOR+.26)
            for i in range(14):
                wall.box("darkbrick", (i-6.5)*.43, .05, TOP-.2, .2, .12, .22)
            for z, row, seed in ((0, low[f], 3), (FLOOR, high[f], 9)):
                for i, o in enumerate(row):
                    if "sill" in o:
                        wall.sash(o["x"], z+o["sill"]+.04, o["w"], o["h"]-.04, 2, 2, panes=.35, seed=seed+i+f, block=False)
                    else:
                        for s in (-1, 1):
                            wall.box("windowwhite", o["x"]+s*(o["w"]/2-.03), -.12, 1.1, .07, .2, 2.2)
            wall.bar("iron", (full/2-.14, .1, .15), (full/2-.14, .1, TOP-.1), .05, 8)
            door, pane = low[f][0], low[f][1]
            for a, b in ((-W/2, door["x"]-.62), (door["x"]+.62, W/2)):
                wall.box("cement", (a+b)/2, .02, .24, b-a-.002, .06, .48)
            for s in (-1, 1):
                wall.shutter(pane["x"]+s*(pane["w"]*.75+.08), pane["sill"], pane["w"]*.46, pane["h"], "girder_red", s*.02)
            wall.bar("iron", (door["x"]+.75, 0, 2.62), (door["x"]+.75, .42, 2.7), .02)
            g.lathe("doorgreen", wall.point(door["x"]+.75, .42, 2.5), [(.17, 0), (.05, .12), (.03, .2)], 12)
    front, back = walls[:2]
    for wall, x in ((front, -1.85), (back, 1.75)):
        # The leaf stands open against the inner wall.
        p = wall.point(x-.55 if wall is front else x+.55, -.3, 0)
        s = 1 if wall is front else -1
        g.box("doorblue", (p[0], p[1]+s*.52, 1.16), (.05, 1.02, 2.1))
        for z in (.55, 1.55):
            g.box("doorblue", (p[0]+s*.03, p[1]+s*.52, z), (.03, .7, .7))
        g.collider((p[0], p[1]+s*.52, 1.16), (.08, 1.02, 2.1))
    gable_ends(g, "redbrick", W, D, TOP, RISE)

    g.asset(name+"_Floors", bundle=name)
    g.block("wood", (0, 0, .03), (W-.02, D-.02, .14))
    for wall, x in ((front, -1.85), (back, 1.75)):
        g.block("cement", wall.point(x, .3, .02), (1.5, .62, .12))
    # Upper floor leaves the stairwell open along the right hand wall.
    z = FLOOR-.02
    well = 1.05
    iw, idp = W-.6, D-.6
    g.block("wood", (-well/2, 0, z), (iw-well, idp, .16))
    y0, y1 = -1.9, 2.
    g.block("wood", (iw/2-well/2, (y1+idp/2)/2, z), (well, idp/2-y1, .16))
    for i in range(6):
        g.box("sleeper", (-well/2, -idp/2+.5+i*1.2, z-.16), (iw-well-.02, .14, .17))
    n = 14
    for i in range(n):
        h = .1+(i+1)*(z+.08-.1)/n
        y = y0+(i+.5)*(y1-y0)/n
        g.box("planks", (iw/2-well/2+.02, y, h-.03), (well-.06, (y1-y0)/n+.03, .055))
        g.box("windowwhite", (iw/2-well/2+.02, y-(y1-y0)/n/2+.02, h-.12), (well-.08, .025, .15))
        g.collider((iw/2-well/2, y, h/2), (well, (y1-y0)/n, h))
    g.beam("planks", (iw/2-well+.02, y0, .12), (iw/2-well+.02, y1, z), .05, .28)
    for i in range(9):
        y = -idp/2+.25+i*.62
        if y < y1:
            g.box("windowwhite", (iw/2-well-.02, y, z+.55), (.045, .045, .95))
    g.box("planks", (iw/2-well-.02, (y1-idp/2)/2, z+1.03), (.07, y1+idp/2, .06))
    g.collider((iw/2-well-.02, (y1-idp/2)/2, z+.55), (.08, y1+idp/2, 1))
    # Fireplace wall between the two rooms, with a wide passage beside it.
    g.block("greywash", (-1.6, .35, FLOOR/2), (2.2, .14, FLOOR-.2))
    g.block("darkbrick", (-1.6, .02, .65), (1.3, .5, 1.2))
    g.box("black", (-1.6, -.24, .5), (.7, .02, .75))
    g.box("cement", (-1.6, -.02, 1.28), (1.5, .62, .08))
    g.box("darkbrick", (-1.6, .1, 2.05), (.9, .36, 1.5))
    g.block("greywash", (-1.3, .35, FLOOR+1.565), (2.8, .14, 3.01))

    g.asset(name+"_Ceiling", bundle=name)
    g.box("limewash", (0, 0, TOP-.03), (iw, idp, .12))
    g.collider((0, 0, TOP-.03), (iw, idp, .12))

    g.asset(name+"_Roof", bundle=name)
    faces = gable_roof(g, W, D, TOP+.04, RISE, "slate", .38, 0, .12)
    stack(g, 2.2, .9, TOP+RISE*.6, 1.75, 8)

    g.asset(name+"_Snow", bundle=name)
    roof_snow(g, faces, .24, .9, 17)
    for wall, x in ((front, -1.85), (back, 1.75)):
        drift(g, wall, [x], 17, .34, .9, .85)


def plaster(wall, holes, z0, z1, base):
    """Thin inner skin that leaves the openings free."""
    cursor = -wall.length/2
    for o in sorted(holes, key=lambda o: o["x"])+[None]:
        left = o["x"]-o["w"]/2 if o else wall.length/2
        wall.skin("limewash", cursor, left, z0, z1)
        if o:
            top = base+o.get("sill", 0)+o["h"]
            sill = base+o.get("sill", 0)
            if z1-top > .01:
                wall.skin("limewash", o["x"]-o["w"]/2, o["x"]+o["w"]/2, top, z1)
            if sill > base:
                wall.skin("greywash" if base else "dado", o["x"]-o["w"]/2, o["x"]+o["w"]/2, base+(0 if base else .1), sill)
            cursor = o["x"]+o["w"]/2


def ruin(g):
    """House opened up by a shell. The rest of the walls gives cover."""
    g.asset("RowHouse_Ruin", "Town", "RowHouse_Ruin")
    r = Random(12)

    def ragged(wall, heights, openings=()):
        n = 2*len(heights)
        w = wall.length/n
        for i in range(n):
            t = min(len(heights)-1.001, max(0, i/2-.25))
            a, b = heights[int(t)], heights[int(t)+1]
            h = max(.3, a+(b-a)*(t % 1)+r.choice((-.3, -.15, 0, 0, .15, .23)))
            x = -wall.length/2+(i+.5)*w
            hole = next((o for o in openings if abs(o[0]-x) < o[1]/2), None)
            spans = [(0, h)]
            if hole:
                spans = [(0, min(h, hole[2])), (hole[3], h)]
            for lo, hi in spans:
                if hi-lo < .1:
                    continue
                wall.block("redbrick", x, (lo+hi)/2, w+.002, hi-lo)
                if lo < 1.3:
                    wall.skin("dado", x-w/2, x+w/2, lo, min(hi, 1.3))
                if hi > 1.35:
                    top = min(hi, FLOOR-.15)
                    wall.skin("limewash", x-w/2, x+w/2, max(lo, 1.3), top)
            if i % 5 < 2:
                wall.g.cap(wall.point(x, -.15, h), (w, .29) if wall.axis[0] else (.29, w), depth=.1, seed=i, over=0, step=.1)
                continue
            # Loose teeth of brick along the broken edge.
            for k in range(3):
                u = x+(k-1)*w/3
                t = r.uniform(.04, .26)
                wall.block("redbrick" if k % 2 else "darkbrick", u, h+t/2-.01, w/3-.01, t, thick=r.uniform(.2, .29), d=-.15, hit=False)
    walls = four_walls(g, W, D)
    ragged(walls[0], [5.4, 5.1, 4.6, 3.9, 3.1, 2.2, 1.5, .9, .5, .7, 1.2, 1.4], [(-1.75, 1.1, 0, 2.25), (.25, .9, .95, 2.45)])
    ragged(walls[1], [1.5, 1.1, .6, .45, .8, 1.9, 2.7, 3.4, 4.4, 5.3, 5.8, 5.9], [(1.25, 1., .95, 2.5)])
    ragged(walls[2], [5.9, 6., 6.3, 6.9, 7.4, 7.7, 7.6, 7.1, 6.6, 6.1, 5.8, 5.6][::-1])
    ragged(walls[3], [1.4, 1.2, .9, .7, .5, .4, .45, .8, 1., 1.1, 1.3, 1.5])
    g.block("wood", (0, 0, .03), (W-.02, D-.02, .14))
    # A slab of the upper floor hangs on to the back left corner.
    for i in range(9):
        length = 3.6-i*.26+r.uniform(-.2, .2)
        g.box("wood", (-2.7+i*.27+.13, D/2-.3-length/2, FLOOR), (.26, length, .06))
    for i in range(4):
        length = 2.9-i*.45
        g.beam("sleeper", (-2.65, D/2-.7-i*.8, FLOOR-.12), (-2.65+length, D/2-.7-i*.8, FLOOR-.13), .14, .18)
    g.collider((-1.7, D/2-1.6, FLOOR-.05), (2.1, 2.6, .16))
    g.blanket((-2.65, D/2-3, FLOOR+.03), (-.9, D/2-2.3, FLOOR+.03), (-.6, D/2-.35, FLOOR+.03), (-2.65, D/2-.35, FLOOR+.03), .13, 5, .2, .25)
    for i, (a, b) in enumerate((((-1.2, 1.4, .1), (.9, -1.6, 2.4)), ((.4, 2.6, .3), (2.7, -.6, 1.1)), ((-.4, -2.7, .5), (2.1, 1.2, .5)), ((-2.5, .3, 4.9), (.7, 1.6, .7)))):
        g.beam("sleeper", a, b, .15, .2)
    g.box("darkbrick", (-2.35, .3, 3.3), (.45, .95, 6.4))
    height = g.mound("rubble", 2.5, 2.7, 1.05, 4, .3, 1.1, .3, at=(1., -.2))
    r2 = Random(5)
    for i in range(150):
        a, d = r2.uniform(0, tau), r2.random()**.5
        x, y = min(2.6, 1+cos(a)*d*2.9), -.2+sin(a)*d*3.3
        s = r2.choice(((.22, .11, .075), (.22, .11, .075), (.4, .3, .2), (.16, .11, .07)))
        g.box(r2.choice(("redbrick", "redbrick", "darkbrick", "limewash")), (x, y, max(.12, height(x, y))+s[2]*.35), s, r2.randrange(180))
    g.mound("snow", 1.5, 1.4, .5, 14, step=.3, boxes=False, at=(1.7, .9))
    g.mound("snow", .9, 1.1, .45, 15, step=.3, boxes=False, at=(-1.9, -2.6))
    for f, wall in enumerate(walls):
        drift(g, wall, [-1.75] if f == 0 else [], 30+f, .3, .8, .85)


def yard(g):
    # Low brick walls, 4 m and a corner post, for gardens and streets.
    for name, h in (("YardWall_4m", 1.25), ("YardWallHigh_4m", 2.35)):
        g.asset(name, "Town")
        g.block("redbrick", (0, 0, h/2), (4, .24, h))
        g.box("cement", (0, 0, .1), (3.99, .32, .3))
        for x in (-1.81, 0):
            g.box("redbrick", (x, 0, h/2+.04), (.36, .36, h+.08))
        g.box("cement", (0, 0, h+.04), (3.99, .39, .09))
        g.cap((0, 0, h+.085), (3.98, .37), depth=.17, seed=round(h*10), over=.015, step=.18)
    g.asset("YardWall_Broken", "Town")
    r = Random(6)
    for i, h in enumerate((1.25, 1.2, 1., .75, .4, .2, .3, .65, .95, 1.25)):
        x = -1.8+i*.4
        g.block("redbrick", (x, 0, h/2), (.402, .24, h))
        for k in (-1, 1):
            g.box("darkbrick" if k > 0 else "redbrick", (x+k*.1, 0, h+.04), (.18, .22, r.uniform(.05, .16)))
    r = Random(8)
    for i in range(34):
        g.box(r.choice(("redbrick", "darkbrick")), (r.gauss(.1, .55), r.uniform(-1, .9), .04), (.22, .11, .075), r.randrange(180))
    for x, w in ((-1.6, .8), (1.75, .5)):
        g.cap((x, 0, 1.28), (w, .22), depth=.12, seed=3, step=.12)
    g.asset("PicketFence_3m", "Town")
    r = Random(3)
    for x in (-1.45, 0, 1.45):
        g.box("sleeper", (x, .05, .55), (.1, .1, 1.1))
    for z in (.3, .85):
        g.box("planks", (0, 0, z), (3, .04, .09))
    for i in range(18):
        if i in (6, 13):
            continue
        x, h = -1.41+i*.166, r.uniform(1.02, 1.12)
        g.prism("planks", [(x-.045, -.04, .06), (x+.045, -.04, .06), (x+.045+r.uniform(-.02, .02), -.04, h-.06), (x, -.04, h), (x-.045, -.04, h-.06)], (0, .022, 0))
    g.collider((0, 0, .55), (3, .14, 1.1))
    g.asset("BoardFence_4m", "Town")
    cladding(g, -2, 2, 0, .02, 2.1, "x", 9)
    for z in (.5, 1.65):
        g.box("sleeper", (0, .06, z), (3.98, .07, .12))
    for x in (-1.9, 0, 1.9):
        g.box("sleeper", (x, .12, 1.05), (.12, .12, 2.1))
    g.cap((0, 0, 2.08), (3.98, .05), depth=.08, seed=2, over=.02, step=.15)
    g.collider((0, .04, 1.05), (4, .2, 2.1))
    g.asset("Shed", "Town")
    # Coal and rabbit shed for behind the houses.
    w, d, h = 2.6, 2.1, 2.05
    g.box("tarred", (0, 0, h/2), (w-.05, d-.05, h))
    for s in (-1, 1):
        cladding(g, -w/2, w/2, s*d/2, .02, h+(.35 if s < 0 else 0), "x", 4+s)
        cladding(g, -d/2, d/2, s*w/2, .02, h+.08, "y", 7+s)
    f = Facade(g, (0, -d/2-.03), (1, 0), w)
    f.box("doorgreen", -.6, .02, 1, .9, .05, 1.9)
    for z in (.4, 1.6):
        f.box("iron", -.65, .05, z, .7, .02, .06)
    for i in range(3):
        f.box("black", .6, .015, .45+i*.55, .8, .03, .42)
        for k in range(7):
            f.box("railhead", .27+k*.11, .035, .45+i*.55, .012, .012, .42)
    q = [(-w/2-.2, -d/2-.25, h+.42), (w/2+.2, -d/2-.25, h+.42), (w/2+.2, d/2+.2, h+.05), (-w/2-.2, d/2+.2, h+.05)]
    g.prism("corrugated", q, (0, 0, .05))
    g.blanket(*[(a, b, c+.055) for a, b, c in (q[3], q[2], q[1], q[0])], .24, 6, .2, .3)
    g.collider((0, 0, 1.2), (w, d, 2.4))
    g.asset("Privy", "Town")
    g.block("redbrick", (0, 0, 1.05), (1.2, 1.3, 2.1))
    f = Facade(g, (0, -.65), (1, 0), 1.2)
    f.panel_door(0, .05, .8, 1.85, "doorgreen", d=.03, light=False)
    g.prism("slate", [(-.72, -.85, 2.25), (.72, -.85, 2.25), (.72, .8, 2.05), (-.72, .8, 2.05)], (0, 0, .07))
    g.blanket((-.72, .8, 2.125), (.72, .8, 2.125), (.72, -.85, 2.325), (-.72, -.85, 2.325), .2, 3, .1, .2)


def build(g):
    g.mat("rubble", "#7a6a60", "lumps", 2.6)
    row_house(g, "RowHouse_A", "redbrick", "doorblue", "doorblue", 21, (("low", 0), (0, 2)))
    row_house(g, "RowHouse_B", "palebrick", "doorgreen", "doorgreen", 34, ((0, 0), (1, 1)))
    row_house(g, "RowHouse_C", "redbrick", "tarred", None, 47, (), True, "greywash")
    open_house(g)
    ruin(g)
    yard(g)

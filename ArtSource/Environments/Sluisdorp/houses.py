"""Brick village houses. Enterable ones come as Walls, Floors and Roof on one shared pivot."""
from math import cos, radians, tan
from random import Random

import masonry as m

STOREY = 3.06


def furnish(side, spec, seed, sealed):
    """Cut the openings of one wall. Returns their outlines."""
    cuts = []
    for item in spec:
        kind, x, z, w, h = item[:5]
        opt = item[5] if len(item) > 5 else {}
        rise = opt.get("rise")
        cuts.append(m.arched(x, z, w, h, rise) if rise else m.rect(x, z, w, h))
    return cuts


def fit(side, spec, sealed, trim):
    for kind, x, z, w, h, *rest in spec:
        opt = dict(rest[0]) if rest else {}
        opt.pop("rise", None)
        if kind == "win":
            opt.setdefault("state", "glass")
            side.window(x, z, w, h, sealed=sealed, **opt)
        elif kind == "door":
            side.door(x, w, h, sealed=sealed, base=z, **{"paint": trim, "leaf": "shut", **opt})
            side.step(x, w+.35)
        elif kind == "shop":
            shopfront(side, x, z, w, h, opt.get("paint", trim), opt.get("sign"), sealed)


def shopfront(side, x, z, w, h, paint, sign, sealed):
    side.box(paint, x, -.06, z/2, w+.3, .2, z+.02)
    for i in range(round(w/.6)):
        side.box("wood_dark", x-w/2+.3+i*.6, .05, z/2, .44, .02, z-.24)
    for s in (-1, 1):
        side.box(paint, x+s*(w/2+.08), .04, (z+h)/2, .2, .12, z+h)
    for i in range(4):
        side.box(paint, x-w/2+w*i/3, -.1, z+h/2, .07, .1, h)
    for i in range(3):
        side.box("dustyglass", x-w/2+w*(i+.5)/3, -.11, z+h/2, w/3-.06, .012, h)
    side.box(paint, x, -.1, z+h*.76, w, .08, .05)
    side.box(paint, x, .06, z+h+.24, w+.5, .18, .5)
    side.box("cream_paint", x, .1, z+h+.52, w+.64, .32, .07)
    if sign:
        m.lettering(side.g, side.f, sign, x, z+h+.12, .32, "cream_paint", .155)
    if sealed:
        side.box("black", x, -side.depth+.02, z+h/2, w, .03, h)


def gable_outline(w, eaves, pitch, kind, top=None):
    rise = w/2*tan(radians(pitch))
    if kind == "flat":
        return [(-w/2, 0), (w/2, 0), (w/2, eaves), (-w/2, eaves)], []
    if kind == "plain":
        return [(-w/2, 0), (w/2, 0), (w/2, eaves), (0, eaves+rise), (-w/2, eaves)], []
    steps = max(3, round(rise/.72))
    tread, lift = (w/2-.42)/steps, rise/steps
    right, caps = [(w/2, 0)], []
    for i in range(steps):
        z = eaves+.5+lift*i
        a, b = w/2-tread*i, w/2-tread*(i+1)
        right += [(a, z), (b, z)]
        caps += [((a+b)/2, z, tread), (-(a+b)/2, z, tread)]
    z = eaves+rise+.62
    right.append((.42, z))
    caps.append((0, z, .84))
    return [(-x, y) for x, y in reversed(right)]+right, caps


def house(g, name, w, d, floors, *, along="y", gable="step", skin="redbrick", trim="bottle", tile="pantile", pitch=50,
          specs=((), (), (), ()), sealed=False, plinth=None, stair=None, cut=((), ()), seed=1, stack=((0, 0),), inner="limeplaster"):
    """along is the ridge direction. stair gives (x, y from, y to) of the flight."""
    g.group = "Houses"
    eaves = floors*STOREY+.12
    g.asset(name if sealed else name+"_Walls")
    faces = m.sides(g, w, d)
    gabled = (0, 1) if along == "y" else (2, 3)
    if along == "x":
        # Gables run the full depth, front and back fit in between.
        faces = (m.Side(g, (0, -d/2), (1, 0), w-.6), m.Side(g, (0, d/2), (-1, 0), w-.6),
                 m.Side(g, (-w/2, 0), (0, -1), d), m.Side(g, (w/2, 0), (0, 1), d))
    for i, (side, spec) in enumerate(zip(faces, specs)):
        out, caps = gable_outline(side.width, eaves, pitch, gable if i in gabled else "flat")
        side.wall(out, furnish(side, spec, seed, sealed), skin, "black" if sealed else inner, skin, not sealed)
        fit(side, spec, sealed, trim)
        for x, z, tread in caps:
            side.box("bluestone", x, -.15, z+.035, tread+.1, .42, .09)
        if i in gabled:
            # Iron wall anchors at the floor and roof beams.
            for k in range(1, floors+1):
                for x in (-side.width*.36, side.width*.36):
                    side.box("wire", x, .02, k*STOREY-.02, .05, .035, .52)
                    side.box("wire", x, .03, k*STOREY-.02, .22, .03, .05)
        else:
            for k in range(3):
                side.box("darkbrick" if skin == "redbrick" else "redbrick", 0, .02*(k+1)-.01, eaves-.32+k*.085, side.width, .02+.04*k, .08)
        gaps = sorted((x-ow/2-.02, x+ow/2+.02) for kind, x, z, ow, oh, *_ in spec if z < .1)
        run = -side.width/2
        for a, b in [*gaps, (side.width/2, None)]:
            if a-run > .05:
                side.box(plinth or "bluestone", (run+a)/2, .012, .2, a-run, .05, .46)
            run = b
    if sealed:
        g.collider((0, 0, eaves/2), (w, d, eaves))
    else:
        g.asset(name+"_Floors")
        a, b = w/2-.3, d/2-.3
        g.box("terracotta_floor", (0, 0, .02), (2*a, 2*b, .12))
        g.collider((0, 0, .02), (2*a, 2*b, .12))
        for k in range(1, floors+1):
            z = k*STOREY+.1
            if stair and k < floors:
                x, y0, y1 = stair
                lo, hi = sorted((y0+(y1-y0)*.03, y1))
                west, east = max(-a, x-.68), min(a, x+.68)
                for x0, x1, p, q in ((-a, west, -b, b), (east, a, -b, b), (west, east, -b, lo), (west, east, hi, b)):
                    if x1-x0 > .05 and q-p > .05:
                        m.boards(g, x0, x1, p, q, z, seed+k)
                m.stairs(g, x, y0, y1, .08+(k-1)*STOREY, z, 1.2, -1 if x > 0 else 1)
                inner = west if x > 0 else east
                for v in (.45, .92):
                    g.box("wood_dark", (inner, (lo+hi)/2, z+v), (.06, hi-lo, .07))
                for i in range(6):
                    g.box("wood_dark", (inner, lo+(hi-lo)*i/5, z+.46), (.05, .05, .92))
                g.collider((inner, (lo+hi)/2, z+.46), (.08, hi-lo, .92))
                n = max(2, round(2*b/.8))
                for i in range(1, n):
                    y = -b+2*b*i/n
                    if lo < y < hi:
                        for x0, x1 in ((-a, west), (east, a)):
                            if x1-x0 > .05:
                                g.box("wood_dark", ((x0+x1)/2, y, z-.14), (x1-x0, .1, .18))
                    else:
                        g.box("wood_dark", (0, y, z-.14), (2*a, .1, .18))
            else:
                m.boards(g, -a, a, -b, b, z, seed+k)
                n = max(2, round(2*b/.8))
                for i in range(1, n):
                    g.box("wood_dark", (0, -b+2*b*i/n, z-.14), (2*a, .1, .18))
        g.asset(name+"_Roof")
    step = gable == "step"
    if along == "y":
        top = m.roof(g, d-(.6 if step else 0), w, eaves, pitch, "y", tile, verge=0 if step else .12, holes=cut, seed=seed, rafters=not sealed)
    else:
        top = m.roof(g, w-(.6 if step else 0), d, eaves, pitch, "x", tile, verge=0 if step else .12, holes=cut, seed=seed, rafters=not sealed)
    for x, y in stack:
        m.chimney(g, x, y, eaves+.4, top+.75)
    return faces, eaves, top


def win(x, z, w=1.05, h=1.5, **k):
    return "win", x, z, w, h, k


def door(x, w=1.12, h=2.25, **k):
    return "door", x, .08, w, h, k


def build(g):
    up = STOREY+.95
    # Merchant's house: stepped gable, shop window, stairs along the east wall.
    house(g, "StepGable", 7.4, 9.6, 2, trim="bottle", seed=3, stair=(2.75, 3.6, -1.7), stack=((1.2, 2.6),), specs=(
        [door(-2.35, leaf="open"), ("shop", 1.15, .72, 3.1, 1.75, {"sign": "BAKKERIJ"}), win(-2.1, up, state="broken"), win(0, up), win(2.1, up, state="broken"),
         win(-.8, 2*STOREY+.75, .85, 1.2), win(.8, 2*STOREY+.75, .85, 1.2, state="broken")],
        [door(1.7, paint="bottle", leaf="ajar"), win(-1.4, .95, state="gone"), win(-1.6, up, state="gone"), win(1.6, up), win(0, 2*STOREY+.8, .85, 1.1)],
        [win(-2.4, .95, state="broken"), win(1.6, .95, state="gone"), win(1.6, up)],
        [win(2.6, up, state="gone")]))
    # Damage: shell strikes and bullet marks on the facade.
    front = m.Side(g, (0, -4.8), (1, 0), 7.4)
    g.current = g.parts["StepGable_Walls"]
    g.index = {v: i for i, v in enumerate(g.current["verts"])}
    front.scars(.2, 3.5, .8, 5, 22)
    front.scars(-3.0, 5.4, .4, 8, 10)

    # Corner café, ridge along the street, limewashed.
    house(g, "Cafe", 10.4, 8.4, 2, along="x", gable="plain", skin="whitebrick", trim="oxblood", plinth="tar", pitch=46, seed=11,
          stair=(-4.1, 2.9, -2.2), stack=((-4.4, 0), (4.4, 0)), specs=(
        [door(0, 1.3, 2.35, leaf="open"), win(-2.9, .85, 1.5, 1.55, state="broken", shut="oxblood"), win(2.9, .85, 1.5, 1.55, shut="oxblood"),
         win(-3.2, up, shut="oxblood"), win(0, up, state="broken", shut="oxblood"), win(3.2, up, state="gone")],
        [door(2.4, leaf="ajar"), win(-2.6, .95, state="gone"), win(-2.8, up, state="broken"), win(2.4, up)],
        [win(1.9, .95, state="broken"), win(-1.8, up, state="gone"), win(0, 2*STOREY+.6, .8, 1.1)],
        [door(-1.6, leaf=None), win(1.8, .95, shut="oxblood"), win(-1.8, up, shut="oxblood"), win(1.8, up, state="broken"), win(0, 2*STOREY+.6, .8, 1.1)]))
    reopen(g, "Cafe_Walls")
    front = m.Side(g, (0, -4.2), (1, 0), 9.8)
    front.box("oxblood", 0, .05, 3.0, 4.2, .09, .5)
    front.box("cream_paint", 0, .06, 3.27, 4.34, .13, .05)
    front.box("cream_paint", 0, .06, 2.73, 4.34, .13, .05)
    m.lettering(g, front.f, "IN DE SLUIS", 0, 2.88, .36, "cream_paint", .1)
    front.patch(-1.55, .95, .9, .8, 4)
    front.patch(4.35, 1.1, .8, 1.5, 6)
    front.scars(1.55, 1.8, .35, 7, 16)
    front.scars(-1.6, 5.2, .5, 9, 12)
    g.asset("Cafe_Bar")
    # Bar, shelves and lamps are a separate part.
    g.box("wood_dark", (3.4, .6, .6), (.7, 3.6, 1.04))
    g.box("wood", (3.38, .6, 1.15), (.9, 3.8, .07))
    for i in range(5):
        g.box("silt", (3.03, -.84+i*.72, .62), (.04, .6, .8))
    g.collider((3.4, .6, .6), (.8, 3.7, 1.16))
    r = Random(4)
    for z in (1.1, 1.5, 1.9, 2.3):
        g.box("wood_dark", (4.72, .6, z), (.32, 3.2, .04))
        for i in range(11):
            if z < 2.2 and r.random() < .7:
                y = -.9+i*.3
                g.cyl(r.choice(("bottle", "glass", "oxblood")), (4.72, y, z+.02), (4.72, y, z+.2), .036, 8)
                g.cyl("bottle", (4.72, y, z+.2), (4.72, y, z+.3), .036, 8, .013)
    for y in (-1, 2.2):
        g.box("wood_dark", (4.72, y, 1.7), (.32, .05, 1.3))
    for x in (-1.5, 1.7):
        g.cyl("wire", (x, -.6, 2.9), (x, -.6, 2.3), .008, 5)
        g.cyl("bottle", (x, -.6, 2.14), (x, -.6, 2.32), .2, 14, .05)

    # Closed terrace houses for the edges of a map.
    house(g, "RowBrick", 6, 8, 2, trim="oxblood", skin="darkbrick", seed=21, sealed=True, stack=((-1.4, 1),), specs=(
        [door(1.7), win(-1.3, .85, 1.3, 1.55, state="boards"), win(-1.5, up), win(1.5, up, state="broken"), win(0, 2*STOREY+.7, .85, 1.1)],
        [door(-1.6), win(1.4, .95), win(-1.4, up), win(1.4, up)], [], []))
    house(g, "RowPlaster", 6.6, 8, 2, along="x", gable="plain", skin="limeplaster", trim="bottle", plinth="tar", seed=22, sealed=True, pitch=45, stack=((2.7, 0),), specs=(
        [door(-1.9), win(1.2, .85, 1.5, 1.5, shut="bottle"), win(-1.8, up, shut="bottle"), win(1.5, up, state="broken", shut="bottle")],
        [door(1.5), win(-1.4, .95, state="boards"), win(-1.5, up), win(1.5, up)], [], []))
    reopen(g, "RowPlaster")
    front = m.Side(g, (0, -4), (1, 0), 6)
    front.patch(2.6, 3.4, .7, 1.5, 3)
    front.patch(-.55, 1.0, .9, 1.1, 14)
    front.scars(0, 4.4, .5, 5, 14)
    front.drain(-2.85, 2*STOREY)
    house(g, "RowYellow", 7, 8.4, 3, trim="dovegrey", skin="yellowbrick", tile="slate", seed=23, sealed=True, stack=((2, 1.5),), specs=(
        [door(-2.5), ("shop", .9, .72, 3.4, 1.75, {"sign": "KRUIDENIER", "paint": "dovegrey"})]+
        [win(x, k*STOREY+.95, state=s) for k, x, s in ((1, -2.2, "glass"), (1, 0, "glass"), (1, 2.2, "broken"), (2, -2.2, "boards"), (2, 0, "glass"), (2, 2.2, "glass"))]+
        [win(0, 3*STOREY+.7, .9, 1.2)],
        [door(1.8), win(-1.5, .95)]+[win(x, k*STOREY+.95) for k in (1, 2) for x in (-1.7, 1.7)], [], []))

    # Lock keeper's house: three ways in, one storey.
    house(g, "LockHouse", 9.2, 6.4, 1, along="x", gable="plain", skin="whitebrick", trim="bottle", plinth="tar", pitch=48, seed=31, inner="limeplaster",
          stack=((-3.2, 0),), specs=(
        [door(-.4, leaf="open"), win(-2.9, .9, shut="bottle"), win(2.6, .9, state="broken", shut="bottle")],
        [door(1.8, leaf=None), win(-1.9, .9, state="gone")],
        [win(0, .95, state="broken"), win(0, STOREY+.75, .8, 1)], [door(.6, leaf="ajar"), win(-1.7, .95, .8, 1.2), win(0, STOREY+.75, .8, 1, state="broken")]))
    ruin(g)
    cottage_ruin(g)


def reopen(g, name):
    """Continue working on a finished part."""
    g.current = g.parts[name]
    g.index = {v: i for i, v in enumerate(g.current["verts"])}


def ruined_wall(side, heights, seed, spec, skin="redbrick", inner="limeplaster", trim="bottle", extra=()):
    boxes = [(x, z, w, h) for _, x, z, w, h, *_ in spec]
    out, kept = m.broken_top(side.width, heights, seed, boxes)
    cuts = [m.rect(*k) for k in kept]+list(extra)
    side.wall(out, cuts, skin, inner, "redbrick")
    fit(side, [s for s in spec if tuple(s[1:5]) in kept], False, trim)
    for kind, x, z, w, h, *_ in spec:
        if (x, z, w, h) not in kept and z > .2:
            side.sill(x, z, w)


def heap(g, r, x, y, spread, height, count, mats=("redbrick", "rubblemix", "darkbrick", "cement")):
    """Climbable rubble cone with bricks and broken timbers."""
    n = 18
    rings = []
    for j in range(5):
        t = j/4
        rings.append([(x+cos(6.2832*i/n)*spread*(1-t*.86)*r.uniform(.86, 1.1), y+cos(6.2832*i/n-1.5708)*spread*(1-t*.86)*r.uniform(.86, 1.1),
                       -.03+height*t**.85*r.uniform(.85, 1.05)) for i in range(n)])
    for lo, hi in zip(rings, rings[1:]):
        for i in range(n):
            mat = "rubblemix"
            g.face(mat, (lo[i-1], lo[i], hi[i]))
            g.face(mat, (lo[i-1], hi[i], hi[i-1]))
    g.face("rubblemix", rings[-1])
    for _ in range(count*2):
        a, q = r.uniform(0, 6.2832), r.random()**.6
        z = height*(1-q)**.85
        px, py = x+cos(a)*spread*q*1.12, y+cos(a-1.5708)*spread*q*1.12
        if r.random() < .62:
            g.box(r.choice(mats[:1]*2+mats), (px, py, z+.03), (.22, .1, .07), r.uniform(0, 180))
        else:
            m.chunk(g, r, r.choice(mats), px, py, z+.02, r.uniform(.04, .15))
    for i in range(3):
        k = (i+.5)/3
        g.collider((x, y, height*k*.5), (spread*1.7*(1-k*.75), spread*1.7*(1-k*.75), height*k))


def ruin(g):
    """Two-storey house with one corner shot away. The upper floor hangs over the street."""
    g.group = "Houses"
    w, d, top = 9, 8, 2*STOREY+.3
    g.asset("Ruin_Walls")
    f, b, l, r = m.sides(g, w, d)
    ruined_wall(f, [(-4.5, top), (-1.6, top), (-.6, 5.1), (1.4, 3.7), (2.6, 1.7), (4.5, .5)], 3,
                [door(-3.1, leaf=None), win(-.9, .95, state="gone"), win(2.0, .95), win(-3.0, up_(), state="broken"), win(-.4, up_())])
    ruined_wall(b, [(-4.5, 5.2), (-2.8, top), (1.4, top+2.4), (2.6, top+2.1), (4.5, top+.2)], 5,
                [door(2.6, leaf="ajar"), win(-1.6, .95, state="gone"), win(-1.4, up_(), state="gone"), win(1.9, up_(), state="broken")])
    ruined_wall(l, [(-3.7, top+.6), (-1.5, top+2), (0, top+3.4), (1.2, top+2.3), (3.7, top)], 7,
                [win(-1.7, .95, state="broken"), win(1.6, .95, state="boards"), win(0, up_(), state="gone")], extra=[m.shellhole(2.4, 4.6, .9, .8, 6)])
    ruined_wall(r, [(-3.7, .6), (-2.2, 1.4), (-.6, 3.2), (1.4, 5.1), (3.7, top-.3)], 9, [win(1.7, .95, state="gone")])
    f.scars(-2, 3.4, .8, 2, 18)
    b.patch(-.2, 1.2, 1.2, .9, 3, "darkbrick")
    m.chimney(g, -4.77, .87, 0, top+4.2, size=(.56, .6))
    g.asset("Ruin_Floors")
    g.box("terracotta_floor", (0, 0, .02), (8.4, 7.4, .12))
    g.collider((0, 0, .02), (8.4, 7.4, .12))
    rng = Random(17)
    z = STOREY+.1
    # Planks break off towards the lost corner. Joists stick out further.
    m.stairs(g, -3.55, 2.9, -2.0, .08, z, 1.2, 1)
    for i in range(38):
        x = -4.2+.22*(i+.5)
        reach = min(3.7, 3.4-(x+.4)*1.15)+rng.uniform(-.35, .25) if x > -.6 else 3.7
        lo = -reach
        if x < -2.9:
            for p, q in ((-3.7, -2.0), (2.8, 3.7)):
                g.box("silt", (x, (p+q)/2, z-.03), (.21, q-p, .05))
        elif 3.7-lo > .3:
            g.box(rng.choice(("wood", "silt")), (x, (lo+3.7)/2, z-.03), (.21, 3.7-lo, .05))
    for y0, y1, x0, x1 in ((-3.7, -2.0, -4.2, -.6), (2.8, 3.7, -4.2, -2.9), (2.1, 3.7, -2.9, 4.2), (-2, 2.1, -2.9, .4), (-.2, 2.1, .4, 2.4)):
        g.collider(((x0+x1)/2, (y0+y1)/2, z-.1), (x1-x0, y1-y0, .2))
    for i in range(1, 9):
        y = -3.7+i*.82
        end = min(4.2, 1.2+(y+3.7)*.62+rng.uniform(-.3, .3))
        a = -2.9 if -2 < y < 2.1 else -4.2
        m.beam(g, "wood_dark", (a, y, z-.15), (end, y, z-.15-(.18 if i < 4 else 0)), .1, .18)
    for v in (.45, .92):
        g.box("wood_dark", (-2.88, .05, z+v), (.06, 4.1, .07))
    g.asset("Ruin_Rubble")
    heap(g, rng, 3.1, -2.7, 2.7, 1.15, 210)
    for a, b in (((1.2, -3.4, .3), (3.4, -.4, 2.6)), ((2.2, -4.6, .1), (4.6, -2.0, 1.5)), ((3.6, -4.4, .5), (1.4, -1.6, 1.0)), ((-1, 1, .15), (2.6, 2.1, .3))):
        m.beam(g, "wood_dark", a, b, .12, .17)
    g.asset("Ruin_Rafters")
    # Skeleton of the roof over the standing half.
    for i in range(5):
        y = 3.4-i*1.15
        z0, z1 = top-.1, top+3.6-(0 if i < 3 else .5)
        m.beam(g, "wood_dark", (-4.3, y, z0), (0, y, z1), .1, .15)
        if i < 3:
            m.beam(g, "wood_dark", (4.3 if i < 1 else 2.6, y, z0+(0 if i < 1 else 1.4)), (0, y, z1), .1, .15)
        m.beam(g, "wood_dark", (-2.7, y, top+1.25), (2.3 if i < 3 else -.8, y, top+1.25), .08, .13)
    m.beam(g, "wood_dark", (0, 3.8, top+3.55), (0, .7, top+3.55), .1, .16)
    for k in range(6):
        m.beam(g, "silt", (-3.9+k*.42, 3.8, top+.35+k*.35), (-3.9+k*.42, rng.uniform(-.8, 1.6), top+.35+k*.35), .05, .03)


def up_():
    return STOREY+.95


def cottage_ruin(g):
    """Burnt-out single-storey shell, chest-high cover on two sides."""
    g.asset("CottageRuin")
    f, b, l, r = m.sides(g, 7, 6)
    ruined_wall(f, [(-3.5, 2.9), (-2.2, 3.1), (-.9, 1.3), (1.2, 1.1), (2.4, 2.4), (3.5, 3)], 12, [door(-.1, leaf=None), win(2.3, .9, state="gone")], "whitebrick")
    ruined_wall(b, [(-3.5, 2.6), (-1.4, 1.4), (1.2, 1.0), (3.5, 3)], 13, [win(-2.3, .9), win(2.2, .9, state="gone")], "whitebrick")
    ruined_wall(l, [(-2.7, 3.1), (-1, 4.3), (.4, 5.2), (1.4, 4), (2.7, 2.6)], 14, [win(-1.3, .95, state="gone")], "whitebrick")
    ruined_wall(r, [(-2.7, 2.9), (-.8, 1.2), (1.2, .9), (2.7, 2.6)], 15, [], "whitebrick")
    m.chimney(g, -3.0, 0, 0, 5.6)
    g.box("black", (-2.62, 0, .55), (.06, .7, .8))
    g.box("terracotta_floor", (0, 0, .0), (6.4, 5.4, .06))
    r = Random(8)
    heap(g, r, 1.6, 1.5, 1.3, .5, 90)
    for a, c in (((-2.8, 1.8, .2), (1.9, .2, .75)), ((-.5, -2.4, .15), (2.4, 1.4, .8)), ((-1.4, 2.4, .1), (-.2, -1.5, .35))):
        m.beam(g, "wire", a, c, .12, .16)
    m.loose_bricks(g, r, 0, 0, 4.2, 90)

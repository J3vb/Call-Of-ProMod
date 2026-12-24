"""Long farmhouse, timber barn and open cart shed."""
from random import Random

import masonry as m
from houses import STOREY, door, house, reopen, win, fit


def barn(g):
    """Brick base, tarred boards, posts and a hay loft. Big doors on both long sides give a way through."""
    g.group = "Farm"
    w, d, h = 16, 9.6, 3.9
    pitch = 46
    from math import tan, radians
    rise = d/2*tan(radians(pitch))
    g.asset("Barn_Walls")
    faces = (m.Side(g, (0, -d/2), (1, 0), w), m.Side(g, (0, d/2), (-1, 0), w), m.Side(g, (-w/2, 0), (0, -1), d-.4, .2), m.Side(g, (w/2, 0), (0, 1), d-.4, .2))
    r = Random(3)
    for i, side in enumerate(faces):
        side.depth = .2
        half = side.width/2
        gaps = [(-2.2 if i == 0 else 2.2, 3.6)] if i < 2 else [(1.9, 1.2)] if i == 2 else []
        runs, a = [], -half
        for x, q in gaps:
            runs.append((a, x-q/2))
            a = x+q/2
        runs.append((a, half))
        for a, b in runs:
            out = [(a, 0), (b, 0), (b, 1.1), (a, 1.1)]
            side.wall(out, (), "redbrick", "redbrick")
            side.box("bluestone", (a+b)/2, -.09, 1.13, b-a, .28, .07)
        # Boards with gaps and a few missing.
        n = round(side.width/.24)
        hit = 5.4 if i == 0 else -4.6
        solid = []
        for k in range(n):
            x = -half+side.width*(k+.5)/n
            top = h if i < 2 else h+(half+.2-abs(x))*rise/(d/2)-.05
            low = 1.16
            for q, ww in gaps:
                if abs(x-q) < ww/2:
                    low = 3.25 if i < 2 else 2.2
            if i < 2 and abs(x-hit) < .75 and r.random() < .75:
                low = 2.7+r.uniform(-.3, .3)
            elif r.random() < .025:
                continue
            side.box("tar_boards", x+r.uniform(-.005, .005), -.07, (low+top)/2, side.width/n-.018, .035, top-low)
        for a, b in runs:
            z1 = h
            g.collider(side.f.at((a+b)/2, (1.16+z1)/2, -.09), (b-a, .12, z1-1.16), side.f.yaw)
        for q, ww in gaps:
            z = 3.25 if i < 2 else 2.2
            side.box("wood_dark", q, -.08, z, ww+.3, .2, .2)
            for s in (-1, 1):
                side.box("wood_dark", q+s*(ww/2+.06), -.08, z/2, .16, .22, z)
        if i < 2:
            # Leaves folded back against the outside wall.
            q, ww = gaps[0]
            for s in (-1, 1):
                c = q+s*(ww+.25)
                if s*(1 if i else -1) > 0 and i == 1:
                    continue
                for k in range(7):
                    side.box("oxblood", c+(k-3)*.25, .08, 1.62, .235, .04, 3.1)
                for z in (.5, 1.65, 2.8):
                    side.box("oxblood", c, .12, z, 1.72, .04, .16)
                side.bar("oxblood", (c-.75, .125, .55), (c+.75, .125, 1.6), .05, 4)
                side.bar("oxblood", (c-.75, .125, 1.7), (c+.75, .125, 2.75), .05, 4)
        else:
            m.plate(g, side.f, m.rect(0, h+1.5, 1.2, 1.3), (), .05, "oxblood", n=.03)
            g.collider(side.f.at(0, h+rise*.3, -.09), (d*.62, .12, rise*.62), side.f.yaw)
    g.asset("Barn_Frame")
    g.box("mud", (0, 0, -.01), (w-.4, d-.4, .06))
    for x in (-6.6, -4.2, -.2, 2.6, 5.2, 7.6):
        for s in (-1, 1):
            if abs(x) < 7:
                g.box("wood_dark", (x, s*2.6, 2.6), (.24, .24, 5.2))
                g.box("bluestone", (x, s*2.6, .1), (.4, .4, .2))
                g.collider((x, s*2.6, 2.6), (.26, .26, 5.2))
                m.beam(g, "wood_dark", (x, s*2.6, 4), (x, s*1.5, 5.1), .12, .14)
        if abs(x) < 7:
            m.beam(g, "wood_dark", (x, -2.9, 5.15), (x, 2.9, 5.15), .2, .24)
            m.beam(g, "wood_dark", (x, -4.6, 3.8), (x, -2.6, 4.2), .14, .18)
            m.beam(g, "wood_dark", (x, 4.6, 3.8), (x, 2.6, 4.2), .14, .18)
    for s in (-1, 1):
        m.beam(g, "wood_dark", (-7.8, s*2.6, 5.3), (7.8, s*2.6, 5.3), .2, .2)
    # Loft at one end with its ladder.
    m.boards(g, 2.6, 7.8, -2.7, 4.55, 2.85, 8)
    for y in (-2.6, -.8, 1, 2.8, 4.4):
        g.box("wood_dark", (5.2, y, 2.68), (5.2, .14, .22))
    for s in (-1, 1):
        m.beam(g, "wood", (2.0, 1.2+s*.24, 0), (2.62, 1.2+s*.24, 3.75), .06, .08)
    for k in range(11):
        g.cyl("wood", (2.06+k*.0515, .96, .35+k*.31), (2.06+k*.0515, 1.44, .35+k*.31), .02, 6)
    g.asset("Barn_Roof")
    hole = m.shellhole(-5.1, 3.3, 3.2, 3.2, 8, .34)
    m.roof(g, w, d, h, pitch, "x", "pantile", over=.45, verge=.2, holes=((), [hole]), seed=4, gutter=False)


def cart_shed(g):
    g.group = "Farm"
    g.asset("CartShed")
    b = m.Side(g, (0, 2.4), (-1, 0), 9, .25)
    b.wall([(-4.5, 0), (4.5, 0), (4.5, 2.5), (-4.5, 2.5)], [m.rect(2, 1.2, .9, .8)], "redbrick", "redbrick")
    for x, axis in ((-4.5, (0, -1)), (4.5, (0, 1))):
        s = m.Side(g, (x, 0), axis, 4.3, .25)
        k = 1 if x < 0 else -1
        s.wall([(-2.15, 0), (2.15, 0), (2.15, 3.4 if k > 0 else 2.5), (-2.15, 2.5 if k > 0 else 3.4)], (), "redbrick", "redbrick")
    for x in (-4.3, -1.45, 1.45, 4.3):
        g.box("wood_dark", (x, -2.2, 1.65), (.22, .22, 3.3))
        g.collider((x, -2.2, 1.65), (.22, .22, 3.3))
        if abs(x) < 4:
            for t in (-1, 1):
                m.beam(g, "wood_dark", (x, -2.2, 2.6), (x+t*.7, -2.2, 3.25), .1, .12)
        m.beam(g, "wood_dark", (x, -2.7, 3.55), (x, 2.5, 2.62), .12, .16)
    m.beam(g, "wood_dark", (-4.6, -2.2, 3.35), (4.6, -2.2, 3.35), .2, .22)
    f = m.Frame((0, -2.8, 3.62), (-1, 0, 0), (0, 5.6, -1.02))
    f = m.Frame((0, 2.75, 2.62), (-1, 0, 0), (0, -5.6, 1.02))
    m.plate(g, f, [(-4.8, 0), (4.8, 0), (4.8, 5.7), (-4.8, 5.7)], [m.shellhole(2.4, 2.6, 2.2, 1.9, 4, .34)], .05, "pantile", "silt", n=.12)
    for i in range(42):
        x = -4.7+i*.228
        g.cyl("pantile", f.at(x, -.03, .11), f.at(x, .25, .12), .062, 8)
    g.collider((0, 1.2, 3.0), (9.6, 2.8, .3))
    g.collider((0, -1.5, 3.5), (9.6, 2.6, .3))
    g.box("mud", (0, 0, -.01), (8.9, 4.7, .06))


def sty(g):
    """Low brick pens, waist cover."""
    g.group = "Farm"
    g.asset("PigPen")
    for (x, y), axis, w, gap in (((0, -2), (1, 0), 6, None), ((0, 2), (-1, 0), 6, None), ((-3, 0), (0, -1), 3.6, 0), ((3, 0), (0, 1), 3.6, None), ((0, 0), (0, 1), 3.6, .8)):
        s = m.Side(g, (x, y), axis, w, .22)
        runs = [(-w/2, w/2)] if gap is None else [(-w/2, gap-.5), (gap+.5, w/2)]
        for a, b in runs:
            s.wall([(a, 0), (b, 0), (b, 1.1), (a, 1.1)], (), "redbrick", "redbrick")
            s.box("bluestone", (a+b)/2, -.11, 1.14+.004*abs(x)+.003*y, b-a+.02, .32, .08)
    for x in (-1.6, 1.6):
        g.box("bluestone", (x, -1.4, .14), (1.4, .42, .28))
        g.box("mud", (x, -1.4, .285), (1.2, .26, .012))
    g.box("straw", (0, 0, .0), (5.6, 3.6, .05))


def build(g):
    g.mat("tar_boards", "#4a453e", "wood", 1.6)
    house(g, "Farmhouse", 14.4, 7.2, 1, along="x", gable="plain", skin="whitebrick", trim="bottle", plinth="tar", pitch=50, seed=41,
          stack=((-6.6, 0), (2.4, 0)), cut=((), [m.shellhole(-4.2, 2.3, 2.6, 2.4, 6, .34)]), specs=(
        [door(-.6, leaf="open"), win(-5.4, .9, shut="bottle"), win(-3, .9, state="broken", shut="bottle"), win(2.4, .9, shut="bottle"), win(5.2, .9, state="gone")],
        [door(-3.2, leaf=None), win(4.8, .9, state="gone"), win(1.4, .9, state="broken")],
        [win(-1.4, .95, state="broken"), win(1.4, .95), win(0, STOREY+.8, .9, 1.1)],
        [door(-1.2, 1.5, 2.3, leaf=None), win(0, STOREY+.8, .9, 1.1, state="gone")]))
    reopen(g, "Farmhouse_Walls")
    f = m.Side(g, (0, -3.6), (1, 0), 14)
    f.patch(4.0, 2.3, 1.1, .9, 4)
    f.scars(1.0, 1.7, .4, 5, 16)
    # Cross wall with a doorway splits kitchen and byre.
    s = m.Side(g, (2.0, 0), (0, 1), 6.6, .22)
    s.wall([(-3.3, .08), (3.3, .08), (3.3, STOREY-.12), (-3.3, STOREY-.12)], [m.rect(.9, .08, 1.2, 2.2)], "limeplaster", "limeplaster")
    barn(g)
    cart_shed(g)
    sty(g)

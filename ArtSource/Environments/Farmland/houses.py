"""Farmhouses that can be entered. Walls, floors and roof are separate models with one pivot."""
from random import Random

from kit import *


def plaster_house(g):
    """Two storeys under clay tiles, 11 x 8 m. Two rooms below, two above."""
    w, d, h1, h2, t = 11, 8, 2.9, 5.7, .34
    x, y = w/2, d/2
    z = .32
    rng = Random(11)
    g.asset("FarmhousePlaster_Walls", "Houses")
    door = (4.2, 1.12, .0, 2.18)
    front = [door, (1.75, 1.2, .85, 2.25), (6.9, 1.2, .85, 2.25), (9.3, 1.2, .85, 2.25),
             (1.75, 1.1, 3.62, 4.92), (4.2, 1.1, 3.62, 4.92), (6.9, 1.1, 3.62, 4.92), (9.3, 1.1, 3.62, 4.92)]
    back = [(2.2, 1.12, 0, 2.18), (5.6, 1.2, .85, 2.25), (9.1, 1.2, .85, 2.25), (3.4, 1.1, 3.62, 4.92), (8.4, 1.1, 3.62, 4.92)]
    left = [(4, 1.2, .85, 2.25), (4, 1.1, 3.62, 4.92), (4, .7, 6.55, 7.35)]
    right = [(2.4, 1.0, .85, 2.25), (4, 1.1, 3.62, 4.92), (4, .7, 6.55, 7.35)]
    peak = [(0, z+h2), (d/2, z+h2+3.35), (d, z+h2)]
    F = wall(g, (-x, -y), (x, -y), z, z+h2, t, "lime", "inner_wall", front)
    B = wall(g, (x, y), (-x, y), z, z+h2, t, "lime", "inner_wall", back)
    L = wall(g, (-x, y-t), (-x, -y+t), z, [(0, z+h2+.26), (d/2-t, z+h2+3.35), (d-2*t, z+h2+.26)], t, "lime", "inner_wall",
             [(u-t, *r) for u, *r in left])
    R = wall(g, (x, -y+t), (x, y-t), z, [(0, z+h2+.26), (d/2-t, z+h2+3.35), (d-2*t, z+h2+.26)], t, "lime", "inner_wall",
             [(u-t, *r) for u, *r in right])
    # Rubble plinth, proud of the render
    for a, b, cuts in (((-x-.05, -y-.05), (x+.05, -y-.05), [(4.25, 1.12, .32, 9)]), ((x+.05, y+.05), (-x-.05, y+.05), [(2.25, 1.12, .32, 9)]),
                       ((-x-.05, y), (-x-.05, -y), []), ((x+.05, -y), (x+.05, y), [])):
        wall(g, a, b, 0, .62, .3, "fieldstone", cuts=[(c, q, lo, .62) for c, q, lo, _ in cuts])
    # Corner blocks and a string course
    for f, size in ((F, w), (B, w)):
        for u in (0, size):
            for k in range(10):
                f.box("pale_brick", u+(.17 if u == 0 else -.17)*(1.25 if k % 2 else .85), .45+k*.55, .012, .42 if k % 2 else .3, .5, .05)
        f.box("concrete", size/2, h1-.02, .03, size+.12, .14, .07)
        f.box("concrete", size/2, h2-.07, .06, size+.3, .15, .14)
    for f, cuts in ((F, front), (B, back)):
        for c, cw, lo, hi in cuts:
            if lo > .1:
                window(f, c, lo, cw, hi-lo, t, rng, "whitewood", "greenwood", .4, trim="concrete")
    for f, cuts in ((L, left), (R, right)):
        for c, cw, lo, hi in cuts:
            window(f, c-t, lo, cw, hi-lo, t, rng, "whitewood", "greenwood" if cw > .8 else None, .4, trim="concrete")
    frame_door(F, 4.2, 0, 1.12, 2.18, t, "greenwood", "darkwood", 78)
    F.box("concrete", 4.2, 2.3, .03, 1.6, .22, .1)
    frame_door(B, 2.2, 0, 1.12, 2.18, t, "oldwood", "darkwood", 104, broken=True)
    for f, u, v, a, b, s in ((F, 5.6, 1.1, 1.1, 1.5, 3), (F, 10.3, 3.2, 1.0, 1.4, 5), (B, 7.3, 1.2, 1.9, 1.3, 7), (B, 5.7, 4.1, 1.2, .9, 9),
                             (L, 1.6, 1.3, 1.6, 1.3, 4), (L, 5.8, 4.6, 1.1, 1.8, 6), (R, 5.3, 1.4, 1.8, 1.4, 8), (R, 1.5, 4.9, .9, 1.2, 2)):
        erosion(f, u, v, a, b, Random(s), "red_brick")
    for f, size, cuts in ((F, w, front), (B, w, back)):
        grime(f, size, rng, z=.29, height=.55, cuts=[(c, q) for c, q, lo, _ in cuts if lo < .1])
        runs(f, [(c, lo-.07, q+.1, .55) for c, q, lo, _ in cuts if lo > .1]+[(size*k/9, h2-.15, .8, .7) for k in range(1, 9)], rng)
    for f, cuts in ((L, left), (R, right)):
        grime(f, d-2*t, rng, z=.29, height=.55)
        runs(f, [(c-t, lo-.07, q+.1, .55) for c, q, lo, _ in cuts], rng)
    # Inner walls: one across, full height, with a door on both floors
    I = wall(g, (.55, -y+t), (.55, y-t), z, z+h2, .16, "inner_wall", "green_wall",
             [(2.0, .98, 0, 2.06), (3.2, .98, 2.92, 4.98)])
    frame_door(I, 2.0, 0, .98, 2.06, .16, "whitewood", "whitewood")
    frame_door(I, 3.2, 2.92, .98, 2.06, .16, "whitewood", "whitewood", 70, collide=False)
    # Chimney through the ridge side
    g.box("red_brick", (2.1, 1.3, z+4.6), (.62, .5, 9.2))
    g.collider((2.1, 1.3, z+4.6), (.62, .5, 9.2))
    g.box("concrete", (2.1, 1.3, z+9.24), (.78, .66, .09))
    for s in (-1, 1):
        g.cyl("tile_dark", (2.1+s*.14, 1.3, z+9.28), (2.1+s*.14, 1.3, z+9.56), .1, 12, .085)
    # Steps at both doors
    for f, u in ((F, 4.2), (B, 2.2)):
        for k in range(2):
            f.box("concrete", u, -.08-k*.16, .22+k*.18, 1.7+k*.3, .16, .44+k*.36)
            c = f.p(u, -.08-k*.16, .22+k*.18)
            g.collider(c, (1.7+k*.3, .44+k*.36, .16))
    gutter(g, "zinc_dull", (-x-.3, -y-.44, z+h2-.17), (x+.3, -y-.44, z+h2-.17))
    g.tube("zinc_dull", [(x-.2, -y-.44, z+h2-.2), (x-.2, -y-.1, z+h2-.55), (x-.2, -y-.1, .35), (x-.2, -y-.3, .15)], .045, 9)

    g.asset("FarmhousePlaster_Floors", "Houses")
    hole = (-4.6, 2.55, -.35, 3.62)
    slab(g, "concrete", -x+t, -y+t, x-t, y-t, z-.022, .28)
    floorboards(g, "oldwood", -x+t, -y+t, .39, y-t, z-.022, rng)
    g.box("lino", (2.86, 0, z-.012), (4.6, d-2*t, .022))
    slab(g, "darkwood", -x+t, -y+t, x-t, y-t, z+h1-.022, .2, [hole], "inner_wall")
    floorboards(g, "oldwood", -x+t, -y+t, .39, y-t, z+h1-.022, rng, holes=[hole])
    floorboards(g, "plank", .56, -y+t, x-t, y-t, z+h1-.022, rng)
    slab(g, "darkwood", -x+t, -y+t, x-t, y-t, z+h2+.02, .14, (), "inner_wall")
    stairs(g, -4.55, 3.1, z, .98, 4.15, h1, (1, 0), "oldwood", rail=(1,))
    # Landing rail
    for i in range(9):
        g.box("oldwood", (-4.55+i*.5, 2.5, z+h1+.5), (.05, .05, 1))
    g.box("oldwood", (-2.5, 2.5, z+h1+1.0), (4.3, .08, .06))
    g.collider((-2.5, 2.5, z+h1+.5), (4.3, .06, 1.06))
    # Beams under the ceiling
    for i in range(6):
        g.box("darkwood", (-4.5+i*.92, 0, z+h1-.3), (.13, d-2*t, .17))

    g.asset("FarmhousePlaster_Roof", "Houses")
    gable(g, -x, x, -y, y, z+h2+.08, z+h2+3.52, "tiles", rng, holes=(((8.6, 1.6, .7), (3.2, 3.4, .45)), ((4.2, 2.2, .85),)), miss=.004)


def log_house(g):
    """Low timber house with a porch and a steep sheet roof, 9 x 6.6 m."""
    w, d, h, t = 9, 6.6, 2.75, .2
    x, y, z = w/2, d/2, .42
    rng = Random(23)
    g.asset("FarmhouseWood_Walls", "Houses")
    front = [(6.1, 1.06, 0, 2.05), (2.1, 1.1, .8, 2.02), (4.2, 1.1, .8, 2.02), (7.8, .9, .8, 2.02)]
    back = [(2.0, .98, 0, 2.05), (5.7, 1.1, .8, 2.02)]
    left = [(2.0, 1.0, .8, 2.02), (4.6, 1.0, .8, 2.02), (3.3, .8, 3.7, 4.7)]
    right = [(3.3, 1.1, .8, 2.02), (3.3, .8, 3.7, 4.7)]
    up = 3.05
    F = wall(g, (-x, -y), (x, -y), z, z+h, t, "darkwood", "plank", front)
    B = wall(g, (x, y), (-x, y), z, z+h, t, "darkwood", "plank", back)
    top = [(0, z+h+.18), (d/2-t, z+h+up), (d-2*t, z+h+.18)]
    L = wall(g, (-x, y-t), (-x, -y+t), z, top, t, "darkwood", "plank", [(u-t, *r) for u, *r in left])
    R = wall(g, (x, -y+t), (x, y-t), z, top, t, "darkwood", "plank", [(u-t, *r) for u, *r in right])
    paint = ("bluewood", "bluewood", "bluewood", "oldwood")
    weatherboard(F, paint, w, h, rng, cuts=[(c, q+.2, lo-.02, hi+.1) for c, q, lo, hi in front], miss=.02)
    weatherboard(B, paint, w, h, rng, cuts=[(c, q+.2, lo-.02, hi+.1) for c, q, lo, hi in back], miss=.05)
    slope = lambda u: h+.18+(up-.18)*(1-abs(u-(d/2-t))/(d/2-t))
    for f, cuts in ((L, left), (R, right)):
        weatherboard(f, paint, d-2*t, h+up, rng, cuts=[(c-t, q+.2, lo-.02, hi+.1) for c, q, lo, hi in cuts], top=slope, miss=.03)
        f.box("whitewood", (d-2*t)/2, h+.02, .055, d-2*t+.1, .2, .05)
    for f, size, cuts, o in ((F, w, front, 0), (B, w, back, 0), (L, 0, left, t), (R, 0, right, t)):
        for c, cw, lo, hi in cuts:
            if lo > .1:
                window(f, c-o, lo, cw, hi-lo, t, rng, "whitewood", "whitewood" if cw > .85 and size else None, .4, sill="whitewood", trim="whitewood")
        for u in (0, size or d-2*t):
            f.box("whitewood", u, h/2, .05, .2, h, .07)
    frame_door(F, 6.1, 0, 1.06, 2.05, t, "redwood", "whitewood", 95)
    frame_door(B, 2.0, 0, .98, 2.05, t, "oldwood", "whitewood", None)
    for a, b in (((-x-.03, -y-.03), (x+.03, -y-.03)), ((x+.03, y+.03), (-x-.03, y+.03)), ((-x-.03, y), (-x-.03, -y)), ((x+.03, -y), (x+.03, y))):
        wall(g, a, b, 0, z, .34, "fieldstone")
    wall(g, (1.0, -y+t), (1.0, y-t), z, z+h, .12, "plank", "blue_wall", [(1.5, .95, 0, 2.05)])
    wall(g, (-x+t, .2), (.88, .2), z, z+h, .12, "blue_wall", "plank", [(4.2, .95, 0, 2.05)])
    g.box("red_brick", (1.55, .9, z+3.5), (.6, .6, 7.0))
    g.collider((1.55, .9, z+3.5), (.6, .6, 7.0))
    g.box("concrete", (1.55, .9, z+7.03), (.74, .74, .08))

    g.asset("FarmhouseWood_Floors", "Houses")
    slab(g, "darkwood", -x+t, -y+t, x-t, y-t, z-.022, .2)
    floorboards(g, "oldwood", -x+t, -y+t, x-t, y-t, z-.022, rng, .2)
    hatch = (2.6, 1.9, 3.7, 3.0)
    slab(g, "darkwood", -x+t, -y+t, x-t, y-t, z+h+.1, .14, [hatch], "plank")
    for i in range(7):
        g.box("darkwood", (-x+.8+i*1.24, 0, z+h-.11), (.12, d-2*t, .14))
    # Porch
    slab(g, "darkwood", .1, -y-1.9, 4.3, -y-.0, z-.03, .12)
    for i in range(21):
        g.box("oldwood", (.2+i*.2, -y-.95, z-.012+rng.uniform(-.004, .004)), (.185, 1.94, .035))
    for px in (.2, 2.2, 4.2):
        g.solid_box("whitewood", (px, -y-1.8, z+1.12), (.12, .12, 2.3))
        g.box("fieldstone", (px, -y-1.8, z/2-.08), (.32, .32, z-.12))
    for a, b in ((2.9, 4.2), ):
        for v in (.45, .92):
            g.box("whitewood", ((a+b)/2, -y-1.8, z+v), (b-a, .05, .09))
        for i in range(8):
            g.box("whitewood", (a+.09+i*(b-a-.18)/7, -y-1.8, z+.68), (.035, .03, .42))
        g.collider(((a+b)/2, -y-1.8, z+.5), (b-a, .07, 1))
    for v in (.45, .92):
        g.box("whitewood", (4.2, -y-.95, z+v), (.05, 1.6, .09))
    for i in range(9):
        g.box("whitewood", (4.2, -y-.2-i*.19, z+.68), (.03, .035, .42))
    g.collider((4.2, -y-.95, z+.5), (.07, 1.7, 1))
    for k in range(2):
        g.solid_box("oldwood", (1.6, -y-2.12-k*.28, z-.17-k*.15), (1.5, .3, .05))
        g.box("darkwood", (1.6, -y-2.0-k*.28, z-.24-k*.15), (1.4, .03, .12))

    g.asset("FarmhouseWood_Roof", "Houses")
    gable(g, -x, x, -y, y, z+h+.02, z+h+up+.16, "corrugated", rng, over=.45, side=.4, mats=("zinc", "zinc_dull", "zinc_dull", "zinc", "rusty"))
    P = Frame(g, (-.1, -y-2.15, z+2.24), (1, 0, 0), (0, 2.15, .52))
    P.box("darkwood", 2.25, 1.1, -.05, 4.7, 2.22, .06)
    corrugated(Frame(g, P.p(-.1, 0, 0), P.u, P.v), 4.7, 2.22, rng, ("zinc_dull", "rusty", "zinc"))
    P.box("whitewood", 2.25, .02, -.05, 4.72, .05, .16)
    g.hull([P.p(a, b, c) for a in (-.1, 4.6) for b in (0, 2.2) for c in (-.08, .05)])


def ruin(g):
    """Brick and fieldstone cottage that lost its roof years ago. 8 x 6 m."""
    w, d, t = 8, 6, .42
    x, y = w/2, d/2
    rng = Random(37)
    g.asset("CottageRuin", "Houses")
    def ragged(size, pts, seed):
        r = Random(seed)
        out = [(0, pts[0][1])]
        n = int(size/.2)
        for i in range(1, n):
            u = size*i/n
            for (a, p), (b, q) in zip(pts, pts[1:]):
                if a <= u <= b:
                    z = p+(q-p)*(u-a)/(b-a)
            out.append((u, max(.25, z+r.uniform(-.13, .13))))
        out += [(size, pts[-1][1])]
        # Break off along the brick courses
        course = [(u, round(z/.1)*.1) for u, z in out]
        steps = [course[0]]
        for (a, p), (b, q) in zip(course, course[1:]):
            m = (a+b)/2
            steps += [(m, p), (m+.004, q)]
        return steps+[course[-1]]
    F = wall(g, (-x, -y), (x, -y), 0, ragged(w, [(0, 2.6), (2.4, 2.75), (4.1, 2.5), (5.6, 1.0), (6.4, .55), (8, 1.6)], 1), t,
             "lime", "pale_brick", [(1.55, 1.05, .8, 2.05), (3.6, 1.1, 0, 2.1)], "red_brick")
    B = wall(g, (x, y), (-x, y), 0, ragged(w, [(0, 1.7), (1.5, 2.6), (6.0, 2.7), (8, 2.9)], 2), t, "lime", "pale_brick",
             [(3.1, 1.05, .8, 2.05), (5.9, 1.05, .8, 2.05)], "red_brick")
    L = wall(g, (-x, y-t), (-x, -y+t), 0, ragged(d-2*t, [(0, 2.9), (2.58, 4.9), (3.3, 4.3), (4.2, 2.9), (5.16, 2.6)], 3), t, "lime", "pale_brick",
             [(2.6, .95, .8, 2.05)], "red_brick")
    R = wall(g, (x, -y+t), (x, y-t), 0, ragged(d-2*t, [(0, 1.5), (1.4, .5), (2.8, .35), (5.16, 1.6)], 4), t, "lime", "pale_brick", (), "red_brick")
    for f, a, b, c, e, s in ((F, 2.6, .55, 1.0, .9, 1), (F, 7.2, .7, 1.2, 1.0, 2), (F, .5, 1.9, .7, 1.1, 12), (B, 1.5, 1.2, 1.8, 1.5, 3), (B, 7.2, 1.9, 1.1, 1.4, 4),
                             (L, .9, 1.5, 1.2, 1.9, 5), (L, 4.1, 1.0, 1.4, 1.2, 6), (L, 2.6, 3.4, 1.3, 1.6, 8), (R, 4.2, .7, 1.1, .8, 7)):
        erosion(f, a, b, c, e, Random(s), "red_brick")
    for f, c, lo, cw, h in ((F, 1.55, .8, 1.05, 1.25), (B, 3.1, .8, 1.05, 1.25), (B, 5.9, .8, 1.05, 1.25), (L, 2.6, .8, .95, 1.25)):
        window(f, c, lo, cw, h, t, Random(int(c*9)), "oldwood", None, .12, sill="concrete", lintel="darkwood")
    for f, size, cuts in ((F, w, [(3.6, 1.1)]), (B, w, ()), (L, d-2*t, ()), (R, d-2*t, ())):
        grime(f, size, rng, "algae", height=.5, cuts=cuts)
    frame_door(F, 3.6, 0, 1.1, 2.1, t, "oldwood", "darkwood")
    # Fallen rafters and what is left of the ridge
    for a, b in (((-3.2, -2.6, 2.75), (-3.3, .1, 4.75)), ((-2.2, -2.6, 2.7), (-2.25, .1, 4.7)), ((-2.9, 2.5, 2.7), (-3.2, -.05, 4.8)),
                 ((-.2, -2.2, .1), (.9, 2.6, 2.55)), ((1.2, 2.5, 2.4), (2.0, -1.5, .12)), ((-1.2, 2.6, 2.6), (-.7, -1.2, .1)), ((2.7, -1.9, .1), (3.6, 1.6, .5)),
                 ((-3.6, .0, 4.75), (-1.9, .05, 4.72))):
        f = Frame(g, a, sub(b, a), (0, 0, 1) if abs(sub(b, a)[2]) < 3 else (0, 1, .0))
        size = sqrt(sum(i*i for i in sub(b, a)))
        u = unit(sub(b, a))
        s = unit(cross((0, 0, 1), u))
        g.obox(rng.choice(("darkwood", "oldwood")), mul(add(a, b), .5), (u, s, cross(u, s)), (size, .12, .16))
    # Rubble heap with bricks and tiles inside, scattered outside
    for i in range(420):
        inside = i < 330
        px = rng.gauss(1.4, 1.5) if inside else rng.uniform(1, 5.6)
        py = rng.gauss(-.2, 1.4) if inside else rng.uniform(-4.6, -3.2)
        if inside and (abs(px) > x-t-.1 or abs(py) > y-t-.1):
            continue
        base = max(0, .75-.28*hypot((px-1.7)/1.2, py+.1)) if inside else 0
        mat = rng.choice(("red_brick", "pale_brick", "tile", "concrete", "red_brick"))
        s = rng.uniform(.7, 1.3)
        a, b, c = rng.uniform(0, tau), rng.uniform(-.5, .5), rng.uniform(-.5, .5)
        u = unit((cos(a), sin(a), b))
        v = unit(cross((c, .1, 1), u))
        g.obox(mat, (px, py, base*rng.uniform(.75, 1.05)+.04), (u, v, cross(u, v)), (.24*s, .13*s, .08*s) if mat != "tile" else (.3*s, .22*s, .02))
    g.lathe("soil", (1.7, -.1, -.02), [(2.1, 0), (1.7, .2), (1.1, .48), (.5, .66), (0, .7)], 18)
    g.hull([(1.7+q*cos(tau*i/8), -.1+q*sin(tau*i/8), h) for i in range(8) for q, h in ((1.9, 0), (.6, .62))])
    # Hearth
    g.solid_box("red_brick", (-3.1, 1.3, 1.4), (.9, 1.3, 2.8))
    g.box("dark", (-2.64, 1.3, .55), (.03, .7, .8))
    g.box("concrete", (-2.62, 1.3, 1.06), (.14, 1.1, .1))
    for i in range(260):
        px, py = rng.uniform(-3.5, 3.5), rng.uniform(-2.5, 2.5)
        blade(g, rng.choice(("grass_a", "grass_b", "grass_dry")), px, py, max(0, .72-.28*hypot((px-1.7)/1.2, py))*.9, rng.uniform(.2, .6), .022, rng.uniform(.2, .6), rng.uniform(0, tau))
    foliage(g, ("leaf_a", "leaf_b", "leaf_c"), (3.7, 1.9, 1.35), (.45, 1.0, .5), 420, .11, rng)
    foliage(g, ("leaf_a", "leaf_b", "leaf_c"), (-4.0, -1.2, 2.2), (.28, .9, 1.0), 420, .11, rng)


def build(g):
    plaster_house(g)
    log_house(g)
    ruin(g)

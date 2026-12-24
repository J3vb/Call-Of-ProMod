"""Shelled blocks of flats and shops. Fronts face -Y. Every room can be seen or walked into."""
from random import Random

import masonry as m
import snow

T = .48
GROUND, STOREY = 4.08, 3.6
PAPERS = ("paper_green", "paper_rose", "paper_blue", "paper_sand")


def bays(length, count, w, z, h):
    pitch = length/count
    return [(round(((i+.5)*pitch-length/2-w/2)/m.U)*m.U+w/2, z, w, h) for i in range(count)]


def level(k):
    return 0 if k == 0 else GROUND+(k-1)*STOREY


def shell(g, w, d, floors, seed, render, top, openings, wear=.32, smoke=.9, papers=True, crown=True, holes=None, arches=None):
    """Four outer walls. top(side, x) is the height left, openings[side] a list of holes."""
    r = Random(seed)
    height = round((level(floors)+.6)/m.U)*m.U
    holes = holes or {}
    faces = dict(S=(m.Face(g, (0, -d/2)), w), N=(m.Face(g, (0, d/2), (-1, 0)), w),
                 W=(m.Face(g, (-w/2, 0), (0, -1)), d-2*T), E=(m.Face(g, (w/2, 0), (0, 1)), d-2*T))
    out = {}
    for i, (side, (f, length)) in enumerate(faces.items()):
        g.piece("Wall"+side)
        p = m.Panel(f, length, height, T, (lambda s: lambda x: top(s, x))(side), openings.get(side, ()),
                    holes.get(side, ()), seed+i*7, arches=(arches or {}).get(side, ()))
        out[side] = p
        p.plaster(render, wear, z0=.6)
        for k in range(floors):
            if papers:
                p.plaster(PAPERS[(k+i+seed) % 4] if k else "chalkwash", .3, back=True, z0=round((level(k)+.12)/m.U)*m.U,
                          z1=round((level(k+1)-.24)/m.U)*m.U)
        if smoke:
            p.soot(smoke, .42)
        p.band("stone", 0, .6, .1, crown="curb")
        p.band("stone", GROUND-.36, .36, .1, crown="curb")
        if crown:
            p.band("stone", level(floors)-.1, .3, .22, crown="curb", frost=.08)
        for x, z, a, b in openings.get(side, ()):
            if a < 2 and z > .3:
                m.window(p, x, z, a, b, r, r.choice(("broken", "broken", "frame", "bare", "boards") if z < 4 else
                                                    ("broken", "broken", "frame", "bare")))
        p.snowline(.1)
        p.collide(.96)
    for sx, sy, a, b in ((-1, -1, ("S", -1), ("W", 1)), (1, -1, ("S", 1), ("E", -1)),
                         (1, 1, ("N", -1), ("E", 1)), (-1, 1, ("N", 1), ("W", -1))):
        pair = [(out[s], q*(-out[s].x0-.2)) for s, q in (a, b)]
        m.quoins(g, sx*w/2, sy*d/2, sx, sy, pair, 0, .72)
        if all(p.has(x, .4) for p, x in pair):
            g.box("stone", (sx*(w/2-.2), sy*(d/2-.2), .3), (.62, .62, .6))
            g.box("curb", (sx*(w/2-.2), sy*(d/2-.2), .63), (.72, .72, .062))
    return out


def stairs(g, x, y, z, rise, run, width, broken=0):
    """Concrete flight going up along +Y. `broken` leaves out the last steps."""
    n = round(rise/.18)
    for i in range(n-broken):
        g.box("concrete", (x, y+(i+.5)*run/n, z+(i+1)*rise/n-.09), (width, run/n+.03, .18))
        if i % 3 == 0:
            g.collider((x, y+(i+1.5)*run/n, z+(i+1.5)*rise/n-.12), (width, 3*run/n, .5))
    if broken:
        r = Random(broken)
        m.rebar(g, r, x, y+(n-broken)*run/n, z+(n-broken)*rise/n-.08, (0, 1), 5, width*.8, .5)


def bed(g, x, y, z, yaw=0, tilt=0):
    from math import cos, radians, sin
    c, s = cos(radians(yaw)), sin(radians(yaw))
    def p(u, v, h):
        return x+u*c-v*s, y+u*s+v*c, z+h+tilt*u
    for e, top in ((-1, 1.05), (1, .8)):
        for v in (-.43, .43):
            g.cyl("iron", p(e, v, 0), p(e, v, top), .022, 6)
        for h in (top, top*.62):
            g.cyl("iron", p(e, -.43, h), p(e, .43, h), .018, 6)
        for i in range(1, 5):
            v = -.43+i*.172
            g.cyl("iron", p(e, v, top*.62), p(e, v, top), .01, 5)
    for v in (-.42, .42):
        g.cyl("iron", p(-1, v, .38), p(1, v, .38), .02, 5)
    for i in range(9):
        g.cyl("iron", p(-.9+i*.225, -.42, .38), p(-.9+i*.225, .42, .38), .006, 4)
    m.chunk(g, "mattress", p(-.12, .03, .48), (1.65, .8, .14), (3, 2, yaw+4))


def stove(g, x, y, z, height=2.3):
    """Tiled corner stove, still standing when the wall behind it is gone."""
    g.box("curb", (x, y, z+.06), (.9, .66, .12))
    g.box("enamel_white", (x, y, z+height*.5), (.8, .56, height-.24))
    for i in range(1, int(height/.3)):
        g.box("ash", (x, y, z+.12+i*.3), (.806, .566, .012))
    g.box("curb", (x, y, z+height-.06), (.94, .7, .14))
    g.box("iron", (x, y-.29, z+.55), (.3, .03, .26))
    g.box("iron", (x, y-.29, z+.26), (.3, .03, .14))
    g.collider((x, y, z+height/2), (.84, .6, height))


def flat_corner(g):
    """Four storeys with one corner shot away, so the rooms stand open like a doll's house."""
    w, d, n, seed = 15.36, 11.52, 4, 41
    r = Random(seed)
    def top(side, x):
        u = {"S": x+7.68, "E": 5.28-x}.get(side)
        full = 15.9
        if side == "S":
            return full if x < 1.2 else max(1.6, full-2.6*(x-1.2)**1.12-1.5*abs(snow.bump(x*.9, 1, seed)))
        if side == "E":
            q = x+5.28
            return max(1.1, 1.5+1.55*max(0, q-2.4)**1.08+1.1*snow.bump(q*.8, 4, seed))
        if side == "N":
            return full-(1.4*max(0, -x-4.2) if x < -4.2 else 0)-.4*abs(snow.bump(x, 7, seed))
        return full-.5*abs(snow.bump(x*.8, 9, seed))
    front = [(x, .96, 1.2, 2.16) for x, *_ in bays(w, 6, 1.2, 0, 1)]
    front[2] = (front[2][0], 0, 1.44, 2.88)
    side = [(x, .96, 1.2, 2.16) for x, *_ in bays(d-2*T, 4, 1.2, 0, 1)]
    up = lambda length, count: [(x, round((level(k)+.84)/m.U)*m.U, a, b) for k in range(1, n)
                                for x, _, a, b in bays(length, count, 1.2, 0, 1.92)]
    opens = dict(S=front+up(w, 6), E=side+up(d-2*T, 4), N=front[:2]+[(front[3][0], 0, 1.2, 2.4)]+front[4:]+up(w, 6),
                 W=up(d-2*T, 2))
    shell(g, w, d, n, seed, "render_ochre", top, opens,
          holes=dict(W=[(-1.6, 9.4, .8)], S=[(-5.1, 12.3, .55), (-2.5, 6.9, .4)]))
    ix, iy = w/2-T, d/2-T
    reach = [9.5, 3.9, 2.9, 1.7]
    def left(k):
        # What is left of floor k is what lies further than an arc around the lost corner.
        def solid(x, y):
            q = ((x-ix-1)**2+(y+iy+1)**2*1.15)**.5
            return q-(6.4+k*1.35)-1.0*snow.rough(x*.8, y*.8, seed+int(k))
        return solid
    for k in range(1, n+1):
        g.piece(f"Floor{k}")
        z = level(k)
        f = left(k)
        roof = k == n
        hole = (lambda f, roof: lambda x, y: f(x, y) if roof or not (-3.0 < x < -.55 and 1.0 < y < iy-.05) else -1)(f, roof)
        m.floor(g, -ix, ix, -iy, iy, z, hole, seed+k, "boards" if not roof else "charred", True, "chalkwash", True)
    # The spine wall and two partitions keep their own ragged outline.
    for k in range(n):
        z = level(k)
        g.piece(f"Rooms{k}")
        high = level(k+1)-z-.24
        f = m.Face(g, (0, .54), (1, 0), z)
        length = 2*ix-.0
        length = round(length/m.U/2)*m.U*2
        cut = lambda x, k=k: high if left(k+.6)(x, .5) > .5 else (left(k+.6)(x, .5)*1.6+high*.72)
        p = m.Panel(f, length, round(high/m.U)*m.U, .24, cut, [(-5.4, 0, .96, 2.16), (-1.68, 0, .96, 2.16), (3.12, 0, .96, 2.16)], seed=seed+90+k)
        for back in (False, True):
            p.plaster(PAPERS[(k+back) % 4] if k else "chalkwash", .3, back=back, lift=.02)
        p.snowline(.07)
        p.collide(1.2)
        for x in (-3.36, .36):
            f2 = m.Face(g, (x, -iy/2+.21), (0, 1), z)
            span = round((iy-.5+.2)/m.U/2)*m.U*2
            c2 = lambda y, k=k, x=x: high if left(k+.6)(x, y-iy/2+.21) > .4 else left(k+.6)(x, y-iy/2+.21)*1.6+high*.7
            p = m.Panel(f2, span, round(high/m.U)*m.U, .24, c2, [(.96, 0, .96, 2.16)] if x > 0 else [], seed=seed+70+k)
            for back in (False, True):
                p.plaster(PAPERS[(k+1+back) % 4] if k else "chalkwash", .3, back=back, lift=.02)
            p.snowline(.07)
            p.collide(1.2)
    for k in range(n-1):
        stairs(g, -2.4, 1.05, level(k), level(k+1)-level(k), iy-1.3, 1.1, 5 if k == 2 else 0)
    g.piece("Ground")
    g.box("concrete", (0, 0, .02), (w-.4, d-.4, .12))
    g.collider((0, 0, .02), (w, d, .12))
    g.piece("Furniture")
    bed(g, -5.4, -4.2, level(1), 90)
    bed(g, -.9, -4.3, level(2), 0)
    stove(g, -6.6, -.05, level(1))
    stove(g, -6.6, -.05, level(2))
    stove(g, -1.6, .0, level(1))
    stove(g, -1.2, .0, level(3))
    g.piece("Rubble")
    m.pile(g, (5.6, -4.2, 0), 4.3, 3.7, 2.1, 51, 230, 12, 9, .5, "render_ochre", 7)
    m.pile_blocks(g, (5.6, -4.2, 0), 4.3, 3.7, 2.1, 4)
    m.pile(g, (-.6, -6.3, 0), 1.8, .8, .35, 52, 40, 1, 1, .5, "render_ochre", 0)
    for f, a, b, h, s in ((m.Face(g, (0, -d/2)), -7.4, -3.4, .55, 3), (m.Face(g, (-w/2, 0), (0, -1)), -5, 4.6, .7, 5),
                          (m.Face(g, (0, d/2), (-1, 0)), 1.6, 7.3, .6, 8)):
        snow.drift(g, f.point, a, b, 1.1, h, s)


def signboard(p, x, z, w, h, mat, seed):
    f = p.face
    f.box("wood_dark", x, .13, z, w+.12, .06, h+.12)
    f.box(mat, x, .17, z, w, .03, h)
    snow.cap(f.g, f.point, x-w/2-.05, x+w/2+.05, .1, .2, z+h/2+.06, .06, seed)


def shop(g):
    """Corner shop of two storeys. The roof and half the upper floor came down inside."""
    w, d, n, seed = 9.6, 8.4, 2, 63
    r = Random(seed)
    def top(side, x):
        full = 8.1
        if side == "S":
            return full-.55*max(0, x-.6)**1.35-.7*abs(snow.bump(x*1.1, 1, seed))
        if side == "E":
            return 4.35+.55*(x+3.7)*.62+.9*snow.bump(x*.9, 2, seed)
        if side == "N":
            return full-.5*max(0, -x-.4)**1.3-.8*abs(snow.bump(x*.8, 5, seed))
        return full-.8*abs(snow.bump(x*.9, 6, seed))
    big = [(-2.88, .6, 2.4, 2.52), (.12, 0, 1.2, 2.76), (3.0, .6, 2.4, 2.52)]
    up = [(x, 4.92, 1.2, 1.92) for x in (-3.24, 0, 3.24)]
    opens = dict(S=big+up, E=[(0, .6, 2.4, 2.52), (-1.8, 4.92, 1.2, 1.92), (1.8, 4.92, 1.2, 1.92)],
                 N=[(2.4, 0, 1.2, 2.4), (-1.8, .96, 1.2, 1.8)]+up, W=[(0, 4.92, 1.2, 1.92)])
    out = shell(g, w, d, n, seed, "render_green", top, opens, crown=True, holes=dict(W=[(1.9, 2.1, .7)]))
    s, e = out["S"], out["E"]
    for p, x in ((s, -2.88), (s, 3.0), (e, 0)):
        g.piece("WallS" if p is s else "WallE")
        f = p.face
        for q in (-1.2, -.4, .4, 1.2):
            f.box("shop_wood", x+q*.97, -.12, 1.86, .1, .12, 2.52)
        f.box("shop_wood", x, -.12, 2.62, 2.4, .1, .09)
        f.box("shop_wood", x, -.1, .7, 2.4, .16, .2)
        for q in (-.8, 0, .8):
            m.shard(p, r, x+q, .82, .7, 1.7)
        for q in (-1.27, 1.27):
            f.box("shop_wood", x+q, .06, 1.7, .2, .14, 2.3)
        f.box("shop_wood", x, .09, 3.24, 2.8, .2, .18)
        snow.cap(g, f.point, x-1.4, x+1.4, .0, .19, 3.33, .06, 5)
        snow.cap(g, f.point, x-1.2, x+1.2, -.4, .06, .6, .1, 8)
        snow.icicles(g, f.point, x-1.3, x+1.3, .16, 3.16, 7, .3, .13)
    g.piece("WallS")
    signboard(s, -1.4, 3.56, 5.4, .42, "enamel_blue", 3)
    # A loaf and a wheat ear cut from sheet iron hang out over the street.
    f = s.face
    f.bar("iron", (-4.3, 0, 3.9), (-4.3, 1.15, 3.9), .025)
    f.bar("iron", (-4.3, 0, 4.4), (-4.3, 1.05, 3.92), .014)
    g.cyl("bread", f.point(-4.36, .68, 3.5), f.point(-4.24, .68, 3.5), .27, 18)
    for q in (.5, .86):
        f.bar("iron", (-4.3, q, 3.9), (-4.3, q, 3.7), .01)
    ix, iy = w/2-T, d/2-T
    g.piece("Ground")
    g.box("concrete", (0, 0, .02), (w-.4, d-.4, .12))
    g.collider((0, 0, .02), (w, d, .12))
    g.piece("Floor1")
    def half(x, y):
        return -.6-x*.8+y*.25+.9*snow.rough(x*.8, y*.8, 5)
    m.floor(g, -ix, ix, -iy, iy, GROUND, half, seed, "boards", True, "chalkwash", True)
    for i in range(6):
        x = -ix+.5+i*.95
        long = iy*2*(1 if i < 3 else r.uniform(.35, .7))
        m.chunk(g, "charred", (x, iy-long/2, 8-(.35*i if i > 2 else 0)), (.16, long, .22), (-i*1.6 if i > 2 else 0, 0, 0))
        snow.cap(g, m.Face(g, (x, 0), (0, 1)).point, iy-long*.97, iy-.05, -.07, .07, 8.1-(.42*i if i > 2 else 0), .06, i)
    g.piece("Furniture")
    # Counter with shelves against the west wall.
    g.box("shop_wood", (-2.4, .3, .54), (.7, 3.4, .92))
    g.box("boards", (-2.4, .3, 1.03), (.86, 3.6, .06))
    g.collider((-2.4, .3, .54), (.8, 3.5, 1.04))
    for z in (.5, 1.0, 1.5, 2.0):
        m.chunk(g, "shop_wood", (-ix+.2, .2, z+.1), (.34, 3.2, .035), (0 if z < 2 else 5, 0, 0))
    for y in (-1.4, .2, 1.8):
        g.box("shop_wood", (-ix+.2, y, 1.15), (.36, .04, 2.1))
    g.piece("Rubble")
    m.pile(g, (2.2, .7, 0), 2.3, 2.6, 1.25, 71, 120, 6, 7, .55, "render_green", 2)
    m.pile_blocks(g, (2.2, .7, 0), 2.3, 2.6, 1.25, 3)
    m.pile(g, (4.5, -3.9, 0), 1.9, 1.7, .7, 72, 70, 4, 2, .5, "render_green", 1)
    m.pile_blocks(g, (4.5, -3.9, 0), 1.9, 1.7, .7, 2)
    snow.drift(g, m.Face(g, (0, -d/2)).point, -4.6, -.8, .9, .5, 9)
    snow.drift(g, m.Face(g, (-w/2, 0), (0, -1)).point, -4, 3.8, 1.0, .6, 11)


def facade(g):
    """Only the front of a block still stands, held up from behind by timber."""
    w, n, seed = 12.48, 4, 83
    r = Random(seed)
    top = lambda x: 15.9-1.5*abs(snow.bump(x*.7, 1, seed))-(1.9*max(0, x-3.4)**1.2)-1.2*max(0, -x-4.9)
    opens = [(x, .96, 1.2, 2.16) for x, *_ in bays(w, 5, 1.2, 0, 1)]
    opens[2] = (opens[2][0], 0, 1.44, 2.88)
    opens += [(x, round((level(k)+.84)/m.U)*m.U, 1.2, 1.92) for k in range(1, n) for x, *_ in bays(w, 5, 1.2, 0, 1)]
    f = m.Face(g, (0, 0))
    p = m.Panel(f, w, 16.08, T, top, opens, [(-2.4, 8.7, .6)], seed)
    p.plaster("render_grey", .36, z0=.6)
    for k in range(n):
        p.plaster(PAPERS[(k+1) % 4] if k else "chalkwash", .3, back=True, z0=round((level(k)+.12)/m.U)*m.U,
                  z1=round((level(k+1)-.24)/m.U)*m.U)
    p.soot(1.0, .6)
    p.band("stone", 0, .6, .1, crown="curb")
    p.band("stone", GROUND-.36, .36, .1, crown="curb")
    p.band("stone", level(n)-.1, .3, .22, crown="curb", frost=.08)
    for x in (-w/2+.3, w/2-.3):
        for k in range(1, n):
            p.band("stone", level(k)+.1, STOREY-.4, .08, x-.24, x+.24, frost=0)
    for x, z, a, b in opens:
        m.window(p, x, z, a, b, r, r.choice(("broken", "frame", "bare", "bare")))
    p.snowline(.1)
    p.collide(.96)
    # Stumps of the floors that used to rest on this wall.
    for k in range(1, n+1):
        for i in range(18):
            x = -w/2+.4+i*.69
            if p.has(x, level(k)-.14):
                long = r.uniform(.15, 1.3)*r.random()+.12
                g.box("charred", (x, T+long/2, level(k)-.14), (.11, long, .2))
    for x in (-4.2, .1, 3.5):
        foot, head = (x, 5.4, .12), (x, T+.1, 8.6)
        beam(g, foot, head, .2)
        beam(g, (x, 3.4, .12), (x, T+.1, 4.4), .16)
        g.box("wood_dark", (x, 4.3, .1), (.3, 3.0, .2))
        for a, b in (((x, 4.35, 1.8), (x, T+.05, 3.2)),):
            beam(g, a, b, .1)
        g.box("wood_dark", (x, T+.05, 8.4), (1.2, .1, .3))
        g.collider((x, 4.6, .8), (.3, 1.4, 1.6))
    m.pile(g, (2.6, 1.8, 0), 3.2, 1.7, 1.1, 85, 130, 6, 5, .52, "render_grey", 3)
    m.pile_blocks(g, (2.6, 1.8, 0), 3.2, 1.7, 1.1, 3)
    m.pile(g, (-3.8, 1.4, 0), 1.9, 1.0, .6, 86, 60, 3, 2, .5, "render_grey", 1)
    snow.drift(g, f.point, -6, -1.1, 1.0, .5, 8)
    snow.drift(g, f.point, 1.2, 6, .9, .42, 9)


def beam(g, a, b, size):
    from geometry import cross, sub, unit
    d = unit(sub(b, a))
    p = unit(cross(d, (1, 0, 0)))
    h = size/2
    pts = [tuple(e[k]+(h*i if k == 0 else 0)+p[k]*h*j for k in range(3)) for e in (a, b)
           for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g.closed([("wood_dark", [pts[i] for i in q]) for q in
              ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))])


def voussoirs(g, f, x, w, spring, rim=.42, out=.09):
    """Wedge stones round an arch, so the stepped brick cut is hidden."""
    from math import cos, pi, sin
    n = 15
    for i in range(n):
        a, b = pi*(i+.03)/n, pi*(i+.97)/n
        r0, r1 = w/2-.05, w/2+rim+(.1 if i == n//2 else 0)
        pts = [f.point(x+q*cos(t), d, spring+q*sin(t)) for d in (-T-.02, out) for q, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
        g.closed([("stone", [pts[k] for k in q]) for q in
                  ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))])
    for s in (-1, 1):
        f.box("stone", x+s*(w/2+rim/2-.02), .02, spring/2, rim, .2, spring)
        f.box("curb", x+s*(w/2+rim/2-.02), .03, spring-.06, rim+.1, .22, .16)


def gatehouse(g):
    """Three storeys over a carriage passage to the yard. Two rooms at street level can be entered."""
    w, d, n, seed = 13.44, 8.64, 3, 97
    r = Random(seed)
    def top(side, x):
        full = 12.3
        if side == "S":
            return full-1.25*max(0, -x-2.6)**1.1-.6*abs(snow.bump(x*.9, 2, seed))
        if side == "W":
            return 8.6+1.1*snow.bump(x*.9, 3, seed)-.35*x
        if side == "N":
            return full-1.5*max(0, x-2.2)**1.1-.7*abs(snow.bump(x*.8, 4, seed))
        return full-.6*abs(snow.bump(x*.8, 5, seed))
    cols = [x for x, *_ in bays(w, 5, 1.2, 0, 1)]
    up = [(x, round((level(k)+.84)/m.U)*m.U, 1.2, 1.92) for k in (1, 2) for x in cols]
    ground = [(x, .96, 1.2, 2.16) for i, x in enumerate(cols) if i not in (2,)]
    gate = (0, 0, 3.36, 1.92)
    side = [(x, round((level(k)+.84)/m.U)*m.U, 1.2, 1.92) for k in (1, 2) for x in (-1.8, 1.8)]
    out = shell(g, w, d, n, seed, "render_rose", top, dict(S=ground+up+[gate], N=ground+up+[gate], E=side, W=side),
                arches=dict(S=[(0, 3.36, 1.92)], N=[(0, 3.36, 1.92)]), holes=dict(S=[(4.6, 9.2, .5)]))
    for key in "SN":
        g.piece("Wall"+key)
        voussoirs(g, out[key].face, 0, 3.36, 1.92)
    ix, iy = w/2-T, d/2-T
    g.piece("Ground")
    g.box("setts", (0, 0, .03), (3.6, d+.6, .1))
    for s in (-1, 1):
        g.box("concrete", (s*(ix+2.04)/2, 0, .05), (ix-1.8, d-.6, .14))
        g.collider((s*(ix+2.04)/2, 0, .05), (ix-1.8, d-.6, .14))
    g.collider((0, 0, .03), (3.6, d+.6, .1))
    g.piece("Rooms0")
    for s in (-1, 1):
        f = m.Face(g, (s*2.04, 0), (0, s))
        p = m.Panel(f, round(2*iy/.24)*.24, 3.72, .24, None, [(1.44*s, 0, .96, 2.16)], seed=seed+s)
        p.plaster("render_rose", .42, back=True)
        p.plaster("chalkwash", .3)
        p.collide(1.4)
        g.box("curb", (s*1.68, 0, .16), (.3, d-1.2, .2))
    def gone(bias):
        return lambda x, y: x+bias+.7*snow.rough(x*.8, y*.8, seed)+.12*y
    for k, bias in ((1, 99), (2, 5.0), (3, 3.2)):
        g.piece(f"Floor{k}")
        solid = gone(bias)
        m.floor(g, -ix, ix, -iy, iy, level(k), solid, seed+k, "boards" if k < 3 else "charred", True, "chalkwash", True)
    g.piece("Furniture")
    stove(g, 5.2, 3.0, level(1))
    bed(g, 4.4, -2.6, level(1), 12)
    g.piece("Rubble")
    m.pile(g, (-4.6, 0, level(1)-.02), 1.6, 1.8, .7, 98, 80, 4, 5, .55, "render_rose", 1)
    m.pile(g, (-7.0, -2.6, 0), 1.7, 2.4, 1.0, 99, 90, 5, 3, .52, "render_rose", 2)
    m.pile_blocks(g, (-7.0, -2.6, 0), 1.7, 2.4, 1.0, 3)
    south = m.Face(g, (0, -d/2))
    snow.drift(g, south.point, 2.6, 6.7, .9, .5, 6)
    snow.drift(g, m.Face(g, (w/2, 0), (0, 1)).point, -4, 4, 1.0, .6, 7)
    snow.icicles(g, south.point, 2.2, 6.4, .11, 3.74, 5, .3, .14)

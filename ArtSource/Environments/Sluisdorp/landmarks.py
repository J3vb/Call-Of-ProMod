"""Church in three parts, tower mill and wayside chapel."""
from math import atan2, cos, degrees, pi, radians, sin, tau
from random import Random

import masonry as m
from houses import heap, reopen


def tracery(side, x, z, w, h, broken=False, seed=0):
    """Leaded church window in an arched opening."""
    r = Random(seed)
    top = z+h-w/2
    d = -.16
    side.box("bluestone", x, d, z+h/2-.05, .09, .12, h-.1)
    for s in (-1, 1):
        side.box("bluestone", x+s*(w/2-.04), d, (z+top)/2, .08, .12, top-z)
    pts = [(x+w/2*.94*cos(pi*i/10), top+w/2*.94*sin(pi*i/10)) for i in range(11)]
    for (a, b), (c, e) in zip(pts, pts[1:]):
        side.bar("bluestone", (a, d, b), (c, d, e), .05, 6)
    rows = max(3, round((h-w/2)/.42))
    for s in (-1, 1):
        for i in range(rows):
            lo, hi = z+(top-z)*i/rows, z+(top-z)*(i+1)/rows
            side.bar("wire", (x+s*.04, d, hi), (x+s*(w/2-.05), d, hi), .012, 4)
            if not broken or r.random() < .35:
                side.box("dustyglass", x+s*w/4, d, (lo+hi)/2, w/2-.1, .012, hi-lo-.01)
    if not broken:
        side.g.face("dustyglass", [side.f.at(a, b, d) for a, b in [*pts]])
        side.g.face("dustyglass", [side.f.at(a, b, d-.01) for a, b in pts[::-1]])


def surround(side, x, z, w, h, mat="fieldstone"):
    """Dressed stone around a round-headed opening."""
    top = z+h-w/2
    for s in (-1, 1):
        for i in range(max(1, round((top-z)/.4))):
            k = (top-z)/max(1, round((top-z)/.4))
            side.box("bluestone", x+s*(w/2+(.138 if i % 2 else .098)), .015, z+(i+.5)*k, .26 if i % 2 else .18, .07, k-.02)
    n = 9
    for i in range(n):
        a, b = pi*i/n+.02, pi*(i+1)/n-.02
        r0, r1 = w/2+.008, w/2+.248
        pts = [(x+q*cos(t), top+q*sin(t)) for q, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
        m.plate(side.g, side.f, pts, (), .07, "bluestone", n=.05)


def buttress(g, x, y, yaw, h):
    """Stepped pier with sloping tops, leaning on the wall at (x, y)."""
    a = radians(yaw)
    f = m.Frame((x, y, 0), (cos(a), sin(a), 0))
    for z, t, q in ((h*.55, .95, .62), (h, .6, .56)):
        lo = 0 if t > .9 else h*.55
        g.box("fieldstone", f.at(0, (lo+z)/2, t/2), (q, t, z-lo), f.yaw)
        pts = [f.at(-q/2-.04, z, t+.05), f.at(q/2+.04, z, t+.05), f.at(q/2+.04, z+t*.7, 0), f.at(-q/2-.04, z+t*.7, 0)]
        g.face("bluestone", pts)
        for s in (-1, 1):
            p = [f.at(s*(q/2+.04), z, 0), f.at(s*(q/2+.04), z, t+.05), f.at(s*(q/2+.04), z+t*.7, 0)]
            g.face("bluestone", p if s < 0 else p[::-1])
    g.box("bluestone", f.at(0, .2, .5), (.72, 1.1, .4), f.yaw)
    g.collider(f.at(0, h/2, .47), (.6, .94, h), f.yaw)


def nave(g):
    """Hall of 10 by 18 m. A shell has opened the roof on the south side."""
    w, d, h = 10, 18, 5.6
    g.group = "Church"
    g.asset("Church_Nave")
    f, b, l, r = m.sides(g, w, d, .5)
    rise = w/2*1.19
    gable = [(-w/2, 0), (w/2, 0), (w/2, h), (0, h+rise+.3), (-w/2, h)]
    # The front joins the tower, so its arch is the way in from there.
    f.wall(gable, [m.arched(0, 0, 2.4, 3.6)], "fieldstone", edge="bluestone")
    b.wall(gable, [m.arched(-2.6, 1.8, 1.3, 3.2), m.arched(2.6, 1.8, 1.3, 3.2), m.arched(0, 1.8, 1.7, 4.6)], "fieldstone", edge="bluestone")
    for x, ww, hh in ((-2.6, 1.3, 3.2), (2.6, 1.3, 3.2), (0, 1.7, 4.6)):
        tracery(b, x, 1.8, ww, hh, x != -2.6, 4)
        surround(b, x, 1.8, ww, hh)
    xs = (-6.2, -2.1, 2.1, 6.2)
    for side, hit, way in ((l, 1, 3), (r, 2, 0)):
        cuts = [m.arched(x, 1.7, 1.3, 3.1) for i, x in enumerate(xs) if i not in (hit, way)]
        cuts.append(m.arched(xs[way], .0, 1.4, 2.7))
        cuts.append(m.shellhole(xs[hit], 2.4, 2.6, 4.2 if side is l else 3.0, hit+4))
        side.wall([(-side.width/2, 0), (side.width/2, 0), (side.width/2, h), (-side.width/2, h)], cuts, "fieldstone", edge="bluestone")
        for i, x in enumerate(xs):
            if i in (hit, way):
                continue
            tracery(side, x, 1.7, 1.3, 3.1, i == 1, i)
            surround(side, x, 1.7, 1.3, 3.1)
        surround(side, xs[way], 0, 1.4, 2.7)
        side.box("bluestone", 0, .06, h-.12, side.width, .16, .2)
        side.scars(0, 2.5, 1, hit, 22)
        yaw = side.f.yaw
        for x in (-4.15, 0, 4.15):
            px, py, _ = side.f.at(x, 0)
            buttress(g, px, py, yaw, 4)
    for x, y in ((-5, 9), (5, 9)):
        buttress(g, x-.3*(1 if x > 0 else -1), y, 180, 4)
    for s in (-1, 1):
        for i in range(12):
            t = i/12
            p, q = (s*(w/2+.05)*(1-t), h+(rise+.3)*t), (s*(w/2+.05)*(1-t-1/12), h+(rise+.3)*(t+1/12))
            m.beam(g, "bluestone", (p[0], 8.76, p[1]+.03), (q[0], 8.76, q[1]+.03), .66, .1)
    g.box("bluestone", (0, 8.76, h+rise+.85), (.14, .16, 1.0))
    g.box("bluestone", (0, 8.76, h+rise+.98), (.6, .15, .14))
    g.asset("Church_Floor")
    g.box("bluestone", (0, 0, .02), (9, 17, .12))
    g.collider((0, 0, .02), (9, 17, .12))
    for z, y, k in ((.17, 6.2, 4.6), (.32, 6.6, 3.8)):
        g.box("marble", (0, y+(8.5-y)/2-.3, z), (9 if z < .2 else 6, 8.5-y+.3, .18))
        g.collider((0, y+(8.5-y)/2-.3, z), (9 if z < .2 else 6, 8.5-y+.3, .18))
    r = Random(12)
    for i in range(9):
        for j in range(17):
            if r.random() < .4:
                g.box(r.choice(("marble", "wire")), (-4+i, -8+j, .084), (.96, .96, .01))
    g.asset("Church_Roof")
    hole = m.shellhole(-2.1, 3.2, 5.2, 4.4, 5, .22)
    m.roof(g, 17, w, h, 50, "y", "slate", verge=0, holes=([hole], ()), seed=5)
    for y in (-6.4, -2.1, 2.1, 6.4):
        m.beam(g, "wood_dark", (-4.8, y, h-.1), (4.8, y, h-.1), .24, .3)
        m.beam(g, "wood_dark", (0, y, h), (0, y, h+rise-.2), .2, .2)
        for s in (-1, 1):
            m.beam(g, "wood_dark", (s*2.6, y, h+2.7), (0, y, h+.6), .16, .16)
    furniture(g)


def furniture(g):
    g.group = "Church"
    g.asset("Church_Pew")
    for z, y, k, a in ((.46, 0, .42, .05), (.82, .24, .05, .5)):
        g.box("wood_dark", (0, y, z), (3, k, a))
    for s in (-1, 1):
        g.box("wood", (s*1.46, .02, .5), (.07, .56, 1.0))
        g.cyl("wood", (s*1.42, .24, 1.04), (s*1.5, .24, 1.04), .1, 10)
    g.box("wood_dark", (0, .26, .28), (2.9, .04, .16))
    g.collider((0, .06, .53), (3, .56, 1.06))
    g.asset("Church_Altar")
    g.box("marble", (0, 0, .08), (3.4, 1.7, .16))
    g.box("bluestone", (0, .1, .6), (2.4, .9, .9))
    g.box("marble", (0, .1, 1.09), (2.7, 1.1, .1))
    for x in (-.8, 0, .8):
        g.box("marble", (x, -.36, .62), (.62, .04, .7))
    g.box("cream", (0, -.1, 1.15), (1.5, .75, .012))
    for x in (-1, 1):
        g.cyl("brass", (x, .2, 1.14), (x, .2, 1.18), .1, 12)
        g.cyl("brass", (x, .2, 1.18), (x, .2, 1.52), .025, 8)
        g.cyl("cream", (x, .2, 1.52), (x, .2, 1.76), .025, 8)
    g.collider((0, .1, .57), (2.6, 1, 1.14))
    g.asset("Church_Rubble")
    r = Random(77)
    heap(g, r, 0, 0, 1.9, .75, 130, ("fieldstone", "slate", "cement", "bluestone"))
    for a, b in (((-2.2, -.6, .1), (1.4, .5, 1.5)), ((-.6, 1.6, .2), (1.6, -1.5, .9))):
        m.beam(g, "wood_dark", a, b, .16, .2)


def tower(g):
    """Square bell tower. The back arch lines up with the nave when both share a yaw,
    with the tower centre 12 m in front of the nave centre."""
    g.group = "Church"
    w, h = 6, 15.5
    g.asset("Church_Tower")
    f, b, l, r = m.sides(g, w, w, .7)
    for i, side in enumerate((f, b, l, r)):
        half = side.width/2
        cuts = [m.arched(x, 12.1, .9, 2.4) for x in (-.8, .8)]
        if i == 0:
            cuts += [m.arched(0, 0, 1.9, 3.3), m.arched(0, 5.2, 1.2, 2.8)]
        elif i == 1:
            cuts.append(m.arched(0, 0, 2.4, 3.6))
        else:
            cuts.append(m.arched(0, 5.6, .7, 1.8))
        if i == 3:
            cuts.append(m.shellhole(.4, 9.4, 1.9, 1.6, 9))
        side.wall([(-half, 0), (half, 0), (half, h), (-half, h)], cuts, "fieldstone", "fieldstone")
        for x in (-.8, .8):
            surround(side, x, 12.1, .9, 2.4)
            for k in range(8):
                c = side.f.at(x, 12.25+k*.27, -.3)
                m.beam(g, "wood_dark", side.f.at(x-.45, 12.25+k*.27, -.3), side.f.at(x+.45, 12.25+k*.27, -.3), .24, .03)
        for z in (4.7, 11.4, 15.3):
            side.box("bluestone", 0, .07, z, side.width+(.3 if i < 2 else 1.7), .2, .2)
        if i == 0:
            surround(side, 0, 0, 1.9, 3.3)
            surround(side, 0, 5.2, 1.2, 2.8)
            tracery(side, 0, 5.2, 1.2, 2.8, True, 3)
        if i in (0, 2, 3):
            # Clock face with stopped hands.
            c = side.f.at(0, 10, -.02)
            e = side.f.at(0, 10, .1)
            if i != 3:
                g.cyl("cream_paint", c, e, .85, 32)
                g.cyl("iron", side.f.at(0, 10, -.04), side.f.at(0, 10, .07), .95, 32)
                for k in range(12):
                    a = tau*k/12
                    p, q = (.68*cos(a), .68*sin(a)), (.8*cos(a), .8*sin(a))
                    side.bar("iron", (p[0], .11, 10+p[1]), (q[0], .11, 10+q[1]), .022, 4)
                side.bar("iron", (0, .12, 10), (.4, .12, 10.3), .028, 4)
                side.bar("iron", (0, .13, 10), (-.2, .13, 10.68), .02, 4)
        side.scars(1.6, 3.2, .7, i, 14)
    for x in (-3, 3):
        for yaw, y in ((0, -3), (180, 3)):
            if y < 0:
                buttress(g, x-.3*(1 if x > 0 else -1), y, yaw, 7)
        buttress(g, x, -2.7, 90 if x > 0 else -90, 7)
    g.asset("Church_TowerFloor")
    g.box("bluestone", (0, 0, .02), (4.6, 4.6, .12))
    g.collider((0, 0, .02), (4.6, 4.6, .12))
    # A ladder leads to the first floor, a firing position behind the west window.
    g.box("wood_dark", (.55, 0, 4.55), (3.5, 4.6, .12))
    g.box("wood_dark", (-1.75, .8, 4.55), (1.1, 3, .12))
    g.collider((.55, 0, 4.55), (3.5, 4.6, .12))
    g.collider((-1.75, .8, 4.55), (1.1, 3, .12))
    for s in (-1, 1):
        m.beam(g, "wood", (-1.75+s*.24, -1.5, .05), (-1.75+s*.24, -.85, 5.4), .06, .08)
    for k in range(16):
        g.cyl("wood", (-2.0, -1.48+k*.039, .4+k*.31), (-1.5, -1.48+k*.039, .4+k*.31), .02, 6)
    g.asset("Church_Spire")
    z0, top = 15.4, 27
    base = [(-3.3, -3.3), (3.3, -3.3), (3.3, 3.3), (-3.3, 3.3)]
    ring = [(2.45*cos(tau*(k+.5)/8), 2.45*sin(tau*(k+.5)/8)) for k in range(8)]
    s = g.materials["slate"][2]
    for k in range(4):
        # Skirt from the square tower to the octagon.
        a, b = base[k], base[(k+1) % 4]
        j = (5+2*k) % 8
        p, q, t = ring[j], ring[(j+1) % 8], ring[(j+2) % 8]
        g.face("slate", [(*a, z0), (*b, z0), (*q, z0+1.7), (*p, z0+1.7)], [(0, 0), (6.6/s, 0), (4.2/s, 2/s), (2.4/s, 2/s)])
        g.face("slate", [(*b, z0), (*t, z0+1.7), (*q, z0+1.7)], [(0, 0), (.9/s, 2/s), (-.9/s, 2/s)])
    hole = Random(3)
    for k in range(8):
        p, q = ring[k], ring[(k+1) % 8]
        for j in range(8):
            t, u = j/8, (j+1)/8
            pts = [(p[0]*(1-t), p[1]*(1-t), z0+1.7+(top-z0-1.7)*t), (q[0]*(1-t), q[1]*(1-t), z0+1.7+(top-z0-1.7)*t),
                   (q[0]*(1-u), q[1]*(1-u), z0+1.7+(top-z0-1.7)*u), (p[0]*(1-u), p[1]*(1-u), z0+1.7+(top-z0-1.7)*u)]
            if k in (5, 6) and j in (2, 3) and not (k == 6 and j == 3):
                for v in (0, 1):
                    m.beam(g, "wood_dark", pts[v], pts[3-v], .08, .1)
                m.beam(g, "silt", pts[0], pts[1], .05, .04)
                continue
            wide = .94*2*(1-t), .94*2*(1-u)
            uv = [(-wide[0]/2/s, t*10/s), (wide[0]/2/s, t*10/s), (wide[1]/2/s, u*10/s), (-wide[1]/2/s, u*10/s)]
            pts, uv = (pts[:3], uv[:3]) if j == 7 else (pts, uv)
            g.face("slate", pts, uv)
            g.face("wood_dark", pts[::-1])
        m.beam(g, "zinc", (*p, z0+1.7), (0, 0, top), .09, .05)
    g.cyl("iron", (0, 0, top-.5), (0, 0, top+1.7), .05, 8)
    g.box("iron", (0, 0, top+1.1), (.9, .06, .08))
    g.ball("brass", (0, 0, top+.1), (.17, .17, .17), 12)
    g.box("brass", (.1, 0, top+1.78), (.55, .02, .22))
    g.asset("Church_Bell")
    for a, b, r0, r1 in ((0, .12, .62, .55), (.12, .45, .55, .4), (.45, .82, .4, .32), (.82, .95, .32, .1)):
        g.cyl("brass", (0, 0, a), (0, 0, b), r0, 24, r1)
    g.cyl("iron", (0, 0, -.12), (0, 0, .1), .08, 8)
    g.box("wood_dark", (0, 0, 1.08), (1.7, .24, .28))


def mill(g):
    """Brick tower mill with a boat-shaped cap and four lattice sails."""
    g.group = "Landmarks"
    g.asset("Mill_Tower")
    n, h = 32, 11.2

    def radius(z):
        return 3.5-1.25*z/h+.12*(1-z/h)**3
    levels = [0, .5]+[.5+i*(h-.5)/10 for i in range(1, 11)]
    s = g.materials["redbrick"][2]
    for lo, hi in zip(levels, levels[1:]):
        for i in range(n):
            a, b = tau*i/n, tau*(i+1)/n
            pts = [(radius(z)*cos(t), radius(z)*sin(t), z) for t, z in ((a, lo), (b, lo), (b, hi), (a, hi))]
            mat = "tar" if hi <= .5 else "redbrick"
            g.face(mat, pts, [(i*.624/s, lo/s), ((i+1)*.624/s, lo/s), ((i+1)*.624/s, hi/s), (i*.624/s, hi/s)])
    for z in (3.6, 7.2, h-.1):
        g.cyl("bluestone", (0, 0, z), (0, 0, z+.16), radius(z)+.05, n)
    for z in (0, 2.8, 5.6, 8.4):
        g.collider((0, 0, z+1.4), (radius(z+1.4)*1.8, radius(z+1.4)*1.8, 2.8))
        g.collider((0, 0, z+1.4), (radius(z+1.4)*1.8, radius(z+1.4)*1.8, 2.8), 45)
    for yaw, z, kind in ((0, 0, "door"), (180, 0, "door"), (0, 4.6, "win"), (90, 4.6, "win"), (-90, 4.4, "win"), (180, 4.6, "win"), (0, 8.2, "win"), (125, 8.2, "win"), (-125, 8.2, "win")):
        a = radians(yaw)
        q = radius(z+(1.1 if kind == "door" else .5))+.07
        side = m.Side(g, (q*sin(a), -q*cos(a)), (cos(a), sin(a)), 1.5)
        if kind == "door":
            side.box("bluestone", 0, 0, 1.25, 1.7, .5, 2.6)
            side.box("bottle", 0, .26, 1.15, 1.2, .05, 2.2)
            for k in range(5):
                side.box("bottle", -.48+k*.24, .295, 1.15, .2, .03, 2.1)
            for k in (.55, 1.75):
                side.box("iron", 0, .32, k, 1.1, .02, .07)
        else:
            side.box("bluestone", 0, -.05, z+.55, 1.06, .34, 1.4)
            side.box("black", 0, .125, z+.55, .82, .02, 1.12)
            side.box("cream_paint", 0, .14, z+.55, .06, .04, 1.12)
            side.box("cream_paint", 0, .14, z+.6, .82, .04, .06)
            for sx in (-1, 1):
                side.box("dustyglass", sx*.2, .138, z+.3, .34, .01, .5)
    f = m.Side(g, (0, -radius(2)-.02), (1, 0), 3)
    f.scars(1.4, 2.4, .5, 4, 8)
    g.asset("Mill_Cap")
    # Pivot on the tower axis at the top of the brickwork.
    g.cyl("wood_dark", (0, 0, -.05), (0, 0, .3), 2.6, n)
    prof = [(-2.75, .35), (-1.9, .85), (-.6, 1.05), (.8, 1.0), (2.0, .8), (2.8, .45)]
    rows = []
    for y, k in prof:
        rows.append([(2.55*k*cos(pi*i/12), y, .3+2.3*k*sin(pi*i/12)**.8) for i in range(13)])
    for lo, hi in zip(rows, rows[1:]):
        for i in range(12):
            g.face("wood_dark", (lo[i], lo[i+1], hi[i+1], hi[i]))
    g.face("bottle", rows[0])
    g.face("bottle", rows[-1][::-1])
    g.cyl("iron", (0, -3.7, 1.35), (0, -1, 1.6), .22, 12)
    for sx in (-1, 1):
        m.beam(g, "wood_dark", (sx*1.6, 2.0, .3), (sx*.2, 5.3, -5.5), .16, .2)
    m.beam(g, "wood_dark", (0, 2.4, .5), (0, 5.4, -7.6), .18, .22)
    g.cyl("wood", (-.5, 5.3, -5.6), (.5, 5.3, -5.6), .1, 8)
    g.asset("Mill_Sails")
    # Pivot on the axle. Turns around its own Y axis. One sail lost its end.
    g.cyl("iron", (0, -.32, 0), (0, .3, 0), .4, 12)
    r = Random(6)
    for k in range(4):
        a = tau*k/4+radians(18)
        u, v = (cos(a), sin(a)), (-sin(a), cos(a))

        def at(p, q, y=0.):
            return p*u[0]+q*v[0], y, p*u[1]+q*v[1]
        reach = 8.6 if k != 2 else 5.4
        m.beam(g, "wood_dark", at(0, 0, -.05*(k % 2)), at(reach, 0, -.05*(k % 2)), .2, .24)
        for i in range(int((reach-1.5)/.42)):
            p = 1.7+i*.42
            if k == 2 and r.random() < .3:
                continue
            m.beam(g, "wood", at(p, -.35, .02), at(p, 1.65, -.1), .05, .05)
        for q in (.55, 1.1, 1.62):
            m.beam(g, "wood", at(1.6, q, -.05), at(reach-(.2 if k != 2 else r.uniform(.3, 1.2)), q, -.05), .045, .045)
        if k in (0, 3):
            end = reach-(.4 if k else 3.2)
            c = [at(1.7, .12, -.16), at(end, .12, -.16), at(end, 1.6, -.2), at(1.7, 1.6, -.2)]
            g.face("cream", c)
            g.face("cream", c[::-1])


def chapel(g):
    """Small roadside shrine, a corner of cover at a crossing."""
    g.group = "Landmarks"
    g.asset("WaysideChapel")
    g.box("bluestone", (0, 0, .12), (2.5, 2.3, .24))
    f, b, l, r = m.sides(g, 2.1, 1.9, .25)
    top = [(-1.05, .24), (1.05, .24), (1.05, 2.6), (0, 3.8), (-1.05, 2.6)]
    f.wall(top, [m.arched(0, .9, 1.1, 1.75)], "whitebrick", "limeplaster", solid=False)
    b.wall(top, (), "whitebrick", solid=False)
    for s in (l, r):
        s.wall([(-.7, .24), (.7, .24), (.7, 2.6), (-.7, 2.6)], (), "whitebrick", solid=False)
    surround(f, 0, .9, 1.1, 1.75)
    m.roof(g, 1.9, 2.1, 2.6, 48.8, "y", "slate", over=.14, verge=.1, rafters=False, gutter=False, solid=False)
    f.box("bluestone", 0, .05, .86, 1.4, .42, .1)
    g.box("bluestone", (0, .3, .98), (1.4, .7, .14))
    g.cyl("cream", (0, .3, 1.05), (0, .3, 1.55), .16, 14, .09)
    g.ball("cream", (0, .3, 1.68), (.085, .09, .11), 12)
    g.cyl("blue", (0, .33, 1.1), (0, .34, 1.76), .15, 10, .07)
    for x in (-.35, .35):
        g.cyl("terracotta", (x, .1, 1.05), (x, .1, 1.2), .06, 10, .08)
        for k in range(5):
            g.ball("leaf" if k % 2 else "red", (x+.05*cos(k*1.3), .1+.05*sin(k*1.3), 1.26+.02*k), (.04, .04, .05), 6)
    g.box("iron", (0, -.95, 4.1), (.05, .05, .6))
    g.box("iron", (0, -.95, 4.2), (.34, .05, .05))
    g.collider((0, 0, 1.4), (2.2, 2.0, 2.8))


def build(g):
    nave(g)
    tower(g)
    mill(g)
    chapel(g)

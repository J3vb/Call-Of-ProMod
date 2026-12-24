"""Track, mine carts and railway wagons. Assets that ride on rails point along X."""
from math import cos, sin, tau
from random import Random

from kit import Ripple, lerp

GAUGE, NARROW = 1.435, .6


def rail(g, points, side, scale):
    """Flat-bottomed rail along a path of (x, y, heading), pushed sideways."""
    shape = [(-.07, 0), (.07, 0), (.07, .015), (.012, .03), (.012, .1), (.036, .11), (.036, .15), (-.036, .15), (-.036, .11), (-.012, .1), (-.012, .03), (-.07, .015)]
    rows = []
    for x, y, a in points:
        rows.append([(x-sin(a)*(side+o*scale), y+cos(a)*(side+o*scale), .1+h*scale) for o, h in shape])
    n = len(shape)
    g.solid_flag(True)
    for p, q in zip(rows, rows[1:]):
        for i in range(n):
            j = (i+1) % n
            g.face("railhead" if i == 6 else "rust", (p[j], p[i], q[i], q[j]))
    g.face("rust", rows[0])
    g.face("rust", rows[-1][::-1])
    g.solid_flag(False)


def track(g, name, points, gauge, scale, step, length, seed):
    g.asset(name, "Rails")
    r = Random(seed)
    for s in (-1, 1):
        rail(g, points, s*(gauge/2+.036*scale), scale)
    count = round(length/step)
    for i in range(count):
        t = (i+.5)/count*(len(points)-1)
        k = min(int(t), len(points)-2)
        x, y, a = lerp(points[k], points[k+1], t-k)
        yaw = a*360/tau+r.uniform(-1.5, 1.5)
        g.box("sleeper", (x, y, .05), (.24*scale**.5, gauge+1.0*scale, .12), yaw)
        for s in (-1, 1):
            u = s*(gauge/2+.036*scale)
            g.box("iron", (x-sin(a)*u, y+cos(a)*u, .116), (.13, .26*scale, .022), yaw)
    # Trodden snow between and beside the rails, just below the rail head.
    ripple = Ripple(seed, 1.2)
    s = g.materials["trodden"][2]
    half = gauge/2+.95*scale
    lanes = [-half, -gauge/2-.25*scale, -gauge/2-.1*scale, -gauge/2+.12*scale, 0, gauge/2-.12*scale, gauge/2+.1*scale, gauge/2+.25*scale, half]
    lift = [-.03, .1, .07, .06, .1, .06, .07, .1, -.03]
    rows = []
    fine = []
    for p, q in zip(points, points[1:]):
        fine += [lerp(p, q, i/4) for i in range(4)]
    fine.append(points[-1])
    end = len(fine)-1
    for i, (x, y, a) in enumerate(fine):
        edge = 0 if i in (0, end) else 1
        rows.append([(x-sin(a)*o, y+cos(a)*o, h+(.045*ripple(x, y+o) if 0 < j < 8 else 0)*edge) for j, (o, h) in enumerate(zip(lanes, lift))])
    for p, q in zip(rows, rows[1:]):
        for j in range(8):
            f = p[j], q[j], q[j+1], p[j+1]
            for t in ((0, 1, 2), (0, 2, 3)):
                pts = [f[k] for k in t]
                g.face("trodden" if 0 < j < 7 else "snow", pts, [(v[0]/s, v[1]/s) for v in pts])


def straight(length, step=1.):
    n = round(length/step)
    return [(-length/2+length*i/n, 0, 0) for i in range(n+1)]


def bend(radius, angle, n=12):
    """Starts at the origin heading +X and turns left."""
    return [(radius*sin(angle*i/n), radius*(1-cos(angle*i/n)), angle*i/n) for i in range(n+1)]


def tracks(g):
    track(g, "Track_8m", straight(8), GAUGE, 1, .62, 8, 1)
    track(g, "Track_Curve", bend(30, tau/24), GAUGE, 1, .62, 30*tau/24, 2)
    track(g, "MineTrack_4m", straight(4, .5), NARROW, .55, .5, 4, 3)
    track(g, "MineTrack_Curve", bend(5, tau/8), NARROW, .55, .5, 5*tau/8, 4)
    # Sleepers crossed under two rails end the line.
    g.asset("BufferStop", "Rails")
    for s in (-1, 1):
        y = s*.75
        g.beam("girder_red", (.2, y, .1), (.2, y, 1.35), .16)
        g.beam("girder_red", (1.9, y, .15), (.25, y, 1.2), .13)
        g.beam("iron", (-.9, y, .2), (.2, y, .75), .1)
        g.cyl("iron", (-.12, y*.98, 1.08), (-.34, y*.98, 1.08), .2, 16)
    g.box("sleeper", (.1, 0, 1.08), (.24, 2.5, .34))
    g.box("cream", (-.03, 0, 1.08), (.02, .5, .3))
    g.cap((.1, 0, 1.25), (.24, 2.5), depth=.1, seed=2)
    g.collider((.35, 0, .65), (.9, 2.5, 1.3))
    g.asset("Turntable", "Rails")
    # Iron plate where carts are turned by hand.
    g.cyl("iron", (0, 0, .02), (0, 0, .13), 1.05, 28)
    g.cyl("cement", (0, 0, -.1), (0, 0, .09), 1.25, 28)
    for a in (0, 1):
        for s in (-1, 1):
            size = (1.95, .05, .05)
            g.box("railhead", (0, s*.32, .15) if a == 0 else (s*.32, 0, .152), size if a == 0 else (.05, 1.95, .05))
    g.collider((0, 0, .03), (2, 2, .2))


def cart_body(g, load=None, seed=0):
    """Riveted tub, 1.5 m long, with a V-shaped floor."""
    w, l, z0, z1 = .46, .78, .42, 1.18
    section = [(-w, z1), (-w, .68), (-.2, z0), (.2, z0), (w, .68), (w, z1)]
    g.prism("rust", [(-l, y, z) for y, z in section], (.03, 0, 0))
    g.prism("rust", [(l, y, z) for y, z in section], (-.03, 0, 0))
    for (y, z), (v, h) in zip(section, section[1:]):
        g.prism("rust", [(-l, y, z), (-l, v, h), (l, v, h), (l, y, z)], (0, (.03 if y+v < 0 else -.03) if abs(y+v) > .1 else 0, .02))
    for s in (-1, 1):
        g.box("iron", (0, s*(w+.02), z1-.03), (2*l+.08, .05, .07))
        g.box("iron", (s*(l+.02), 0, z1-.03), (.05, 2*w+.09, .072))
        for x in (-.4, .4):
            g.box("iron", (x, s*(w+.015), .92), (.07, .03, .46))
        for i in range(9):
            g.ball("iron", (-l+.1+i*.17, s*(w+.012), .74), (.016, .012, .016), 5)
        g.box("iron", (0, s*.24, .37), (1.62, .08, .12))
        for x in (-.42, .42):
            g.wheel((x, s*.32, .32), .175, .06)
            g.cyl("iron", (x, s*.27, .32), (x, s*.3, .32), .205, 18)
        g.box("iron", (s*.86, 0, .37), (.12, .3, .12))
        g.tube("iron", [(s*.92, -.05, .37), (s*1.02, -.05, .33), (s*1.02, .05, .33), (s*.92, .05, .37)], .018, 5)
    for x in (-.42, .42):
        g.cyl("iron", (x, -.32, .32), (x, .32, .32), .035, 8)
    if load == "coal":
        q = Ripple(seed, .5)
        f = lambda x, y: 1.1+.24*(1-(x/.75)**2)*(1-(y/.44)**2)*(1+.3*q(x, y))
        g.field("anthracite", -.75, .75, -.44, .44, f, 12, 8, .9)
        g.lumps("anthracite", 26, (.6, .34), (.04, .09), seed, lambda x, y: f(x, y)-.02)
    elif load == "snow":
        g.field("snow", -.75, .75, -.44, .44, lambda x, y: 1.0+.16*(1-(x/.78)**2)*(1-(y/.46)**2), 8, 6, .8)
    g.collider((0, 0, .68), (1.7, 1., 1.16))


def carts(g):
    g.asset("MineCart_Coal", "Rails")
    cart_body(g, "coal", 3)
    g.asset("MineCart_Empty", "Rails")
    cart_body(g, "snow", 4)
    g.asset("MineCart_Tipped", "Rails")
    # The same tub lying on its side with the load spilled out.
    keep = len(g.current["verts"])
    cart_body(g, None)
    turn = [(x, -(z-.46), y+.46) for x, y, z in g.current["verts"][keep:]]
    g.current["verts"] = turn
    g.index = {v: i for i, v in enumerate(turn)}
    g.current["boxes"] = [((0, -.24, .47), (1.7, 1.2, .94), 0)]
    q = g.mound("anthracite", .95, .75, .34, 6, step=.14, boxes=False, at=(.1, -1.15))
    g.lumps("anthracite", 45, (1.3, 1.1), (.04, .11), 8, lambda x, y: 0)
    # Move the lumps in front of the opening.
    g.collider((.1, -1.05, .12), (1.3, .8, .24))

    g.asset("MineLoco", "Rails")
    for s in (-1, 1):
        g.box("iron", (0, s*.42, .42), (3.1, .1, .34))
        for x in (-.75, .75):
            g.wheel((x, s*.33, .34), .24, .07)
        g.cyl("iron", (s*1.55, 0, .45), (s*1.72, 0, .45), .13, 14)
        g.cyl("iron", (s*1.7, 0, .45), (s*1.74, 0, .45), .2, 16)
    g.box("mustard_paint", (.45, 0, .98), (2., .86, .86))
    g.prism("mustard_paint", [(-.55, -.43, 1.41), (-.55, .43, 1.41), (-.55, .25, 1.55), (-.55, -.25, 1.55)], (2, 0, 0))
    g.box("mustard_paint", (-1.02, 0, .95), (.94, .96, .8))
    for i in range(9):
        g.box("iron", (1.47, 0, .7+i*.07), (.03, .6, .03))
        for s in (-1, 1):
            g.box("iron", (.1+i*.12, s*.44, 1.05), (.06, .02, .4))
    for x in (-1.45, -.6):
        for s in (-1, 1):
            g.box("iron", (x, s*.44, 1.68), (.06, .06, .72))
    g.box("mustard_paint", (-1.02, 0, 2.06), (1.12, 1.08, .06))
    g.cap((-1.02, 0, 2.09), (1.12, 1.08), depth=.13, seed=6)
    g.cap((.5, 0, 1.55), (1.7, .5), depth=.07, seed=7, over=0)
    g.cyl("cream", (1.46, 0, 1.36), (1.56, 0, 1.36), .11, 16)
    g.cyl("iron", (1.4, 0, 1.36), (1.55, 0, 1.36), .13, 16)
    g.cyl("iron", (.9, .25, 1.5), (.9, .25, 1.9), .05, 10)
    g.box("tarred", (-1.2, 0, 1.38), (.4, .7, .1))
    g.collider((.3, 0, .8), (2.8, .96, 1.5))
    g.collider((-1.05, 0, 1.08), (1.1, 1.05, 2.1))


def chassis(g, length):
    z = .98
    for s in (-1, 1):
        g.box("iron", (0, s*.95, z), (length, .12, .26))
        g.box("iron", (s*(length/2-.06), 0, z), (.14, 2.5, .3))
        for x in (-length*.27, length*.27):
            g.wheel((x, s*GAUGE/2+s*.03, .72), .47, .12)
            g.cyl("iron", (x, s*(GAUGE/2-.06), .72), (x, s*(GAUGE/2-.03), .72), .52, 22)
            g.box("girder", (x, s*.96, .72), (.3, .16, .3))
            for k in range(4):
                g.box("iron", (x, s*.96, .9+k*.02), (1.1-k*.2, .1, .018))
            g.box("sleeper", (x+.58, s*.72, .72), (.07, .12, .34))
            g.box("sleeper", (x-.58, s*.72, .72), (.07, .12, .34))
        for y in (-.88, .88):
            g.cyl("iron", (s*length/2, y, 1.02), (s*(length/2+.36), y, 1.02), .07, 10)
            g.cyl("iron", (s*(length/2+.34), y, 1.02), (s*(length/2+.4), y, 1.02), .19, 18)
        g.tube("iron", [(s*(length/2), 0, 1.), (s*(length/2+.2), 0, .97), (s*(length/2+.24), 0, .72)], .035, 6)
    for x in (-length*.27, length*.27):
        g.cyl("iron", (x, -.7, .72), (x, .7, .72), .07, 10)


def wagons(g):
    r = Random(7)
    l, w = 7., 2.7

    def boards(y, x0, x1, z0, rows, h, mats, thick=.05):
        for i in range(rows):
            g.box(r.choice(mats), ((x0+x1)/2, y, z0+(i+.5)*h), (x1-x0, thick, h-.012))
    oxide = ("oxide", "oxide", "oxide_dark")
    for name, load in (("CoalWagon_Full", True), ("CoalWagon_Empty", False)):
        g.asset(name, "Rails")
        chassis(g, l)
        z0, rows, h = 1.14, 6, .23
        top = z0+rows*h
        g.box("tarred", (0, 0, z0+.04), (l, w, .08))
        for s in (-1, 1):
            boards(s*w/2, -l/2, -.72, z0, rows, h, oxide)
            boards(s*w/2, .72, l/2, z0, rows, h, oxide)
            boards(s*(w/2+.02), -.7, .7, z0, rows, h, oxide)
            for i in range(rows):
                g.box(r.choice(oxide), (s*l/2, 0, z0+(i+.5)*h), (.05, w-.06, h-.012))
            for x in (-l/2+.06, -2.1, -.75, .75, 2.1, l/2-.06):
                g.box("iron", (x, s*(w/2+.05), z0+rows*h/2-.05), (.1, .07, rows*h+.12))
            for x in (-.35, .35):
                g.box("iron", (x, s*(w/2+.06), z0+.65), (.07, .025, 1.2))
            for y in (-.9, 0, .9):
                g.box("iron", (s*(l/2+.05), y, z0+rows*h/2), (.07, .1, rows*h+.04))
            g.box("iron", (0, s*(w/2+.02), top+.02), (l+.1, .11, .05))
            g.box("iron", (s*(l/2+.02), 0, top+.02), (.11, w-.07, .052))
            g.beam("iron", (-3.3, s*(w/2+.04), z0+.05), (-2.2, s*(w/2+.04), top-.1), .06)
            g.beam("iron", (3.3, s*(w/2+.04), z0+.05), (2.2, s*(w/2+.04), top-.1), .06)
            g.box("chalk", (-1.45, s*(w/2+.028), z0+.55), (.7, .012, .34))
            for i in range(3):
                g.box("tarred", (-1.65+i*.2, s*(w/2+.036), z0+.55), (.1, .012, .2))
            g.cap((0, s*(w/2+.02), top+.045), (l+.1, .11), depth=.07, seed=4+s, over=.01, step=.2)
        if load:
            q = Ripple(12, 1.1)
            f = lambda x, y: top-.16+.5*(1-(x/3.5)**2)*(1-(y/1.36)**2)*(1+.35*q(x, y))
            g.field("anthracite", -l/2+.03, l/2-.03, -w/2+.03, w/2-.03, f, 26, 12, z0+.4)
            g.lumps("anthracite", 60, (3, 1.1), (.06, .16), 9, lambda x, y: f(x, y)-.03)
            g.blanket((-3.2, .15, top+.1), (1.6, .15, top+.1), (1.6, 1.2, top+.0), (-3.2, 1.2, top+.0), .2, 6, .3)
            g.collider((0, 0, (z0+top)/2+.1), (l+.1, w+.14, top-z0+.4))
        else:
            g.field("snow", -l/2+.03, l/2-.03, -w/2+.03, w/2-.03, lambda x, y: z0+.2+.08*sin(x*1.7+y), 16, 8, z0+.05)
            for s in (-1, 1):
                g.collider((0, s*w/2, (z0+top)/2), (l+.1, .16, top-z0))
                g.collider((s*l/2, 0, (z0+top)/2), (.16, w, top-z0))
            g.collider((0, 0, z0+.05), (l, w, .3))
        g.collider((0, 0, .62), (l+.1, w-.1, 1.05))

    g.asset("BoxWagon", "Rails")
    chassis(g, l)
    z0, h = 1.14, 2.25
    g.box("tarred", (0, 0, z0+h/2), (l-.06, w-.06, h))
    for s in (-1, 1):
        n = 31
        for i in range(n):
            g.box(r.choice(("doorgreen_worn", "doorgreen_worn", "fieldboard")), (-l/2+(i+.5)*l/n, s*w/2, z0+h/2), (l/n-.012, .05, h))
        for i in range(12):
            g.box(r.choice(("doorgreen_worn", "fieldboard")), (s*l/2, -w/2+(i+.5)*w/12, z0+h/2+.1), (.05, w/12-.012, h+.2))
        for x in (-l/2+.06, -2.2, 2.2, l/2-.06):
            g.box("iron", (x, s*(w/2+.05), z0+h/2), (.1, .07, h+.1))
        for i in range(9):
            g.box("fieldboard", (.05-.72+i*.18, s*(w/2+.07), z0+h/2-.06), (.17, .05, h-.2))
        for z in (z0+.25, z0+h/2, z0+h-.35):
            g.box("iron", (.05, s*(w/2+.105), z), (1.6, .025, .08))
        g.box("iron", (.7, s*(w/2+.09), z0+h-.1), (3.2, .05, .07))
        g.box("iron", (.7, s*(w/2+.09), z0+.05), (3.2, .05, .05))
        for x in (-2.75, 2.75):
            g.box("iron", (x, s*(w/2+.035), z0+h-.4), (.7, .03, .36))
            for k in range(4):
                g.box("doorgreen_worn", (x, s*(w/2+.055), z0+h-.53+k*.09), (.6, .02, .06))
        g.beam("iron", (-3.3, s*(w/2+.045), z0+.1), (-2.3, s*(w/2+.045), z0+h-.2), .06)
        g.beam("iron", (3.3, s*(w/2+.045), z0+.1), (2.3, s*(w/2+.045), z0+h-.2), .06)
    arc = [(-1.48+2.96*i/10, z0+h+.42*(1-((i-5)/5)**2)) for i in range(11)]
    g.prism("tarred", [(-l/2-.14, y, z) for y, z in arc]+[(-l/2-.14, 1.48, z0+h-.07), (-l/2-.14, -1.48, z0+h-.07)], (l+.28, 0, 0))
    q = Ripple(3, 1.3)
    e = l/2+.12

    def roof(x, y):
        k = min(1, (e-abs(x))/.25+.05, (1.47-abs(y))/.22+.05)
        return z0+h+.42*(1-(y/1.48)**2)+.2*max(0, k)**.5*(1+.3*q(x, y))
    g.field("snow", -e, e, -1.47, 1.47, roof, 26, 14, z0+h-.02)
    g.collider((0, 0, z0+h/2+.12), (l+.15, w+.2, h+.4))
    g.collider((0, 0, .62), (l+.1, w-.1, 1.05))

    g.asset("FlatWagon_PitProps", "Rails")
    chassis(g, l)
    for i in range(28):
        g.box(r.choice(("planks", "sleeper")), (-l/2+(i+.5)*l/28, 0, 1.17), (l/28-.012, w, .07))
    for s in (-1, 1):
        for x in (-2.9, -.95, .95, 2.9):
            g.beam("iron", (x, s*(w/2+.03), .95), (x, s*(w/2+.03), 2.45), .09)
    for stack in (-1.78, 1.78):
        logs(g, stack, 0, 1.21, 3.1, 2.55, 5, r)
    g.collider((0, 0, 1.75), (l, w+.1, 1.2))
    g.collider((0, 0, .62), (l+.1, w-.1, 1.05))


def logs(g, x, y, z, length, width, rows, r, snow=True):
    """Stack of pit props along X."""
    d = .23
    n = int(width/d)
    for row in range(rows):
        count = n-(row % 2)
        for i in range(count):
            v = y+(i-(count-1)/2)*d
            h = z+d/2+row*d*.87
            e = r.uniform(-.07, .07)
            a = d/2*r.uniform(.86, .99)
            g.cyl("bark", (x-length/2+e, v, h), (x+length/2+e, v, h), a, 9)
            for s in (-1, 1):
                g.cyl("pine_end", (x+e+s*length/2, v, h), (x+e+s*(length/2+.006), v, h), a*.9, 9)
    if snow:
        top = z+d+(rows-1)*d*.87-.03
        w = width/2-.1
        g.blanket((x-length/2+.1, y-w, top), (x+length/2-.1, y-w, top), (x+length/2-.1, y+w, top), (x-length/2+.1, y+w, top), .16, rows, .2)


def build(g):
    for name, color, kind, scale in (("oxide", "6c4133", "wood", 1.6), ("oxide_dark", "553529", "wood", 1.6), ("mustard_paint", "8f7434", "paint", 2),
                                     ("doorgreen_worn", "4f5a4b", "wood", 1.8), ("fieldboard", "5a6152", "wood", 1.8), ("pine_end", "b08d62", "plain", 1)):
        g.mat(name, "#"+color, kind, scale)
    tracks(g)
    carts(g)
    wagons(g)

"""The winding tower and its machinery."""
from math import cos, pi, sin, tau
from random import Random

from kit import Facade, Ripple, four_walls, gable_ends, gable_roof, lerp, letters, roof_snow

LEVEL = 18.2     # Axle height of the winding wheels.
WHEEL = 1.85


def lattice(g, a, b, c, d, n, mat="girder", w=.09):
    """Cross bracing between leg a-b and leg c-d."""
    for i in range(n):
        p, q = lerp(a, b, i/n), lerp(a, b, (i+1)/n)
        r, s = lerp(c, d, i/n), lerp(c, d, (i+1)/n)
        g.beam(mat, p, s, w)
        g.beam(mat, r, q, w)
        g.beam(mat, q, s, w*1.3)
        for v in (q, s):
            g.box(mat, v, (.42, .42, .34))


def winding_tower(g):
    g.asset("WindingTower", "Landmarks", "WindingTower")
    base, neck, z = 3.1, 1.75, 15.6
    legs = [((sx*base, sy*base, .9), (sx*neck, sy*neck, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i, (a, b) in enumerate(legs):
        x, y, _ = a
        g.block("cement", (x, y, .45), (1.15, 1.15, .9))
        g.cap((x, y, .9), (1.15, 1.15), depth=.16, seed=i)
        g.beam("girder", a, b, .36)
        for s in (-1, 1):
            g.beam("girder", (a[0]+s*.17, a[1], a[2]), (b[0]+s*.17, b[1], b[2]), .05, .46)
        g.collider((x*.95, y*.95, 2.1), (.5, .5, 2.4))
        lattice(g, a, b, *legs[(i+1) % 4], 5)
    # Head platform with a railing, reached by a ladder with safety hoops.
    g.box("girder", (0, 0, z+.12), (5.6, 4.9, .24))
    for s in (-1, 1):
        g.box("planks", (s*1.98, 0, z+.28), (1.5, 4.7, .07))
        g.blanket((s*1.98-.7, -2.3, z+.31), (s*1.98+.7, -2.3, z+.31), (s*1.98+.7, 2.3, z+.31), (s*1.98-.7, 2.3, z+.31), .13, 5+s, step=.3)
        for h in (.55, 1.05):
            g.box("girder", (0, s*2.4, z+.24+h), (5.5, .05, .05))
            g.box("girder", (s*2.75, 0, z+.24+h), (.05, 4.8, .05))
        for i in range(7):
            g.box("girder", (-2.72+i*.907, s*2.4, z+.76), (.06, .06, 1.05))
        for i in range(1, 6):
            g.box("girder", (s*2.75, -2.4+i*.8, z+.76), (.06, .06, 1.05))
    # Bearing frames for two wheels that run side by side.
    for x in (-1.3, 0, 1.3):
        for s in (-1, 1):
            g.beam("girder", (x, s*1.75, z+.24), (x, s*.24, LEVEL-.18), .2)
        g.beam("girder", (x, -.95, z+1.35), (x, .95, z+1.35), .13)
        g.box("iron", (x, 0, LEVEL-.02), (.26, .62, .34))
    for s in (-1, 1):
        g.beam("girder", (-1.4, s*1.75, z+.3), (1.4, s*1.75, z+.3), .18)
    # Crane beam and a small roof above the wheels.
    top = LEVEL+2.75
    for x in (-1.75, 1.75):
        for s in (-1, 1):
            g.beam("girder", (x, s*1.75, z+.2), (x, s*1.35, top), .16)
        g.beam("girder", (x, -1.8, top), (x, 1.8, top), .16)
        g.beam("girder", (x, -1.7, z+.4), (x, 1.36, top-.1), .08)
    for s in (-1, 1):
        g.beam("girder", (-2.1, s*1.35, top), (2.1, s*1.35, top), .14)
    faces = gable_roof(g, 4.1, 3.2, top+.08, .8, "corrugated", .25, .2, .07)
    g.current["boxes"] = [b for b in g.current["boxes"] if b[0][2] < 5]
    roof_snow(g, faces, .2, .15, 41)
    # Lift guides inside the tower.
    for x in (-1.15, -.15, .15, 1.15):
        for s in (-1, 1):
            g.box("sleeper", (x, s*.62, z/2+.2), (.13, .13, z-.4))
    for k in range(1, 7):
        g.box("girder", (0, -.72, k*2.5), (3.9-k*.3, .09, .12))
        g.box("girder", (0, .72, k*2.5), (3.9-k*.3, .09, .12))
    # Ladder on the right hand face.
    a, b = (3.32, 0, .3), (2.02, 0, z+.2)
    for s in (-1, 1):
        g.beam("iron", (a[0], s*.23, a[2]), (b[0], s*.23, b[2]), .05)
    for i in range(50):
        p = lerp(a, b, (i+.5)/50)
        g.cyl("railhead", (p[0], -.23, p[2]), (p[0], .23, p[2]), .014, 5)
    for i in range(12):
        x, _, h = lerp(a, b, .17+i*.068)
        g.tube("iron", [(x+.42*sin(pi*k/7), -.3*cos(pi*k/7), h) for k in range(8)], .014, 4)
    # Name board.
    g.box("tarred", (0, -2.5, z+.72), (4.6, .07, .82))
    wall = Facade(g, (0, -2.53), (1, 0), 4)
    letters(wall, "MIJN NOORD", 0, z+.49, .46)

    g.asset("WindingTower_Wheels", bundle="WindingTower")
    for x in (-.65, .65):
        sheave(g, x)
    g.cyl("railhead", (-1.42, 0, LEVEL), (1.42, 0, LEVEL), .09, 12)

    g.asset("WindingTower_Stays", bundle="WindingTower")
    # Two raking legs take the pull of the ropes towards the engine house (+Y).
    for s in (-1, 1):
        a, b = (s*2.5, 10.6, .85), (s*1.45, 1.9, 15.9)
        g.block("cement", (a[0], a[1]+.2, .42), (1.3, 1.7, .84))
        g.cap((a[0], a[1]+.2, .84), (1.3, 1.7), depth=.17, seed=9+s)
        g.beam("girder", a, b, .34, .46)
        for k in (-1, 1):
            g.beam("girder", (a[0]+k*.2, a[1], a[2]), (b[0]+k*.2, b[1], b[2]), .05, .54)
        for i in range(3):
            p = lerp(a, b, (i+.5)*.055)
            g.collider(p, (.5, .7, .85))
    lattice(g, (-2.5, 10.6, .85), (-1.45, 1.9, 15.9), (2.5, 10.6, .85), (1.45, 1.9, 15.9), 5)

    g.asset("WindingTower_Ropes", bundle="WindingTower")
    for x in (-.65, .65):
        g.cyl("iron", (x, -WHEEL+.06, 3), (x, -WHEEL+.06, LEVEL), .03, 6)
        g.cyl("iron", (x, .9, LEVEL+WHEEL*.86), (x, 17.2, 5.4+(x > 0)*.7), .03, 6)


def sheave(g, x):
    """Spoked rope wheel around X, with a grooved rim."""
    n = 40

    def rim(i, r, dx):
        a = tau*i/n
        return x+dx, r*cos(a), LEVEL+r*sin(a)
    outer = [(-.11, WHEEL), (-.03, WHEEL-.1), (.03, WHEEL-.1), (.11, WHEEL), (.11, WHEEL-.2), (-.11, WHEEL-.2)]
    g.solid_flag(True)
    for i in range(n):
        for (d, r), (e, q) in zip(outer, outer[1:]+outer[:1]):
            g.face("iron", (rim(i, r, d), rim(i+1, r, d), rim(i+1, q, e), rim(i, q, e)))
    g.solid_flag(False)
    g.cyl("iron", (x-.2, 0, LEVEL), (x+.2, 0, LEVEL), .24, 16)
    for i in range(10):
        a = tau*i/10
        for s in (-1, 1):
            g.beam("iron", (x+s*.15, .2*cos(a), LEVEL+.2*sin(a)), (x+s*.06, (WHEEL-.15)*cos(a), LEVEL+(WHEEL-.15)*sin(a)), .055, .08)


def drift(g, wall, gaps, seed, high=.42, deep=1.05, gap=1.75):
    """Blown snow along the foot of a wall, thin in front of its doors."""
    ripple = Ripple(seed, 1.4)
    n, m = round(wall.length/.5)+2, 5
    s = g.materials["snow"][2]
    half = wall.length/2+.3
    rows = []
    for j in range(m+1):
        row = []
        for i in range(n+1):
            x, t = -half+2*half*i/n, j/m
            k = min([1]+[max(.0, min(1, (abs(x-q)-gap)/.9)) for q in gaps])*min(1, (half-abs(x))/.6+.05)
            h = high*k*(1+.45*ripple(x, 0))*(1-t)**1.7
            row.append(wall.point(x, .02+deep*t*(1+.25*ripple(x, 5)), h-.03))
        rows.append(row)
    for j in range(m):
        for i in range(n):
            q = rows[j][i], rows[j+1][i], rows[j+1][i+1], rows[j][i+1]
            for t in ((0, 1, 2), (0, 2, 3)):
                pts = [q[k] for k in t]
                if max(p[2] for p in pts) > -.025:
                    g.face("snow", pts, [(p[0]/s, p[1]/s) for p in pts])


def hall(g, name, w, d, h, bays, doors, brick="redbrick", rise=2.2, roof="slate", side_doors=(), panes=.75, seed=3,
         arch=.55, tall=2.6, sill=1.25, text=None, vent=True):
    """Brick works hall to enter, with pilasters and tall arched windows. Doors are bay numbers, front then back."""
    g.asset(name+"_Walls", "Mine buildings", name)
    walls = four_walls(g, w, d)
    pitch = w/bays
    for f, wall in enumerate(walls):
        long = f < 2
        n = bays if long else max(1, round(d/pitch))
        step = wall.length/n
        taken = doors[f] if long else side_doors[f-2] if side_doors else ()
        openings = []
        for i in range(n):
            x = (i-(n-1)/2)*step
            if i in taken:
                openings.append(dict(x=x, w=min(2.5, step-.9), h=3, sill=0, arch=0, door=True))
            else:
                openings.append(dict(x=x, w=min(1.9, step-1.1), h=tall, sill=sill, arch=arch))
        wall.build(brick, 0, h, openings, inner="dado")
        for k, o in enumerate(openings):
            if o.get("door"):
                wall.box("girder", o["x"], -.01, 3.09, o["w"]+.5, .12, .22)
                for s in (-1, 1):
                    wall.box("cement", o["x"]+s*(o["w"]/2+.09), .03, .55, .2, .14, 1.1)
                    # Sliding leaves stand open against the wall.
                side = 1 if o["x"]+o["w"]/2+1.3 < wall.length/2 else -1
                leaf = o["x"]+side*(o["w"]/2+.62)
                wall.box("iron", o["x"]+side*.62, .21, 3.32, o["w"]+1.3, .05, .08)
                for j in range(6):
                    wall.box("doorgreen", leaf-.52+j*.21, .2, 1.62, .2, .05, 3.1)
                for z in (.35, 1.6, 2.9):
                    wall.box("iron", leaf, .235, z, 1.2, .025, .09)
                wall.g.collider(wall.point(leaf, .2, 1.6), (1.26, .1, 3.2), wall.yaw)
            else:
                wall.sash(o["x"], sill, o["w"], tall, 5, 4, "girder", panes, seed*31+f*7+k, arch=arch)
        for i in range(n+1):
            x = (i-n/2)*step
            x += (.27 if i == 0 else -.27 if i == n else 0)*(1 if long else 0)
            wall.box(brick, x, .06, h/2, .54, .13, h)
            wall.box("cement", x, .075, .24, .62, .17, .48)
        full = w+.02 if long else d
        for z, t, k in ((h-.123, .24, .15), (h-.42, .12, .09), (sill-.34, .12, .06)):
            if z > 2:
                wall.box("darkbrick", 0, k/2, z, full, k, t)
        # Stepped brick teeth under the eaves.
        m = round(full/.44)
        for i in range(m):
            wall.box("darkbrick", (i+.5)*full/m-full/2, .06, h-.62, .2, .12, .26)
        wall.bar("iron", (full/2-.75, .16, .1), (full/2-.75, .16, h-.1), .06, 8)
    gable_ends(g, brick, w, d, h, rise)
    for s, wall in ((-1, walls[2]), (1, walls[3])):
        for k, (r, mat) in enumerate(((.62, "darkbrick"), (.46, "black"))):
            g.cyl(mat, (s*(w/2-.02), 0, h+rise*.42), (s*(w/2+.05+k*.012), 0, h+rise*.42), r, 24)
        for a in range(3):
            c, q = cos(a*pi/3)*.45, sin(a*pi/3)*.45
            g.beam("windowwhite", (s*(w/2+.07), -c, h+rise*.42-q), (s*(w/2+.07), c, h+rise*.42+q), .05)
    if text:
        wall = walls[0]
        size = .5
        wall.box("limewash", 0, .165, h-.95, len(text)*size*.95+.6, .06, .82)
        letters(wall, text, 0, h-1.2, size, "tarred", d=.195, depth=.025)

    g.asset(name+"_Floor", bundle=name)
    g.block("setts", (0, 0, -.02), (w-.02, d-.02, .16))
    for f, wall in enumerate(walls[:2]):
        for i in doors[f]:
            x = (i-(bays-1)/2)*pitch
            wall.box("cement", x, .3, .03, 2.8, .7, .08)

    g.asset(name+"_Roof", bundle=name)
    faces = gable_roof(g, w, d, h, rise, roof, .45, .2, .14)
    slope = rise/(d/2)
    for i in range(bays+1):
        x = (i-bays/2)*pitch*.965
        g.box("girder", (x, 0, h-.1), (.14, d-.1, .2))
        for s in (-1, 1):
            g.beam("girder", (x, s*(d/2-.15), h-.02), (x, 0, h+rise-.16), .12)
            g.beam("girder", (x, s*d*.25, h), (x, s*d*.25, h+rise*.46), .08)
            g.beam("girder", (x, s*d*.25, h), (x, 0, h+rise-.25), .07)
    for s in (-1, 1):
        for t in (.25, .6):
            y = s*d/2*(1-t)
            g.box("tarred", (0, y, h+rise*t-.06), (w-.3, .12, .16))
    if vent:
        z = h+rise+.05
        g.box("girder", (0, 0, z+.35), (w*.55, 1.1, .75))
        for s in (-1, 1):
            for k in range(5):
                g.box("corrugated", (0, s*.57, z+.13+k*.13), (w*.55-.2, .05, .05))
        g.box("iron", (0, 0, z+.76), (w*.55+.3, 1.5, .08))

    g.asset(name+"_Snow", bundle=name)
    roof_snow(g, faces, .26, .7, seed)
    for f, wall in enumerate(walls):
        n = bays if f < 2 else max(1, round(d/pitch))
        open_at = doors[f] if f < 2 else side_doors[f-2] if side_doors else ()
        drift(g, wall, [(i-(n-1)/2)*wall.length/n for i in open_at], seed+f)
    if vent:
        g.cap((0, 0, h+rise+.85), (w*.55+.3, 1.5), depth=.24, seed=seed)
    return walls


def engine_house(g):
    walls = hall(g, "EngineHouse", 12, 9, 6.2, 4, ((1,), ()), seed=5, side_doors=((), (1,)), text="MIJN NOORD")
    # Slots for the two ropes sit in a steel plate high on the front.
    g.asset("EngineHouse_Winder", bundle="EngineHouse")
    y = 1.6
    for x in (-2.9, 2.9):
        g.block("cement", (x, y, .75), (.8, 2.6, 1.4))
        g.box("iron", (x, y, 1.62), (.6, .8, .5))
    g.cyl("railhead", (-3.5, y, 1.72), (3.9, y, 1.72), .14, 14)
    for x in (-1.25, 1.25):
        g.cyl("iron", (x-.95, y, 1.72), (x+.95, y, 1.72), 1.12, 32)
        for k in range(15):
            g.cyl("wire", (x-.84+k*.12, y, 1.72), (x-.74+k*.12, y, 1.72), 1.17, 24)
        for s in (-1, 1):
            g.cyl("girder_red", (x+s*1., y, 1.72), (x+s*1.08, y, 1.72), 1.5, 32)
    g.collider((0, y, 1.55), (4.8, 2.6, 2.9))
    g.block("girder", (4.3, y, .85), (1.1, 1.5, 1.5))
    g.cyl("girder", (4.3, y-.6, 1.6), (4.3, y+.6, 1.6), .62, 18)
    g.block("tarred", (0, -1.4, .5), (1.6, .7, .9))
    for i in range(4):
        g.beam("railhead", (-.55+i*.36, -1.4, .95), (-.55+i*.36, -1.55, 1.5), .035)
        g.ball("girder_red", (-.55+i*.36, -1.55, 1.52), (.05, .05, .05), 8)
    g.cyl("iron", (0, -1.05, .95), (0, -1.05, 2), .06, 8)
    g.cyl("cream", (0, -1.17, 2.2), (0, -1.05, 2.2), .42, 24)
    g.cyl("iron", (0, -1.1, 2.2), (0, -1.02, 2.2), .46, 24)
    g.beam("tarred", (0, -1.18, 2.2), (.22, -1.18, 2.42), .03)


def chimney(g):
    g.asset("Chimney", "Landmarks")
    g.block("darkbrick", (0, 0, 1.6), (3.5, 3.5, 3.2))
    g.box("cement", (0, 0, 3.24), (3.8, 3.8, .16))
    g.cap((0, 0, 3.32), (3.8, 3.8), depth=.2, seed=4)
    g.box("iron", (0, -1.77, .75), (.9, .08, 1.1))
    n = 28
    profile = [(1.42-.021*i, 3.3+i*1.3) for i in range(19)]
    s = g.materials["redbrick"][2]
    g.solid_flag(True)
    for (r, a), (q, b) in zip(profile, profile[1:]):
        band = "darkbrick" if a > 21 and a < 24 else "redbrick"
        for i in range(n):
            t, u = tau*i/n, tau*(i+1)/n
            k = 2.8*pi/n/s*1.0
            g.face(band, ((r*cos(t), r*sin(t), a), (r*cos(u), r*sin(u), a), (q*cos(u), q*sin(u), b), (q*cos(t), q*sin(t), b)),
                   ((i*k, a/s), ((i+1)*k, a/s), ((i+1)*k, b/s), (i*k, b/s)))
    g.solid_flag(False)
    top, r = profile[-1][1], profile[-1][0]
    g.lathe("darkbrick", (0, 0, top-1.1), [(r+.03, 0), (r+.2, .35), (r+.2, .8), (r+.08, .95), (r+.08, 1.3)], n)
    g.cyl("black", (0, 0, top+.2), (0, 0, top+.215), r-.12, n)
    for i in range(7):
        z = 5+i*3
        g.cyl("iron", (0, 0, z), (0, 0, z+.1), 1.42-.021*(z-3.3)/1.3+.03, n)
    for i in range(62):
        z = 3.6+i*.37
        r = 1.42-.021*(z-3.3)/1.3
        g.tube("iron", [(-.2, -r, z), (-.2, -r-.16, z), (.2, -r-.16, z), (.2, -r, z)], .014, 4)
    g.collider((0, 0, 9), (2.5, 2.5, 11.6))


def lamp_house(g):
    hall(g, "LampHouse", 9, 6, 3.7, 3, ((0,), (2,)), rise=1.6, brick="palebrick", seed=11, side_doors=((), ()), arch=0,
         tall=1.35, sill=1.2, text=None, vent=False, panes=.85)
    g.asset("LampHouse_Racks", bundle="LampHouse")
    r = Random(4)
    for x, y, yaw in ((-.3, 2.35, 0), (2.3, 2.35, 0), (3.9, -.6, 90), (.9, 0, 0)):
        g.block("doorgreen", (x, y, 1.05), (2.2, .32, 2.05), yaw)
        for row in range(5):
            for i in range(8):
                u, z = -.95+i*.27, .3+row*.38
                for s in ((-1, 1) if (x, y) == (.9, 0) else (-1,) if yaw == 0 else (1,)):
                    dx, dy = (u, s*.24) if yaw == 0 else (-s*.24, u)
                    if r.random() < .72:
                        lamp(g, x+dx, y+dy, z)
                    if i == 0:
                        g.box("planks", (x, y, z-.02) if yaw == 0 else (x, y, z-.02), (2.24, .72, .03), yaw)
    g.block("planks", (-2.4, -.6, .5), (.7, 2.6, 1))
    g.box("wood", (-2.4, -.6, 1.02), (.85, 2.75, .06))


def lamp(g, x, y, z):
    g.cyl("railhead", (x, y, z), (x, y, z+.1), .042, 8)
    g.cyl("cream", (x, y, z+.1), (x, y, z+.17), .034, 8)
    g.cyl("iron", (x, y, z+.17), (x, y, z+.24), .042, 8, .02)


def shaft_house(g):
    """Timber hall between the feet of the tower, open to the front and back."""
    g.asset("ShaftHouse", "Mine buildings")
    w, h = 4.5, 4.3
    for sx in (-1, 1):
        for y in (-w/2, 0, w/2):
            g.block("sleeper", (sx*w/2, y, h/2), (.24, .24, h))
        g.collider((sx*w/2, 0, h/2), (.16, w, h))
        for i in range(18):
            g.box(("planks", "planks", "tarred")[i % 7 % 3], (sx*(w/2+.08), -w/2+.125+i*.25, h/2), (.05, .235, h-.06*(i % 3)))
        g.box("tarred", (sx*(w/2-.02), 0, 1.3), (.1, w, .16))
    for y in (-w/2, w/2):
        g.block("sleeper", (0, y, h-.15), (w+.3, .26, .3))
        for s in (-1, 1):
            g.beam("sleeper", (s*(w/2-.1), y, h-1.2), (s*(w/2-1), y, h-.25), .16)
        g.box("planks", (0, y, h+.3), (w+.2, .07, .7))
    faces = gable_roof(g, w+.1, w+.1, h+.1, 1.0, "corrugated", .3, .15, .06)
    # The tower stands around it, so the snow on this roof stays thin.
    roof_snow(g, faces, .13, .5, 19)
    g.box("iron", (0, 0, .03), (w-.3, w-.2, .06))
    g.collider((0, 0, .02), (w, w, .08))
    # Shaft mouths, one closed by gates and one with the cage at the bank.
    for s in (-1, 1):
        x = s*.65
        for y in (-.72, .72):
            for z in (.2, .75, 1.3, 1.85):
                g.box("girder_red", (x, y, z), (1.1, .05, .06))
            for i in range(6):
                g.box("girder_red", (x-.52+i*.208, y, 1.02), (.04, .04, 1.7))
        g.collider((x, 0, 1.1), (1.2, 1.5, 2.2))
        g.box("black", (x, 0, .065), (1.05, 1.3, .02))
    g.asset("ShaftCage", "Mine buildings")
    for x in (-.5, .5):
        for y in (-.62, .62):
            g.box("iron", (x, y, 1.25), (.09, .09, 2.5))
    g.box("iron", (0, 0, .06), (1.1, 1.34, .12))
    g.box("iron", (0, 0, 2.5), (1.16, 1.4, .1))
    for x in (-.52, .52):
        for k in range(12):
            g.box("girder", (x*.98, -.55+k*.1, 1.1), (.02, .025, 2))
        g.box("girder", (x*.97, 0, 1.2), (.05, 1.3, .1))
    g.beam("iron", (-.5, 0, 2.5), (0, 0, 3.2), .06)
    g.beam("iron", (.5, 0, 2.5), (0, 0, 3.2), .06)
    g.cyl("iron", (0, 0, 3.15), (0, 0, 3.7), .03, 6)
    g.collider((0, 0, 1.25), (1.14, 1.36, 2.5))


def cladding(g, x0, x1, y, z0, z1, axis, seed, mats=("planks", "planks", "tarred", "silt")):
    r = Random(seed)
    n = round((x1-x0)/.24)
    for i in range(n):
        u = x0+(i+.5)*(x1-x0)/n
        size = ((x1-x0)/n-.012, .05, z1-z0-r.uniform(0, .07))
        g.box(r.choice(mats), (u, y, (z0+z1)/2) if axis == "x" else (y, u, (z0+z1)/2),
              size if axis == "x" else (size[1], size[0], size[2]))


def sorting_hall(g):
    """Timber sorting floor on concrete legs. A track and the players pass underneath."""
    w, d, z, h = 14, 8, 4.5, 4.1
    g.asset("SortingHall_Legs", "Mine buildings", "SortingHall")
    for i in range(4):
        x = (i-1.5)*4.3
        for s in (-1, 1):
            g.block("cement", (x, s*3.55, z/2), (.6, .6, z))
            g.prism("cement", [(x-.3, s*3.25, z-1.1), (x-.3, s*3.25, z), (x-.3, s*2.2, z)], (.6, 0, 0))
        g.block("cement", (x, 0, z-.25), (.5, d-.4, .5))
    g.block("cement", (0, 0, z+.1), (w, d, .2))
    for s in (-1, 1):
        g.box("girder", (0, s*(d/2-.06), z+.1), (w+.1, .16, .34))
        for x in (-2.15, 2.15):
            # Loading chutes above the track in the middle.
            y = s*1.1
            g.prism("corrugated", [(x-.75, y-.55, z), (x+.75, y-.55, z), (x+.75, y+.55, z), (x-.75, y+.55, z)], (0, 0, -.35))
            g.lathe("corrugated", (x, y, z-1.05), [(.36, 0), (.4, .1), (.78, .72)], 4)
            g.beam("girder_red", (x+.5, y, z-.95), (x+1.1, y, z-1.25), .06)
    g.asset("SortingHall_Upper", bundle="SortingHall")
    z += .2
    g.collider((0, 0, z+h/2), (w, d, h))
    for s in (-1, 1):
        cladding(g, -w/2, w/2, s*(d/2), z, z+h, "x", 3+s)
        cladding(g, -d/2, d/2, s*(w/2), z, z+h, "y", 8+s)
    g.box("tarred", (0, 0, z+h/2), (w-.08, d-.08, h))
    for s, axis in ((-1, (1, 0)), (1, (-1, 0))):
        wall = Facade(g, (0, s*(d/2+.03)), axis, w)
        for i in range(5):
            x = (i-2)*2.65
            wall.box("black", x, .005, z+2.3, 1.72, .06, 1.33)
            wall.box("glow" if (i, s) in ((1, -1), (3, -1), (2, 1)) else "dustyglass", x, .035, z+2.3, 1.65, .02, 1.25)
            wall.sash(x, z+1.62, 1.75, 1.36, 3, 4, "windowwhite", 0, d=.063, block=False, seed=1)
            wall.box("windowwhite", x, .08, z+1.58, 1.95, .16, .07)
            g.cap(wall.point(x, .08, z+1.62), (1.9, .14), depth=.06, seed=i, over=0, step=.15)
        for x in (-w/2+.08, -3.97, 0, 3.97, w/2-.08):
            wall.box("sleeper", x, .045, z+h/2, .18, .1, h)
        for q in (z+.12, z+h-.12):
            wall.box("sleeper", 0, .05, q, w, .11, .2)
        for i in range(4):
            a = -w/2+.2+i*3.5+(.3 if i in (1, 2) else 0)
            wall.bar("sleeper", (a, .05, z+.2), (a+1, .05, z+1.45), .06, 4)
    board = Facade(g, (0, -d/2-.06), (1, 0), w)
    board.box("tarred", 0, .07, z+.86, 4.6, .05, .68)
    letters(board, "KOLEN", 0, z+.64, .44, "enamel", d=.096, depth=.02)
    gable_ends(g, "planks", w+.05, d+.05, z+h, 2.1, .2)
    faces = gable_roof(g, w, d, z+h, 2.1, "corrugated", .4, .3, .07)
    g.current["boxes"] = g.current["boxes"][:1]+[((0, 0, z+h+1), (w, d*.55, 2), 0)]
    g.asset("SortingHall_Snow", bundle="SortingHall")
    roof_snow(g, faces, .25, .6, 23)
    for i in range(4):
        for s in (-1, 1):
            g.mound("snow", .8, .7, .28, i*3+s, at=((i-1.5)*4.3, s*3.6), step=.2, boxes=False)


RUN, RISE = 8., 2.4


def conveyors(g):
    """Covered conveyor bridge. Each 8 m piece climbs 2.4 m, so pieces chain end to end."""
    g.asset("ConveyorBridge", "Mine buildings")

    def p(x, y, z):
        return x, y, z+x*RISE/RUN
    w, h = 1.05, 2.15
    for s in (-1, 1):
        g.prism("corrugated", [p(0, s*w, .2), p(RUN, s*w, .2), p(RUN, s*w, h), p(0, s*w, h)], (0, -s*.05, 0))
        for z in (.12, h-.02):
            g.beam("girder", p(0, s*(w+.02), z), p(RUN, s*(w+.02), z), .14, .2)
        for i in range(9):
            g.beam("girder", p(i, s*(w+.03), .1), p(i, s*(w+.03), h), .07)
        for i in range(8):
            a, b = (.15, h-.1) if i % 2 else (h-.1, .15)
            g.beam("girder", p(i, s*(w+.05), a), p(i+1, s*(w+.05), b), .06)
        for i in (1, 3, 5):
            g.prism("dustyglass", [p(i+.2, s*(w+.01), 1.15), p(i+1.4, s*(w+.01), 1.15), p(i+1.4, s*(w+.01), 1.75), p(i+.2, s*(w+.01), 1.75)], (0, s*.015, 0))
    g.prism("planks", [p(0, -w, .1), p(RUN, -w, .1), p(RUN, w, .1), p(0, w, .1)], (0, 0, .1))
    for s in (-1, 1):
        q = [p(0, s*(w+.18), h-.02), p(RUN, s*(w+.18), h-.02), p(RUN, 0, h+.42), p(0, 0, h+.42)]
        g.prism("corrugated", q if s < 0 else q[::-1], (0, 0, .06))
        up = [(a, b, c+.065) for a, b, c in q]
        g.blanket(*up, .17, 30+s, .12)
    g.prism("black", [p(.02, -w+.05, .22), p(.02, w-.05, .22), p(.02, w-.05, h-.05), p(.02, 0, h+.35), p(.02, -w+.05, h-.05)], (.01, 0, .003))
    for i in range(8):
        x = i+.5
        g.collider(p(x, 0, h/2+.15), (1.04, 2*w+.1, h+.5))
    for name, z in (("ConveyorTrestleLow", 2.4), ("ConveyorTrestleHigh", 4.8)):
        # The top meets the underside of a joint between two pieces.
        g.asset(name, "Mine buildings")
        for s in (-1, 1):
            a, b = (0, s*(1+z*.13), .3), (0, s*.95, z)
            g.block("cement", (0, a[1], .15), (.7, .7, .36))
            g.cap((0, a[1], .33), (.7, .7), depth=.1, seed=3+s)
            g.beam("girder", a, b, .2)
            for i in range(round(z/.8)):
                c = lerp(a, b, (i+.5)/round(z/.8))
                g.collider(c, (.3, .36, z/round(z/.8)))
        n = round(z/2.4)*1+1
        lattice(g, (0, -(1+z*.13), .3), (0, -.95, z), (0, 1+z*.13, .3), (0, .95, z), n, w=.08)
        g.beam("girder", (0, -1.15, z+.02), (0, 1.15, z+.02), .2, .16)

    g.asset("ConveyorLow", "Mine buildings")
    # Open belt at chest height, 6 m long, for cover.
    for s in (-1, 1):
        g.box("girder", (0, s*.52, .86), (6, .1, .22))
        for x in (-2.7, -.9, .9, 2.7):
            g.box("girder", (x, s*.52, .4), (.1, .08, .8))
        for i in range(3):
            g.beam("girder", (-2.7+i*1.8, s*.52, .1), (-.9+i*1.8, s*.52, .74), .05)
    for i in range(13):
        x = -2.85+i*.475
        g.cyl("railhead", (x, -.46, .9), (x, .46, .9), .055, 8)
    g.box("rubber", (0, 0, .97), (6.1, .84, .025))
    g.box("rubber", (0, 0, .7), (6.1, .84, .02))
    for x in (-3.02, 3.02):
        g.cyl("rubber", (x, -.42, .835), (x, .42, .835), .145, 16)
        g.cyl("iron", (x, -.6, .835), (x, .6, .835), .05, 8)
    ripple = Ripple(5, .7)
    g.field("anthracite", -2.8, 2.6, -.38, .38, lambda x, y: .98+.24*(1-(y/.38)**2)*(1+.4*ripple(x, y))*min(1, (2.75-abs(x))*1.5), 26, 6, .96)
    g.collider((0, 0, .55), (6.3, 1.15, 1.1))
    g.blanket((-3, -.6, .975), (3, -.6, .975), (3, -.44, .975), (-3, -.44, .975), .05, 4, step=.12)


def coal_bunker(g):
    """Concrete bunker on legs. A cart track fits underneath."""
    g.asset("CoalBunker", "Mine buildings")
    w, z, h = 5.2, 3.1, 3.4
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.block("cement", (sx*2.25, sy*2.25, z/2), (.62, .62, z-.02))
    for s in (-1, 1):
        g.block("cement", (0, s*(w/2-.13), z+h/2), (w-.01, .26, h-.02))
        g.block("cement", (s*(w/2-.13), 0, z+h/2), (.26, w-.52, h))
        for t in (.12, h-.16):
            g.box("cement", (0, s*(w/2+.05), z+t), (w+.24, .14, .3))
            g.box("cement", (s*(w/2+.05), 0, z+t), (.14, w-.04, .3))
        for x in (-1.7, 0, 1.7):
            g.box("cement", (x, s*w/2, z+h/2), (.24, .18, h-.7))
            g.box("cement", (s*w/2, x, z+h/2), (.18, .24, h-.7))
    g.prism("cement", [(-w/2, -w/2, z), (w/2, -w/2, z), (w/2, w/2, z), (-w/2, w/2, z)], (0, 0, .2))
    g.lathe("corrugated", (0, 0, z-.75), [(.42, 0), (.45, .12), (1.3, .75)], 4)
    g.beam("girder_red", (.4, 0, z-.6), (1.4, 0, z-.95), .07)
    q = Ripple(8, 1.6)
    g.field("anthracite", -2.35, 2.35, -2.35, 2.35, lambda x, y: z+h-.75+1.3*(1-min(1, (x*x+y*y)/8.5))+.12*q(x, y), 16, 16, z+.3)
    g.collider((0, 0, z+h-.6), (4.7, 4.7, 1.2))
    for s in (-1, 1):
        g.cap((0, s*(w/2-.1), z+h), (w+.2, .4), depth=.13, seed=s+2)
        g.cap((s*(w/2-.1), 0, z+h), (.4, w-.8), depth=.13, seed=s+5)
    wall = Facade(g, (0, -w/2-.09), (1, 0), w)
    letters(wall, "3", .85, z+1.05, 1.1, "enamel", d=0, depth=.015)
    for i in range(18):
        z0 = .5+i*.35
        g.tube("iron", [(w/2+.02, -1.05, z0), (w/2+.22, -1.05, z0), (w/2+.22, -.65, z0), (w/2+.02, -.65, z0)], .015, 4)


def build(g):
    winding_tower(g)
    engine_house(g)
    lamp_house(g)
    shaft_house(g)
    sorting_hall(g)
    conveyors(g)
    coal_bunker(g)
    chimney(g)

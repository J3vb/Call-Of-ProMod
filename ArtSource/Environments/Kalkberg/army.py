"""Wartime camp gear: drums, crates, sandbags, tents and trucks. No unit or maker marks."""
from math import cos, pi, sin, tau
from random import Random

from hillside import pillow, rope
from shape import beam, lathe

DRUM = [(.24, .02), (.285, .02), (.3, 0), (.3, .03), (.285, .04), (.285, .28), (.3, .295), (.285, .31), (.285, .58), (.3, .595), (.285, .61), (.285, .85), (.3, .86), (.3, .89), (.285, .885), (.28, .86), (.05, .86)]


def drum(g, x, y, z=0, mat="army_sand", lying=None, seed=1, dent=0):
    from mathutils import Matrix
    r = Random(seed); m = Matrix.Rotation(r.uniform(0, 6), 3, "Z")
    if lying is not None: m = Matrix.Rotation(lying, 3, "Z")@Matrix.Rotation(pi/2, 3, "Y")@m
    lathe(g, mat, DRUM, (x, y, z), 28, m)
    from mathutils import Vector
    at = lambda *p: tuple(Vector((x, y, z))+m@Vector(p))
    g.cyl("rust", at(.17, 0, .855), at(.17, 0, .885), .035, 10); g.cyl("rust", at(-.18, .05, .855), at(-.18, .05, .875), .02, 8)
    for _ in range(9):
        a, h, w, t = r.uniform(0, tau), r.choice((.05, .32, .63, .8)), r.uniform(.03, .14), r.uniform(.01, .05); q = .2865
        g.face("rust", [at(q*cos(b), q*sin(b), v) for b, v in ((a, h), (a+w, h+.01), (a+w*.8, h+t), (a+w*.2, h+t*.7))])


def fuel_drum(g): g.asset("FuelDrum"); drum(g, 0, 0); g.collider((0, 0, .445), (.58, .58, .89))
def fuel_drum_green(g): g.asset("FuelDrumGreen"); drum(g, 0, 0, 0, "army_green", None, 4); g.collider((0, 0, .445), (.58, .58, .89))


def drum_stack(g):
    """Fuel dump: standing drums, two lying across the top, and one rolled away."""
    g.asset("DrumStack")
    for i, (x, y) in enumerate(((-.92, -.3), (-.31, -.32), (.3, -.29), (-.9, .32), (-.29, .31), (.33, .33))): drum(g, x, y, 0, "army_green" if i in (1, 5) else "army_sand", None, 10+i)
    for i, y in enumerate((-.3, .31)): drum(g, -.98+i*.12, y, 1.19, ("army_sand", "army_green")[i], .04-.1*i, 20+i)
    drum(g, 1.15, -.55, .3, "army_sand", 1.1, 25); g.collider((-.3, 0, .45), (1.86, 1.24, .9)); g.collider((-.45, 0, 1.18), (.95, 1.2, .58)); g.collider((1.35, -.15, .3), (.6, .9, .6), 0)
    for x in (-.35, .1): beam(g, "wood", (x, -.7, .91), (x+.03, .7, .91), .09, .035)


def tin(g, x, y, z, yaw=0, mat="army_sand", seed=1):
    """Square fuel tin with pressed sides, cap and wire handle."""
    r = Random(seed); u, v = cos(yaw), sin(yaw); P = lambda a, b, c: (x+a*u-b*v, y+a*v+b*u, z+c); d = yaw*360/tau
    g.box(mat, P(0, 0, .175), (.235, .235, .35), d)
    for c in (.006, .344): g.box(mat, P(0, 0, c), (.248, .248, .014), d)
    for s in (-1, 1):
        for t in (-1, 1): beam(g, mat, P(s*.119, t*.085, .05), P(s*.119, -t*.085, .3), .012, .012); beam(g, mat, P(t*.085, s*.119, .05), P(-t*.085, s*.119, .3), .012, .012)
        g.box("rust", P(s*.1205, r.uniform(-.05, .05), r.uniform(.04, .12)), (.003, .1, .05), d)
    g.cyl("wire", P(.07, .07, .35), P(.07, .07, .385), .027, 10); g.tube("wire", [P(-.08, -.03, .35), P(-.06, -.03, .4), P(.02, -.03, .4), P(.04, -.03, .35)], .006, 5)


def fuel_tins(g):
    g.asset("FuelTins"); r = Random(31); g.collider((0, 0, .36), (1.05, .8, .72))
    for i in range(12): tin(g, -.38+(i % 4)*.255, -.26+(i//4)*.255, 0, r.uniform(-.05, .05), "army_green" if i in (2, 7) else "army_sand", i)
    for i, (x, y) in enumerate(((-.38, -.24), (-.12, -.23), (-.1, .03), (.14, .02), (-.36, .05))): tin(g, x, y, .353, r.uniform(-.14, .14), "army_sand", 40+i)
    tin(g, .78, -.25, 0, .6, "army_sand", 50)


def crate(g, x, y, z, size, yaw=0, mat="army_green", mark=1, opened=False):
    """Boarded ammunition box with battens, rope handles and plain stencil bars."""
    w, d, h = size; u, v = cos(yaw), sin(yaw); P = lambda a, b, c: (x+a*u-b*v, y+a*v+b*u, z+c); deg = yaw*360/tau
    n = max(2, round(h/.13))
    for i in range(n):
        q = h/n; c = (i+.5)*q
        for s in (-1, 1): g.box(mat, P(0, s*(d/2-.012), c), (w, .024, q-.008), deg); g.box(mat, P(s*(w/2-.012), 0, c), (.024, d-.05, q-.008), deg)
    g.box(mat, P(0, 0, .015), (w-.04, d-.04, .03), deg)
    if not opened:
        for i in range(3): g.box(mat, P(0, (i-1)*d/3, h+.012), (w+.02, d/3-.008, .024), deg)
        for s in (-1, 1): g.box("wood_dark", P(s*w*.32, 0, h+.034), (.06, d+.01, .02), deg)
    for s in (-1, 1):
        for t in (-1, 1): g.box("wood_dark", P(t*w*.32, s*(d/2+.009), h/2), (.06, .02, h), deg)
        g.box("wood_dark", P(s*(w/2+.012), 0, h*.72), (.024, d*.8, .055), deg)
        g.tube("sacking", [P(s*(w/2+.02), -.11, h*.7), P(s*(w/2+.055), -.07, h*.56), P(s*(w/2+.055), .07, h*.56), P(s*(w/2+.02), .11, h*.7)], .012, 6)
        g.box("metal", P(s*w*.2, -d/2-.02, h-.04), (.045, .012, .08), deg)
        for k in range(4): g.box("paper", P(-.12+k*.07, s*(d/2+.0025), h*(.42+.14*(k % 2))), ((.05, .03, .05, .04)[(k+mark) % 4], .003, .022), deg)


def ammo_crate(g): g.asset("AmmoCrate"); crate(g, 0, 0, 0, (.95, .46, .38)); g.collider((0, 0, .21), (.98, .48, .42))


def ammo_stack(g):
    """Four closed boxes and an open one with shells packed in it."""
    g.asset("AmmoStack"); s = (.95, .46, .38); r = Random(7)
    crate(g, -.5, .1, 0, s, .03); crate(g, .52, .12, 0, s, -.04, "wood"); crate(g, -.44, .1, .42, s, -.09, "wood", 2); crate(g, .46, .1, .42, s, .12); crate(g, -.1, .12, .84, s, .06)
    x, y = .15, -.62; crate(g, x, y, 0, (.95, .5, .36), .28, "army_green", 3, True); u, v = cos(.28), sin(.28)
    for i in range(7):
        for k in range(2):
            a, b = -.36+i*.12, -.09+k*.18; c = (x+a*u-b*v, y+a*v+b*u, .04)
            if (i, k) != (4, 1): lathe(g, "brass", [(.04, 0), (.043, .01), (.04, .02), (.04, .2), (.03, .23), (.029, .26)], c, 14); lathe(g, "wire", [(.03, .25), (.028, .31), (.014, .36), (.004, .375)], c, 12)
    beam(g, "army_green", (-.62, -.72, .02), (-.3, -.38, .3), .42, .024); g.collider((0, .1, .4), (2, .5, .8)); g.collider((-.1, .12, 1.03), (.95, .48, .4)); g.collider((.15, -.62, .19), (1, .72, .38))


def bag(g, r, x, y, z, yaw): pillow(g, r.choice(("sandbag", "sandbag", "sandbag_pale")), (x, y, z+.085), (.62*r.uniform(.94, 1.05), .34, .2), yaw+r.uniform(-.09, .09), r.randrange(9999), 18, 7, .66, .008)


def sandbag_wall(g):
    """Straight breastwork, 3 m long and 1.1 m high."""
    g.asset("SandbagWall"); r = Random(61); g.collider((0, 0, .34), (3.05, .66, .68)); g.collider((0, 0, .88), (2.95, .36, .42))
    for row in range(7):
        n = 5; o = .3*(row % 2)
        for i in range(n):
            x = -1.2+i*.6+(o-.15)*.9
            for y in ((-.16, .16) if row < 4 else (0,)): bag(g, r, max(-1.24, min(1.24, x)), y, row*.155, 0)


def sandbag_nest(g):
    """Curved position, open at the back, with a firing gap."""
    g.asset("SandbagNest"); r = Random(62); R = 1.75
    for row in range(7):
        n = 13
        for i in range(n):
            a = pi+(i+.5*(row % 2)+.1)*1.16*pi/n-.08*pi
            if row > 4 and abs(a-1.5*pi) < .24: continue
            for q in ((R-.17, R+.17) if row < 3 else (R,)): bag(g, r, q*cos(a), q*sin(a), row*.155, a+pi/2)
    for i in range(9):
        a = pi*(.95+i*1.12/8); gap = abs(a-1.5*pi) < .2; g.collider((R*cos(a), R*sin(a), .4 if gap else .54), (.62, .75, .8 if gap else 1.08), a*360/tau+90)


def cloth(g, mat, grid, thick=.012):
    """Sheet with an inside, from rows of points."""
    for a, b in zip(grid, grid[1:]):
        for i in range(len(a)-1):
            q = [a[i], a[i+1], b[i+1], b[i]]; g.face(mat, q); g.face(mat, [(x, y, z-thick) for x, y, z in q][::-1])


def tent(g, name, L, W, H, wall, mat, seed):
    """Ridge tent with sagging canvas, side walls, open front flaps, poles and guys."""
    r = Random(seed); g.asset(name); n, m = 26, 9
    def roof(s):
        rows = []
        for j in range(m+1):
            t = j/m; row = []
            for i in range(n+1):
                u = i/n; y = -L/2+L*u; bays = abs(sin(u*pi*3)); row.append((s*(t*W/2+.1*max(0, t-.93)*10*.35), y, H-(H-wall)*t-.09*sin(pi*t)*(.55+.45*bays)-.07*bays*(1-t)+.012*sin(u*23+t*9)))
            rows.append(row)
        return rows
    for s in (-1, 1):
        rows = roof(s); cloth(g, mat, rows); edge = rows[-1]
        cloth(g, mat, [[(x-s*(.035)+s*.03*sin(i*1.9+k), y, (wall+.05)*(1-k/4)+(-.03 if k == 4 else 0)) for i, (x, y, _) in enumerate(edge)] for k in range(5)])
        for i in range(0, n+1, 5 if L < 4 else 4):
            x, y, z = edge[i]; rope(g, [(x, y, z), (x+s*.62, y+r.uniform(-.05, .05), .05)], .009); beam(g, "wood_dark", (x+s*.6, y, .16), (x+s*.68, y, -.1), .035, .035, (0, 1, 0))
    for e in (-1, 1):
        y = e*(L/2-.02); g.cyl("wood", (0, y, -.1), (0, y, H+.12), .04, 8); g.collider((0, y, H/2), (.1, .1, H))
        rope(g, [(0, y, H+.06), (0, y+e*1.3, .04)], .011); beam(g, "wood_dark", (0, y+e*1.26, .18), (0, y+e*1.36, -.12), .04, .04, (1, 0, 0))
        for s in (-1, 1):
            half = W/2; k = 10
            if e > 0: cols = [[(s*half*q/k*1.012, y-.03+.02*sin(q*2.1+t), (wall+(H-wall)*(1-q/k)-.01)*(1-t/5)) for q in range(k+1)] for t in range(6)]
            else:  # The front flaps are tied back into folds.
                cols = [[(s*half*(1-(1-q/k)*(.3+.42*(t/5-.45)**2*2+(.5 if t == 0 else .15*max(0, 1-t*.5)))), y-.07*sin(q*2.6)*min(1, t), (wall+(H-wall)*(1-(1-(1-q/k)*(.3+.42*(t/5-.45)**2*2+(.5 if t == 0 else .15*max(0, 1-t*.5)))))-.05)*(1-t/5)) for q in range(k+1)] for t in range(6)]
            cloth(g, mat, cols)
    g.cyl("wood", (0, -L/2-.1, H-.03), (0, L/2+.1, H-.03), .035, 8)
    for s in (-1, 1): g.collider((s*(W/2-.02), 0, wall/2), (.08, L, wall)); g.collider((s*W*.36, 0, wall+(H-wall)*.24), (W*.22, L, .1)); g.collider((s*W*.15, 0, wall+(H-wall)*.66), (W*.24, L, .1))
    g.collider((0, L/2-.02, H*.42), (W-.1, .06, H*.84))


def tent_large(g):
    """Mess tent, 6 by 4.4 m, tall enough to walk in."""
    tent(g, "TentLarge", 6, 4.4, 3, 1.35, "canvas", 71)
    for x in (-1.45, 1.45): beam(g, "wood", (x, -1.6, .72), (x, 1.8, .72), .7, .04); g.collider((x, .1, .37), (.72, 3.4, .74)); [beam(g, "wood_dark", (x+s*.25, y, 0), (x+s*.25, y, .71), .06, .06, (1, 0, 0)) for s in (-1, 1) for y in (-1.4, .1, 1.6)]


def tent_small(g):
    """Two-man tent with bedrolls."""
    tent(g, "TentSmall", 2.6, 2.1, 1.65, .35, "canvas_dark", 72)
    for x in (-.48, .48): pillow(g, "army_green", (x, .15, .06), (.62, 1.8, .12), 0, 5, 16, 6, .5); g.cyl("sacking", (x-.27, .98, .14), (x+.27, .98, .14), .11, 12)


def net(g):
    """Camouflage net over four poles. Players and shots pass beneath it."""
    g.asset("CamoNet"); r = Random(81); n = 22; w, d = 7, 6
    def z(i, j):
        u, v = i/n, j/n; peak = sum(max(0, 1-((u-a)**2+(v-b)**2)**.5*2.1)**1.7 for a, b in ((.16, .16), (.84, .18), (.15, .85), (.85, .83)))
        return 1.95+peak*1.15+.05*sin(i*1.7+j)-.5*max(0, abs(u-.5)*2-.86)*7*.5-.5*max(0, abs(v-.5)*2-.86)*7*.5
    P = lambda i, j: ((i/n-.5)*w+.04*sin(j*1.3), (j/n-.5)*d+.04*sin(i*1.1), z(i, j))
    for i in range(n+1): g.tube("sacking", [P(i, j) for j in range(n+1)], .009, 3); g.tube("sacking", [P(j, i) for j in range(n+1)], .009, 3)
    for i in range(n):
        for j in range(n):
            for _ in range(r.choice((1, 2, 2, 3))):
                a, b = i+r.random()*.7, j+r.random()*.7; q = lambda s, t: (lambda p: (p[0], p[1], p[2]+r.uniform(-.05, .03)))(tuple((1-s)*(1-t)*A+s*(1-t)*B+s*t*C+(1-s)*t*D for A, B, C, D in zip(P(i, j), P(i+1, j), P(i+1, j+1), P(i, j+1))))
                s, t, k, l = r.uniform(0, .45), r.uniform(0, .45), r.uniform(.35, .6), r.uniform(.2, .5); g.face(r.choice(("canvas", "canvas_dark", "sandbag", "army_green")), [q(s, t), q(s+k, t), q(s+k, t+l), q(s, t+l)])
    for a, b in ((.16, .16), (.84, .18), (.15, .85), (.85, .83)):
        x, y = (a-.5)*w, (b-.5)*d; g.cyl("wood", (x, y, -.1), (x, y, z(a*n, b*n)+.04), .045, 8); g.collider((x, y, 1.4), (.1, .1, 2.8)); g.cyl("wood_dark", (x, y, z(a*n, b*n)-.02), (x, y, z(a*n, b*n)+.02), .17, 12)
    for i, j, u, v in ((0, 0, -1, -1), (n, 0, 1, -1), (0, n, -1, 1), (n, n, 1, 1)): p = P(i, j); rope(g, [p, (p[0]+u*.8, p[1]+v*.8, .05)], .011); beam(g, "wood_dark", (p[0]+u*.78, p[1]+v*.78, .2), (p[0]+u*.84, p[1]+v*.84, -.1), .04, .04, (0, 1, 0))


def wire_hedge(g):
    """Portable barbed-wire frame, 3 m long."""
    g.asset("WireHedge"); r = Random(91); g.cyl("wood_dark", (-1.6, 0, .62), (1.6, 0, .62), .05, 8); g.collider((0, 0, .55), (3.1, .8, 1.1)); tips = []
    for x in (-1.4, 0, 1.4):
        for a in (.72, pi-.72): g.cyl("wood", (x-.05, -.78*cos(a), .62-.7*sin(a)), (x+.05, .78*cos(a), .62+.66*sin(a)), .042, 8)
        tips.append([(x, .74*cos(k*pi/2+pi/4), .62+.6*sin(k*pi/2+pi/4)) for k in range(4)])
    def strand(a, b, sag):
        pts = [tuple(p+(q-p)*t+(0, 0, -sag*4*t*(1-t))[k] for k, (p, q) in enumerate(zip(a, b))) for t in (i/10 for i in range(11))]; g.tube("rust", pts, .006, 4)
        for p in pts[1:-1]:
            for _ in range(2): v = [r.uniform(-1, 1) for _ in range(3)]; m = sum(q*q for q in v)**.5/.035; g.cyl("rust", tuple(c-q/m for c, q in zip(p, v)), tuple(c+q/m for c, q in zip(p, v)), .003, 3)
    for A, B in zip(tips, tips[1:]):
        for k in range(4): strand(A[k], B[k], .05); strand(A[k], B[(k+1) % 4], .02)


def radio_post(g):
    """Folding table with field radio, map, lantern and stool."""
    g.asset("RadioPost"); r = Random(95); g.collider((0, 0, .4), (1.5, .8, .8)); g.collider((-.35, .1, 1), (.62, .36, .42)); g.collider((.1, -.85, .23), (.36, .36, .46))
    for i in range(5): beam(g, "wood", (-.75, -.32+i*.16, .78), (.75, -.32+i*.16, .78), .152, .03)
    for x in (-.6, .6): beam(g, "wood_dark", (x, -.36, 0), (x, .3, .76), .05, .04, (1, 0, 0)); beam(g, "wood_dark", (x+.05, .36, 0), (x+.05, -.3, .76), .05, .04, (1, 0, 0))
    g.box("army_green", (-.35, .1, .99), (.6, .33, .38)); g.box("wire", (-.35, -.072, .99), (.54, .012, .33))
    for x, z, q in ((-.54, 1.06, .055), (-.36, 1.06, .055), (-.17, 1.07, .035), (-.55, .92, .025), (-.45, .92, .025), (-.35, .92, .025), (-.17, .95, .035)): g.cyl("paper" if q > .05 else "metal", (x, -.076, z), (x, -.09, z), q, 18); g.cyl("wire", (x, -.09, z), (x, -.108, z), q*.35, 10)
    for x in (-.63, -.07): g.box("metal", (x, -.03, 1.1), (.012, .03, .12))
    g.tube("wire", [(-.1, .15, 1.18), (-.1, .15, 1.24)], .02, 8); g.cyl("metal", (-.1, .15, 1.2), (-.05, .2, 2.3), .008, 5, .003)
    g.tube("wire", [(-.2, -.08, .88), (-.1, -.2, .81), (.06, -.22, .805), (.1, -.14, .82)], .007, 5); beam(g, "wire", (.06, -.18, .82), (.24, -.1, .82), .045, .035)
    m = [(.1, -.36), (.66, -.3), (.62, .1), (.08, .06)]; g.closed([("paper", [(x, y, .803) for x, y in m]), ("paper", [(x, y, .797) for x, y in m][::-1])]+[("paper", ((*m[i-1], .797), (*m[i], .797), (*m[i], .803), (*m[i-1], .803))) for i in range(4)])
    for i in range(7): beam(g, ("rust", "army_green", "blue")[i % 3], (.16+i*.06, -.28+.05*(i % 3), .805), (.24+i*.055, .02-.07*(i % 2), .805), .005, .002)
    g.cyl("rust", (.6, .24, .8), (.6, .24, .86), .07, 14); g.cyl("dustyglass", (.6, .24, .86), (.6, .24, .99), .045, 14, .035); g.cyl("rust", (.6, .24, .99), (.6, .24, 1.04), .05, 14, .02); g.tube("wire", [(.53, .24, .86), (.525, .24, 1.06), (.6, .24, 1.13), (.675, .24, 1.06), (.67, .24, .86)], .005, 5)
    g.cyl("wood", (.1, -.85, .42), (.1, -.85, .46), .18, 18)
    for k in range(3): a = k*tau/3+.4; g.cyl("wood_dark", (.1+.1*cos(a), -.85+.1*sin(a), .42), (.1+.19*cos(a), -.85+.19*sin(a), 0), .02, 7)


MODELS = dict(FuelDrum=fuel_drum, FuelDrumGreen=fuel_drum_green, DrumStack=drum_stack, FuelTins=fuel_tins, AmmoCrate=ammo_crate, AmmoStack=ammo_stack, SandbagWall=sandbag_wall, SandbagNest=sandbag_nest,
              TentLarge=tent_large, TentSmall=tent_small, CamoNet=net, WireHedge=wire_hedge, RadioPost=radio_post)

"""Zandstad: a loose set of our own desert town assets, made with the wall, window and material tools of our Crash.
Metres, pivot on the ground, front faces -Y. Every model is called Zandstad_<Name>."""
import random
import sys
from math import cos, sin, tau, pi
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/"Crash"), str(HERE.parent/"Wawa")]
import geometry, district, architecture, blocks

SET = "Zandstad_"


def solid(g, mat, c, s, yaw=0): g.box(mat, c, s, yaw); g.collider(c, s, yaw)


def batter(g, mat, x, y, w, d, z0, z1, lean=.16):
    """A mud wall block that gets narrower towards the top."""
    a = [(x+i*w/2, y+j*d/2, z0) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b = [(x+i*(w/2-lean), y+j*(d/2-lean), z1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    g.face(mat, b)
    for i in range(4): k = (i+1) % 4; g.face(mat, (a[i], a[k], b[k], b[i]))
    g.collider((x, y, (z0+z1)/2), (w-lean, d-lean, z1-z0))


def walls(g, w, d, x=0, y=0):
    out = [architecture.Wall(g, (x, y-d/2), (1, 0)), architecture.Wall(g, (x, y+d/2), (-1, 0)), architecture.Wall(g, (x-w/2, y), (0, -1)), architecture.Wall(g, (x+w/2, y), (0, 1))]
    for f, n in zip(out, (w, w, d, d)): f.width = n
    return out


def beams(g, w, d, z, x=0, y=0, step=.75, out=.42):
    """Round roof beams that stick out of the front and back."""
    n = int((w-.8)/step)
    for i in range(n+1):
        u = x+(i-n/2)*step; r = .065+.012*((i*7) % 3)
        for s in (-1, 1): g.cyl("wood_dark", (u, y+s*(d/2-.3), z), (u, y+s*(d/2+out-.07*((i*5) % 3)), z), r, 9)


def rim(g, mat, w, d, z, h=.55, t=.3, x=0, y=0):
    """Hand-made parapet: a wavy top edge with worn corners."""
    r = random.Random(w*31+d)
    for s in (-1, 1):
        for L, horiz in ((w, True), (d-2*t, False)):
            n = max(3, round(L/1.1))
            for i in range(n):
                u = -L/2+(i+.5)*L/n; k = h*r.uniform(.8, 1.06)
                c, q = ((x+u, y+s*(d/2-t/2), z+k/2), (L/n, t, k)) if horiz else ((x+s*(w/2-t/2), y+u, z+k/2), (t, L/n, k))
                g.box(mat, c, q)
        g.collider((x, y+s*(d/2-t/2), z+h/2), (w, t, h)); g.collider((x+s*(w/2-t/2), y, z+h/2), (t, d, h))


def curve(o, spring, rise, n=16):
    """Pointed arch, left to right."""
    return [(-o/2+o*i/n, spring+rise*(1-abs(2*i/n-1)**1.75)**.8) for i in range(n+1)]


def arched(g, mat, L, H, t, o, spring, rise, trim="chalk", x=0, y=0):
    """A wall of length L with a pointed arch cut through it."""
    p = curve(o, spring, rise)
    for s in (-1, 1): solid(g, mat, (x+s*(L+o)/4, y, H/2), ((L-o)/2, t, H))
    for (a, za), (b, zb) in zip(p, p[1:]):
        for s in (-1, 1):
            q = [(x+a, y+s*t/2, za), (x+b, y+s*t/2, zb), (x+b, y+s*t/2, H), (x+a, y+s*t/2, H)]; g.face(mat, q if s < 0 else q[::-1])
            e = 1.13; m = [(x+a, y+s*(t/2+.05), za), (x+b, y+s*(t/2+.05), zb), (x+b*e, y+s*(t/2+.05), zb+.17), (x+a*e, y+s*(t/2+.05), za+.17)]; g.face(trim, m if s < 0 else m[::-1])
        g.face(mat, [(x+a, y+t/2, za), (x+b, y+t/2, zb), (x+b, y-t/2, zb), (x+a, y-t/2, za)]); g.face(mat, [(x+a, y-t/2, H), (x+b, y-t/2, H), (x+b, y+t/2, H), (x+a, y+t/2, H)])
    for i in range(0, 16, 2): a, b = p[i][0], p[i+2][0]; z = min(p[i][1], p[i+2][1]); g.collider((x+(a+b)/2, y, (z+H)/2), (b-a, t, H-z))


def start(g, name, group): g.group = group; g.asset(SET+name)


def house_small(g):
    start(g, "HuisKoepel", "Huizen"); batter(g, "mud", 0, 0, 6.4, 5.4, 0, 3.3); batter(g, "mud_dark", 0, 0, 6.6, 5.6, 0, .45, .05)
    rim(g, "mud", 6.05, 5.05, 3.3, .42); g.cyl("mud", (0, 0, 3.3), (0, 0, 3.75), 2.05, 28, 1.95)
    g.ball("mud_light", (0, 0, 3.7), (1.93, 1.93, 1.35), 28); g.cyl("wood_dark", (0, 0, 4.95), (0, 0, 5.6), .04, 6); g.collider((0, 0, 4.1), (3, 3, 1.6))
    f, b, l, r = walls(g, 6.3, 5.3); f.door(-1.2, 0, "teal"); f.window(1.45, 1.1, .95, 1.05, "bars"); r.window(.2, 1.2, .9, 1, "shut"); l.window(0, 1.2, .9, 1, "boards"); beams(g, 6.2, 5.3, 2.95)
    for w, x, z, k in ((f, 2.5, .8, 1), (r, -1.6, 1.9, 5), (l, 1.5, .9, 8), (b, .6, 1.4, 11)): w.erosion(x, z, 1.3, .9, k, True)


def house_terrace(g):
    start(g, "HuisTerras", "Huizen"); batter(g, "mud_light", 0, 0, 8.4, 7, 0, 3.4); batter(g, "mud_light", 1.7, 0, 4.7, 6.7, 3.4, 6.5, .1); batter(g, "mud_dark", 0, 0, 8.6, 7.2, 0, .45, .05)
    rim(g, "mud_light", 4.5, 6.5, 6.5, .5, .28, 1.7)
    for s in (-1, 1): solid(g, "mud_light", (-2.35, s*3.2, 3.85), (3.35, .28, .9))
    solid(g, "mud_light", (-3.92, -1.5, 3.85), (.28, 3.15, .9)); solid(g, "mud_light", (-3.92, 2.75, 3.85), (.28, .65, .9))
    for i in range(17): h = 3.4*(i+1)/17; y = .1-(16.5-i)*.25; solid(g, "mud", (-4.75, y, h/2), (1.15, .25, h)); g.box("chalk", (-4.75, y, h), (1.17, .26, .05))
    solid(g, "mud", (-4.75, 1.25, 1.7), (1.15, 2.3, 3.4))
    f, b, l, r = walls(g, 8.3, 6.9); f.door(-2, 0, "wood"); f.window(.6, 1.1, 1.1, 1.2, "shut"); f.window(2.8, 1.1, 1.1, 1.2, "half"); b.window(-1.6, 1.1, 1.1, 1.2, "bars"); b.door(1.8, 0, "teal"); r.window(1.4, 1.1, 1.1, 1.2, "boards")
    u = walls(g, 4.62, 6.62, 1.7); u[0].window(0, 4.4, 2, 1.35, "open", "ochre"); u[1].window(0, 4.4, 1.1, 1.3, "shut"); u[2].door(1.2, 3.4, "sea_paint"); u[3].window(-1, 4.4, 1.1, 1.3, "shut"); u[3].window(1.4, 4.4, 1.1, 1.3, "half")
    beams(g, 8.2, 6.9, 3.05); beams(g, 4.5, 6.6, 6.15, 1.7); g.box("wood", (-1.9, 1.2, 5.75), (2.9, 3.4, .05))
    for x, y in ((-3.2, -.4), (-3.2, 2.8)): g.cyl("wood_dark", (x, y, 3.4), (x, y, 5.75), .06, 8)
    for i in range(12): g.cyl("dry_leaf", (-3.3+i*.26, -.6, 5.8), (-3.3+i*.26, 3, 5.8), .05, 6)
    f.erosion(3.6, 2.4, 1.2, 1.4, 3, True); r.erosion(-1.7, 1.1, 1.9, 1.1, 4, True); b.erosion(3.2, .9, 1.2, 1, 9, True)


def house_open(g):
    """The house to enter. Walls, floor and roof are separate models with one shared pivot."""
    start(g, "HuisOpen_Muren", "Huizen"); w, d, t, H = 8, 6, .35, 3.2
    def run(axis, at, cuts, L):
        def put(a, b, z0, z1):
            if b-a > .01 and z1-z0 > .01: solid(g, "mud", ((a+b)/2, at, (z0+z1)/2) if axis == "x" else (at, (a+b)/2, (z0+z1)/2), (b-a, t, z1-z0) if axis == "x" else (t, b-a, z1-z0))
        c = -L/2
        for u, k, lo, hi in cuts:
            put(c, u-k/2, 0, H); put(u-k/2, u+k/2, 0, lo); put(u-k/2, u+k/2, hi, H); c = u+k/2
            m, q = ((u, at, hi+.09), (k+.5, t+.12, .18)) if axis == "x" else ((at, u, hi+.09), (t+.12, k+.5, .18)); g.box("wood_dark", m, q)
            if lo: m, q = ((u, at, lo), (k+.2, t+.16, .08)) if axis == "x" else ((at, u, lo), (t+.16, k+.2, .08)); g.box("wood", m, q)
        put(c, L/2, 0, H)
    run("x", -d/2+t/2, [(-1.8, 1.3, 0, 2.3), (1.6, 1.3, 1, 2.2)], w); run("x", d/2-t/2, [(-2, 1.1, 1, 2.1), (2.2, 1.3, 0, 2.3)], w)
    run("y", -w/2+t/2, [(0, 1.1, 1, 2.1)], d-2*t); run("y", w/2-t/2, [(.4, 1.1, 1, 2.1)], d-2*t)
    f, b, l, r = walls(g, w, d); f.erosion(3.1, .8, 1.3, 1, 2, True); f.erosion(-3.3, 2.5, .9, .7, 3); r.erosion(-1.6, 1.4, 1.5, 1.6, 6, True); l.erosion(1.7, .7, 1.3, .8, 7, True)
    start(g, "HuisOpen_Vloer", "Huizen"); solid(g, "cement", (0, 0, .02), (w-2*t, d-2*t, .12))
    for i in range(5): g.box(("red", "cream", "blue", "cream", "red")[i], (1.2, -.8+i*.4, .09), (2.6, .4, .02))
    start(g, "HuisOpen_Dak", "Huizen"); solid(g, "mud_light", (0, 0, H+.12), (w, d, .24)); rim(g, "mud", w, d, H+.24, .5); beams(g, w, d, H-.1)
    for i in range(10): g.cyl("wood_dark", (-3.4+i*.755, -d/2+t, H-.1), (-3.4+i*.755, d/2-t, H-.1), .075, 8)


def wind_tower(g):
    start(g, "Windtoren", "Huizen"); batter(g, "mud", 0, 0, 4, 4, 0, 5.6, .3); batter(g, "mud_dark", 0, 0, 4.2, 4.2, 0, .5, .05)
    solid(g, "mud_light", (0, 0, 5.75), (3.7, 3.7, .3)); solid(g, "black", (0, 0, 7.3), (2.7, 2.7, 2.8)); solid(g, "mud_light", (0, 0, 8.85), (3.6, 3.6, .3)); g.box("mud", (0, 0, 9.15), (3.1, 3.1, .3))
    for a in range(4):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][a]
        for i in range(6): u = -1.45+i*.58; g.box("mud_light", (c*u-s*1.5, s*u+c*1.5, 7.3), (.2, .34, 2.8), a*90)
        g.box("mud_light", (-s*1.5, c*1.5, 7.25), (3.2, .26, .16), a*90)
    f, b, l, r = walls(g, 3.7, 3.7); f.door(0, 0, "wood"); f.window(0, 3.3, .7, .9, "bars"); r.window(0, 3.2, .7, .9, "shut"); beams(g, 3.5, 3.5, 5.3); beams(g, 3.2, 3.3, 8.6)
    l.erosion(.4, 1.3, 1.4, 1.2, 4, True); r.erosion(-.9, 1, 1.1, 1, 5, True)


def arches(g):
    start(g, "BoogPoort", "Bogen")
    for y in (-1.6, 1.6): arched(g, "mud_light", 6.4, 5, .5, 3.4, 2, 1.65, "sea_paint", 0, y)
    for s in (-1, 1): solid(g, "mud_light", (s*2.95, 0, 2.5), (.5, 2.7, 5)); solid(g, "mud_light", (s*2.95, 0, 5.3), (.5, 3.7, .6))
    solid(g, "mud", (0, 0, 4.9), (5.4, 2.7, .2)); solid(g, "mud_light", (0, -1.6, 5.3), (5.4, .5, .6)); solid(g, "mud_light", (0, 1.6, 5.3), (5.4, .5, .6))
    for i in range(8): g.cyl("wood_dark", (-1.55+i*.443, -1.3, 4.72), (-1.55+i*.443, 1.3, 4.72), .07, 8)
    for y in (-1.86, 1.86):
        for i in range(9): g.box("sea_paint" if i % 2 else "ochre", (-2.4+i*.6, y, 4.45), (.34, .04, .34), 0)
    start(g, "BoogMuur", "Bogen"); arched(g, "mud", 4, 3, .4, 1.6, 1.4, .85); g.box("chalk", (0, 0, 3.05), (4, .52, .1))
    start(g, "BoogRij", "Bogen")
    for i in range(3): arched(g, "mud_light", 3, 3.7, .45, 2.1, 1.5, 1.1, "ochre", (i-1)*3)
    for i in range(4): g.box("mud_dark", ((i-1.5)*3, 0, .25), (1.05, .6, .5))
    g.box("chalk", (0, 0, 3.75), (9, .6, .1))


def garden_walls(g):
    start(g, "Muur_4m", "Muren"); r = random.Random(6); solid(g, "mud", (0, 0, 1), (4, .36, 2)); g.box("mud_dark", (0, 0, .2), (4.02, .44, .4))
    for i in range(8): h = r.uniform(.1, .2); g.box("mud", (-1.75+i*.5, 0, 2+h/2), (.5, .4, h))
    for s in (-1, 1): architecture.Wall(g, (0, s*.18), (-s, 0)).erosion(.8*s, 1.1, 1.5, .8, 9+s, True)
    start(g, "Muur_Hoek", "Muren"); batter(g, "mud", 0, 0, .8, .8, 0, 2.5, .07); g.box("chalk", (0, 0, 2.54), (.84, .84, .09)); g.ball("mud_light", (0, 0, 2.6), (.3, .3, .32), 12)
    start(g, "Trap_2m", "Muren")
    for i in range(10): solid(g, "mud", (0, -1.35+i*.3, .1*(i+1)), (1.6, .3, .2*(i+1))); g.box("chalk", (0, -1.35+i*.3, .2*(i+1)), (1.62, .31, .045))


def stall(g, name, kind, cloth):
    start(g, name, "Markt"); r = random.Random(name); g.collider((0, 0, .5), (2.8, 1.3, 1))
    g.box("wood", (0, 0, .88), (2.8, 1.3, .07)); g.box("wood_dark", (0, .1, .4), (2.6, .95, .05))
    for x in (-1.3, 1.3): g.cyl("wood_dark", (x, -.6, 0), (x, -.6, 2.1), .05, 8); g.cyl("wood_dark", (x, .6, 0), (x, .6, 2.6), .05, 8)
    n = 10
    for i in range(n):
        a, b = -1.55+i*.31, -1.24+i*.31; q = lambda t: .16*sin(t*pi)
        for k in range(4):
            t, v = k/4, (k+1)/4; P = lambda x, t: (x, .75-1.75*t, 2.62-.62*t-q(t)); m = cloth if i % 2 else "cream"
            f = (P(a, v), P(b, v), P(b, t), P(a, t)); g.face(m, f); g.face(m, [(x, y, z-.012) for x, y, z in f][::-1])
    if kind == "fruit":
        for j, c in enumerate(("ochre", "red", "olive", "date")):
            x = -1.02+j*.68; g.box("wood_dark", (x, 0, .97), (.6, 1, .12))
            for _ in range(46): u, v = r.uniform(-.24, .24), r.uniform(-.44, .44); s = r.uniform(.05, .075); g.ball(c, (x+u, v, 1.06+.1*(1-abs(v)*2)*(1-abs(u)*3)), (s, s, s*.92), 6)
    if kind == "pots":
        for _ in range(13): jar(g, r.uniform(-1.2, 1.2), r.uniform(-.45, .45), r.uniform(.16, .3), .915, r.choice(("kiln_red", "clay", "sea_paint")))
    if kind == "spice":
        for i in range(12):
            x, y = -1.1+(i % 6)*.44, -.32+(i//6)*.6; g.cyl("cream", (x, y, .915), (x, y, 1.12), .17, 12, .19); g.cyl(("ochre", "red", "date", "sea_paint")[i*5 % 4], (x, y, 1.12), (x, y, 1.3), .18, 12, 0)


def jar(g, x, y, h, z=0, mat="clay"):
    """A turned pot from stacked rings."""
    shape = ((0, .28), (.12, .42), (.4, .56), (.62, .5), (.8, .27), (.9, .22), (1, .3))
    for (a, r), (b, q) in zip(shape, shape[1:]): g.cyl(mat, (x, y, z+a*h), (x, y, z+b*h), r*h*.72, 14, q*h*.72)
    g.cyl("black", (x, y, z+h), (x, y, z+h+.004), .22*h, 12)


def fountain(g):
    """Eight-sided basin with a star of tiles and a stepped spout column."""
    start(g, "Fontein", "Plein"); n = 8; P = lambda r, k, z: (r*cos((k+.5)*tau/n), r*sin((k+.5)*tau/n), z)
    g.cyl("cement", (0, 0, 0), (0, 0, .15), 2.75, 8)
    for k in range(n):
        q = [P(2.2, k, .15), P(2.2, k+1, .15), P(2.2, k+1, .75), P(2.2, k, .75)]; g.face("chalk", q)
        g.face("chalk", [P(1.8, k+1, .2), P(1.8, k, .2), P(1.8, k, .75), P(1.8, k+1, .75)]); g.face("cement", [P(2.32, k, .75), P(2.32, k+1, .75), P(2.32, k+1, .86), P(2.32, k, .86)]); g.face("cement", [P(1.7, k, .86), P(2.32, k, .86), P(2.32, k+1, .86), P(1.7, k+1, .86)])
        g.face("cement", [P(1.7, k+1, .75), P(1.7, k, .75), P(1.7, k, .86), P(1.7, k+1, .86)])
        a = (k+1)*tau/n; c, s = cos(a), sin(a); deg = a*360/tau
        for i in range(-3, 4): g.box(("sea_paint", "ochre")[i % 2], (2.045*c-i*.22*s, 2.045*s+i*.22*c, .45), (.03, .17, .3), deg)
        g.collider((2*c, 2*s, .43), (.55, 1.75, .86), deg)
    g.cyl("water", (0, 0, .5), (0, 0, .62), 1.84, 8); g.collider((0, 0, .9), (.8, .8, 1.8))
    for z, r, h in ((.2, .55, .9), (1.1, .4, .5), (1.6, .27, .5)): g.cyl("chalk", (0, 0, z), (0, 0, z+h), r, 8, r*.86); g.cyl("sea_paint", (0, 0, z+h-.08), (0, 0, z+h), r*1.12, 8)
    g.ball("ochre", (0, 0, 2.24), (.2, .2, .24), 12)
    for k in range(4): a = k*tau/4; g.tube("metal", [(.3*cos(a), .3*sin(a), 1.35), (.62*cos(a), .62*sin(a), 1.4), (.68*cos(a), .68*sin(a), 1.28)], .03, 8)


def well(g):
    start(g, "Waterput", "Plein"); r = random.Random(3); g.collider((0, 0, .45), (1.8, 1.8, .9))
    for row in range(4):
        for k in range(14): a = (k+.5*(row % 2))*tau/14; g.box(r.choice(("cement", "chalk", "mud_dark")), (.82*cos(a), .82*sin(a), .11+row*.215), (.3, .35, .205), a*360/tau)
    g.cyl("black", (0, 0, .3), (0, 0, .34), .7, 20)
    for s in (-1, 1): solid(g, "wood_dark", (s*1.08, 0, 1.15), (.14, .14, 2.3)); g.cyl("wood", (s*1.08, -.55, 0), (s*1.08, 0, 1.3), .05, 7)
    g.cyl("wood_dark", (-1.3, 0, 2.2), (1.3, 0, 2.2), .08, 10); g.cyl("wood", (-.25, 0, 2.2), (.25, 0, 2.2), .16, 12); g.cyl("cream", (.05, -.16, 2.2), (.05, -.16, 1.35), .015, 6); g.cyl("wood", (.05, -.16, 1.02), (.05, -.16, 1.35), .13, 12, .16)


def small(g):
    start(g, "Oven", "Plein"); g.cyl("mud_dark", (0, 0, 0), (0, 0, .35), 1.35, 20, 1.3); g.ball("mud", (0, 0, .35), (1.2, 1.2, 1.45), 24); g.cyl("mud_dark", (0, 0, 1.6), (0, 0, 2.1), .26, 14, .2); g.box("black", (0, -1.12, .72), (.62, .2, .62)); g.box("mud_dark", (0, -1.16, 1.1), (.95, .3, .16)); g.collider((0, 0, .9), (2, 2, 1.8))
    for s in (-1, 1): g.box("mud_dark", (s*.4, -1.16, .7), (.16, .3, .7))
    start(g, "Kruiken", "Spullen"); g.collider((0, 0, .4), (1.5, 1, .8))
    for x, y, h, m in ((-.45, .1, .95, "clay"), (.2, .22, .8, "kiln_red"), (.62, -.1, .55, "clay"), (-.05, -.3, .5, "kiln_red"), (-.7, -.32, .36, "sea_paint")): jar(g, x, y, h, 0, m)
    start(g, "Handkar", "Spullen"); solid(g, "wood", (0, 0, .72), (1.8, 1, .08)); g.cyl("wood_dark", (.2, -.62, .45), (.2, .62, .45), .04, 8)
    for s in (-1, 1):
        g.box("wood", (0, s*.48, .9), (1.8, .05, .3)); g.cyl("wood_dark", (-.85, s*.42, .7), (-1.75, s*.36, .82), .035, 7); g.box("wood_dark", (-.7, s*.4, .35), (.07, .07, .7))
        ring = [(.2+.43*cos(k*tau/16), s*.6, .45+.43*sin(k*tau/16)) for k in range(17)]; g.tube("wood_dark", ring, .045, 6)
        for k in range(8): g.cyl("wood", (.2, s*.6, .45), (.2+.42*cos(k*tau/8), s*.6, .45+.42*sin(k*tau/8)), .022, 5)
    for i, (x, y) in enumerate(((-.4, -.15), (.25, .15), (.5, -.2), (-.2, .22))): g.ball(("cream", "ochre")[i % 2], (x, y, 1), (.32, .24, .26), 12)
    start(g, "Tapijtrek", "Spullen"); g.collider((0, 0, .8), (2.6, .5, 1.6))
    for s in (-1, 1): g.cyl("wood_dark", (s*1.3, -.35, 0), (s*1.3, 0, 1.75), .04, 7); g.cyl("wood_dark", (s*1.3, .35, 0), (s*1.3, 0, 1.75), .04, 7)
    g.cyl("wood", (-1.45, 0, 1.75), (1.45, 0, 1.75), .045, 8)
    for i, (m, q) in enumerate((("red", "ochre"), ("blue", "cream"), ("ochre", "red"))):
        x = -.84+i*.84
        for s in (-1, 1):
            g.box(m, (x, s*.11, 1.12), (.76, .025, 1.3)); 
            for z in (.62, .8, 1.44): g.box(q, (x, s*.126, z), (.76, .012, .06))
            for k in range(3): g.box(q, (x-.22+k*.22, s*.126, 1.12), (.12, .012, .2))
        g.box(m, (x, 0, 1.785), (.76, .25, .025))
    start(g, "Schaduwdoek", "Spullen")
    for x, y, h in ((-2.4, -2, 2.7), (2.4, -2, 3.2), (2.4, 2, 2.7), (-2.4, 2, 3.2)): g.cyl("wood_dark", (x, y, 0), (x, y, h), .07, 9); g.collider((x, y, h/2), (.16, .16, h))
    n = 10; Z = lambda u, v: 2.95+(.25 if 1 else 0)*(2*u-1)*(1-2*v)*1.0-.35*sin(pi*u)*sin(pi*v)
    for i in range(n):
        for j in range(n):
            q = [(-2.4+4.8*a/n, -2+4*b/n, Z(a/n, b/n)) for a, b in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]; m = "sail"; g.face(m, q); g.face(m, [(x, y, z-.015) for x, y, z in q][::-1])


def build():
    g = geometry.Kit(); district.palette(g)
    for n, c, k, s in (("mud", "a08a6c", "plaster", 3), ("mud_light", "b7a588", "plaster", 3.5), ("mud_dark", "84715a", "plaster", 2.5), ("kiln_red", "93674f", "plaster", 2), ("date", "5b4232", "cloth", 1), ("water", "4f6f70", "glass", 2), ("sail", "bfae8c", "cloth", 1.6)): g.mat(n, "#"+c, k, s)
    house_small(g); house_terrace(g); house_open(g); wind_tower(g); arches(g); garden_walls(g)
    stall(g, "KraamFruit", "fruit", "red"); stall(g, "KraamPotten", "pots", "blue"); stall(g, "KraamKruiden", "spice", "ochre"); fountain(g); well(g); small(g)
    return g


# x, y, yaw of a small show scene.
SHOW = [("Fontein", 0, 0, 0), ("HuisTerras", 8.5, 9, 0), ("HuisKoepel", -9, 8.5, 0), ("BoogPoort", .2, 10.5, 0), ("Windtoren", -14.5, 3.4, 90), ("HuisOpen_Muren", -13, -4.5, 90), ("HuisOpen_Vloer", -13, -4.5, 90), ("HuisOpen_Dak", -13, -4.5, 90),
        ("KraamFruit", -5.4, 3.4, 20), ("KraamKruiden", 5.2, 3.2, -18), ("KraamPotten", 6.4, -1.4, -80), ("Waterput", -5.8, -3.4, 0), ("Kruiken", -8, 4.9, 0), ("Handkar", 2.9, -3.6, 28), ("Tapijtrek", 11, 4.3, 0), ("Oven", 14.6, 1.2, -40),
        ("Schaduwdoek", 9.6, -1.6, 10), ("Kruiken", 3.6, 5.3, 80), ("BoogRij", 16, -6.5, 90), ("Muur_4m", 15.4, 6.6, 0), ("Muur_Hoek", 13.2, 6.6, 0), ("HuisKoepel", 21, 11, 0), ("HuisTerras", -5.5, 18.5, 0), ("HuisTerras", 9, 19.5, 180), ("HuisKoepel", -18, 11.5, 90)]

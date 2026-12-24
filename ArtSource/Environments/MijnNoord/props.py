"""Cover, yard gear and walkways."""
from math import cos, pi, sin, tau
from random import Random

from kit import Facade, Ripple, lerp, letters
from rails import logs


def sandbags(g, name, path, rows, seed):
    """Rows of sacks along a path of (x, y, yaw) places."""
    g.asset(name, "Cover")
    r = Random(seed)
    for row in range(rows):
        for i, (x, y, yaw) in enumerate(path):
            if row % 2 and i == len(path)-1:
                continue
            if row % 2:
                nx, ny, nyaw = path[i+1]
                x, y, yaw = (x+nx)/2, (y+ny)/2, (yaw+nyaw)/2
            sack(g, x, y, .02+row*.165, yaw+r.uniform(-5, 5), r)
    top = .02+rows*.165
    for i, (x, y, yaw) in enumerate(path[:-1]):
        nx, ny, nyaw = path[i+1]
        if rows % 2 == 0 or i:
            g.cap(((x+nx)/2, (y+ny)/2, top-.045), (.48, .3), (yaw+nyaw)/2, .08, i+seed, 0, .1)


def sack(g, x, y, z, yaw, r):
    c, s = cos(yaw*pi/180), sin(yaw*pi/180)
    n, m = 12, 7
    l, w, h = .29, .185, .1
    ring = []
    for j in range(m):
        t = -1+2*j/(m-1)
        k = (1-abs(t)**4.5)**.5 if abs(t) < 1 else .18
        k = max(.2, k)
        ring.append([])
        for i in range(n):
            a = tau*i/n
            v = w*k*abs(cos(a))**.8*(1 if cos(a) > 0 else -1)
            q = h*k**.6*abs(sin(a))**.7*(1 if sin(a) > 0 else -1)*(1+.08*sin(t*5+x*7))
            u = t*l
            ring[-1].append((x+u*c-v*s, y+u*s+v*c, z+h*.85+q*.95))
    faces = [("sack", ring[0]), ("sack", ring[-1][::-1])]
    for a, b in zip(ring, ring[1:]):
        faces += [("sack", (a[i], a[i-1], b[i-1], b[i])) for i in range(n)]
    g.closed(faces)


def cover(g):
    sandbags(g, "Sandbags_3m", [(-1.3+i*.52, 0, 0) for i in range(6)], 6, 3)
    g.collider((0, 0, .5), (3.1, .38, 1))
    sandbags(g, "Sandbags_Curve", [(1.5*cos(a), 1.5*sin(a), a*180/pi+90) for a in (pi*(1.08+i*.12) for i in range(8))], 6, 4)
    for i in range(6):
        a = pi*(1.14+i*.144)
        g.collider((1.5*cos(a), 1.5*sin(a), .5), (.74, .38, 1), a*180/pi+90)
    for name, rx, ry, h, seed, count in (("CoalHeap_Small", 1.3, 1.1, .75, 3, 60), ("CoalHeap_Large", 3.1, 2.4, 1.9, 4, 110)):
        g.asset(name, "Cover")
        height = g.mound("anthracite", rx, ry, h, seed, .2, 1.05, max(.12, rx/15))
        g.lumps("anthracite", count, (rx*1.02, ry*1.02), (.04, .09+rx*.02), seed, lambda x, y: height(x, y)-.02)
        g.mound("snow", rx*.55, ry*.5, .16, seed+5, .3, step=rx/9, boxes=False, at=(-rx*.1, ry*.08))
        # Lift the snow on to the crown of the heap.
        lift_last(g, "snow", lambda x, y: max(0, height(x, y)))
    g.asset("PitProps_Stack", "Cover")
    r = Random(4)
    logs(g, 0, 0, .12, 2.6, 1.75, 5, r)
    for x in (-.8, .8):
        g.box("sleeper", (x, 0, .06), (.16, 2, .12))
        for s in (-1, 1):
            g.beam("sleeper", (x, s*.98, 0), (x, s*.98, 1.25), .1)
    g.collider((0, 0, .62), (2.6, 1.85, 1.24))
    g.asset("PitProps_Loose", "Cover")
    for i, (x, y, yaw) in enumerate(((0, -.3, .06), (.15, 0, -.1), (-.1, .3, .02), (0, -.12, .16))):
        z = .12 if i < 3 else .3
        a, b = (x-1.25*cos(yaw), y-1.25*sin(yaw), z), (x+1.25*cos(yaw), y+1.25*sin(yaw), z+.02)
        g.cyl("bark", a, b, .115, 10)
        for p, q in ((a, b), (b, a)):
            e = lerp(p, q, -.003)
            g.cyl("pine_end", e, lerp(p, q, -.0005), .1, 10)
    g.collider((0, 0, .18), (2.5, .85, .36))
    crate(g)
    drums(g)


def lift_last(g, mat, height):
    """Raise the vertices of one surface by a height function."""
    part = g.current
    slot = part["slots"].index(mat)
    ids = {v for f, s in zip(part["faces"], part["ids"]) if s == slot for v in f}
    for v in ids:
        x, y, z = part["verts"][v]
        part["verts"][v] = (x, y, z+height(x, y)-(0 if z > 0 else .05))
    g.index = {v: i for i, v in enumerate(part["verts"])}


def one_crate(g, x, y, z, w, d, h, yaw, mat="planks"):
    c, s = cos(yaw*pi/180), sin(yaw*pi/180)

    def box(m, u, v, q, size):
        g.box(m, (x+u*c-v*s, y+u*s+v*c, z+q), size, yaw)
    g.box("tarred", (x, y, z+h/2), (w-.05, d-.05, h-.04), yaw)
    n = max(3, round(h/.15))
    for i in range(n):
        q = (i+.5)*h/n
        for k in (-1, 1):
            box(mat, 0, k*(d/2-.012), q, (w-.01, .024, h/n-.012))
            box(mat, k*(w/2-.012), 0, q, (.024, d-.05, h/n-.012))
    m = max(3, round(d/.15))
    for i in range(m):
        box(mat, 0, -d/2+(i+.5)*d/m, h-.01, (w, d/m-.01, .024))
    for a in (-1, 1):
        for b in (-1, 1):
            box("wood", a*(w/2-.05), b*(d/2+.012), h/2, (.09, .024, h))
            box("wood", a*(w/2+.012), b*(d/2-.05), h/2, (.024, .09, h-.004))
    g.collider((x, y, z+h/2), (w+.04, d+.04, h), yaw)


def crate(g):
    g.asset("Crate", "Cover")
    one_crate(g, 0, 0, 0, 1.1, .8, .75, 0)
    g.cap((0, 0, .752), (1.1, .8), depth=.12, seed=2, over=0, step=.15)
    g.asset("Crate_Stack", "Cover")
    one_crate(g, -.6, 0, 0, 1.1, .9, .8, 2)
    one_crate(g, .62, .05, 0, 1.1, .9, .8, -5, "silt")
    one_crate(g, -.35, .02, .81, 1.1, .8, .62, 9)
    g.cap((-.35, .02, 1.432), (1.1, .8), 9, .13, 3, 0, .15)
    g.cap((.92, .03, .812), (.46, .88), -5, .1, 4, 0, .12)
    g.asset("PowderCrates", "Cover")
    # Explosives for the shaft. Red band, rope handles.
    for x, y, z, yaw in ((-.38, 0, 0, 0), (.38, .03, 0, 4), (-.3, -.02, .34, -3), (.42, 0, .34, 2), (.02, .02, .68, 8)):
        one_crate(g, x, y, z, .68, .42, .33, yaw, "wood")
        g.box("red", (x, y, z+.17), (.735, .475, .07), yaw)
    g.cap((.02, .02, 1.012), (.68, .42), 8, .09, 3, 0, .12)


def drum(g, x, y, z, mat, seed=0, snow=True):
    prof = [(.285, 0), (.285, .02), (.29, .27), (.305, .285), (.29, .3), (.29, .57), (.305, .585), (.29, .6), (.285, .86), (.295, .88)]
    g.lathe(mat, (x, y, z), prof, 20)
    if snow:
        g.lathe("snow", (x, y, z+.875), [(.275, 0), (.26, .06), (.18, .1), (.05, .115)], 14)
    g.collider((x, y, z+.44), (.52, .52, .88))


def drums(g):
    g.asset("OilDrum", "Cover")
    drum(g, 0, 0, 0, "fieldgrey")
    g.asset("OilDrum_Group", "Cover")
    drum(g, -.33, 0, 0, "fieldgrey")
    drum(g, .3, .12, 0, "rust")
    drum(g, 0, -.5, 0, "girder")
    g.cyl("rust", (.65, -.75, .29), (1.35, -1.2, .29), .29, 20)
    for t in (.33, .66):
        a = lerp((.65, -.75, .29), (1.35, -1.2, .29), t-.015)
        g.cyl("rust", a, lerp((.65, -.75, .29), (1.35, -1.2, .29), t+.015), .305, 20)
    g.collider((1, -.975, .29), (.84, .56, .58), -32.7)
    g.asset("Brazier", "Yard")
    # Burning coal in a pierced drum. The light is placed in the level.
    g.lathe("rust", (0, 0, .16), [(.24, 0), (.27, .05), (.29, .3), (.29, .6), (.3, .62)], 16)
    for i in range(16):
        for z in (.3, .47):
            a = tau*(i+.5)/16
            g.box("glow", (.283*cos(a), .283*sin(a), z), (.03, .05, .1), a*180/pi)
    for i in range(3):
        a = tau*i/3
        g.beam("iron", (.2*cos(a), .2*sin(a), .2), (.33*cos(a), .33*sin(a), 0), .04)
    g.cyl("anthracite", (0, 0, .7), (0, 0, .775), .27, 14)
    r = Random(4)
    for i in range(26):
        a, d = r.uniform(0, tau), r.random()**.5*.22
        s = r.uniform(.03, .06)
        g.ball("glow" if i % 2 else "anthracite", (d*cos(a), d*sin(a), .79), (s, s, s*.8), 6)
    g.collider((0, 0, .4), (.56, .56, .8))


def gear(g):
    g.asset("CableDrum", "Yard")
    for s in (-1, 1):
        g.cyl("planks", (0, s*.38, .75), (0, s*.46, .75), .75, 28)
        g.cyl("iron", (0, s*.46, .75), (0, s*.475, .75), .14, 14)
        for i in range(3):
            a = tau*i/6
            g.beam("silt", (.68*cos(a), s*.475, .75+.68*sin(a)), (-.68*cos(a), s*.475, .75-.68*sin(a)), .09, .03+.004*i)
    for k in range(9):
        g.cyl("wire", (0, -.37+k*.0825, .75), (0, -.295+k*.0825, .75), .55+.012*(k % 2), 24)
    g.cap((0, -.42, 1.47), (.5, .07), depth=.06, seed=2, step=.1)
    g.cap((0, .42, 1.47), (.5, .07), depth=.06, seed=3, step=.1)
    g.collider((0, 0, .75), (1.2, .95, 1.4))

    g.asset("HandCart", "Yard")
    for i in range(6):
        g.box("planks", (0, -.4+i*.16, .72), (1.7, .15, .04))
    for s in (-1, 1):
        for k in range(2):
            g.box("silt", (0, s*.5, .82+k*.17), (1.72, .035, .16))
            g.box("silt", (s*.86, 0, .82+k*.17), (.035, .96, .155))
        for x in (-.8, 0, .8):
            g.box("sleeper", (x, s*.53, .86), (.07, .05, .4))
        g.beam("sleeper", (.8, s*.36, .67), (2.15, s*.3, .9), .06)
        g.beam("sleeper", (-.8, s*.36, .67), (.82, s*.36, .67), .08)
        y = s*.66
        for i in range(24):
            a, b = tau*i/24, tau*(i+1)/24
            for r0, r1, mat, w in ((.43, .5, "wood", .06), (.5, .515, "iron", .065)):
                g.prism(mat, [(r0*cos(a), y-w/2, .52+r0*sin(a)), (r1*cos(a), y-w/2, .52+r1*sin(a)), (r1*cos(b), y-w/2, .52+r1*sin(b)), (r0*cos(b), y-w/2, .52+r0*sin(b))], (0, w, 0))
        for i in range(10):
            a = tau*i/10
            g.beam("wood", (.05*cos(a), y, .52+.05*sin(a)), (.44*cos(a), y, .52+.44*sin(a)), .04)
        g.cyl("iron", (0, y-.09, .52), (0, y+.09, .52), .075, 12)
    g.cyl("iron", (0, -.7, .52), (0, .7, .52), .03, 8)
    g.beam("sleeper", (2.1, -.32, .89), (2.1, .32, .89), .05)
    for s in (-1, 1):
        g.beam("sleeper", (1., s*.33, .7), (1.05, s*.33, .02), .05)
    q = Ripple(3, .5)
    g.field("anthracite", -.83, .83, -.47, .47, lambda x, y: .93+.2*(1-(x/.9)**2)*(1-(y/.55)**2)*(1+.4*q(x, y)), 12, 7, .75)
    g.collider((0, 0, .6), (1.75, 1.4, 1))
    g.collider((1.5, 0, .75), (1.3, .7, .3))

    g.asset("Sledge", "Yard")
    for s in (-1, 1):
        g.tube("wood", [(-.7, s*.24, .02), (.45, s*.24, .02), (.62, s*.24, .08), (.72, s*.24, .2), (.7, s*.24, .3)], .02, 6)
        for x in (-.5, 0, .45):
            g.box("wood", (x, s*.24, .13), (.035, .035, .22))
    for i in range(5):
        g.box("wood", (-.05, -.24+i*.12, .255), (1.25, .085, .022))
    g.tube("sack", [(.72, -.24, .2), (1.1, -.1, .03), (1.35, .1, .02), (1.1, .25, .03), (.72, .24, .2)], .01, 4)
    sack(g, -.2, 0, .27, 12, Random(1))
    g.collider((0, 0, .2), (1.4, .55, .4))

    g.asset("YardLamp", "Yard")
    # Timber post with an enamel shade. Put the light at 4.55 m, 1.0 m in front.
    g.cyl("sleeper", (0, 0, -.2), (0, 0, 5.4), .12, 10, .085)
    g.tube("iron", [(0, 0, 4.9), (0, -.5, 5.05), (0, -.95, 4.98), (0, -1., 4.8)], .022, 6)
    g.beam("iron", (0, -.05, 4.4), (0, -.55, 5.03), .025)
    g.lathe("doorgreen", (0, -1, 4.6), [(.3, 0), (.28, .03), (.12, .15), (.06, .22)], 18)
    g.lathe("cream", (0, -1, 4.595), [(.27, 0), (.1, .01)], 18)
    g.ball("glow", (0, -1, 4.57), (.07, .07, .09), 10)
    g.lathe("snow", (0, -1, 4.66), [(.22, 0), (.17, .09), (.06, .15)], 12)
    g.box("iron", (0, -.13, 1.5), (.2, .1, .3))
    g.collider((0, 0, 2.6), (.24, .24, 5.2))
    g.asset("TelegraphPole", "Yard")
    g.cyl("sleeper", (0, 0, -.2), (0, 0, 7.6), .15, 10, .1)
    for z in (6.6, 7.2):
        g.box("sleeper", (0, -.1, z), (1.9, .1, .12))
        g.cap((0, -.1, z+.06), (1.9, .1), depth=.06, seed=round(z), over=.01, step=.15)
        for x in (-.85, -.45, .45, .85):
            g.cyl("iron", (x, -.1, z+.05), (x, -.1, z+.16), .014, 5)
            g.lathe("cream", (x, -.1, z+.14), [(.045, 0), (.03, .04), (.045, .06), (.02, .12)], 9)
    for s in (-1, 1):
        g.beam("iron", (s*.62, -.12, 6.56), (0, -.1, 6), .03)
    g.collider((0, 0, 3.7), (.28, .28, 7.6))
    g.asset("WaterPump", "Yard")
    g.block("cement", (0, 0, .1), (.9, .9, .2))
    g.lathe("doorgreen", (0, 0, .2), [(.16, 0), (.16, .06), (.095, .1), (.085, .85), (.12, .88), (.12, .95), (.09, .98), (.1, 1.15), (.03, 1.25)], 14)
    g.tube("doorgreen", [(0, -.08, .95), (0, -.32, .95), (0, -.38, .85)], .035, 8)
    g.tube("iron", [(0, .02, 1.36), (0, .3, 1.3), (0, .48, .85)], .02, 6)
    g.cyl("iron", (0, 0, 1.2), (0, 0, 1.4), .025, 6)
    g.icicles((-.02, -.38, .84), (.02, -.38, .84), 5, .4, 2)
    g.lathe("rust", (0, -.4, .2), [(.13, 0), (.17, .28), (.18, .29)], 14)
    g.cap((.2, .25, .2), (.45, .35), depth=.1, seed=1, step=.1)
    g.collider((0, 0, .75), (.3, .4, 1.2))
    g.asset("Bench", "Yard")
    for s in (-1, 1):
        g.box("cement", (s*.65, 0, .21), (.12, .36, .42))
    for k in (-1, 1):
        g.box("wood", (0, k*.1, .45), (1.7, .18, .05))
    g.cap((0, 0, .475), (1.7, .38), depth=.12, seed=3, over=.0, step=.14)
    g.collider((0, 0, .24), (1.7, .4, .48))
    for name, text in (("Sign_Halt", "HALT"), ("Sign_Shaft", "SCHACHT 1")):
        g.asset(name, "Yard")
        n = len(text)
        w = n*.17+.2
        for s in (-1, 1):
            g.box("sleeper", (s*(w/2-.12), .04, .85), (.08, .06, 1.9))
        for k in range(2):
            g.box("limewash", (0, 0, 1.4+k*.21), (w, .03, .2))
        f = Facade(g, (0, -.015), (1, 0), w)
        letters(f, text, 0, 1.4, .2, "red" if n < 5 else "tarred", d=0, depth=.01)
        g.cap((0, .02, 1.8), (w-.08, .06), depth=.07, seed=n, over=.01, step=.1)
        g.collider((0, .02, 1), (w, .1, 1.9))
    g.asset("PipeStack", "Cover")
    # Concrete pipes, wide enough to crawl behind.
    for y, z in ((-.62, .6), (.62, .6), (0, 1.67)):
        ring(g, "cement", y, z, .6, .48, 2.4)
    g.blanket((-1.15, -.3, 2.2), (1.15, -.3, 2.2), (1.15, .3, 2.2), (-1.15, .3, 2.2), .16, 2, .06, .15)
    for s in (-1, 1):
        g.box("sleeper", (0, s*1.28, .1), (1.4, .2, .2))
    g.collider((0, 0, .6), (2.4, 2.4, 1.2))
    g.collider((0, 0, 1.7), (2.4, 1.1, 1.1))


def ring(g, mat, y, z, r1, r0, length, n=26):
    g.solid_flag(True)
    s = g.materials[mat][2]
    for i in range(n):
        a, b = tau*i/n, tau*(i+1)/n
        p = lambda t, r, x: (x, y+r*cos(t), z+r*sin(t))
        h = length/2
        u, v = a*r1/s, b*r1/s
        g.face(mat, (p(a, r1, -h), p(a, r1, h), p(b, r1, h), p(b, r1, -h))[::-1], [(-h/s, u), (h/s, u), (h/s, v), (-h/s, v)][::-1])
        g.face(mat, (p(b, r0, -h), p(b, r0, h), p(a, r0, h), p(a, r0, -h))[::-1])
        g.face(mat, (p(a, r0, h), p(b, r0, h), p(b, r1, h), p(a, r1, h))[::-1])
        g.face(mat, (p(a, r1, -h), p(b, r1, -h), p(b, r0, -h), p(a, r0, -h))[::-1])
    g.solid_flag(False)


def walkways(g):
    """Steel stairs and gantries at 3 m, to link roofs and floors."""
    g.asset("Gantry_4m", "Walkways")
    deck(g, 4)
    for x in (-1.85, 1.85):
        for s in (-1, 1):
            g.beam("girder", (x, s*.62, 0), (x, s*.62, 2.84), .12)
            g.collider((x, s*.62, 1.4), (.16, .16, 2.8))
            g.box("cement", (x, s*.62, .05), (.34, .34, .16))
        g.beam("girder", (x, -.62, .3), (x, .62, 2.6), .05)
        g.beam("girder", (x, .62, .3), (x, -.62, 2.6), .05)
    g.asset("Gantry_4m_NoLegs", "Walkways")
    deck(g, 4)
    g.asset("SteelStair_3m", "Walkways")
    # Climbs along +X from the ground to the 3 m deck.
    n, run = 16, 4.
    for s in (-1, 1):
        g.beam("girder", (-.05, s*.6, .02), (run, s*.6, 2.93), .06, .24)
        g.beam("girder", (0, s*.6, 1.15), (run, s*.6, 4.02), .045)
        g.beam("girder", (0, s*.6, .65), (run, s*.6, 3.52), .035)
        for i in range(5):
            t = i/4
            g.beam("girder", (.02+t*(run-.06), s*.6, .1+t*2.87), (.02+t*(run-.06), s*.6, 1.15+t*2.87), .045)
            if i < 4:
                g.collider(((t+.125)*run, s*.6, .95+(t+.125)*2.95), (run/4, .06, 1.7))
    for i in range(n):
        x, z = (i+.5)*run/n, (i+1)*3/n
        g.box("iron", (x, 0, z-.02), (run/n+.03, 1.14, .04))
        g.box("railhead", (x-run/n/2, 0, z-.005), (.025, 1.15, .037))
        g.collider((x, 0, z/2), (run/n, 1.16, z))
        if i % 3 == 0:
            g.cap((x, .32, z), (run/n, .42), depth=.05, seed=i, over=0, step=.12)


def deck(g, l):
    z = 3
    g.collider((0, 0, z-.08), (l, 1.3, .16))
    for s in (-1, 1):
        g.box("girder", (0, s*.62, z-.106), (l, .08, .2))
        for h in (.55, 1.05):
            g.box("girder", (0, s*.62, z+h), (l, .045, .045))
        g.box("girder", (0, s*.62, z+.07), (l, .02, .12))
        for i in range(5):
            g.box("girder", (-l/2+.03+i*(l-.06)/4, s*.62, z+.53), (.05, .05, 1.05))
        g.collider((0, s*.62, z+.55), (l, .07, 1.1))
        g.blanket((-l/2, s*.42-.16, z), (l/2, s*.42-.16, z), (l/2, s*.42+.16, z), (-l/2, s*.42+.16, z), .07, 3+s, step=.14)
    n = round(l/.2)
    for i in range(n):
        g.box("iron", (-l/2+(i+.5)*l/n, 0, z-.02), (l/n-.025, 1.2, .04))


def lorry(g):
    """Small two-axle works lorry with a coal bed, pre-war shapes of our own. Front is +X."""
    g.asset("Lorry", "Vehicles")
    for s in (-1, 1):
        g.box("iron", (0, s*.42, .72), (5.3, .1, .18))
    for x in (1.75, -1.45):
        g.cyl("iron", (x, -.8, .46), (x, .8, .46), .06, 8)
        for s in (-1, 1):
            for off in ((0,) if x > 0 else (-.13, .13)):
                g.lathe_y("rubber", (x, s*.86+off, .46), .46, .2)
            g.cyl("fieldgrey", (x, s*.86, .46), (x, s*(1.02 if x < 0 else 1.), .46), .25, 16)
            g.cyl("iron", (x, s*.9, .46), (x, s*1.06, .46), .09, 10)
            # Curved mudguards.
            n = 10
            for i in range(n):
                a, b = pi*(.06+.88*i/n), pi*(.06+.88*(i+1)/n)
                q = [(x+.6*cos(t), s*.68, .5+.58*sin(t)) for t in (a, b)]
                p = [(x+.64*cos(t), s*.68, .5+.62*sin(t)) for t in (b, a)]
                if x > 0:
                    g.prism("fieldgrey", q+p, (0, s*.4, 0))
    # Bonnet narrows towards the radiator.
    back = [(1.02, -.62, .82), (1.02, .62, .82), (1.02, .62, 1.35), (1.02, .42, 1.55), (1.02, -.42, 1.55), (1.02, -.62, 1.35)]
    front = [(2.45, -.4, .78), (2.45, .4, .78), (2.45, .4, 1.25), (2.45, .28, 1.42), (2.45, -.28, 1.42), (2.45, -.4, 1.25)]
    g.closed([("fieldgrey", back[::-1]), ("fieldgrey", front)]+[("fieldgrey", (back[i-1], back[i], front[i], front[i-1])) for i in range(6)])
    g.box("iron", (2.47, 0, 1.05), (.05, .7, .58))
    for i in range(9):
        g.box("railhead", (2.5, -.3+i*.075, 1.05), (.015, .018, .52))
    for s in (-1, 1):
        for i in range(7):
            g.beam("iron", (1.25+i*.12, s*(.605-i*.0185), 1.02), (1.25+i*.12, s*(.605-i*.0185), 1.27), .03, .03)
        g.cyl("iron", (2.2, s*.68, 1.2), (2.42, s*.68, 1.2), .1, 14, .15)
        g.cyl("cream", (2.42, s*.68, 1.2), (2.43, s*.68, 1.2), .135, 14)
        g.box("fieldgrey", (.75, s*.98, .68), (1.5, .3, .05))
        g.beam("fieldgrey", (1.2, s*.98, .68), (1.35, s*.88, .88), .04, .3)
    g.box("iron", (2.72, 0, .68), (.08, 1.8, .16))
    # Cab with a flat windscreen.
    g.box("fieldgrey", (.45, 0, 1.12), (1.2, 1.5, .8))
    g.box("fieldgrey", (.42, 0, 2.16), (1.32, 1.56, .08))
    for x in (-.12, 1.02):
        for s in (-1, 1):
            g.box("fieldgrey", (x, s*.71, 1.83), (.08, .08, .66))
    g.box("fieldgrey", (-.13, 0, 1.6), (.06, 1.4, .3))
    g.box("dustyglass", (1.03, 0, 1.83), (.015, 1.36, .58))
    g.box("dustyglass", (-.13, 0, 1.92), (.015, 1.36, .36))
    g.box("fieldgrey", (1.04, 0, 1.83), (.04, .04, .6))
    for s in (-1, 1):
        g.box("dustyglass", (.45, s*.715, 1.83), (1.06, .015, .58))
        g.box("iron", (.2, s*.765, 1.35), (.14, .03, .03))
        for x in (-.08, .98):
            g.box("iron", (x, s*.754, 1.15), (.012, .012, .75))
        g.box("iron", (.45, s*.754, .8), (1.06, .012, .012))
    # Bed.
    z = 1.0
    g.box("sleeper", (-1.5, 0, z-.06), (2.6, .9, .14))
    g.box("planks", (-1.5, 0, z+.03), (2.75, 1.9, .06))
    r = Random(2)
    for s in (-1, 1):
        for k in range(3):
            g.box(r.choice(("planks", "silt")), (-1.5, s*.95, z+.15+k*.18), (2.75, .04, .17))
            g.box(r.choice(("planks", "silt")), (-1.5+s*1.34, 0, z+.15+k*.18), (.04, 1.86, .17))
        for x in (-2.8, -1.95, -1.05, -.2):
            g.box("iron", (x, s*.98, z+.3), (.06, .03, .62))
    q = Ripple(4, .8)
    f = lambda x, y: z+.42+.32*(1-((x+1.5)/1.5)**2)*(1-(y/1.05)**2)*(1+.3*q(x, y))
    g.field("anthracite", -2.84, -.16, -.92, .92, f, 16, 11, z+.1)
    g.cap((.42, 0, 2.2), (1.32, 1.56), depth=.16, seed=5, step=.2)
    g.blanket((1.1, -.4, 1.55), (2.4, -.26, 1.43), (2.4, .26, 1.43), (1.1, .4, 1.55), .09, 6, step=.14)
    g.collider((-1.5, 0, 1.1), (2.8, 2., 1.2))
    g.collider((.45, 0, 1.2), (1.3, 1.6, 2.1))
    g.collider((1.8, 0, .95), (1.5, 1.6, 1.15))


def build(g):
    cover(g)
    gear(g)
    walkways(g)
    lorry(g)

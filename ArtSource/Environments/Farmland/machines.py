"""Farm machines without brands. The nose points to -X, wheels stand on the ground."""
from random import Random

from kit import *


def loop(x, y, z0, z1, w, r, top=None, n=3):
    """Rounded rectangle across the machine at position x. top is another radius for the upper corners."""
    top = r if top is None else top
    out = []
    for cy, cz, q, a0 in ((w/2, z0, r, -pi/2), (w/2, z1, top, 0), (-w/2, z1, top, pi/2), (-w/2, z0, r, pi)):
        sy = 1 if cy > 0 else -1
        sz = 1 if cz == z0 else -1
        for i in range(n+1):
            a = a0+pi/2*i/n
            out.append((x, y+cy-sy*q+q*cos(a), cz+sz*q+q*sin(a)))
    return out


def tyre(g, x, y, z, r, w, side, lugs=0, rim="t_cream", hub=.55, flat=0):
    """Tyre and dished rim, axle along Y. side is the outer side."""
    c = (x, y, z)
    g.lathe("tyre", c, [(r*hub, -w*.36), (r*(hub+.12), -w*.47), (r*.88, -w*.5), (r*.965, -w*.42), (r, -w*.25), (r, w*.25),
                        (r*.965, w*.42), (r*.88, w*.5), (r*(hub+.12), w*.47), (r*hub, w*.36)], 32, (0, 1, 0))
    for i in range(lugs):
        for s in (-1, 1):
            a = tau*(i+(.5 if s > 0 else 0))/lugs
            radial = (cos(a), 0, sin(a))
            tangent = (-sin(a), 0, cos(a))
            along = unit(add(mul((0, 1, 0), s), mul(tangent, .75)))
            across = cross(radial, along)
            g.obox("tyre", add(c, mul(radial, r+.008), (0, s*w*.24, 0)), (along, across, radial), (w*.56, r*.06, r*.075))
    if not lugs:
        for k in (-.2, 0, .2):
            g.ring("dark", (x, y+k*w, z), (0, 1, 0), r-.004, .012, 32, 4)
    o = side
    g.lathe(rim, c, [(r*hub*1.04, o*w*.4), (r*hub*.95, o*w*.38), (r*hub*.9, o*w*.16), (r*hub*.45, o*w*.1), (r*.2, o*w*.2), (0, o*w*.22)], 28, (0, 1, 0))
    g.lathe(rim, c, [(r*hub*1.04, -o*w*.4), (r*hub*.93, -o*w*.3), (r*hub*.9, o*w*.02), (0, o*w*.02)], 28, (0, 1, 0))
    g.cyl("steel", (x, y+o*w*.18, z), (x, y+o*w*.34, z), r*.11, 12)
    for i in range(6):
        a = tau*i/6
        p = (x+r*.16*cos(a), z+r*.16*sin(a))
        g.cyl("steel", (p[0], y+o*w*.18, p[1]), (p[0], y+o*w*.25, p[1]), .014, 6)


def lamp(g, x, y, z, r=.085, back=.1, body="t_grey", direction=-1):
    g.lathe(body, (x, y, z), [(0, -direction*back), (r*.7, -direction*back*.75), (r, 0)], 14, (1, 0, 0))
    g.lathe("lamp", (x, y, z), [(r*.93, 0), (r*.6, direction*.018), (0, direction*.026)], 14, (1, 0, 0))
    g.ring("steel", (x, y, z), (1, 0, 0), r, .009, 16, 5)


def tractor(g, name, paint, rim, cab=False, wreck=False):
    """Classic two-wheel-drive tractor, 3.7 m long."""
    g.asset(name, "Machines")
    rng = Random(len(name))
    grey, glass = ("rusty", None) if wreck else ("t_grey", "pane")
    R, r = .76, .43
    rear, front = 1.0, -1.18
    if wreck:
        paint2 = "rusty"
        for s in (-1,):
            tyre(g, rear, s*.8, R*.93, R, .4, s, 20, "rusty")
        g.cyl("rusty", (rear, .55, R*.93), (rear, .78, R*.93), .13, 12)
        g.cyl("darkwood", (rear, .72, 0), (rear, .72, R*.93-.12), .15, 10)
        tyre(g, front, .66, r*.9, r, .2, 1, 0, "rusty", .52)
        g.cyl("rusty", (front, -.52, r*.9), (front, -.7, r*.9), .07, 10)
        for k in range(3):
            g.box("red_brick", (front, -.6, .06+k*.1), (.3, .2, .095), 7*k)
    else:
        paint2 = paint
        for s in (-1, 1):
            tyre(g, rear, s*.8, R, R, .42, s, 20, rim)
            tyre(g, front, s*.68, r, r, .2, s, 0, rim, .52)
    # Rear axle, gearbox and engine block
    g.cyl(grey, (rear, -.6, R), (rear, .6, R), .13, 14)
    for s in (-1, 1):
        g.cyl(grey, (rear, s*.3, R), (rear, s*.52, R), .21, 16)
    g.loft(grey, [loop(rear+.32, 0, .5, 1.02, .5, .08), loop(rear-.35, 0, .48, 1.05, .52, .08), loop(.2, 0, .56, .98, .36, .06), loop(-.1, 0, .54, .98, .38, .05)])
    g.loft("grease", [loop(-.1, 0, .58, 1.02, .36, .03), loop(-.95, 0, .6, 1.02, .34, .03)])
    for i in range(4):
        px = -.25-i*.17
        for s in (-1, 1):
            g.cyl("steel", (px, s*.17, .92), (px, s*.24, .92), .035, 8)
            g.box(grey, (px, s*.185, .76), (.11, .03, .14))
    g.cyl("t_yellow" if not wreck else "rusty", (-.62, .19, .72), (-.62, .32, .72), .05, 12)
    g.box("grease", (-.35, -.24, .8), (.34, .1, .16))
    # Front axle on a pivot
    g.box(grey, (front, 0, r+.12), (.14, 1.0, .12))
    g.box(grey, (front+.05, 0, r+.24), (.3, .26, .2))
    for s in (-1, 1):
        g.cyl(grey, (front, s*.5, r-.06), (front, s*.5, r+.25), .045, 10)
        g.cyl(grey, (front, s*.48, r), (front, s*.62, r), .04, 8)
        g.cyl("steel", (front+.16, s*.46, r+.06), (rear-.9, s*.3, .78), .016, 6)
    # Bonnet: a rounded nose that widens towards the dash
    rows = [(-1.62, .93, 1.33, .40, .1), (-1.585, .9, 1.4, .47, .12), (-1.45, .88, 1.45, .5, .13), (-.8, .98, 1.475, .52, .13), (-.05, 1.0, 1.5, .55, .13), (.08, .98, 1.51, .56, .13)]
    g.loft(paint, [loop(x, 0, a, b, w, .03, q, 4) for x, a, b, w, q in rows])
    g.box("dark", (-1.622, 0, 1.12), (.014, .32, .34))
    for i in range(9):
        g.box("t_cream" if not wreck else "rusty", (-1.63, 0, .97+i*.038), (.012, .31, .014))
    g.box("t_cream" if not wreck else "rusty", (-1.63, 0, 1.12), (.02, .025, .36))
    for s in (-1, 1):
        g.box("t_cream" if not wreck else "rusty", (-.78, s*.262, 1.27), (1.2, .008, .035))
        for i in range(7):
            g.box("dark", (-1.3+i*.075, s*.256, 1.12), (.04, .006, .2))
        lamp(g, -1.5, s*.37, 1.12, body=paint)
        g.cyl(grey, (-1.42, s*.24, 1.08), (-1.44, s*.36, 1.1), .018, 6)
    g.box(grey, (-1.6, 0, .78), (.12, .42, .2))
    g.cyl("steel", (-1.72, 0, .78), (-1.6, 0, .78), .03, 8)
    # Exhaust and filter
    g.cyl("rusty", (-.62, -.16, 1.4), (-.62, -.16, 1.78), .045, 12)
    g.cyl("rusty", (-.62, -.16, 1.62), (-.62, -.16, 1.98), .07, 12)
    g.tube("rusty", [(-.62, -.16, 1.98), (-.62, -.16, 2.2), (-.55, -.16, 2.32)], .032, 10)
    g.cyl(grey, (-1.05, .13, 1.44), (-1.05, .13, 1.62), .03, 10)
    g.cyl(grey, (-1.05, .13, 1.62), (-1.05, .13, 1.74), .075, 14)
    # Dash, steering wheel, seat, levers and pedals
    g.loft(paint2, [loop(.08, 0, 1.0, 1.5, .55, .03, .1, 4), loop(.18, 0, 1.0, 1.44, .5, .03, .08, 4)])
    for y0, z0 in ((-.13, 1.33), (0, 1.36), (.13, 1.33)):
        g.cyl("steel", (.18, y0, z0), (.195, y0, z0), .045, 14)
        g.cyl("lamp", (.195, y0, z0), (.199, y0, z0), .037, 14)
    hub = (.52, 0, 1.6)
    g.cyl("steel", (.16, 0, 1.3), hub, .022, 8)
    tilt = unit(sub(hub, (.16, 0, 1.3)))
    g.ring("dark", hub, tilt, .21, .015, 24, 6)
    a = unit(cross((0, 1, 0), tilt))
    for k in range(3):
        t = tau*k/3
        g.cyl("steel", hub, add(hub, mul((0, 1, 0), .21*cos(t)), mul(a, .21*sin(t))), .009, 5)
    g.cyl("steel", (1.02, 0, 1.0), (1.05, 0, 1.22), .04, 8)
    if not wreck:
        g.loft("seat", [loop(.86, 0, 1.24, 1.31, .4, .03), loop(1.18, 0, 1.22, 1.31, .44, .03)])
        f = Frame(g, (1.2, 0, 1.28), (0, 1, 0), (.16, 0, 1))
        f.box("seat", 0, .19, 0, .42, .34, .06)
    else:
        for i in range(4):
            g.ring("rusty", (1.02, 0, 1.24+i*.03), (0, 0, 1), .1, .01, 12, 5)
        g.box("rusty", (1.02, 0, 1.37), (.36, .4, .02), 12)
    for y0, h in ((.2, .3), (.26, .24), (-.22, .36)):
        g.cyl("steel", (.5, y0, 1.0), (.42, y0, 1.0+h), .011, 6)
        g.ball("dark", (.42, y0, 1.0+h), (.024, .024, .028), 8)
    for s in (-1, 1):
        g.box(grey, (.42, s*.42, .72), (.8, .34, .03))
        g.box(grey, (.12, s*.36, .84), (.03, .1, .13))
        # Mudguards over the rear wheels
        rad = R+.09
        arc = [(rear+rad*cos(t), R+rad*sin(t)) for t in (radians(18+i*13.5) for i in range(12))]
        for (p, q), (u, v) in zip(arc, arc[1:]):
            for d, turned in ((0, False), (-.012, True)):
                w0, w1 = s*.55, s*1.02
                pts = [(p, w0, q+d), (p, w1, q+d), (u, w1, v+d), (u, w0, v+d)]
                g.face(paint2, pts if (s > 0) != turned else pts[::-1])
            g.face(paint2, [(p, s*1.02, q), (u, s*1.02, v), (u, s*1.02, v-.05), (p, s*1.02, q-.05)])
            low = 1.0
            g.face(paint2, [(p, s*.55, max(low, q)), (u, s*.55, max(low, v)), (u, s*.55, low), (p, s*.55, low)])
        g.cyl("t_red" if not wreck else "rusty", (rear+.62, s*.95, R+.62), (rear+.67, s*.95, R+.6), .045, 12)
    # Hitch
    g.box("steel", (rear+.42, 0, .52), (.36, .1, .05))
    g.box("steel", (rear+.6, 0, .55), (.1, .24, .12))
    for s in (-1, 1):
        g.cyl("steel", (rear+.25, s*.28, .5), (rear+.85, s*.38, .55), .025, 7)
        g.cyl("steel", (rear+.3, s*.24, 1.0), (rear+.65, s*.35, .56), .015, 6)
    if cab:
        posts = [(.12, .52), (1.46, .56)]
        for s in (-1, 1):
            for (x0, w0), x1 in zip(posts, (.22, 1.36)):
                g.cyl(paint, (x0, s*w0, 1.0 if x0 < 1 else 1.55), (x1, s*(w0-.03), 2.32), .035, 8)
            g.cyl(paint, (.8, s*.54, 1.5), (.8, s*.52, 2.32), .028, 8)
            g.face(glass, [(.17, s*.52, 1.5), (.78, s*.535, 1.55), (.79, s*.52, 2.28), (.23, s*.5, 2.28)])
            g.box(paint, (.45, s*.53, 1.48), (.7, .03, .05))
            g.box(paint, (1.1, s*.55, 1.6), (.65, .03, .05))
        g.face(glass, [(.13, -.5, 1.52), (.13, .5, 1.52), (.22, .47, 2.28), (.22, -.47, 2.28)])
        g.box(paint, (.13, 0, 1.5), (.04, 1.04, .05))
        g.loft(paint, [loop(.02, 0, 2.3, 2.38, 1.16, .03, .03), loop(.3, 0, 2.3, 2.45, 1.22, .03, .06), loop(1.35, 0, 2.3, 2.45, 1.22, .03, .06), loop(1.62, 0, 2.3, 2.37, 1.16, .03, .03)])
        lamp(g, .02, .42, 2.24, .06, .07, "dark")
        lamp(g, .02, -.42, 2.24, .06, .07, "dark")
        g.collider((.82, 0, 2.38), (1.6, 1.2, .15))
        for x0 in (.17, 1.41):
            for s in (-1, 1):
                g.collider((x0, s*.52, 1.9), (.1, .1, .85))
    else:
        for s in (-1, 1):
            g.cyl(grey, (1.5, s*.45, .95), (1.5, s*.45, 2.0), .032, 8)
        g.tube(grey, [(1.5, -.45, 2.0), (1.5, -.36, 2.12), (1.5, .36, 2.12), (1.5, .45, 2.0)], .032, 8)
    if wreck:
        foliage(g, ("leaf_a", "leaf_c", "leaf_b"), (-1.0, .1, .7), (.6, .55, .55), 330, .1, rng)
        for _ in range(170):
            blade(g, rng.choice(("grass_a", "grass_b", "grass_dry")), rng.uniform(-1.7, 1.7), rng.gauss(0, .6), 0, rng.uniform(.3, .85), .022, rng.uniform(.15, .5), rng.uniform(0, tau))
    g.collider((-.75, 0, 1.03), (1.8, .58, 1.0))
    g.collider((.75, 0, .78), (1.3, .6, .75))
    for s in (-1, 1):
        g.collider((rear, s*.8, .82), (1.35, .46, 1.64))
        g.collider((front, s*.68, r), (.75, .22, 2*r))


def cart_tyres(g, xs, y, r, rim="t_cream"):
    for x in xs:
        for s in (-1, 1):
            tyre(g, x, s*y, r, r, .19, s, 0, rim, .5)
        g.cyl("steel", (x, -y, r), (x, y, r), .045, 8)


def trailer(g):
    rng = Random(83)
    g.asset("TrailerFlat", "Machines")
    cart_tyres(g, (-1.45, 1.45), .82, .4, "t_red")
    for s in (-1, 1):
        g.box("steel", (0, s*.45, .84), (4.5, .1, .14))
        for x in (-1.45, 1.45):
            g.box("steel", (x, s*.45, .66), (.7, .07, .05))
            g.box("steel", (x, s*.45, .57), (.12, .1, .3))
    for i in range(9):
        g.box("steel", (-2.1+i*.525, 0, .93), (.07, 2.1, .06))
    for i in range(11):
        g.box(rng.choice(("oldwood", "plank", "oldwood")), (0, -1.0+i*.2, .985), (4.6, .19, .045))
    for s in (-1, 1):
        for k in range(3):
            g.box("t_green" if k != 1 else "oldwood", (0, s*1.12, 1.1+k*.15), (4.6, .035, .14))
        for i in range(5):
            g.box("steel", (-2.2+i*1.1, s*1.15, 1.2), (.06, .03, .5))
        g.box("t_green", (s*2.31, 0, 1.18), (.04, 2.2, .34))
        g.collider((0, s*1.12, 1.2), (4.6, .07, .5))
        g.collider((s*2.31, 0, 1.18), (.07, 2.2, .45))
    for s in (-1, 1):
        g.cyl("steel", (-2.2, s*.45, .7), (-3.35, 0, .5), .035, 8)
    g.ring("steel", (-3.42, 0, .5), (0, 0, 1), .07, .022, 14, 7)
    g.box("t_red", (2.35, -.8, .86), (.03, .16, .08))
    g.box("t_red", (2.35, .8, .86), (.03, .16, .08))
    g.collider((0, 0, .9), (4.6, 2.25, .22))
    for x in (-1.45, 1.45):
        g.collider((x, 0, .4), (.8, 1.8, .8))


def plough(g):
    g.asset("Plough", "Machines")
    g.cyl("t_blue", (-1.0, .55, .78), (1.35, -.65, .72), .065, 8)
    for s in (-1, 1):
        g.cyl("t_blue", (-1.0, .3+s*.35, .5), (-1.0, .3+s*.1, 1.25), .04, 8)
    g.cyl("t_blue", (-1.0, -.1, .5), (-1.0, .7, .5), .045, 8)
    g.cyl("t_blue", (-1.0, .3, 1.25), (.1, 0, .78), .03, 8)
    for i in range(3):
        x, y = -.55+i*.75, .3-i*.38
        g.box("t_blue", (x, y, .52), (.09, .05, .5))
        # Curved mouldboard, sweeping up and back
        rows = []
        for a in range(7):
            u = a/6
            rows.append([(x-.3+u*.75+.1*v, y-.12+.28*u*(.4+v)+.12*v*v, .03+v*(.34+.1*u)) for v in (j/5 for j in range(6))])
        for a, b in zip(rows, rows[1:]):
            for j in range(5):
                g.face("zinc_dull" if j < 4 else "rusty", [a[j], b[j], b[j+1], a[j+1]])
        g.box("rusty", (x-.12, y-.13, .05), (.42, .1, .02), 20)
        for k in (.36, .44):
            g.cyl("steel", (x, y-.05, k), (x, y+.05, k), .016, 6)
    g.lathe("steel", (1.2, -.78, .28), [(.28, -.03), (.28, .03)], 24, (0, 1, 0))
    for k in range(6):
        g.cyl("steel", (1.2, -.78, .28), (1.2+.27*cos(k*tau/6), -.78, .28+.27*sin(k*tau/6)), .012, 5)
    g.cyl("t_blue", (1.2, -.78, .28), (1.2, -.6, .72), .025, 7)
    g.collider((.1, 0, .5), (2.4, .8, .95), -26)

    g.asset("Harrow", "Machines")
    for k in (-1, 0, 1):
        for s in (-.32, .32):
            f = Frame(g, (0, k*.98+s, .3), (1, 0, 0))
            f.box("rusty", 0, 0, 0, 1.1, .05, .05)
        for i in range(4):
            x = -.48+i*.32
            g.box("rusty", (x, k*.98, .3), (.05, .82, .05))
            for j in range(4):
                y = k*.98-.32+j*.213
                g.cyl("steel", (x, y, .3), (x-.05, y, .03), .013, 5, .004)
    g.box("t_red", (-.75, 0, .42), (.1, 2.9, .1))
    for k in (-1, 0, 1):
        for s in (-1, 1):
            g.cyl("steel", (-.72, k*.98+s*.25, .4), (-.5, k*.98+s*.25, .32), .013, 5)
    for s in (-1, 1):
        g.cyl("t_red", (-.78, s*1.0, .44), (-1.6, 0, .5), .035, 8)
    g.collider((-.1, 0, .22), (1.3, 2.95, .44))


def seeder(g):
    rng = Random(89)
    g.asset("SeedDrill", "Machines")
    for s in (-1, 1):
        r = .58
        g.ring("rusty", (0, s*1.42, r), (0, 1, 0), r-.03, .035, 32, 5)
        for i in range(10):
            a = tau*i/10
            g.cyl("rusty", (0, s*1.42, r), (r*cos(a)*.95, s*1.42, r+r*sin(a)*.95), .012, 5)
        g.cyl("rusty", (0, s*1.36, r), (0, s*1.5, r), .06, 10)
        g.collider((0, s*1.42, r), (.95, .1, 1.1))
    g.cyl("steel", (0, -1.4, .58), (0, 1.4, .58), .03, 8)
    prof = [(-.12, .78), (.12, .78), (.3, 1.22), (-.3, 1.22)]
    g.loft("t_green", [[(x, y, z) for x, z in prof] for y in (-1.25, 1.25)])
    lid = Frame(g, (.31, 0, 1.23), (0, 1, 0), (-1, 0, .06))
    lid.box("t_green", 0, .32, .01, 2.56, .66, .03)
    for y in (-.8, 0, .8):
        g.box("steel", (-.33, y, 1.2), (.03, .1, .06))
    g.box("t_red", (0, 0, .7), (.12, 2.6, .1))
    for i in range(13):
        y = -1.14+i*.19
        g.cyl("dark", (.02, y, .78), (.32, y, .3), .025, 7)
        g.lathe("steel", (.36, y, .17), [(.17, -.006), (.17, .006)], 16, (0, 1, 0))
        g.cyl("steel", (.36, y-.01, .17), (.36, y+.01, .17), .17, 16)
        g.cyl("rusty", (-.05, y, .66), (.36, y, .22), .013, 5)
    g.box("oldwood", (.75, 0, .4), (.24, 2.5, .035))
    for s in (-1, 1):
        g.cyl("t_red", (0, s*.9, .7), (-1.3, 0, .55), .035, 8)
        g.cyl("steel", (0, s*1.1, .68), (.75, s*1.1, .4), .02, 6)
    g.ring("steel", (-1.37, 0, .55), (0, 0, 1), .06, .02, 14, 6)
    g.collider((0, 0, .85), (.62, 2.6, .85))


def combine(g):
    """Old combine harvester, 7 m long with its header. Big cover for a field."""
    rng = Random(97)
    body, trim = "t_red", "t_cream"
    g.asset("Combine", "Machines")
    for s in (-1, 1):
        tyre(g, -1.0, s*1.18, .76, .76, .5, s, 20, trim)
        tyre(g, 2.35, s*.95, .46, .46, .28, s, 0, trim, .52)
    g.cyl("steel", (-1.0, -1.1, .76), (-1.0, 1.1, .76), .12, 12)
    g.box("steel", (2.35, 0, .62), (.16, 1.8, .16))
    side = [(-1.55, .95), (-1.55, 2.35), (1.6, 2.35), (3.1, 2.1), (3.65, 1.55), (3.65, 1.05), (2.9, .78), (.2, .72)]
    g.loft(body, [[(x, y, z) for x, z in side] for y in (-.86, .86)])
    for s in (-1, 1):
        f = Frame(g, (0, s*.865, 0), (-s, 0, 0))
        flip = -1 if s > 0 else 1
        for x0, x1, z0, z1 in ((-1.45, -.1, 1.55, 2.25), (.0, 1.5, 1.0, 2.25), (1.6, 2.9, 1.0, 1.98)):
            u = flip*(x0+x1)/2
            f.box("t_red", u, (z0+z1)/2, .012, x1-x0, z1-z0, .025)
            for v in (z0+.03, z1-.03):
                f.box("rusty", u, v, .028, x1-x0, .03, .012)
            f.box("steel", u+(x1-x0)*.35, (z0+z1)/2, .035, .05, .12, .02)
        f.box(trim, flip*.65, 2.02, .03, 4.2, .09, .012)
        # Belts and pulleys on the flank
        for x, z, r in ((.35, 1.2, .24), (1.15, 1.45, .15), (2.1, 1.15, .28)):
            g.cyl("t_yellow" if s < 0 else "steel", (x, s*.9, z), (x, s*.96, z), r, 20)
            g.cyl("grease", (x, s*.96, z), (x, s*.985, z), r*.3, 10)
        if s < 0:
            for a, b in (((.35, 1.44), (1.15, 1.6)), ((.35, .96), (1.15, 1.3)), ((1.15, 1.6), (2.1, 1.43)), ((1.15, 1.3), (2.1, .87))):
                g.cyl("dark", (a[0], -.94, a[1]), (b[0], -.94, b[1]), .014, 5)
    # Grain tank, engine deck and unloading auger
    tank = [(-.55, 2.35), (1.2, 2.35), (1.35, 3.0), (-.65, 3.0)]
    g.loft(body, [[(x, y, z) for x, z in tank] for y in (-.8, .8)])
    g.box("rusty", (.35, 0, 3.01), (1.9, 1.5, .03))
    for x in (-.4, .1, .6, 1.1):
        g.box("steel", (x, 0, 3.03), (.04, 1.6, .04))
    g.loft("t_grey", [loop(1.55, 0, 2.3, 2.85, 1.3, .05), loop(2.5, 0, 2.2, 2.75, 1.3, .05)])
    for i in range(8):
        g.box("dark", (1.65+i*.1, -.655, 2.55), (.05, .02, .35))
    g.cyl("rusty", (2.1, .3, 2.75), (2.1, .3, 3.3), .05, 10)
    g.tube("t_red", [(1.0, .95, 1.6), (1.0, .95, 2.95), (3.6, 1.1, 3.1)], .14, 14)
    g.tube("t_red", [(3.6, 1.1, 3.1), (3.8, 1.12, 2.9)], .15, 14)
    # Cab over the header
    posts = [(-2.35, -.62), (-2.35, .62), (-1.4, .72), (-1.4, -.72)]
    g.box("t_grey", (-1.95, 0, 1.62), (1.1, 1.6, .06))
    for i, (x, y) in enumerate(posts):
        g.cyl(trim, (x, y, 1.62), (x*.985, y, 3.12), .035, 8)
        a, b = posts[i], posts[(i+1) % 4]
        if i != 3:
            f = Frame(g, (*a, 1.62), (b[0]-a[0], b[1]-a[1], 0))
            size = hypot(b[0]-a[0], b[1]-a[1])
            f.box(body, size/2, .28, 0, size, .55, .03)
            f.face("pane", (.05, .56, 0), (size-.05, .56, 0), (size-.05, 1.44, 0), (.05, 1.44, 0))
    g.loft(trim, [loop(-2.6, 0, 3.1, 3.18, 1.55, .03), loop(-2.3, 0, 3.1, 3.27, 1.62, .03, .06), loop(-1.35, 0, 3.1, 3.27, 1.62, .03, .06)])
    for s in (-1, 1):
        lamp(g, -2.6, s*.55, 3.02, .07, .08, "dark")
    g.ring("dark", (-2.1, 0, 2.38), (-.4, 0, 1), .19, .014, 20, 6)
    g.cyl("steel", (-2.22, 0, 1.65), (-2.1, 0, 2.38), .02, 8)
    g.box("seat", (-1.68, 0, 2.05), (.42, .44, .1))
    g.box("seat", (-1.5, 0, 2.32), (.09, .42, .5))
    g.box("t_grey", (-1.66, 0, 1.82), (.3, .3, .38))
    # Ladder and platform
    for i in range(5):
        g.box("steel", (-1.72, -.98-.09*(4-i)*.5, .45+i*.28), (.45, .16, .025))
    for x in (-1.95, -1.49):
        g.cyl("steel", (x, -1.2, .4), (x, -.92, 1.65), .018, 6)
        g.cyl("steel", (x, -.95, 1.62), (x, -.95, 2.5), .016, 6)
    # Feeder house and header with reel
    g.loft(body, [[(x, y, z) for x, z in ((-1.5, .95), (-1.5, 1.5), (-3.0, .72), (-3.0, .3))] for y in (-.5, .5)])
    w = 2.1
    trough = [(-2.85, 1.0), (-2.85, .22), (-3.3, .12), (-3.85, .1)]
    for (a, b), (c, d) in zip(trough, trough[1:]):
        g.face(body, [(a, -w, b), (a, w, b), (c, w, d), (c, -w, d)])
        g.face("rusty", [(a-.015, -w, b+.015), (c-.015, -w, d+.015), (c-.015, w, d+.015), (a-.015, w, b+.015)])
    g.box(body, (-2.85, 0, 1.02), (.1, 2*w, .09))
    for s in (-1, 1):
        g.loft(body, [[(x, y, z) for x, z in ((-2.8, .2), (-3.85, .08), (-4.6, .12), (-3.9, .62), (-2.8, 1.05))] for y in (s*w, s*(w+.06))])
        g.cyl("steel", (-2.85, s*(w-.03), 1.05), (-3.65, s*(w-.03), 1.18), .035, 8)
    g.cyl("steel", (-3.22, -w, .42), (-3.22, w, .42), .1, 14)
    for i in range(44):
        a = i*tau/11
        y = -w+.1+i*(2*w-.2)/43
        b, c = a+tau/11, y+(2*w-.2)/43
        g.face("rusty", [(-3.22+.1*cos(a), y, .42+.1*sin(a)), (-3.22+.24*cos(a), y, .42+.24*sin(a)), (-3.22+.24*cos(b), c, .42+.24*sin(b)), (-3.22+.1*cos(b), c, .42+.1*sin(b))])
    hub = (-3.65, 1.12)
    g.cyl("steel", (hub[0], -w+.02, hub[1]), (hub[0], w-.02, hub[1]), .04, 10)
    for k in range(6):
        a = tau*k/6+.2
        p = (hub[0]+.52*cos(a), hub[1]+.52*sin(a))
        g.box("t_yellow", (p[0], 0, p[1]), (.05, 2*w-.12, .035))
        for y in (-w+.08, -.7, .7, w-.08):
            g.cyl("t_yellow", (hub[0], y, hub[1]), (p[0], y, p[1]), .016, 5)
        for i in range(24):
            y = -w+.15+i*(2*w-.3)/23
            g.cyl("steel", (p[0], y, p[1]), (p[0]+.04, y, p[1]-.2), .006, 4)
    for i in range(42):
        y = -w+.05+i*(2*w-.1)/41
        g.face("steel", [(-3.84, y-.04, .1), (-3.84, y+.04, .1), (-3.97, y, .105)])
    g.collider((-3.35, 0, .6), (1.4, 4.3, 1.15))
    g.hull([(x, y, z) for x, z in side for y in (-.9, .9)])
    g.collider((.35, 0, 2.7), (2.0, 1.65, .7))
    g.collider((2.05, 0, 2.55), (1.0, 1.35, .6))
    g.collider((-1.95, 0, 1.85), (1.15, 1.6, .55))
    g.collider((-1.95, 0, 3.17), (1.3, 1.62, .16))
    for x, y in posts:
        g.collider((x, y, 2.6), (.1, .1, 1.0))
    for s in (-1, 1):
        g.collider((-1.0, s*1.18, .76), (1.3, .52, 1.52))
        g.collider((2.35, s*.95, .46), (.82, .3, .92))


def truck(g):
    """Small flatbed farm truck, 5 m long, with wooden stake sides."""
    rng = Random(101)
    paint = "t_blue"
    g.asset("FarmTruck", "Machines")
    r = .4
    for s in (-1, 1):
        tyre(g, -1.55, s*.78, r, r, .22, s, 0, "t_cream", .52)
        tyre(g, 1.35, s*.78, r, r, .3, s, 0, "t_cream", .52)
        g.box("steel", (.35, s*.4, .6), (4.2, .09, .15))
    for x in (-1.55, 1.35):
        g.cyl("steel", (x, -.75, r), (x, .75, r), .06, 8)
    # Bonnet, lofted across the truck
    nose = [(-2.42, .62), (-2.45, .95), (-2.36, 1.1), (-1.15, 1.24), (-1.15, .55)]
    g.loft(paint, [[(x+.05, y, z-.03) for x, z in nose] if abs(y) > .5 else [(x, y, z) for x, z in nose] for y in (-.52, -.44, .44, .52)])
    # Rounded wings
    for s in (-1, 1):
        arc = [(-1.55+.52*cos(t), .42+.5*sin(t)) for t in (pi*i/10 for i in range(11))]
        for (a, b), (c, d) in zip(arc, arc[1:]):
            for off, flip in ((0, 0), (-.015, 1)):
                pts = [(a, s*.5, b+off), (a, s*.93, b+off-.03), (c, s*.93, d+off-.03), (c, s*.5, d+off)]
                g.face(paint, pts[::-1] if (s > 0) == bool(flip) else pts)
            g.face(paint, [(a, s*.93, b-.03), (c, s*.93, d-.03), (c, s*.93, d-.1), (a, s*.93, b-.1)])
        lamp(g, -2.2, s*.72, .82, .095, .16, paint)
        g.box(paint, (-2.08, s*.72, .72), (.12, .1, .12))
        g.box("dark", (-.45, s*.8, .44), (1.25, .22, .05))
        g.box("steel", (-1.05, s*1.0, 1.52), (.03, .14, .2))
        g.cyl("steel", (-1.05, s*.86, 1.38), (-1.05, s*.98, 1.46), .009, 5)
    g.box("dark", (-2.45, 0, .86), (.02, .66, .3))
    for i in range(7):
        g.box("t_cream", (-2.465, -.3+i*.1, .86), (.02, .035, .32))
    g.box("t_cream", (-2.58, 0, .53), (.09, 1.7, .14))
    for s in (-1, 1):
        g.box("steel", (-2.45, s*.35, .56), (.26, .06, .06))
    # Cab
    z0, z1, z2 = .5, 1.24, 1.98
    low = [(-1.17, z0), (-1.17, z1), (.12, z1), (.12, z0)]
    g.loft(paint, [[(x, y, z) for x, z in low] for y in (-.84, .84)])
    corners = [(-1.13, -.8), (-1.13, .8), (.1, .8), (.1, -.8)]
    head = [(-.86, -.68), (-.86, .68), (.06, .7), (.06, -.7)]
    for i in range(4):
        j = (i+1) % 4
        a, b, c, d = (*corners[i], z1), (*corners[j], z1), (*head[j], z2), (*head[i], z2)
        g.cyl(paint, a, d, .045, 8)
        mid = [add(mul(p, .93), mul(add(a, b, c, d), .0175)) for p in (a, b, c, d)]
        g.face("pane", mid)
        g.cyl(paint, a, b, .035, 8)
        g.cyl(paint, d, c, .04, 8)
    g.loft(paint, [loop(-.93, 0, z2-.02, z2+.03, 1.36, .015), loop(-.8, 0, z2-.02, z2+.09, 1.46, .015, .05), loop(.02, 0, z2-.02, z2+.09, 1.46, .015, .05), loop(.12, 0, z2-.02, z2+.03, 1.4, .015)])
    for s in (-1, 1):
        for x in (-1.08, .02):
            g.box("dark", (x, s*.842, .9), (.012, .008, .7))
        g.box("dark", (-.53, s*.842, .55), (1.1, .008, .012))
        g.box("steel", (-.1, s*.86, 1.12), (.14, .03, .03))
    # Bed with stakes
    for i in range(6):
        g.box("steel", (.35+i*.43, 0, .72), (.06, 1.75, .08))
    for i in range(9):
        g.box(rng.choice(("oldwood", "plank")), (1.38, -.82+i*.205, .785), (2.35, .197, .045))
    for s in (-1, 1):
        for i in range(4):
            g.box("darkwood", (.3+i*.72, s*.92, 1.12), (.07, .05, .8))
        for k in range(3):
            g.box("oldwood", (1.38, s*.96, .95+k*.24), (2.36, .03, .17))
        g.collider((1.38, s*.94, 1.12), (2.4, .1, .75))
    for k in range(3):
        g.box("oldwood", (.22, 0, .95+k*.24), (.03, 1.85, .17))
    g.box("t_blue", (2.57, 0, .95), (.04, 1.85, .3))
    for s in (-1, 1):
        g.box("t_red", (2.56, s*.78, .66), (.04, .16, .1))
        g.box("dark", (1.75, s*.78, .45), (.03, .3, .4))
    g.box("t_cream", (2.58, 0, .7), (.02, .5, .11))
    g.collider((-1.8, 0, .8), (1.35, 1.75, .85))
    g.collider((-.5, 0, .87), (1.3, 1.7, .8))
    g.hull([(x, y, z1) for x, y in corners]+[(x, y, z2+.09) for x, y in head])
    g.collider((1.38, 0, .72), (2.4, 1.85, .2))
    g.collider((1.35, 0, .4), (.8, 1.85, .8))


def cart(g):
    """Two-wheeled wooden hand cart and a hay wagon wheel."""
    rng = Random(103)
    def spoked(x, y, z, r, side):
        g.ring("darkwood", (x, y, z), (0, 1, 0), r-.045, .04, 28, 4)
        g.lathe("rusty", (x, y, z), [(r, -.028), (r, .028)], 28, (0, 1, 0))
        for i in range(12):
            a = tau*i/12
            g.cyl("oldwood", (x, y, z), (x+(r-.06)*cos(a), y, z+(r-.06)*sin(a)), .02, 6)
        g.cyl("darkwood", (x, y-.1, z), (x, y+.1, z), .085, 12)
        g.cyl("rusty", (x, y+side*.1, z), (x, y+side*.13, z), .05, 10)
    g.asset("WoodenCart", "Machines")
    for s in (-1, 1):
        spoked(.1, s*.78, .56, .56, s)
        g.box("oldwood", (-.35, s*.5, .68), (3.3, .08, .1))
        g.collider((.1, s*.78, .56), (1.0, .12, 1.1))
    g.cyl("darkwood", (.1, -.75, .56), (.1, .75, .56), .05, 8)
    for i in range(6):
        g.box(rng.choice(("oldwood", "plank")), (.2, -.5+i*.2, .755), (2.1, .19, .04))
    for s in (-1, 1):
        for k in range(2):
            g.box("oldwood", (.2, s*.62, .9+k*.19), (2.1, .035, .17))
        for x in (-.75, .2, 1.15):
            g.box("darkwood", (x, s*.65, .92), (.06, .05, .5))
        g.collider((.2, s*.62, .97), (2.1, .06, .45))
    for x in (-.86, 1.26):
        for k in range(2):
            g.box("oldwood", (x, 0, .9+k*.19), (.035, 1.24, .17))
    g.box("oldwood", (-1.95, 0, .68), (.07, 1.1, .07))
    g.cyl("darkwood", (-1.6, 0, 0), (-1.6, 0, .66), .035, 7)
    g.collider((.2, 0, .72), (2.1, 1.25, .12))

    g.asset("Wheelbarrow", "Machines")
    tyre(g, -.62, 0, .19, .19, .09, 1, 0, "t_grey", .5)
    for s in (-1, 1):
        g.tube("t_green", [(-.62, s*.09, .19), (-.35, s*.22, .32), (.55, s*.3, .52), (.85, s*.31, .53)], .017, 7)
        g.cyl("dark", (.72, s*.305, .525), (.87, s*.31, .53), .022, 8)
        g.tube("t_green", [(.3, s*.27, .45), (.42, s*.3, 0), (.15, s*.24, .4)], .015, 6)
    lo = [(-.3, -.2, .38), (.3, -.23, .42), (.3, .23, .42), (-.3, .2, .38)]
    hi = [(-.58, -.32, .68), (.48, -.36, .68), (.48, .36, .68), (-.58, .32, .68)]
    g.face("rusty", lo)
    for i in range(4):
        j = (i+1) % 4
        g.face("zinc_dull", [lo[i], lo[j], hi[j], hi[i]])
        g.cyl("zinc_dull", hi[i], hi[j], .012, 6)
    g.collider((0, 0, .45), (1.1, .65, .5))


def build(g):
    tractor(g, "TractorRed", "t_red", "t_cream")
    tractor(g, "TractorCab", "t_blue", "t_yellow", cab=True)
    tractor(g, "TractorWreck", "rusty", "rusty", wreck=True)
    trailer(g)
    plough(g)
    seeder(g)
    combine(g)
    truck(g)
    cart(g)

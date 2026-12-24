"""Tanks, pipes, machines and steel walkways."""
from math import cos, degrees, pi, sin, tau


def tanks(g):
    g.asset("Tank_Large", "Plant")
    r, h = 5.0, 7.6
    g.lathe(["quay", "quay", "sheet", "sheet", "sheet", "sheet", "sheet", "sheet", "sheet", "sheet", "galv"],
            [(0, 0), (r+.35, 0), (r+.35, .25), (r, .25), (r, 2.05), (r+.025, 2.08), (r, 2.11), (r, 4.55), (r+.025, 4.58), (r, 4.61), (r, h), (0, h+.55)], n=72)
    g.lathe("galv", [(r, h-.08), (r+.09, h-.08), (r+.09, h+.02), (r, h+.02)], n=72)
    for k in range(24):
        a = tau*k/24
        g.box("sheet", (r*cos(a), r*sin(a), 1.3+(k % 2)*2.4), (.012, .05, 2.2), degrees(a))
    g.text("wire", "14", lambda u, v: ((r+.012)*sin(u/r), -(r+.012)*cos(u/r), 4.9+v), 1.5)
    g.round_collider(0, 0, r, 0, h+.12, 8)
    # Stairs wind up the wall. The rail stands on the outside.
    steps, first = 38, 1.75*pi
    turn = .052
    last = None
    for i in range(steps):
        a = first+(i+.5)*turn
        z = (i+1)*.2
        c, s = cos(a), sin(a)
        g.box("galv", ((r+.47)*c, (r+.47)*s, z-.02), (.84, .31, .04), degrees(a))
        g.collider(((r+.47)*c, (r+.47)*s, z-.1), (.84, .31, .2), degrees(a))
        p = (r+.88)*c, (r+.88)*s, z
        if last:
            g.strut("safety", (*last[:2], last[2]-.05), (*p[:2], z-.05), .04, .22)
            for lift in (.55, 1.05):
                g.cyl("safety", (*last[:2], last[2]+lift), (*p[:2], z+lift), .022, 6)
        if i % 4 == 0 or i == steps-1:
            g.box("safety", (p[0], p[1], z+.5), (.045, .045, 1.1), degrees(a))
        if i % 6 == 2:
            g.strut("galv", (r*c, r*s, z-.65), ((r+.8)*c, (r+.8)*s, z-.08), .06)
        last = p
    ring = [((r-.1)*cos(first+steps*turn+.12+i*(tau-.25)/36), (r-.1)*sin(first+steps*turn+.12+i*(tau-.25)/36), h) for i in range(37)]
    g.rail(ring, gap=1.2, solid=False)
    for i in range(0, 36, 2):
        x, y = (ring[i][0]+ring[i+2][0])/2, (ring[i][1]+ring[i+2][1])/2
        g.collider((x, y, h+.53), (.06, 1.75, 1.06), degrees(first+steps*turn+.12+(i+1)*(tau-.25)/36))
    g.lathe("galv", [(0, 0), (.35, 0), (.35, .3), (.42, .3), (.42, .36), (0, .36)], (-2.5, 1, h+.25), n=20)
    # Outlet with a valve and a manhole at the foot.
    g.cyl("galv", (0, -r+.05, .6), (0, -r-.9, .6), .16, 18)
    g.lathe("galv", [(0, -.05), (.28, -.05), (.28, .05), (0, .05)], (0, -r-.88, .6), "y", 18)
    g.lathe("galv", [(0, -.05), (.52, -.05), (.52, .05), (0, .05)], (1.6, -r+.18, 1.0), "y", 26)
    for i in range(14):
        a = tau*i/14
        g.cyl("wire", (1.6+.45*cos(a), -r+.12, 1+.45*sin(a)), (1.6+.45*cos(a), -r+.1, 1+.45*sin(a)), .03, 6)

    g.asset("Tank_Lying")
    R, z = 1.15, 1.85
    prof = [(0, -3.4), (.6, -3.3), (.98, -3.05), (R, -2.7), (R, 2.7), (.98, 3.05), (.6, 3.3), (0, 3.4)]
    g.lathe(["sheet"]*7, prof, (0, 0, z), "x", 36)
    for x in (-1.8, 0, 1.8):
        g.lathe("galv", [(R-.03, x-.04), (R+.02, x-.04), (R+.02, x+.04), (R-.03, x+.04)], (0, 0, z), "x", 36)
    for x in (-1.9, 1.9):
        g.mass("quay", (x, 0, .5), (.5, 2.0, 1.0))
        g.box("quay", (x, 0, .12), (.8, 2.3, .24))
    g.box("oxblood", (0, -R-.004, z), (6, .006, .16))
    g.lathe("galv", [(0, 0), (.3, 0), (.3, .22), (.38, .22), (.38, .28), (0, .28)], (0, 0, z+R-.04), n=20)
    g.hose("galv", [(1.0, 0, z+R-.05), (1.0, 0, z+R+.4), (1.1, 0, z+R+.55), (1.3, 0, z+R+.6), (1.55, 0, z+R+.5), (1.6, 0, z+R+.3)], .05, 10)
    g.ladder(-1.0, -R-.12, .1, z+R+.2, "galv")
    g.box("safety", (2.4, -.72, z+.55), (.36, .02, .36))
    g.cyl("galv", (0, 0, z-R+.05), (0, 0, .4), .08, 12)
    valve(g, 0, 0, .4, .09)
    g.collider((0, 0, z), (6.4, 1.75, 2.0))
    g.collider((0, 0, z), (6.0, 2.25, 1.1))

    g.asset("Silo")
    for i in range(4):
        a = tau*(i+.5)/4
        x, y = 1.35*cos(a), 1.35*sin(a)
        g.box("galv", (x, y, 2.5), (.16, .16, 5.0))
        g.box("quay", (x, y, .1), (.5, .5, .2))
        g.collider((x, y, 2.5), (.18, .18, 5))
        b = tau*(i+1.5)/4
        g.strut("galv", (x, y, .5), (1.35*cos(b), 1.35*sin(b), 2.7), .07)
        g.strut("galv", (x, y, 2.7), (1.35*cos(b), 1.35*sin(b), .5), .07)
        g.strut("galv", (x, y, 2.75), (1.35*cos(b), 1.35*sin(b), 2.75), .1)
    g.lathe("sheet", [(0, 1.5), (.24, 1.5), (.24, 1.75), (1.5, 3.9), (1.5, 5.9), (1.53, 5.94), (1.5, 5.98), (1.5, 7.9), (1.53, 7.94),
                      (1.5, 7.98), (1.5, 9.8), (.35, 10.5), (.35, 10.7), (0, 10.75)], n=36)
    g.cyl("wire", (0, 0, 1.3), (0, 0, 1.52), .3, 18)
    g.ladder(0, -1.62, .3, 10.4, cage=True)
    g.hose("galv", [(1.62, 0, .4), (1.62, 0, 9.9), (1.5, 0, 10.3), (1.15, 0, 10.45), (.5, 0, 10.45)], .06, 10)
    g.round_collider(0, 0, 1.5, 3.7, 10, 3)
    g.collider((0, 0, 2.6), (1.2, 1.2, 2.2))

    g.asset("Stack")
    g.mass("quay", (0, 0, .3), (2.2, 2.2, .6))
    g.lathe(["sheet"]*4+["oxblood", "chalk", "oxblood", "wire"], [(0, .6), (.8, .6), (.8, .75), (.62, .8), (.55, 12), (.54, 13.2), (.53, 14.4), (.52, 15.6), (0, 15.4)], n=30)
    for i in range(8):
        a = tau*i/8
        g.box("sheet", (.72*cos(a), .72*sin(a), .95), (.26, .03, .5), degrees(a))
    for i in range(3):
        a = tau*i/3+.4
        g.cyl("wire", (.55*cos(a), .55*sin(a), 11.5), (3.6*cos(a), 3.6*sin(a), 0), .018, 6)
    g.collider((0, 0, 8), (1.1, 1.1, 15))


def valve(g, x, y, z, r, wheel=True):
    """Flanged body with a hand wheel."""
    for d in (-1, 1):
        g.lathe("galv", [(0, d*2.2*r-.02), (r*1.75, d*2.2*r-.02), (r*1.75, d*2.2*r+.02), (0, d*2.2*r+.02)], (x, y, z), "x", 18)
    g.ball("teal", (x, y, z), (r*2.1, r*1.5, r*1.5), 16)
    if wheel:
        g.cyl("wire", (x, y, z), (x, y, z+r*3.6), r*.3, 10)
        R = r*1.7
        g.hose("oxblood", [(x+R*cos(tau*i/20), y+R*sin(tau*i/20), z+r*3.6) for i in range(20)], r*.17, 6, True)
        for i in range(2):
            a = pi*i/2
            g.cyl("oxblood", (x-R*cos(a), y-R*sin(a), z+r*3.6), (x+R*cos(a), y+R*sin(a), z+r*3.6), r*.12, 6)


LINES = ((-.5, .13, "galv"), (-.05, .19, "box_ochre"), (.42, .13, "oxblood"))
LOW, HIGH = .5, 4.6


def flange(g, p, axis, r, mat="galv"):
    g.lathe(mat, [(0, -.035), (r*1.5, -.035), (r*1.5, .035), (0, .035)], p, axis, 20)


def pipes(g):
    """Three lines on one pitch. Every section starts and ends flush, so they join up."""
    g.asset("Pipes_6m", "Plant")
    for y, r, mat in LINES:
        g.cyl(mat, (-3, y, LOW), (3, y, LOW), r, 20)
        for x in (-2.96, 2.96):
            flange(g, (x, y, LOW), "x", r)
        for x in (-1.8, 1.8):
            g.lathe("galv", [(r-.01, x-.03), (r+.015, x-.03), (r+.015, x+.03), (r-.01, x+.03)], (0, y, LOW), "x", 20)
    for x in (-1.8, 1.8):
        g.box("cement", (x, 0, .1), (.34, 1.4, .2))
        g.box("wire", (x, 0, .24), (.12, 1.3, .1))
        for y, r, _ in LINES:
            g.box("wire", (x, y, (LOW-r+.27)/2), (.08, .12, LOW-r-.25))
    g.collider((0, 0, .36), (6, 1.24, .66))
    g.asset("Pipes_Valves")
    for y, r, mat in LINES:
        g.cyl(mat, (-1.5, y, LOW), (1.5, y, LOW), r, 20)
        for x in (-1.46, 1.46):
            flange(g, (x, y, LOW), "x", r)
    for k, (y, r, _) in enumerate(LINES):
        valve(g, (-.7, 0, .7)[k], y, LOW, r*.95)
    g.box("cement", (0, 0, .1), (.34, 1.4, .2))
    g.box("wire", (0, 0, .24), (.12, 1.3, .1))
    g.collider((0, 0, .4), (3, 1.24, .8))
    g.asset("Pipes_Corner")
    # From -X round to +Y.
    for y, r, mat in LINES:
        R = .9-y
        path = [(-1.5, y, LOW), *[(-.9+R*sin(a), .9-R*cos(a), LOW) for a in (pi*i/20 for i in range(11))], (-y, 1.5, LOW)]
        g.hose(mat, path, r, 20)
        flange(g, (-1.46, y, LOW), "x", r)
        flange(g, (-y, 1.46, LOW), "y", r)
    g.box("cement", (-.27, .27, .1), (1.3, .3, .2), -45)
    for y in (-.4, 0, .4):
        g.box("wire", (-.27-y*.7, .27+y*.7, .28), (.1, .1, .2), 45)
    g.collider((-.75, 0, .36), (1.5, 1.24, .66))
    g.collider((0, .75, .36), (1.24, 1.5, .66))
    g.asset("Pipes_Riser")
    # Low lines at -X climb to the height of the bridge at +X.
    for k, (y, r, mat) in enumerate(LINES):
        x = -.4+k*.4
        q = .35
        low = [(x-q+q*sin(a), y, LOW+q-q*cos(a)) for a in (pi*i/16 for i in range(9))]
        top = [(x+q-q*cos(a), y, HIGH-q+q*sin(a)) for a in (pi*i/16 for i in range(9))]
        g.hose(mat, [(-1.5, y, LOW), *low, *top, (1.5, y, HIGH)], r, 20)
        flange(g, (-1.46, y, LOW), "x", r)
        flange(g, (1.46, y, HIGH), "x", r)
        flange(g, (x, y, 1.5), "z", r)
        g.collider((x, y, 2.5), (2*r, 2*r, 4))
    g.box("cement", (-1.05, 0, .1), (.34, 1.4, .2))
    g.box("wire", (-1.05, 0, .24), (.12, 1.3, .1))
    g.collider((-.95, 0, .36), (1.1, 1.24, .66))
    g.collider((.95, 0, HIGH), (1.1, 1.24, .4))
    g.asset("Pipes_Bridge")
    for x in (-2.6, 2.6):
        for s in (-1, 1):
            g.ibeam("teal", (x, s*.95, .2), (x, s*.95, HIGH+.75), .18, .18)
            g.box("quay", (x, s*.95, .1), (.5, .5, .2))
            g.collider((x, s*.95, 2.6), (.2, .2, 5.2))
        g.strut("teal", (x, -.95, .7), (x, .95, 3.9), .07)
        for z in (HIGH-.3, HIGH+.7):
            g.ibeam("teal", (x, -.95, z), (x, .95, z), .14, .18)
    for s in (-1, 1):
        g.ibeam("teal", (-3, s*.95, HIGH-.3), (3, s*.95, HIGH-.3), .14, .2)
        g.strut("teal", (-2.6, s*.95, HIGH-1.3), (-1.6, s*.95, HIGH-.4), .07)
        g.strut("teal", (2.6, s*.95, HIGH-1.3), (1.6, s*.95, HIGH-.4), .07)
    for y, r, mat in LINES:
        g.cyl(mat, (-3, y, HIGH), (3, y, HIGH), r, 20)
        for x in (-2.96, 2.96):
            flange(g, (x, y, HIGH), "x", r)
        for x in (-2.6, 2.6):
            g.box("wire", (x, y, HIGH-r-.03), (.1, .16, .1))
    g.box("galv", (0, 0, HIGH+.82), (6, .5, .06))
    g.collider((0, 0, HIGH), (6, 1.24, .4))
    g.collider((0, 0, HIGH+.82), (6, .5, .08))


def machines(g):
    g.asset("Generator", "Plant")
    g.box("wire", (0, 0, .12), (3.0, 1.2, .24))
    g.prism("box_ochre", [(-1.45, .24), (-1.45, 1.6), (-1.35, 1.72), (1.35, 1.72), (1.45, 1.6), (1.45, .24)], .56, .04)
    for s in (-1, 1):
        for x in (-.95, 0, .95):
            g.box("box_ochre", (x, s*.565, .95), (.86, .02, 1.2))
            g.box("wire", (x+.34, s*.58, .95), (.04, .03, .14))
        for x in (-.95, 0):
            for i in range(7):
                g.box("wire", (x, s*.58, 1.08+i*.06), (.6, .02, .03))
    for i in range(12):
        g.box("wire", (1.455, 0, .5+i*.085), (.02, .9, .045))
    g.box("wire", (.95, -.58, 1.25), (.5, .02, .32))
    for i in range(3):
        g.cyl("chalk", (.8+i*.15, -.59, 1.32), (.8+i*.15, -.6, 1.32), .05, 14)
    g.hose("wire", [(-.9, .2, 1.7), (-.9, .2, 2.05), (-.95, .2, 2.15), (-1.15, .2, 2.2)], .06, 10)
    g.box("indicator", (.95, -.577, .62), (.3, .006, .26))
    g.collider((0, 0, .86), (3, 1.2, 1.72))
    g.asset("Transformer")
    g.box("quay", (0, 0, .1), (2.6, 2.0, .2))
    g.box("binsteel", (0, 0, 1.05), (1.7, 1.0, 1.6))
    g.box("binsteel", (0, 0, 1.88), (1.85, 1.15, .08))
    for s in (-1, 1):
        for i in range(11):
            g.box("binsteel", (-.7+i*.14, s*.68, 1.05), (.03, .36, 1.35))
        for z in (.45, 1.65):
            g.cyl("binsteel", (-.75, s*.68, z), (.75, s*.68, z), .05, 10)
    for x in (-.5, 0, .5):
        g.lathe("oxblood", [(0, 1.9), (.1, 1.9)]+[(r, 1.98+i*.06+d) for i in range(5) for r, d in ((.06, 0), (.12, .02), (.06, .04))]+[(.04, 2.3), (.04, 2.4), (0, 2.4)], (x, .2, 0), n=16)
    g.cyl("binsteel", (-.7, -.25, 2.15), (.5, -.25, 2.15), .18, 20)
    g.box("binsteel", (-.4, -.25, 1.98), (.1, .2, .2))
    g.box("safety", (.3, -.8605, 1.2), (.4, .004, .36))
    g.face("wire", [(.18, -.864, 1.08), (.42, -.864, 1.08), (.3, -.864, 1.3)])
    g.collider((0, 0, .96), (1.85, 1.72, 1.92))
    g.collider((0, 0, .1), (2.6, 2.0, .2))
    g.asset("SwitchCabinet")
    g.box("quay", (0, 0, .06), (1.7, .6, .12))
    for i, x in enumerate((-.4, .4)):
        g.box("box_grey", (x, 0, 1.0), (.79, .5, 1.76))
        g.box("box_grey", (x, -.255, 1.0), (.7, .02, 1.64))
        g.box("wire", (x+.27, -.275, 1.05), (.04, .03, .16))
        for k in range(5):
            g.box("wire", (x, -.268, .34+k*.05), (.4, .01, .022))
    g.box("box_grey", (0, -.03, 1.91), (1.72, .66, .05))
    g.box("safety", (-.4, -.267, 1.5), (.2, .006, .18))
    g.collider((0, 0, .97), (1.62, .54, 1.94))
    g.asset("Gas_Cage")
    for x in (-.85, .85):
        for y in (-.4, .4):
            g.box("galv", (x, y, 1.0), (.05, .05, 2.0))
    g.box("galv", (0, 0, .05), (1.75, .85, .05))
    g.box("sheet", (0, 0, 2.03), (1.95, 1.05, .05))
    for z in (.7, 1.3, 1.95):
        for y in (-.4, .4):
            g.box("galv", (0, y, z), (1.7, .03, .04))
        for x in (-.85, .85):
            g.box("galv", (x, 0, z), (.03, .8, .04))
    for i in range(14):
        for y in (-.4, .4):
            g.cyl("galv", (-.8+i*.123, y, .08), (-.8+i*.123, y, 1.95), .006, 4)
    for i in range(5):
        for j in range(2):
            bottle(g, -.62+i*.31, -.17+j*.34, .075, ("box_red", "box_green", "box_ochre")[(i+j) % 3])
    g.collider((0, 0, 1.03), (1.8, .9, 2.06))
    g.asset("Gas_Bottle")
    bottle(g, 0, 0, 0, "box_red")
    g.collider((0, 0, .75), (.24, .24, 1.5))
    g.asset("Vent_Unit")
    g.box("galv", (0, 0, .06), (2.2, 1.3, .12))
    g.box("box_grey", (0, 0, .75), (2.1, 1.2, 1.26))
    for x in (-.5, .5):
        g.lathe(["wire", "wire", "black"], [(.42, 0), (.46, 0), (.46, .16), (.0, .1)], (x, 0, 1.38), n=26)
        for r in (.15, .28, .4):
            g.hose("galv", [(x+r*cos(tau*i/20), r*sin(tau*i/20), 1.54) for i in range(20)], .008, 5, True)
        for i in range(3):
            a = pi*i/3
            g.cyl("galv", (x-.45*cos(a), -.45*sin(a), 1.54), (x+.45*cos(a), .45*sin(a), 1.54), .01, 5)
        for i in range(9):
            g.box("wire", (x, -.605, .35+i*.09), (.85, .02, .05))
    g.collider((0, 0, .77), (2.1, 1.2, 1.54))
    g.asset("Pump")
    g.box("quay", (0, 0, .1), (2.0, .9, .2))
    g.lathe(["wire", "teal", "teal", "teal", "wire"], [(0, -.85), (.2, -.85), (.27, -.78), (.27, -.1), (.2, -.02), (0, 0)], (0, 0, .55), "x", 24)
    for i in range(16):
        a = tau*i/16
        g.strut("teal", (-.72, .27*cos(a), .55+.27*sin(a)), (-.14, .27*cos(a), .55+.27*sin(a)), .02, .05)
    g.box("wire", (-.45, 0, .27), (.5, .5, .14))
    g.cyl("galv", (0, 0, .55), (.3, 0, .55), .05, 12)
    g.lathe("oxblood", [(0, -.14), (.3, -.14), (.36, -.08), (.36, .08), (.3, .14), (0, .14)], (.45, 0, .58), "x", 28)
    g.cyl("oxblood", (.45, 0, .7), (.45, 0, 1.15), .11, 18)
    flange(g, (.45, 0, 1.15), "z", .11)
    g.cyl("oxblood", (.5, 0, .58), (.95, 0, .58), .13, 18)
    flange(g, (.95, 0, .58), "x", .13)
    g.box("wire", (.45, 0, .22), (.3, .4, .1))
    g.collider((0, 0, .5), (2, .9, 1.0))


def bottle(g, x, y, z, mat):
    g.lathe([mat]*6+["galv"]*3, [(0, .02), (.105, 0), (.115, .03), (.115, 1.15), (.095, 1.24), (.05, 1.31), (.04, 1.35), (.055, 1.36), (.055, 1.48), (0, 1.5)], (x, y, z), n=18)


def walkways(g):
    H = 3.0
    g.asset("Walkway_4m", "Plant")
    deck(g, 0, 0, 4, 1.4, H)
    g.rail([(-2, -.68, H), (2, -.68, H)])
    g.rail([(-2, .68, H), (2, .68, H)])
    for s in (-1, 1):
        g.ibeam("teal", (-1.6, s*.55, 0), (-1.6, s*.55, H-.2), .14, .14)
        g.box("wire", (-1.6, s*.55, .015), (.3, .3, .03))
        g.collider((-1.6, s*.55, H/2), (.15, .15, H))
    g.strut("teal", (-1.6, -.55, .5), (-1.6, .55, 2.5), .06)
    g.asset("Walkway_Corner")
    deck(g, 0, 0, 1.4, 1.4, H)
    g.rail([(-.68, .68, H), (.68, .68, H), (.68, -.68, H)])
    for x, y in ((-.55, .55), (.55, .55), (.55, -.55), (-.55, -.55)):
        g.ibeam("teal", (x, y, 0), (x, y, H-.2), .14, .14)
        g.collider((x, y, H/2), (.15, .15, H))
    g.asset("Walkway_Stairs")
    # Fifteen steps to three metres. Join the top at +X to a walkway.
    g.flight(-2.1, 0, 0, 15, 1.2)
    for s in (-1, 1):
        g.ibeam("teal", (1.7, s*.62, 0), (1.7, s*.62, 2.45), .12, .12)
        g.collider((1.7, s*.62, 1.2), (.14, .14, 2.4))


def deck(g, x, y, w, d, z):
    for s in (-1, 1):
        g.ibeam("teal", (x-w/2, y+s*(d/2-.04), z-.13), (x+w/2, y+s*(d/2-.04), z-.13), .1, .2)
    n = round(w/.045)
    for i in range(n+1):
        g.box("galv", (x-w/2+.004+(w-.008)*i/n, y, z-.015), (.008, d-.1, .03))
    for k in range(int(d/.2)):
        g.box("galv", (x, y-d/2+.12+k*.2, z-.006), (w, .008, .01))
    g.collider((x, y, z-.08), (w, d, .16))


def lights(g):
    g.asset("LightMast", "Plant")
    g.mass("quay", (0, 0, .3), (.9, .9, .6))
    g.cyl("galv", (0, 0, .6), (0, 0, 12), .17, 12, .09)
    for i in range(6):
        a = tau*i/6
        g.box("wire", (.2*cos(a), .2*sin(a), .62), (.06, .06, .05))
    g.box("wire", (0, -.17, 1.4), (.18, .06, .5))
    g.box("galv", (0, 0, 11.9), (2.4, .1, .1))
    for x in (-1, -.35, .35, 1):
        for s in (-1, 1):
            g.prism("wire", [(x-.2, 11.98), (x-.17, 12.36), (x+.17, 12.36), (x+.2, 11.98)], .09, .02, s*.2)
            g.face("lampglass", [(x-.17, s*.292, 12.0), (x+.17, s*.292, 12.0), (x+.15, s*.292, 12.33), (x-.15, s*.292, 12.33)][::-s])
    g.collider((0, 0, 6.2), (.3, .3, 11.4))
    g.asset("WallLamp")
    # Mount the back at Y zero.
    g.box("wire", (0, -.02, 0), (.16, .04, .22))
    g.hose("galv", [(0, -.03, .04), (0, -.2, .18), (0, -.42, .22), (0, -.55, .16), (0, -.57, .08)], .022, 8)
    g.lathe(["teal", "teal", "teal", "lampglass"], [(0, .1), (.07, .1), (.1, .03), (.24, -.08), (0, -.05)], (0, -.57, 0), n=24)


def build(g):
    tanks(g)
    pipes(g)
    machines(g)
    walkways(g)
    lights(g)

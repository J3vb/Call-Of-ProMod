"""Three-ton desert truck of our own design. Nose is +X, ground is zero."""
from math import cos, pi, sin, tau
from random import Random

from army import cloth, crate
from hillside import pillow
from shape import beam, boulder, lathe


def loft(g, mat, rings):
    g.closed([(mat, rings[0][::-1]), (mat, rings[-1])]+[(mat, (a[i-1], a[i], b[i], b[i-1])) for a, b in zip(rings, rings[1:]) for i in range(len(a))])


def hood(w, h, base, x, n=10):
    """Rounded bonnet section, from the lower left edge over the top."""
    pts = [(x, -w/2, base)]
    for i in range(n+1): a = pi*(1-i/n); c, s = cos(a), sin(a); pts.append((x, w/2*abs(c)**.55*(1 if c > 0 else -1), base+h*(.45+.55*s**.6)))
    return pts+[(x, w/2, base)]


def wheel(g, x, y, r=.47, w=.24, rim="army_sand", burnt=False, z=None):
    from mathutils import Matrix
    s = 1 if y > 0 else -1; z = r if z is None else z; m = Matrix.Rotation(-s*pi/2, 3, "X"); at = (x, y, z)
    if not burnt:
        lathe(g, "rubber", [(r*.62, -w/2), (r*.8, -w*.52), (r*.94, -w*.48), (r, -w*.32), (r*1.005, 0), (r, w*.32), (r*.94, w*.48), (r*.8, w*.52), (r*.62, w/2), (r*.6, 0)], at, 32, m, True)
        for i in range(28):
            a = i*tau/28
            for e in (-1, 1): g.box("rubber", (x+(r+.003)*cos(a), y+e*w*.25, z+(r+.003)*sin(a)), (.045, w*.4, .045) if abs(sin(a)) > .7 else (.03, w*.4, .06))
    lathe(g, rim, [(r*.66, -w*.3), (r*.66, w*.46), (r*.6, w*.46), (r*.55, w*.2), (r*.34, w*.1), (r*.3, w*.28), (r*.14, w*.36), (r*.12, w*.5), (.02, w*.5)], at, 28, m)
    for i in range(6): a = i*tau/6; p = (x+r*.23*cos(a), z+r*.23*sin(a)); g.cyl("wire", (p[0], y+s*w*.28, p[1]), (p[0], y+s*w*.42, p[1]), .018, 6)


def truck(g, name="Truck", canopy=True, wreck=False, paint="army_sand"):
    g.asset(name); r = Random(301+wreck); body = "burnt" if wreck else paint; dark = "burnt_dark" if wreck else "wire"; wood = "charred" if wreck else "wood"
    low = -.2 if wreck else 0; front, rear = 1.75, -1.45
    for s in (-1, 1):
        beam(g, dark, (2.5, s*.4, .72), (-2.75, s*.4, .78), .08, .15)
        if not wreck or s > 0: wheel(g, front, s*.82, burnt=wreck, rim=body, z=.47 if not wreck else .33)
        for o in ((0, -.27) if not wreck else (0,)): wheel(g, rear, s*(.86+o), burnt=wreck, rim=body, z=.47 if not wreck else .33)
        for x in (front, rear):
            for k in range(3): beam(g, dark, (x-.5+k*.1, s*.52, .6-k*.028), (x+.5-k*.1, s*.52, .6-k*.028), .06, .02)
    for x in (front, rear): g.cyl(dark, (x, -.8, .47), (x, .8, .47), .05, 10); g.ball(dark, (x, 0 if x < 0 else .2, .47), (.17, .19, .17), 12)
    g.cyl(dark, (1.2, 0, .68), (rear, 0, .5), .04, 8)
    for x in (2.1, .4, -.6, -2.6): beam(g, dark, (x, -.42, .74), (x, .42, .74), .07, .1)
    # Bonnet, grille and lamps.
    loft(g, body, [hood(w, h, .84, x) for x, w, h in ((1.02, 1.12, .72), (1.1, 1.1, .71), (1.8, .92, .64), (2.32, .8, .59))]); loft(g, body, [hood(.86, .66, .8, 2.3), hood(.86, .66, .8, 2.42)])
    loft(g, "black", [hood(.72, .55, .85, 2.38), hood(.72, .55, .85, 2.425)])
    for i in range(9): y = -.3+i*.075; h = .5*(1-(abs(y)/.42)**3*.25); g.box(body, (2.44, y, .87+h/2), (.03, .022, h))
    g.cyl(dark, (2.36, 0, 1.45), (2.36, 0, 1.51), .045, 10)
    for s in (-1, 1):
        for i in range(9): x = 1.28+i*.085; w = .5-(x-1.1)*.085; g.box("black", (x, s*(w+.012), 1.15), (.03, .05, .2))
        g.cyl(body, (2.2, s*.6, 1.13), (2.42, s*.6, 1.13), .06, 16, .115); g.cyl("dustyglass" if not wreck else "black", (2.415, s*.6, 1.13), (2.425, s*.6, 1.13), .1, 16); beam(g, dark, (2.2, s*.6, 1.05), (2.2, s*.45, .8), .035, .035)
        # Sheet wing with a rolled edge, running into the step.
        arc = [(front+.68*cos(a), .47+.66*sin(a)) for a in (pi*(.02+i*.8/12) for i in range(13))]+[(1.05, .74), (.9, .62)]
        if not (wreck and s < 0):
            y0, y1 = s*.5, s*1.02; cloth(g, body, [[(x, y, z) for x, z in arc] for y in (y0, y1)], .02); g.tube(body, [(x, y1, z-.01) for x, z in arc], .017, 6)
        g.box(body, (.4, s*.83, .6), (1.1, .4, .035)); g.box(dark, (.4, s*.83, .625), (1, .32, .012))
        for x in (0, .8): beam(g, dark, (x, s*.42, .7), (x, s*.95, .58), .04, .04)
    beam(g, body, (2.66, -.98, .72), (2.66, .98, .72), .07, .17, (0, 0, 1))
    for s in (-1, 1): beam(g, dark, (2.3, s*.4, .72), (2.65, s*.4, .72), .06, .1); g.tube(dark, [(2.7, s*.55, .66), (2.78, s*.55, .66), (2.78, s*.55, .58), (2.7, s*.55, .58)], .015, 6)
    # Open cab with cut-down doors.
    g.box(body, (.45, 0, .84), (1.2, 1.6, .06)); g.box(body, (1.02, 0, 1.2), (.05, 1.6, .74)); g.box(body, (-.13, 0, 1.38), (.05, 1.66, 1.1)); g.box("wire", (.99, .4, 1.38), (.03, .5, .14))
    for s in (-1, 1):
        if not (wreck and s > 0):
            pts = [(.98, .84), (.98, 1.52), (.72, 1.5), (.42, 1.3), (.02, 1.3), (.02, .84)]; loft(g, body, [[(x, s*y, z) for x, z in pts] for y in (.79, .825)]); g.box("wire", (.14, s*.84, 1.22), (.12, .03, .03))
        beam(g, body, (1.0, s*.76, 1.5), (.9, s*.74, 2.12), .05, .05); beam(g, body, (-.12, s*.8, 1.9), (-.12, s*.78, 2.16), .05, .05)
    for z, h in ((1.58, .05), (2.12, .1)): beam(g, body, (.99-(z-1.5)*.16, -.76, z), (.99-(z-1.5)*.16, .76, z), .045, h)
    beam(g, body, (.94, 0, 1.55), (.89, 0, 2.12), .04, .04)
    if not wreck:
        for s in (-1, 1): g.closed([("dustyglass", p) for p in [[(.965, s*.03, 1.6), (.965, s*.73, 1.6), (.89, s*.72, 2.08), (.89, s*.03, 2.08)], [(.955, s*.03, 1.6), (.88, s*.03, 2.08), (.88, s*.72, 2.08), (.955, s*.73, 1.6)]]])
        cloth(g, "canvas", [[(1.0-i*.2, y, 2.15+.05*cos(y*2)-.02*abs(sin(i*1.57))) for i in range(7)] for y in (-.84, -.5, 0, .5, .84)], .02)
        for s in (-1, 1): cloth(g, "canvas", [[(1-i*.2, s*(.84+.012*sin(i*2)), 2.18-k*.1) for i in range(7)] for k in range(2)], .01)
        for y in (-.4, .4): pillow(g, "leather", (.2, y, 1.02), (.55, .66, .22), 0, 4, 16, 6, .4); pillow(g, "leather", (-.03, y, 1.38), (.18, .66, .6), 0, 5, 16, 6, .4)
        g.cyl("wire", (.98, .4, 1.2), (.66, .4, 1.46), .018, 7)
    ring = [(.64+.13*sin(a), .4+.21*cos(a), 1.48+.17*sin(a)) for a in (i*tau/18 for i in range(19))]; g.tube(dark, ring, .014, 6)
    for a in (0, 6, 12): g.cyl(dark, (.65, .4, 1.47), ring[a], .01, 5)
    # Boarded bed.
    x0, x1, z = -2.85, -.25, 1.06; mid = (x0+x1)/2
    for i in range(6): x = x0+.2+i*.45; beam(g, wood, (x, -.95, z-.09), (x, .95, z-.09), .09, .1)
    for i in range(10):
        if not wreck or r.random() < .55: beam(g, wood, (x0, -.9+i*.2, z), (x1-(r.uniform(0, 1.4) if wreck else 0), -.9+i*.2, z), .19, .035)
    for s in (-1, 1):
        for k in range(3):
            if not wreck or (k+s) % 3: beam(g, wood if wreck else paint, (x0+(r.uniform(0, 1) if wreck else 0), s*1.01, z+.13+k*.19), (x1, s*1.01, z+.13+k*.19), .03, .18)
        for i in range(5): beam(g, dark, (x0+.1+i*.6, s*1.035, z-.12), (x0+.1+i*.6, s*1.035, z+.62), .05, .025, (1, 0, 0))
    for x in (x1,)+((x0,) if not wreck else ()):
        for k in range(3): beam(g, wood if wreck else paint, (x, -1, z+.13+k*.19), (x, 1, z+.13+k*.19), .03, .18)
    if not wreck:
        for s in (-1, 1): beam(g, dark, (x0-.025, s*.6, z-.1), (x0-.025, s*.6, z+.62), .05, .025, (1, 0, 0)); g.box("rust", (x0-.03, s*.9, .92), (.05, .12, .08))
    top = lambda t: (abs(cos(pi*t))**.6*(1 if t < .5 else -1), z+.62+1.12*sin(pi*t)**.6)
    hoops = [x0+.06, x0+.85, x0+1.7, x1-.05]
    for x in hoops if not canopy else (x0+.06, x1-.05):
        if wreck and x == hoops[1]: continue
        lean = r.uniform(-.25, .25) if wreck else 0; g.tube(dark if wreck else "metal", [(x, 1.0, z+.3)]+[(x+lean*sin(pi*i/16), *top(i/16)) for i in range(17)]+[(x, -1.0, z+.3)], .018, 6)
    if canopy:
        rows = []
        for i in range(25):
            x = x0+(x1-x0)*i/24; sag = .055*abs(sin((i/24)*pi*3)); row = []
            for j in range(23): t = j/22; y, h = top(t); row.append((x, y*1.018*(1-sag*.5)+.006*sin(i*2.1+j), h+.025-sag*sin(pi*t)))
            low1, low2 = (x, row[0][1]*1.01, z+.38+.02*sin(i*1.3)), (x, row[-1][1]*1.01, z+.38+.02*sin(i*1.7)); rows.append([low1]+row+[low2])
        cloth(g, "canvas", rows, .015); a = rows[-1]; cloth(g, "canvas", [a, [(x1+.03, y*.02, z+.4+(h-z-.4)*.5) for _, y, h in a]], .01)
        for i in range(0, 25, 4):
            for q in (rows[i][0], rows[i][-1]): g.tube("sacking", [q, (q[0], q[1]*1.005, z+.1)], .008, 5)
        crate(g, x1-.6, -.45, z+.02, (.95, .46, .38), 1.57); crate(g, x1-.6, .3, z+.02, (.95, .46, .38), 1.5, "wood"); crate(g, x1-.62, -.1, z+.44, (.95, .46, .38), 1.62)
    elif not wreck:
        for i in range(5): pillow(g, "sandbag", (x0+.55+i*.4, -.55 if i % 2 else .45, z+.13), (.6, .36, .22), i*.7, i, 18, 7, .66, .008)
    g.box(body, (-.02, -.72, .72), (.75, .3, .3)); g.cyl(dark, (-.02, -.9, .82), (-.02, -.95, .82), .05, 10)
    if wreck:
        g.current["verts"] = [(x, y, z+low+.13+y*.09-x*.02) for x, y, z in g.current["verts"]]; g.index = {}
        for _ in range(60): boulder(g, r, (r.uniform(-3, 3), r.uniform(-1.5, 1.5), -.03), r.uniform(.03, .08), r.choice(("burnt_dark", "burnt", "charred")))
        pts = [(1.9+.5*cos(i*tau/16), -1.45+.5*sin(i*tau/16), .07) for i in range(17)]; g.tube("charred", pts, .06, 6)
    c = low
    for a, b in (((1.75, 0, .95+c), (1.8, 2.05, .8)), ((.45, 0, 1.05+c), (1.2, 1.7, .95)), ((mid, 0, 1.3+c), (2.65, 2.1, .85)), ((-.1, 0, .72+c), (5.2, 1, .35))): g.collider(a, b)
    if canopy: g.collider((mid, 0, 2.2), (2.65, 2.05, 1.1))
    if not wreck: g.collider((.45, 0, 2.15), (1.25, 1.7, .12))
    for x in (rear,): g.collider((x, 0, .45), (.95, 2.05, .9))


def truck_covered(g): truck(g)
def truck_open(g): truck(g, "TruckOpen", False, False, "army_green")
def truck_wreck(g): truck(g, "TruckWreck", False, True)


MODELS = dict(Truck=truck_covered, TruckOpen=truck_open, TruckWreck=truck_wreck)

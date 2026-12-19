"""Plaza buildings reconstructed from the supplied street and interior photographs.

Metres, +Z up. Local -Y faces the square before the site rotates each asset.
Unseen rooms are inferred. All three stairs ascend towards local +Y.
"""
from math import cos, sin, tau
from random import Random

import architecture
from blocks import Elevation, solid


GROUND = .08
RISE = 3.42


def close_bay(wall, x, width, base, sill, overhead=False):
    """Recessed timber shutters or corrugated slats in a real, solid inset panel."""
    h = 2.6 - sill
    z = base + sill
    wall.box("wood_dark", x, -.195, z+h/2, width+.008, .16, h+.008)
    span = (width, .16, h) if wall.axis[0] else (.16, width, h)
    wall.g.collider(wall.point(x, -.195, z+h/2), span)
    if overhead:
        for i in range(25):
            wall.box("metal", x, -.101, z+(i+.5)*h/25, width, .031, h/25-.009)
        for side in (-1, 1):
            wall.box("wood_dark", x+side*(width/2-.052), -.06, z+h/2, .092, .081, h)
            wall.box("rust", x+side*.37, -.061, z+.35, .154, .059, .099)
            wall.box("black", x+side*.37, -.03, z+.35, .094, .015, .048)
        wall.box("cement", x, -.072, z+.055, width, .091, .11)
    else:
        for sign in (-1, 1):
            mid = x+sign*width/4
            for dx in (-1,1):
                wall.box("silt", mid+dx*(width/4-.045), -.067, z+h/2, .074, .1, h-.04)
            rows = round(h/.102)
            for i in range(rows):
                wall.box("silt", mid, -.083, z+(i+.5)*h/rows, width/2-.15, .065, h/rows-.019)
            for level in (.15,h-.15):
                wall.box("wood_dark", mid, -.047, z+level, width/2-.081, .046, .094)
                wall.box("rust", mid+sign*(width/4-.136), -.018, z+level, .184, .024, .053)


def walls(g, width, depth, base, skin, cuts, center=(0, 0), trim="cement", closed=False, arcade=False):
    x, y = center
    front = Elevation(g, (x, y-depth/2), (1, 0))
    back = Elevation(g, (x, y+depth/2), (-1, 0))
    left = Elevation(g, (x-width/2, y), (0, -1))
    right = Elevation(g, (x+width/2, y), (0, 1))
    front.width = back.width = width
    left.width = right.width = depth-.56
    order = front, back, left, right
    for wall, holes in zip(order, cuts, strict=True):
        wall.wall(skin, trim, base, holes)
        # A masonry arcade gets separate inset gates behind its arches.
        if closed and not (arcade and wall is front):
            for x, w, sill in holes:
                close_bay(wall, x, w, base, sill, overhead=not sill and base == GROUND)
    return order


def flight(g, width, depth, x, run, z):
    """Slab with an open, repeatable stairwell and unobstructed return aisle."""
    for a, b in ((-width/2, x-1.11), (x+1.11, width/2)):
        solid(g, "cement", ((a+b)/2, 0, z-.11), (b-a, depth, .22))
    for s in (-1, 1):
        solid(g, "cement", (x, s*(depth+run)/4, z-.11), (2.22, (depth-run)/2, .22))
    step = run/18
    for i in range(18):
        y = (i-8.5)*step
        top = z-RISE+(i+1)*.19
        solid(g, "cement", (x, y, top-.096), (2.22, step, .192))
        g.box("chalk", (x, y-step/2, top-.027), (2.22, .052, .061))
    # Keeps the underside of the lowest flight out of the playable volume.
    inner = x-1.2 if x > 0 else x+1.2
    if z < 4:
        solid(g, "brick", (inner, 0, z-1.82), (.18, run, 3.2))
        solid(g, "brick", (x, run/2-.121, z-1.92), (2.22, .19, 3.0))
    solid(g, "plaster", (inner, 0, z+.47), (.18, run, .94))
    g.box("wood_dark", (inner, 0, z+.95), (.225, run+.025, .081))
    # Continuous handrail on the opposite side.
    rail = x+(.97 if x > 0 else -.97)
    g.cyl("wood_dark", (rail, -run/2, z-RISE+1), (rail, run/2, z+1), .048)
    for i in range(7):
        y = run*(i/6-.5)
        t = z-RISE+i*RISE/6
        g.cyl("metal", (rail, y, t-.04), (rail, y, t+1), .026)


def parapet(g, width, depth, z, mat="limestone", h=.92):
    for s in (-1, 1):
        for x, y, w, d in ((0, s*(depth/2-.136), width, .272),
                           (s*(width/2-.136), 0, .272, depth-.544)):
            solid(g, mat, (x, y, z+h/2), (w, d, h))
            g.box("cement", (x, y, z+h), (w+.06, d+.055, .061))


def balcony(g, x, y, width, z, timber=True, slab=True):
    if slab:
        solid(g, "cement", (x, y+1, z-.11), (width, 2, .22))
    mat = "silt" if timber else "limestone"
    solid(g, mat, (x, y+.077, z+.432), (width, .154, .864))
    for s in (-1, 1):
        solid(g, mat, (x+s*(width/2-.077), y+1.075, z+.432), (.154, 1.85, .864))
    g.box("wood_dark", (x, y+.072, z+.872), (width+.06, .202, .095))
    if timber:
        count = round(width/.147)
        for j in range(count):
            g.box("wood_dark" if j % 8 == 3 else "silt",
                  (x+width*((j+.5)/count-.5), y-.012, z+.426),
                  (width/count-.016, .045, .832))
    else:
        for s in (-1, 1):
            for i in range(8):
                g.box("metal", (x+s*2.7+.17*(i-3), y-.027, z+.442), (.058, .07, .856))


def lettering(w, x, d, z, scale, paint, pharmacy=False):
    """Painted sign strokes, read from the exterior."""
    marks = [
        [(1.57,.72),(1.57,.29),(1.42,.25),(1.33,.41),(1.26,.27),(1.08,.27),(.98,.44),
         (.91,.26),(.64,.26),(.62,.85)],
        [(.4,.82),(.45,.32),(.28,.29),(.18,.4),(.08,.31),(.13,.14),(.35,.07),(.48,.13)],
        [(1.21,.68),(1.24,.7)], [(1.42,.81),(1.44,.83)], [(1.25,.95),(1.27,.97)],
        [(.25,-.08),(.29,-.06)], [(.44,-.06),(.47,-.04)]
    ]
    if pharmacy:
        marks = [
            [(2.77,.36),(2.62,.61),(2.45,.54),(2.15,.28),(2.61,.26),(2.77,.36)],
            [(2.22,.47),(2.14,.28),(1.85,.27),(1.77,.47)],
            [(1.93,.44),(1.85,.21),(1.54,.22)], [(1.5,.58),(1.58,.26),(1.26,.21)],
            [(1.09,.86),(1.1,.37),(.96,.27),(.67,.27),(.61,.45)],
            [(.62,.29),(.45,.27),(.29,.32),(.26,.55),(.069,.43),(.05,.29),(.27,.29)],
            [(1.9,.05),(1.96,.07)], [(1.69,.06),(1.75,.08)],
            [(.58,.06),(.64,.08)], [(.43,.05),(.48,.07)],
            [(.14,.79),(.19,.81)], [(.32,.75),(.37,.79)]
        ]
    for path in marks:
        points = [w.point(x+u*scale, d, z+v*scale) for u, v in path]
        w.g.tube(paint, points, .048*scale, 6)


def cafe_signs(g):
    f = Elevation(g, (0, -9.25), (1, 0))
    f.box("cream", -3.64, .18, 3.81, 3.47, .092, .871)
    f.box("black", -3.64, .23, 3.81, 3.415, .038, .817)
    lettering(f, -4.18, .273, 3.54, .624, "cream")
    for x in (-4.94, -2.34):
        for mat, d, radius in (("ochre", .258, .363), ("black", .268, .332)):
            f.bar(mat, (x, d-.02, 3.81), (x, d, 3.81), radius, 24)
        for i in range(-3, 4):
            f.box("ochre", x+i*.068, .276, 3.81, .02, .014, .59-i*i*.021)
    # Double-sided locksmith's board visible along the shaded arcade.
    f.box("metal", -3.13, -2.06, 2.67, .073, 1.47, .102)
    for d in (-2.43,-1.49):
        f.bar("metal",(-3.13,d,2.67),(-3.13,d,3.31),.019)
    f.box("black", -3.13, -1.96, 2.34, .095, 1.26, .63)
    f.box("mustard", -3.13, -1.96, 2.34, .119, 1.198, .58)
    for sign in (-1, 1):
        x = -3.13+sign*.068
        f.bar("black", (x-sign*.017, -1.655, 2.34), (x, -1.655, 2.34), .189, 18)
        f.bar("mustard", (x, -1.588, 2.34), (x+sign*.011, -1.588, 2.34), .042, 10)
        f.box("black", x, -2.084, 2.34, .026, .651, .091)
        for i in range(4):
            f.box("black", x, -2.31+i*.107, 2.39, .027, .059, .089)
    # Vertical navy cafe board with arrow heads.
    x = -6.026
    f.box("black", x, -.29, 1.998, .443, .345, 1.917)
    f.box("cream", x, -.101, 2.01, .411, .038, 1.54)
    f.box("navy", x, -.079, 2.01, .374, .021, 1.49)
    for h in (1.162, 2.837):
        for mat, d, s in (("metal", -.098, 1), ("cream", -.077, .74)):
            f.face(mat, *((x+u*s, d, h+v*s) for u,v in
                           ((-.28,-.105),(.155,-.105),(.274,0),(.155,.105),(-.28,.105),(-.17,0))))
    for i, segments in enumerate(("adef", "acefg", "aefg", "adefg")):
        strokes = dict(a=(0,1,1,1), c=(1,0,1,1), d=(0,0,1,0),
                       e=(0,0,0,.5), f=(0,.5,0,1), g=(0,.5,1,.5))
        z = 2.39-i*.328
        for key in segments:
            a, b, c, d = strokes[key]
            f.bar("cream", (x-.087+a*.174,-.058,z+b*.247),
                  (x-.087+c*.174,-.058,z+d*.247), .014, 5)


def booth(g, x, y, z):
    for sign in (-1, 1):
        u = x+sign*.94
        solid(g, "black", (u, y, z+.215), (.628, 1.53, .43))
        g.box("leather", (u, y, z+.441), (.664, 1.55, .141))
        solid(g, "leather", (u+sign*.279, y, z+.771), (.168, 1.54, .719))
        g.cyl("leather", (u+sign*.279, y-.77, z+1.115), (u+sign*.279, y+.77, z+1.115), .084)
    solid(g, "metal", (x, y, z+.388), (.116, .185, .776))
    solid(g, "silt", (x, y, z+.81), (.849, 1.48, .096))
    g.cyl("chalk", (x, y+.31, z+.856), (x, y+.31, z+.876), .137, 16, .155)


def arcade_screen(g):
    # The wall spans the narrow return between shop and column. Its cap
    # clears the eye on foot but is low enough to see over from the pallets.
    x = -4.06
    solid(g,"brick",(x,8.85,.985),(1.86,.34,1.81))
    solid(g,"cement",(x,8.85,1.94),(1.88,.41,.1))
    for level in range(4):
        cx = x+.019*sin(2*level)
        y = 9.69
        z = level*.16
        for i in range(3):
            xx = cx+(i-1)*.605
            for j in range(3):
                g.box("wood_dark",(xx,y+(j-1)*.448,z+.08),(.153,.149,.106))
            g.box("silt",(xx,y,z+.014),(.159,1.06,.028))
        for j in range(7):
            g.box("silt" if (j+level)%4 else "wood_dark",
                  (cx,y+(j-3)*.153,z+.146),(1.396,.138,.028))
    g.collider((x,9.69,.32),(1.396,1.06,.64))


def cafe(g):
    g.asset("Cafe")
    solid(g, "cement", (0, 0, -.024), (12.8, 18.5, .208))
    f, b, l, r = walls(g, 9.55, 14.25, GROUND, "plaster", (
        [(-2.64, 2.29, .925), (-.175, 2.13, 0)], [(1.375, 2.44, 0), (3.31, 1.23, 1)],
        [(-3.775, 2.44, 0), (-.27, 1.66, 1), (4.225, 2.42, 0)], [(-5.65, 1.7, 1), (4.33, 2.39, 1)]),
        (1.625, 2.125), closed=True)
    # Front and side arcade with four different courses of square stone tiles.
    sites = [(x,-8.70) for x in (-5.4,-1.8,1.8,5.4)] + [(-5.4,y) for y in (-4.31,.27,4.4,8.52)]
    for i, (x, y) in enumerate(sites):
        solid(g, "ivory_stucco", (x,y,1.68), (.83,.83,3.2))
        for z, w in ((.13,1.04),(1.091,.988),(3.16,1.006),(3.242,1.075)):
            g.box("chalk", (x,y,z), (w,w,.092))
        for j in range(4):
            for k in (-1,1):
                for s in (-1,1):
                    stone = ("cement","brick","chalk","plaster")[(i+j+k*s)%4]
                    g.box(stone, (x+k*.233,y+s*.441,.283+.222*j), (.455,.055,.214))
                    g.box(stone, (x+s*.441,y+k*.211,.283+.222*j), (.055,.412,.214))
        Elevation(g,(x,y-.415),(1,0)).chips(0,2.13,i+8)
    cafe_signs(g)
    arcade_screen(g)
    f.scar(2.69,1.85,1.093,1.88,27)
    l.scar(1.63,1.66,1.24,2.17,28)
    f.garage(2.96,2.85)
    for z in (3.50, 6.92):
        flight(g, 12.8, 18.5, 4.8, 5.28, z)
        front, back, left, right = walls(g,12.8,16.5,z,"ivory_stucco",(
            [(-4.27,1.42,.91),(0,2.74,0),(4.18,1.52,.91)],
            [(-4.14,1.8,1.0),(.2,2.11,1.0),(4.3,1.64,.965)],
            [(-5.86,1.89,.94),(-1.9,1.76,.94),(2.01,1.46,.94),(5.64,1.82,.94)],
            [(-6.07,1.94,.97),(5.86,2.11,1.04)]), (0,1), closed=True)
        balcony(g,0,-9.25,12.8,z,z>4,False)
        front.scar(2.79,z+1.8,1.71,1.67,int(z*9))
        left.ac(.08,z+1.5)
        right.ac(2.73,z+1.41)
        back.chips(2.41,z+1.74,int(z*4))
        # Two restaurant booths along an interior wall. The end doorways lead
        # around the brick partition into the next room.
        booth(g,-1.48,-4.133,z)
        booth(g,1.23,-4.133,z)
        solid(g,"plaster",(-.11,-3.22,z+1.60),(5.69,.18,3.20))
        for x in (-1.48,1.23):
            g.box("wood_dark",(x,-3.326,z+1.805),(1.05,.05,.694))
            g.box("cream",(x,-3.358,z+1.805),(.96,.022,.591))
            for k in range(9):
                h = .232+.145*sin(k*2+x)
                g.box("metal",(x-.424+k*.106,-3.374,z+1.527+h/2),(.106,.01,h))
        for i in range(10):
            g.box("metal",(-5.61+1.015*i,1,z+3.173),(.028,15.95,.056))
        for i in range(16):
            g.box("metal",(-1.27,-6.34+.994*i,z+3.173),(9.81,.028,.056))
        g.box("cement",(0,-9.23,z-.088),(12.97,.23,.184))
    flight(g,12.8,18.5,4.8,5.28,10.34)
    parapet(g,12.8,18.5,10.34,"cement",1.01)
    architecture.dish(g,-4.32,6.85,10.34,-41)
    architecture.aerial(g,-2.61,7.36,10.34)


def pharmacy(g):
    g.asset("Pharmacy")
    solid(g,"cement",(0,0,-.024),(12.5,9.3,.208))
    f,b,l,r = walls(g,12.5,9.3,GROUND,"limestone",(
        [(1.8,2.1,0)], [(0,2.46,0), (4.11,1.52,1.04)],
        [(-1.8,2.26,0)], [(-3.21,1.84,0)]), trim="blue")
    flight(g,12.5,9.3,4.85,5.1,3.5)
    front,back,left,right = walls(g,12.5,9.3,3.5,"butter",(
        [(-4.33,1.37,.89),(-1.53,1.39,.89),(1.8,2.21,0)],
        [(-3.9,1.41,.93),(-1.12,1.26,.94),(1.23,1.46,.96),(3.8,1.5,.92)],
        [(-2.89,1.43,.95),(.33,1.37,.93),(3.05,1.46,.93)],
        [(-2.68,1.51,.94),(2.71,1.51,.87)]))
    solid(g,"cement",(0,0,6.81),(12.8,9.56,.22))
    parapet(g,12.5,9.3,6.92,"brick",1.20)
    balcony(g,1.8,-6.65,4.48,3.50,False)
    for x in (-5.85,-3.65,-1.45,.75,2.95,5.15):
        g.box("brick",(x,-4.52,8.225),(.68,.27,.25))
    # Dark mottled stone shopfront and contrasting limestone mortar joints.
    rng = Random(82)
    for wall, cuts in ((f,[(-6.25,.75),(2.85,6.25)]),
                       (l,[(-4.37,-2.93),(-.67,4.37)])):
        for start,end in cuts:
            for j in range(6):
                u = start
                while u < end-.04:
                    v = min(end,u+rng.choice((.28,.48,.54,.67)))
                    wall.box(rng.choice(("basalt","basalt","metal")), (u+v)/2,.048,
                             .747+.448*j,v-u-.021,.058,.426)
                    u = v
    for x in (-4.65,-1.65,4.85):
        f.window(x,.67,1.42,1.85,"shut")
    f.box("blue",1.8,-.138,2.614,2.13,.33,.14)
    for sign in (-1,1):
        f.box("blue",1.8+sign*1.082,-.087,1.31,.154,.402,2.53)
    f.box("cement",0,.098,3.39,12.84,.379,.22)
    f.box("paper",-.174,.099,1.66,.745,.065,1.257)
    for z in (1.13,2.19):
        f.box("red",-.174,.137,z,.75,.03,.203)
    for w,h in ((.443,.122),(.122,.443)):
        f.box("metal",-.174,.149,1.67,w,.035,h)
    # The repeated cream drugstore boards are visible from two approaches.
    for wall, x, z, width in ((front,4.49,5.33,2.49),(left,1.71,6.49,4.35)):
        wall.box("silt",x,.067,z,width+.095,.174,.941)
        wall.box("cream",x,.174,z,width,.061,.874)
        for n in range(1 if width < 3 else 2):
            lettering(wall,x-width/2+.116+n*2.08,.226,z-.302,.723,"black",True)
            for j in range(12):
                wall.box("silt",x-width/2+.38+n*2.08+j*.119,.214,
                         z-.336,.092,.012,.046+.032*cos(j))
    for x in (-4.33,-1.53):
        front.face("cream",(x-.86,.68,5.91),(x+.86,.68,5.91),
                   (x+.86,0,6.33),(x-.86,0,6.33))
        front.box("cream",x,.681,5.879,1.72,.035,.121)
    for wall,x,z,n in ((front,-3,5.17,64),(front,-.31,5.65,11),(front,4.1,4.27,66),
                       (left,1.78,4.46,86),(left,-1.33,5.71,87),(back,-2.5,5.42,88)):
        wall.chips(x,z,n)
    left.ac(1.63,5.37)
    back.ac(2.55,4.49)
    front.ac(-1.46,3.94)
    b.garage(-3.4,3.47)
    b.awning(-3.4,3.16,4.12,"blue",1.21)
    b.scar(1.93,1.41,.8,1.55,32)
    architecture.dish(g,-2.2,-2.91,6.92,133)
    architecture.dish(g,-.21,-2.91,6.92,141)
    architecture.aerial(g,4.75,2.92,6.92)
    # Interior dispensary counter and narrow shelves against the wall.
    solid(g,"silt",(-1.81,-1.13,.587),(3.34,.631,1.014))
    g.box("chalk",(-1.81,-1.13,1.108),(3.44,.707,.069))
    for x in (-4.65,-1.65):
        solid(g,"wood_dark",(x,-4.108,1.176),(2.34,.474,2.17))
        for i in range(5):
            for j in range(9):
                h = .12+.14*rng.random()
                g.box(rng.choice(("paper","blue","cream","red")), (x-.96+j*.239,-3.842,.49+i*.391+h/2),
                      (.184,.169,h))
            g.box("metal",(x,-3.84,.472+i*.391),(2.39,.282,.043))


def arches(g):
    g.asset("Arches")
    solid(g,"brick",(0,0,-.024),(17,8,.208))
    _,back,left,right = walls(g,17,8,GROUND,"limestone",(
        [(x,3.1,0) for x in (-6,-2,2,6)], [(0,2.38,0)],
        [(-2.66,1.27,1.12)], [(1.9,2.28,0)]), closed=True, arcade=True)
    f = Elevation(g,(0,-4),(1,0))
    # Original stone arcs and piers sit in front of recessed metal gates.
    for x in (-6,-2,2,6):
        gate = Elevation(g,(0,-3.78),(1,0))
        close_bay(gate, x, 3.1, GROUND, 0, overhead=True)
        gate.box("limestone",x,-.185,2.961,3.1,.145,.587)
        for i in range(20):
            def curve(j,d):
                a = tau*j/40
                return (x+1.55*cos(a),d,1.87+.839*sin(a))
            a,b = curve(i,.207),curve(i+1,.207)
            f.face("limestone",a,(a[0],.207,3.28),(b[0],.207,3.28),b)
            f.face("limestone",a,b,curve(i+1,-.28),curve(i,-.28))
            f.face("brick",a,b,(b[0],.211,b[2]+.16),(a[0],.211,a[2]+.16))
    for i in (-8,-4,0,4,8):
        f.box("limestone",i,.096,1.667,.902,.223,3.218)
        f.box("cement",i,.102,1.789,1.036,.32,.151)
        f.box("cement",i,.103,.254,.971,.29,.357)
    flight(g,17,8,-7,4,3.5)
    front,rear,l,r = walls(g,17,8,3.5,"ivory_stucco",(
        [(2,2.07,0)], [(-5.3,1.38,.99),(-1,1.81,.94),(3.69,1.33,.95)],
        [(-2.38,1.24,1.01)],[(1.45,2.43,.95)]), closed=True)
    for x in (-6.6,-3.69,6.14):
        front.window(x,4.451,1.04,1.258,"glass")
        for i in range(14):
            def point(j,rad,d):
                return x+rad*cos(tau*j/28),d,5.7+rad*sin(tau*j/28)
            front.face("glass",(x,.131,5.693),point(i,.53,.131),point(i+1,.53,.131))
            front.bar("metal",point(i,.54,.146),point(i+1,.54,.146),.044)
    front.ac(-1.01,5.49)
    front.ac(-1.01,4.72)
    front.scar(-5.05,5.13,1.25,1.85,41)
    front.scar(4.52,4.76,.721,1.417,46)
    front.drain(7.84,6.92)
    balcony(g,2,-6,3.86,3.5)
    for x in (.12,3.88):
        front.box("wood_dark",x,1.901,5.031,.137,.145,3.11)
        front.bar("wood_dark",(x,1.91,5.83),(x,.986,6.611),.066)
    solid(g,"cement",(0,0,6.81),(17.32,8.35,.22))
    g.box("wood_dark",(2,-4.98,6.648),(4.17,2.21,.17))
    parapet(g,17,8,6.92,"limestone",.739)
    for x in (-4.83,4.86):
        back.garage(x,3.7)
        rear.window(x,4.329,1.2,1.56,"boards")
    right.garage(-1.69,2.96)
    r.ac(-.83,4.52)
    g.box("brick",(4.92,1.03,7.952),(4.97,3.95,2.064))
    g.box("cement",(4.92,1.03,9.013),(5.27,4.27,.154))
    architecture.aerial(g,3.84,2.33,9.1)
    architecture.tank(g,-5.27,1.41,6.92)
    architecture.dish(g,-1.1,1.072,6.92,157)


def build(g):
    g.group = "Buildings"
    g.mat("silt", "#897761", "wood", 2)
    g.mat("dustyglass", "#776f61", "glass", 2)
    g.mat("limestone","#a8a99e","brick",4.35)
    g.mat("ivory_stucco","#bcb9a6","plaster",3.68)
    g.mat("basalt","#454a47","brick",2.63)
    g.mat("butter","#bdb88a","plaster",3.43)
    g.mat("mustard","#e1bd40","metal",1.7)
    g.mat("navy","#1d253d","metal",1.25)
    g.mat("leather","#492e27","cloth",.94)
    cafe(g)
    pharmacy(g)
    arches(g)

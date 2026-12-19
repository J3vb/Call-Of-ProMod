"""Split transport fuselage in metres, reconstructed from the three supplied views.

The local origin lies in the walkable break. The rear hull has a clear cargo
corridor at both ends. Panel seams, lettering and torn edges are geometry.
"""
from itertools import pairwise
from math import cos, radians, sin, tau
from random import Random


def blend(a,b,t):
    return tuple(i+(j-i)*t for i,j in zip(a,b))


def sheet(g, mat, a, b, closed=False):
    for i in range(0 if closed else 1,len(a)):
        g.face(mat,(a[i-1],b[i-1],b[i],a[i]))


def loop(g, mat, points, radius):
    g.tube(mat, [*points,points[0]], radius, 6)


def build(g):
    # Keep the underside heavily smoke-stained. All patina is generated.
    for key, color in (("skin","acb0a7"),("alloy","959d9a"),("heat","767f7c"),
                       ("sear","525c60"),("ash","3b4548"),("char","252b2c"),
                       ("ink","303b40"),("rim","bfc2b9")):
        g.mat("h_"+key,"#"+color,"metal",1.82)
    g.mat("h_pane","#28363b","glass",1)
    g.mat("h_shine","#64757a","glass",1)
    g.mat("h_seat","#714e40","cloth",.7)
    rng = Random(461)
    nose(g, rng)
    tail(g, rng)


def broken_pane(g, rng, points, hit):
    """Recessed laminated glass with an actual ragged break and radial cracks."""
    loop(g, "h_char", points,.050)
    a,b,c,d = points
    def pos(u,v):
        return blend(blend(a,b,u),blend(d,c,u),v)
    damaged = pos(*hit)
    perimeter = [blend(p,q,k/7) for p,q in pairwise([*points,a]) for k in range(7)]
    inner = [blend(damaged, p, rng.uniform(.11,.40)) for p in perimeter]
    for j in range(len(perimeter)):
        p,q = perimeter[j-1],perimeter[j]
        m,n = inner[j-1],inner[j]
        g.face("h_shine" if 13 <= j <= 17 else "h_pane", [p,q,n,m])
        if j%3 != 1:
            g.cyl("h_rim",m,n,.006,5)
        if j%4 == 1:
            t = blend(n,q,.34)
            g.tube("h_rim",[n,blend(t,p,.13),blend(n,q,.62),q],.004,4)
            g.cyl("h_alloy",blend(t,p,.13),blend(m,p,.71),.003,4)
    loop(g,"h_alloy",points,.035)


def torn(g, rng, points, direction):
    """Staggered torn skin over a dark inner frame."""
    for i,(p,q) in enumerate(pairwise(points)):
        last = p
        for k in range(1,4):
            corner = blend(p,q,k/3)
            x,y,z = blend(last,corner,rng.uniform(.14,.83))
            tip = (x+direction*rng.uniform(.035,.255), y*rng.uniform(.95,1.065), z+rng.uniform(-.08,.08))
            g.face(rng.choice(("h_heat","h_ash","h_alloy")), [last,tip,corner])
            if k == 1:
                g.cyl("h_rim",last,tip,.008,5)
            last = corner
        if i%2 == 1 and abs(p[1]) > 1 and p[2] > .75:
            x,y,z = p
            g.tube("h_char",[p,(x+direction*.22,y*.91,z-.075),
                             (x+direction*.26,y*.88,z-.34),(x,y*.82,z-.47)],.012,6)


def rotor(g, center, tracks):
    x,y,z = center
    for mat,h,r,top in (("h_ash",-.47,.29,-.29),("h_heat",-.29,.124,.03),
                        ("h_char",-.155,.29,-.096),("h_ash",-.04,.24,.046),
                        ("h_heat",.046,.10,.079)):
        g.cyl(mat,(x,y,z+h),(x,y,z+top),r,16)
    for track in tracks:
        # Form a closed airfoil strip around the buckled hand-drawn spar.
        points = [center,*track]
        p = blend(center,track[0],.55)
        g.cyl("h_ash",center,track[0],.076)
        g.cyl("h_heat",(x,y,z-.26),p,.029,7)
        g.cyl("h_alloy",(p[0],p[1],p[2]-.083),(p[0],p[1],p[2]+.083),.044)
        prev = None
        for i,(u,v,w) in enumerate(points[1:],1):
            a,b,_ = points[i-1]
            c,d,_ = points[min(i+1,len(track))]
            width = (.097 if i == 1 else .204)/max(.001,((d-b)**2+(c-a)**2)**.5)
            dx,dy = (b-d)*width,(c-a)*width
            section = [(u+dx*s,v+dy*s,w+h+.031*s) for s,h in
                       ((-1,-.027),(1,-.027),(1,.027),(-1,.027))]
            if prev:
                sheet(g,"h_heat" if i < 3 else "h_alloy",prev,section,True)
                g.cyl("h_ash",prev[0],section[0],.021,6)
            else:
                g.face("h_ash",section[::-1])
            if i == 3:
                loop(g,"h_char",section,.024)
            prev = section
        g.face("h_ash",section)


def nose(g,rng):
    g.asset("Nose")
    # Half-sections from the centre of the snout to the ripped end. Stations
    # converge both in plan and in elevation at the cockpit windscreen.
    for s in (-1,1):
        rows = []
        for x,w,recess in [(0,0,.81),(.17,.70,.70),(.53,1.18,.53),
                           (1.24,1.47,.14),(1.99,1.56,0),(2.76,1.56,0),
                           (3.45,1.56,0),(3.78,1.56,0),(4.20,1.56,0),(4.48,1.56,0)]:
            y = s*w
            rows.append([(x+.40*recess,0,-.02),(x+.25*recess,.66*y,.01),
                         (x+.07*recess,.88*y,.16),(x,.966*y,.44),
                         (x+.06*recess,y,.86),(x+.31*recess,y,1.18),
                         (x+recess,.95*y,2.09),(x+1.30*recess,.82*y,2.46),
                         (x+1.52*recess,.59*y,2.64),(x+1.63*recess,0,2.72)])
        rows[-1] = [(x+rng.uniform(-.074,.039),y,z) for x,y,z in rows[-1]]
        for i,(a,b) in enumerate(pairwise(rows)):
            for j in range(9):
                quad = (a[j],b[j],b[j+1],a[j+1])
                pane = i <= 3 and j in (5,6) or i in (2,3) and j == 4
                if pane:
                    # Preserve a few intact panes. Impacts cluster near the
                    # front and vary across the curved windscreen.
                    if (i,j) in ((0,6),(2,6),(2,4),(3,5),(3,6)) or (i,j,s) == (0,5,-1):
                        loop(g,"h_char",quad,.046)
                        g.face("h_shine" if j == 6 else "h_pane",quad)
                        loop(g,"h_alloy",quad,.031)
                    else:
                        broken_pane(g,rng,quad,(rng.uniform(.24,.74),rng.uniform(.27,.75)))
                    if j == 5 and i < 2:
                        foot = blend(a[5],b[5],.26)
                        pivot = blend(blend(a[5],a[6],.39),blend(b[5],b[6],.39),.72)
                        g.cyl("h_char",foot,pivot,.014,7)
                        g.cyl("h_char",blend(a[5],a[6],.25),blend(b[5],b[6],.44),.017,7)
                    continue
                if i == 5 and j == 5:
                    loop(g,"h_ash",quad,.041)
                    for k in (0,1,3):
                        q,r = quad[k],quad[(k+1)%4]
                        g.face("h_sear",[q,r,tuple(v*f for v,f in zip(r,(1,.91,1))),
                                         tuple(v*f for v,f in zip(q,(1,.91,1)))])
                    continue
                mat = ["h_char","h_ash","h_sear","h_heat","h_alloy","h_skin",
                       "h_skin","h_skin","h_alloy"][j]
                if i == 7:
                    mat = "h_sear" if j > 3 else "h_ash"
                if i == 8 and j < 5:
                    mat = "h_sear"
                g.face(mat,quad if s < 0 else quad[::-1])
                if (i in (2,3,4,5,7,8) and j >= 2):
                    g.cyl("h_sear",a[j],a[j+1],.008,5)
                    for f in (.15,.45,.75):
                        x,y,z = blend(a[j],a[j+1],f)
                        g.cyl("h_rim",(x,y,z),(x,y+s*.012,z),.012,6)
                if j == 5:
                    g.cyl("h_heat",a[5],b[5],.011,5)
                if i > 2 and 2 <= j <= 7:
                    for _ in range(5):
                        u,v = rng.uniform(.08,.94),rng.uniform(.08,.91)
                        fleck = []
                        for du,dv in ((-.02,-.04),(.05,-.03),(.042,.02),(.003,.051)):
                            x,y,z = blend(blend(a[j],b[j],u+du),blend(a[j+1],b[j+1],u+du),v+dv)
                            fleck.append((x,y+.006*s,z+.002))
                        g.face(rng.choice(("h_heat","h_alloy","h_sear")),fleck)
        # Side access panel, stamped handles and cooling grille.
        g.tube("h_sear",[(2.75,s*1.56,1.2),(2.75,s*1.56,.63),
                         (3.45,s*1.56,.63),(3.45,s*1.56,1.2)],.02)
        g.box("h_heat",(3.10,s*1.56,.94),(.65,.042,.51))
        g.box("h_ash",(3.29,s*1.60,1.08),(.20,.037,.046))
        for i in range(6):
            x = 2.12+.071*i
            g.cyl("h_ash",(x,s*1.40,2.24),(x,s*1.31,2.43),.029,6)
        g.tube("h_sear",[(.035,s*.28,.42),(.18,s*.74,.59),(.57,s*1.16,.81)],.021)
        g.tube("h_ash",rows[-2],.058)
        torn(g,rng,rows[-1],1)
        # Pilot seat backs, dashboard and the wall seen from the cargo end.
        g.box("h_ash",(1.68,s*.77,.62),(.59,.55,.24))
        g.box("h_sear",(1.93,s*.77,1.10),(.16,.54,.88))
        g.box("h_char",(1.92,s*.77,1.63),(.15,.43,.22))
        g.box("h_char",(1.23,s*.62,1.03),(.33,.86,.27))
        for k in range(4):
            y = s*(.33+k*.19)
            g.cyl("h_rim",(1.395,y,1.02),(1.41,y,1.02),.063)
            g.cyl("h_ash",(1.41,y,1.02),(1.42,y,1.02),.047)
        g.box("h_char",(2.22,s*.91,1.29),(.12,.98,2.26))
        g.box("h_heat",(2.30,s*.91,1.42),(.058,.81,1.60))
        for x in (2.65,3.54,4.14):
            g.tube("h_ash",[(x,s*1.31,.16),(x,s*1.45,1.16),
                             (x,s*1.39,2.06),(x,s*.91,2.51),(x,0,2.61)],.044)
        g.box("h_ash",(3.45,s*1.21,.38),(1.71,.32,.49))
        for i in range(5):
            g.box("h_sear",(2.76+.33*i,s*1.19,.65),(.30,.38,.085))
    g.box("h_ash",(2.60,0,.087),(3.8,2.53,.129))
    for y in (-.87,-.57,.57,.87):
        g.box("h_heat",(3.16,y,.16),(2.64,.045,.02))
    # Forward transmission fairing, sloping to the open aft air scoop.
    prev = None
    for mat,x,lo,hi,w in (("h_ash",1.18,2.47,3.96,.21),("h_heat",1.44,2.50,4.03,.64),
                          ("h_heat",2.09,2.48,4.00,.69),("h_sear",2.94,2.51,3.46,.60),
                          ("h_heat",3.42,2.59,3.19,.49)):
        row = [(x,y*w,z) for y,z in [(-1,lo),(-.98,hi-.22),(-.73,hi-.03),
                                       (0,hi),(.73,hi-.03),(.98,hi-.22),(1,lo)]]
        if prev:
            sheet(g,mat,prev,row,True)
        else:
            g.face("h_sear",row)
        prev = row
    g.face("h_char",row)
    loop(g,"h_ash",row,.047)
    g.ball("h_ash",(1.72,0,3.99),(.71,.76,.14),20)
    g.cyl("h_heat",(3.17,0,2.69),(4.52,0,2.69),.144,12)
    # Settle the nose into the street with a small yaw and a starboard list.
    tilt,angle = radians(-13),radians(7)
    def place(x,y,z):
        yy = y*cos(tilt)-(z-1.32)*sin(tilt)
        zz = 1.24+y*sin(tilt)+(z-1.32)*cos(tilt)
        return (-6.32+x*cos(angle)-yy*sin(angle),-.32+x*sin(angle)+yy*cos(angle),zz)
    verts = g.current["verts"]
    verts[:] = [place(*p) for p in verts]
    x,y,z = place(1.72,0,4.33)
    rotor(g,(x,y,z),[
        [(x-.63,y+.29,z-.09),(-6.01,1.02,3.79),(-7.23,1.64,3.17),
         (-8.25,2.16,1.51),(-7.50,1.58,.08)],
        [(x+.56,y-.37,z+.10),(-3.29,-.91,4.59),(-2.01,-1.84,4.13),(-1.07,-2.62,2.71)],
        [(x+.14,y+.63,z-.06),(-4.10,2.61,3.83),(-3.86,3.51,3.25),(-3.64,4.15,2.34)]
    ])
    g.collider((-3.55,.03,1.26),(3.48,3.10,2.56),7)
    g.collider((-5.66,-.20,1.03),(1.12,2.16,2.09),7)
    g.collider((-4.33,.40,3.11),(1.61,1.19,1.24),7)


# Narrow stencil strokes. World-space projection follows the skin and fin.
STROKES = {
    "M":"0009 0944 4499 9990", "A":"0039 3969 6990 2373",
    "R":"0009 0989 8985 8505 4590", "I":"4049",
    "N":"0009 0990 9099", "E":"0009 0989 0484 0080",
    "S":"8909 0905 0585 8580 8000", "H":"0009 0494 9990",
    "Y":"0945 4599 4540", "0":"0009 0989 8980 8000",
    "1":"1849 4940", "4":"0914 1494 6960", "5":"8909 0905 0585 8580 8000",
    "6":"8909 0900 0080 8085 8505", "7":"0989 8930",
    "8":"0009 0989 8980 8000 0585", "-":"1585"
}


def stencil(g,text,cx,base,height,side,project):
    advance = height*.86
    for i,c in enumerate(text):
        x = cx-side*advance*(i-(len(text)-1)*.5)
        for stroke in STROKES[c].split():
            u,v,p,q = map(int,stroke)
            a,b = (p-u)*.74,q-v
            width = height*.071/(a*a+b*b)**.5
            pts = []
            for dx,dz,j in ((u,v,-1),(p,q,-1),(p,q,1),(u,v,1)):
                xpos = x-side*((dx-4.5)*height*.079-j*b*width)
                z = base+dz*height/9+j*a*width
                pts.append((xpos,side*project(z),z))
            g.face("h_ink",pts)


def port(g, s, x, hatch):
    """Open circular port with rolled rim and a squared interior reinforcing plate."""
    center = 1.33
    def ring(r,d,square=False):
        result = []
        for k in range(24):
            u,v = cos(k*tau/24),sin(k*tau/24)
            factor = r/max(abs(u),abs(v)) if square else r
            result.append((x+u*factor,s*d,center+v*factor))
        return result
    rim = ring(.344,1.55)
    inner = ring(.344,1.438)
    frame = ring(.50,1.55,True)
    sheet(g,"h_alloy" if hatch else "h_heat",frame,rim,True)
    sheet(g,"h_ash",rim,inner,True)
    sheet(g,"h_sear",inner,ring(.49,1.438,True),True)
    loop(g,"h_ash",rim,.021)
    loop(g,"h_heat",inner,.014)
    if hatch:
        loop(g,"h_sear",frame,.012)
        g.cyl("h_ash",(x-.41,s*1.55,1.73),(x-.41,s*1.571,1.73),.044)
        g.cyl("rust",(x-.41,s*1.57,1.73),(x-.41,s*1.58,1.73),.031)
    for k in range(0,24,3):
        a = tau*k/24
        x1,z = x+.39*cos(a),center+.39*sin(a)
        g.cyl("h_rim",(x1,s*1.55,z),(x1,s*1.563,z),.012,6)


def stains(g,s,rng):
    """Ragged layers of scorching and pitting below the lettering."""
    for _ in range(84):
        x = rng.uniform(5.23,6.53)
        height = rng.uniform(.16,.76)
        base = rng.uniform(.64,1.51)
        peak = min(base+height,1.91)
        w = rng.uniform(.016,.117)
        mat = rng.choice(("h_heat","h_heat","h_alloy","h_sear"))
        y = s*(1.553+rng.uniform(.001,.009))
        g.face(mat,[(x-w,y,base),(x+w,y,base+.029),
                    (x+.43*w,y,peak-.03),(x-.23*w,y,peak)])
    for _ in range(144):
        x = rng.uniform(1.95,8.04)
        z = rng.uniform(.63,1.95)
        if any((x-x0)**2 + (z-1.33)**2 < .42**2 for x0 in (3.17,4.52,7.22)):
            continue
        y = s*1.565
        size = rng.uniform(.006,.026)
        g.face(rng.choice(("h_heat","h_sear","h_alloy","h_char")),
               [(x-size,y,z),(x,y,z-size),(x+size,y,z+.3*size),(x,y,z+1.6*size)])


def tail(g,rng):
    g.asset("Tail")
    # Bottom, upper shoulder and ceiling are continuous between the two
    # openings. The ramp is missing, exposing a diagonal cut at the back.
    for s in (-1,1):
        rows = []
        for x,t in ((1.69,0),(1.93,0),(2.56,0),(3.88,0),(5.10,0),(6.56,0),(7.66,.39),(8.44,1)):
            row = [(x-.84*t,0,-.013),(x-.84*t,s*1.04,-.013),(x-.73*t,s*1.36,.135),
                   (x-.39*t,s*1.55,.61),(x+1.06*t,s*1.55,1.97),
                   (x+1.43*t,s*1.30,2.50),(x+1.57*t,s*.90,2.71),(x+1.62*t,0,2.81)]
            if not rows:
                row = [(u+rng.uniform(-.041,.059),v,w) for u,v,w in row]
            rows.append(row)
        for i,(a,b) in enumerate(pairwise(rows)):
            for j,mat in enumerate(("h_char","h_ash","h_sear",None,"h_alloy","h_alloy","h_skin")):
                if mat:
                    shade = "h_sear" if i == 0 else mat
                    if j == 4 and i in (3,4):
                        shade = "h_heat"
                    quad = (a[j],b[j],b[j+1],a[j+1])
                    g.face(shade,quad if s < 0 else quad[::-1])
                    if j in (2,5):
                        g.cyl("h_heat",a[j],b[j],.009,6)
            if i in (0,1,2,3,4,5):
                inner = [(u,v*.936,w-.09 if w>2 else w) for u,v,w in a]
                g.tube("h_ash",inner[2:],.047,7)
                g.tube("h_sear",inner[3:],.030,6)
                if not i:
                    sheet(g,"h_ash",inner,a)
            if i > 0:
                for j in (4,5,6):
                    g.cyl("h_heat",a[j],a[j+1],.008,5)
        torn(g,rng,rows[0],-1)
        g.tube("h_ash",rows[-1],.040)
        # A hole in the mesh for each circular port. The side between the
        # windows is planar where the outer wall meets the hatch seals.
        def wall(mat,x1,x2,z1=.61,z2=1.97):
            g.face(mat,[(x1,s*1.55,z1),(x2,s*1.55,z1),
                        (x2,s*1.55,z2),(x1,s*1.55,z2)])
        a = rows[0]
        g.face("h_heat",[a[3],(2.67,s*1.55,.61),(2.67,s*1.55,1.97),a[4]])
        for x in (3.17,4.52,7.22):
            wall("h_sear",x-.5,x+.5,.61,.83)
            wall("h_heat",x-.5,x+.5,1.83,1.97)
            port(g,s,x,x == 3.17)
        wall("h_heat",3.67,4.02)
        wall("h_heat",5.02,6.72)
        b = rows[-1]
        g.face("h_alloy",[(7.72,s*1.55,.61),b[3],b[4],(7.72,s*1.55,1.97)])
        stains(g,s,rng)
        # Keep the seam lettering at a constant offset from the tapered skin.
        def shoulder(z):
            return 1.563-(z-1.97)*.25/.53
        stencil(g,"MARINES",5.83,2.05,.34,s,shoulder)
        stencil(g,"154857",7.78 if s > 0 else 3.88,2.10,.161,s,shoulder)
        stencil(g,"HMM-161",5.86,1.72,.209,s,lambda z:1.571)
        for x in (2.12,3.85,5.08,6.61,7.87):
            g.cyl("h_sear",(x,s*1.555,.64),(x,s*1.555,1.97),.009,5)
            for j in range(6):
                z = .72+j*.22
                g.cyl("h_alloy",(x,s*1.55,z),(x,s*1.569,z),.013,5)
        for i in range(6):
            x = 5.37+i*.15
            g.face("h_char",[(x,s*1.576,.87),(x+.072,s*1.576,.87),
                             (x+.19,s*1.576,1.16),(x+.12,s*1.576,1.16)])
        # Cargo bay lining, folding benches, restraint straps and roof runs.
        for x in (2.19,3.60,4.86,6.11,7.39):
            g.tube("h_ash",[(x,s*1.10,.21),(x,s*1.42,.51),(x,s*1.42,.85)],.028,6)
            g.box("h_heat",(x,s*1.31,.48),(.056,.37,.046))
        for y,z in ((1.385,.80),(1.38,1.91),(1.15,2.47),(.66,2.61)):
            g.cyl("h_ash",(1.85,s*y,z),(7.63,s*y,z),.027,8)
        for k in range(8):
            x = 2.37+k*.686
            g.box("h_seat",(x,s*1.274,.536),(.664,.386,.088))
            g.box("h_ash",(x,s*1.35,.331),(.066,.065,.28))
            g.box("h_char",(x-.24,s*1.274,.584),(.057,.376,.018))
            g.box("h_heat",(x-.24,s*1.165,.599),(.066,.058,.022))
        # Scorched fairings beside the old cargo ramp.
        prev = None
        for x,w,h,z in ((4.31,.10,.08,.42),(4.55,.31,.294,.48),(5.21,.43,.424,.51),
                        (6.13,.46,.49,.50),(7.49,.47,.48,.48),(8.19,.38,.32,.36),
                        (8.39,.12,.19,.33)):
            section = [(x,s*(1.63+w*cos(tau*i/16)),z+h*sin(tau*i/16)) for i in range(16)]
            if prev:
                sheet(g,"h_ash" if x <= 7.49 else "h_sear",prev,section,True)
            else:
                g.face("h_ash",section)
            prev = section
        g.face("h_char",section)
        # Turbines and deep exhausts with annular lips.
        y = s*.82
        for mat,x1,x2,r,r2 in (("h_ash",6.91,7.12,.28,.47),("h_sear",7.12,7.87,.47,.53),
                               ("h_ash",7.87,8.42,.53,.50),("h_ash",8.42,9.52,.50,.40),
                               ("h_heat",9.52,9.62,.41,.42),("h_char",9.62,9.64,.361,.361),
                               ("h_char",6.88,6.92,.25,.25)):
            g.cyl(mat,(x1,y,3.04),(x2,y,3.04),r,20,r2)
        for i in range(5):
            x = 7.40+.072*i
            g.cyl("h_char",(x,y,3.04),(x+.03,y,3.04),.512,20)
        for i in range(8):
            t = i*tau/8
            g.cyl("h_sear",(9.645,y,3.04),(9.645,y+.296*cos(t),3.04+.296*sin(t)),.013,6)
        g.collider((4.67,s*1.435,1.25),(5.93,.37,2.42))
        g.collider((8.13,s*1.435,1.77),(1.08,.37,1.40))
        g.collider((6.41,s*1.76,.449),(3.67,.66,.897))
    g.box("h_sear",(4.66,0,.074),(5.96,2.58,.248))
    for y in (-1.05,-.56,.56,1.05):
        g.box("h_heat",(4.65,y,.201),(5.82,.047,.012))
        for i in range(12):
            g.box("h_ash",(1.95+.49*i,y,.211),(.104,.048,.008))
    for x in (2.63,3.85,5.10,6.53,7.44):
        g.box("h_ash",(x,0,.202),(.018,2.52,.008))
    g.cyl("h_heat",(1.78,0,2.85),(7.21,0,2.85),.169,14)
    g.cyl("h_char",(2.22,0,2.96),(2.22,0,3.42),.074,8)
    g.box("h_ash",(2.22,0,3.42),(.29,.215,.041))
    # Large aft transmission fin, including the lettering visible from behind.
    prev = None
    for mat,z,x1,x2,w in (("h_sear",2.63,6.77,9.77,.72),("h_heat",3.54,7.04,9.94,.59),
                           ("h_alloy",4.16,7.46,10.02,.52),("h_alloy",5.59,8.08,10.11,.43)):
        row = [(x1,-w*.57,z),(x1+.13,-w,z),(x2,-w,z),(x2,w,z),(x1+.13,w,z),(x1,w*.57,z)]
        if prev:
            sheet(g,mat,prev,row,True)
        prev = row
    g.face("h_sear",row)
    g.box("h_ash",(9.09,0,5.60),(2.17,1.09,.076))
    for s in (-1,1):
        def fin(z):
            return .531-(z-4.16)*.09/1.43
        stencil(g,"YR",9.10,4.74,.65,s,fin)
        stencil(g,"6451",9.05,4.39,.198,s,fin)
        stencil(g,"05",9.62,4.05,.231,s,fin)
        g.cyl("h_heat",(9.87,s*.584,3.54),(10.04,s*.438,5.56),.028,6)
    rotor(g,(8.73,0,5.94),[
        [(8.06,-.31,6.02),(6.75,-.98,6.29),(5.44,-1.67,5.70),(4.35,-2.36,3.66)],
        [(9.08,.64,5.92),(9.58,1.91,5.42),(9.93,3.55,4.36),(10.21,4.41,3.78)],
        [(9.01,-.62,5.94),(9.50,-1.70,5.54),(10.13,-2.77,5.18)]
    ])
    g.collider((4.66,0,.077),(5.96,2.66,.25))
    g.collider((5.68,0,2.601),(7.94,2.58,.39))
    g.collider((8.71,0,4.129),(2.23,1.10,2.74))

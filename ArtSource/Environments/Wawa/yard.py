"""Court, edge treatment, distant terrain and capture points."""
from math import cos, sin, tau
from random import Random

CAMERAS = (
    ("01_South", (-9.64,13.09,3.81), -48.9, -4.59, 86.8),
    ("02_East", (-10.04,-10.29,8.18), 43.94, -26.98, 86.8),
    ("03_West", (11.61,-12.21,3.79), 137.4, -4.64, 90),
    ("04_Plan", (.94,1.03,31), 90, -90, 80.5),
    ("05_Fabric", (4.4,2.4,1.7), -152, -5, 76),
)
STARTS = [(-10,11.8,-49),(10,-11.8,132),(-10,-11.8,46),(10,11.8,-129)]


def build(g):
    r = Random(444)
    g.asset("Court")
    g.box("ground", (0,0,-.17), (32,32,.34))
    g.box("sand", (0,0,-.29), (109,109,.52))
    g.collider((0,0,-.17), (27,29,.34))
    for center, size in (
        ((12.41,0,3),(.32,27.5,6)), ((-12.40,0,3),(.30,27.5,6)),
        ((0,-13.46,3),(25,.3,6)), ((0,13.6,3),(25,.3,6))
    ):
        g.collider(center, size)
    # A thin, uneven drift of aggregate along the bases. No gameplay collision.
    for i in range(300):
        east = i%2
        a, b = (12.2,13.45) if east else (13.35,12.25)
        d = (a - r.expovariate(2.5)) * r.choice((-1,1))
        p = r.uniform(-b,b)
        x,y = (d,p) if east else (p,d)
        s = r.uniform(.008,.045)
        g.ball(r.choice(("sand","cement","wood_dark","brick")), (x,y,.002),(s,s*.66,s*.42),5)

    def wall(name, pos, yaw, length, height):
        g.asset(name, (*pos,0),yaw)
        g.box("brick", (0,0,height*.5), (length,.27,height))
        g.box("cement", (0,0,.063), (length,.294,.13))
        pieces = max(1, round(length/.6))
        width = length/pieces
        for i in range(pieces):
            x = -length/2+(i+.5)*width
            z = height+r.uniform(.042,.05)
            g.box("brick",(x,0,z),(width-.004,.286,.1))
            for j in range(4):
                g.box("wire",(x+width*((j+.5)/4-.5),0,z+.0505),(width*.18,.18,.002))

    wall("NorthWall", (0,13.59),0,24.94,2.94)
    wall("WestReturn", (-12.39,11.28),90,4.58,2.65)
    wall("SouthReturn", (-10.7,-13.60),0,25.5,2.95)
    wall("Alley", (-23.5,-8.7),90,9.85,3.1)
    wall("EastNorth", (12.39,8.17),90,10.54,.59)
    wall("EastSouth", (12.39,-8.08),90,10.76,.59)

    # Continuous clipped diamond weave. Ribbons present a real silhouette on both sides.
    g.asset("Fence", (12.39,0,0))
    for low,high in ((-13.45,-2.70),(2.90,13.45)):
        count = round((high-low)/2.5)
        for i in range(count+1):
            y = low+(high-low)*i/count
            g.cyl("metal",(0,y,.66),(0,y,2.48),.032,8)
            g.cyl("cement",(0,y,2.46),(0,y,2.51),.038,8,.022)
        for z in (.72,2.35):
            g.cyl("wire",(0,low,z),(0,high,z),.009,6)
        for slope in (1,-1):
            for i in range(-9, int((high-low)/.167)+11):
                y = low+i*.167
                a,b = sorted(((low-y)*slope,(high-y)*slope))
                a,b = max(0,a),min(1.63,b)
                if b-a > .01:
                    def pt(h, offset):
                        return (.003*slope, y+h*slope+offset, h+.72)
                    g.face("cement", (pt(a,-.006),pt(a,.006),pt(b,.006),pt(b,-.006)))

    g.asset("Dunes")
    for ring,dist in enumerate((68,92)):
        pts = []
        for i in range(240):
            t = i*tau/240
            h = 9+4*sin(3*t)+3*sin(7*t+ring)+sin(11*t)+.7*sin(23*t)+r.uniform(-.35,.35)+ring*3
            pts.append((dist*cos(t),dist*sin(t),h))
        for i, b in enumerate(pts):
            a = pts[i-1]
            g.face("sand", [b,a,(a[0]*.78,a[1]*.78,-3),(b[0]*.78,b[1]*.78,-3)])

    g.asset("Sky")
    # Inward hemisphere with UVs to the authored cloud field.
    def vertex(i,j):
        a,b = tau*i/96, (j/40-.25)*tau*.25
        return (205*cos(a)*cos(b),205*sin(a)*cos(b),205*sin(b))
    for i in range(96):
        for j in range(50):
            cells = [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            g.face("sky", [vertex(x,y) for x,y in cells], [(x/96,y/50) for x,y in cells])

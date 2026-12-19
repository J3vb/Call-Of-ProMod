"""Original roadside props. Each object has a ground pivot. Units are metres."""
from math import cos, sin, tau
from random import Random


def rubble(g, rng, x, y, size):
    """Chipped aggregate with an irregular cross-section and sloping top."""
    mat = rng.choice(("cement","brick","chalk","metal"))
    lo, hi = [], []
    for i in range(6):
        angle = tau*i/6
        r = size*rng.uniform(.62,1.24)
        dx,dy = cos(angle)*r,sin(angle)*r*.75
        lo.append((x+dx,y+dy,-.005))
        hi.append((x+dx*.69,y+dy*.73,rng.uniform(.28,.68)*size))
    g.face(mat, hi)
    g.face(mat, lo[::-1])
    for i in range(6):
        g.face(mat, (lo[i-1],lo[i],hi[i],hi[i-1]))


def wall(g):
    g.asset("BrokenWall")
    rng = Random(17)
    fired = g.mat("kiln", "#877e6c", "plaster", 1.25)
    g.box("cement", (0,0,.116), (4.2,.556,.232))
    g.box("cement", (0,0,.577), (4.144,.38,.72))
    for row in range(7):
        z = .31+.159*row
        for col in range(12):
            x = (col-5.5)*.35+.171*(row%2)
            if x > 1.96 or (row > 4 and -.44 < x < 1.1) or (row > 5 and x > .98):
                continue
            mat = rng.choice((fired,"ochre","cement",fired))
            g.box(mat, (x,0,z), (.343,rng.uniform(.419,.45),.152), rng.uniform(-1.6,1.6))
    # Remaining limewash breaks away along a jagged edge to reveal the brickwork.
    for s in (-1,1):
        for i in range(2):
            edge = [-1.03,-1.21,-.831,-1.37,-1.21,-1.69,-1.42,-1.61] if i == 0 else [
                1.35,1.42,1.26,1.57,1.69,1.76,1.51]
            start = -2.083 if i == 0 else 2.077
            for row in range(len(edge)-1):
                z = .23+.159*row
                y = s*.235
                pts = [(start,y,z), (edge[row],y,z), (edge[row+1],y,z+.159), (start,y,z+.159)]
                g.face("sand", pts if (i==0)==(s<0) else pts[::-1])
    g.collider((-1.27,0,.67), (1.66,.47,1.34))
    g.collider((.33,0,.51), (1.54,.47,1.02))
    g.collider((1.6,0,.59), (1,.47,1.18))
    for _ in range(36):
        rubble(g,rng,rng.uniform(-1.87,1.9),rng.choice((-1,1))*rng.uniform(.23,.59),rng.uniform(.025,.144))
    for x,y,yaw in ((.53,-.42,-13),(.67,.45,47),(-1.47,-.38,29)):
        g.box(fired, (x,y,.076), (.34,.2,.152), yaw)


def debris(g):
    g.asset("RoadDebris")
    rng = Random(704)
    for i in range(42):
        a = rng.uniform(0,tau)
        distance = rng.random()
        r = .024+.264*(1-distance)**2*rng.uniform(.38,1)
        rubble(g, rng, 1.14*distance*cos(a),.84*distance*sin(a), r)
    g.box("rust", (.54,.227,.072), (.346,.235,.141), 18)
    g.tube("metal", [(-.82,.31,.033), (-.19,.175,.273), (.35,.28,.189), (.94,.09,.029)], .026)
    for x,y,a in ((.48,-.41,31), (-.72,-.17,-32), (-.16,.54,16)):
        g.box("paper", (x,y,.008), (.151,.22,.006), a)


def palm(g):
    g.asset("PhoenixPalm")
    rng = Random(111)
    dry = g.mat("husk", "#9d8550", "cloth", 1.15)
    olive = g.mat("phoenix", "#667046", "cloth", .95)

    def stem(t):
        return 1.12*t*t,.11*sin(t*tau),6.2*t

    for i in range(28):
        p, q = stem(i/28), stem((i+1)/28)
        r = .256+.076*(1-i/28)**5+.088*(i/28)**7
        g.cyl("bark", p, q, r, 10, r+.04)
        for j in range(8):
            a = (j+.5*(i%2))*tau/8
            x,y,z = q
            tip = (x+(r+.089)*cos(a), y+(r+.089)*sin(a), z+rng.uniform(.04,.121))
            for s in (-1,1):
                g.face("bark" if s<0 else dry, [
                    (p[0]+r*cos(a),p[1]+r*sin(a),p[2]),
                    (x+(r+.04)*cos(a+s*.37),y+(r+.04)*sin(a+s*.37),z), tip])
    for i in range(4):
        g.collider(stem((i+.5)/4), (.602,.59,1.55))

    # Fronds radiate in successive spirals. Each leaflet fans out from its midrib.
    for i in range(26):
        angle = i*2.39996+rng.uniform(-.16,.16)
        u,v = cos(angle),sin(angle)
        reach = rng.uniform(2.35,3.37)*(1-.24*abs(i-12)/13)
        rise = -.8+3.55*i/25
        bend = rng.uniform(.86,1.64)
        color = dry if i<4 else rng.choice(("leaf","frond",olive,olive))

        def rib(t):
            d = t*reach
            return 1.12+u*d, v*d, 6.05+rise*t+bend*t*(1-2*t)

        for k in range(6):
            g.cyl(color, rib(k/6), rib((k+1)/6), .052-.007*k, 5, .045-.007*k)
        for j in range(2,23):
            t = j/23
            for s in (-1,1):
                width = rng.uniform(.41,.686)*sin(t*tau*.5)**.59
                dx = rng.uniform(.15,.42)
                x,y,z = rib(t)
                tip = (x+dx*u-s*v*width,y+dx*v+s*u*width,z-width*rng.uniform(.55,1.35))
                mid = (x+.53*dx*u-s*v*width*.61,y+.53*dx*v+s*u*width*.61,z-.18*width)
                a,b = rib(t-.023),rib(t+.022)
                g.face(color, (a,mid,tip))
                g.face(color, (b,tip,mid))
                g.face(color, (a,b,mid))
    for a in range(5):
        g.ball("rust", (1.12+.391*cos(a*1.26),.391*sin(a*1.26),5.72), (.157,.159,.315), 8)

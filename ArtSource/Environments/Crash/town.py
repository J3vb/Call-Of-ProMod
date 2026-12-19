"""Additional street buildings, gardens and the perimeter of the screenshot study."""
from math import atan2, cos, degrees, hypot, sin, tau
from random import Random

import architecture as a
import blocks

# Pixel coordinates of the supplied 675-pixel plan. East and north become +X and +Y.
SCALE = 4.5


def xy(i,j):
    return (i-300)/SCALE, (308-j)/SCALE


def point(i,j,z=0):
    return (*xy(i,j),z)


EDGE = [(42,339),(65,335),(94,346),(131,346),(131,270),(195,270),(195,172),
        (310,170),(471,170),(471,184),(582,184),(582,223),(635,223),(635,248),
        (591,248),(591,261),(564,261),(564,290),(597,290),(597,415),(550,415),
        (519,428),(449,427),(369,422),(351,427),(314,418),(314,464),(253,464),
        (253,484),(99,484),(99,464),(41,461)]

# Several lengths stay low to preserve the views into and out of the gardens.
SCREENS = [
    ([(190,291),(190,272)],2.3), ([(234,291),(261,291),(261,295)],1.49),
    ([(248,291),(248,265)],1.35), ([(249,231),(249,199)],2.7),
    ([(280,216),(326,216),(326,231)],2.19), ([(384,230),(409,230)],2.04),
    ([(471,218),(486,218)],2.13), ([(440,259),(440,289)],1.15),
    ([(490,289),(494,289),(494,377)],1.99), ([(453,327),(473,327)],1.14),
    ([(345,400),(411,400),(411,385)],1.52), ([(249,376),(263,346)],1.7),
    ([(218,368),(218,346)],1.68), ([(134,326),(189,326)],1.06),
    ([(133,384),(156,384)],1.3), ([(252,437),(278,437)],2.45),
    ([(155,396),(155,404)],1.39)
]


def fences(g):
    g.asset("Parcels")
    def run(p1,p2,h):
        x,y = xy(*p1)
        u,v = xy(*p2)
        w = hypot(u-x,v-y)
        yaw = degrees(atan2(v-y,u-x))
        center = ((x+u)/2,(y+v)/2,h/2)
        size = (w+.06,.32,h)
        if g.current is g.parts["Parcels"]:
            # Windows and roof ledges overlook the non-playable surroundings.
            g.collider((center[0],center[1],7), (size[0],size[1],14),yaw)
        else:
            g.collider(center,size,yaw)
        g.box("brick" if h<3.6 else "plaster",center,size,yaw)
        count = max(1, round(w/.64))
        for i in range(count):
            t = (i+.5)/count
            g.box("cement",(x+(u-x)*t,y+(v-y)*t,h+.052),(w/count-.006,.387,.105),yaw)
        for i in range(int(w/4)+1):
            t = i/(int(w/4)+1)
            g.box("cement",(x+(u-x)*t,y+(v-y)*t,h*.5),(.45,.44,h+.15),yaw)
    for i,(p1,p2) in enumerate(zip(EDGE,EDGE[1:]+EDGE[:1])):
        run(p1,p2,4.1 if i%4==0 else 3.37)
    g.asset("Gardens")
    for chain,h in SCREENS:
        for x,y in zip(chain,chain[1:]):
            run(x,y,h)
    g.asset("Lattice")
    for x in (-2.15,2.15):
        g.box("brick",(x,0,.72),(.33,.31,1.44))
    g.box("brick",(0,0,.24),(4.33,.26,.48))
    g.collider((0,0,.71),(4.4,.25,1.42))
    g.box("metal",(0,0,1.41),(4.3,.14,.08))
    for sign in (-1,1):
        for i in range(-19,20):
            x = i*.144
            l,r = max(-2.18,x-.47),min(2.18,x+.47)
            if r>l:
                g.cyl("wood",(l,.02*sign,.94+sign*(l-x)),(r,.02*sign,.94+sign*(r-x)),.024,5)


def terrain(g):
    g.mat("asphalt","#887f72","ground",160)
    g.asset("Roads")
    g.box("asphalt",(0,0,-.17),(160,160,.34))
    g.collider((0,0,-.17),(158,158,.34))
    g.box("sand",(0,0,-.71),(300,300,.68))
    g.asset("Kerbs")
    lines = [
        [(232,345),(232,298),(228,287),(191,287)],
        [(238,373),(250,352),(274,351),(346,372),(350,387)],
        [(321,234),(322,307),(328,319),(380,319),(389,313),(389,234)],
        [(412,254),(447,254),(483,254),(496,258)],
        [(404,300),(405,376),(411,387),(486,387)],
        [(502,226),(516,232),(524,251),(524,286),(530,297),(566,298)],
        [(95,391),(131,391),(143,394),(151,400),(217,400)],
        [(190,432),(226,432),(289,432)],[(264,221),(285,221),(307,221)],
        [(138,337),(168,337),(175,340),(181,362),(214,362)]]
    for chain in lines:
        for p,q in zip(chain,chain[1:]):
            x,y = xy(*p)
            u,v = xy(*q)
            w = hypot(u-x,v-y)
            yaw = degrees(atan2(v-y,u-x))
            count = max(1, round(w/.72))
            for i in range(count):
                t = (i+.5)/count
                pos = (x+(u-x)*t,y+(v-y)*t,.05)
                g.box(("chalk","chalk","ochre","cement")[i%4],pos,(w/count-.008,.21,.10),yaw)
                g.box("cement",(pos[0]+(v-y)/w*.61,pos[1]-(u-x)/w*.61,.029),
                      (w/count-.005,1.02,.067),yaw)
            g.collider(((x+u)/2,(y+v)/2,.043),(w,.27,.086),yaw)
    fences(g)


def shop(g,name,w,d,hue,grill=False,garage=False):
    """Walk-through single-storey house. The shallow back shop has no side entrances."""
    g.asset(name)
    def solid(mat,pos,size):
        g.box(mat,pos,size)
        g.collider(pos,size)
    solid("cement",(0,0,.02),(w,d,.12))
    solid("cement",(0,0,3.39),(w+.27,d+.31,.22))
    for s in (-1,1):
        x,y = s*(w/2-.16),s*(d/2-.16)
        solid(hue,(x,0,1.68),(.32,d,3.2))
        solid("brick",(x,0,3.82),(.32,d,.64))
        solid("brick",(0,y,3.82),(w-.6,.32,.64))
        g.box("chalk",(0,y,4.15),(w,.38,.1))
        wall = a.Wall(g,(0,y+.16*s),(-s,0))
        side = a.Wall(g,(s*w/2,0),(0,s))
        side.window(0,.8,min(d/2,2.4),1.51,"shut")
        side.erosion(-d*.36,1.11,1.09,1.59,32,True)
        for k in (-1,1):
            span = (w-2.95)/2
            solid(hue,(k*(1.15+span/2),y,1.68),(span+.014,.32,3.2))
            if s==-1 and garage and k==1:
                wall.garage(w*.31,span-.53)
            else:
                wall.window(w*.31*k,.86,min(1.46,span*.7),1.41,"bars" if grill else "shut")
        solid(hue,(0,y,2.91),(2.3,.32,.74))
        wall.box("wood_dark",0,.04,2.55,2.54,.21,.14)
        if s==-1:
            wall.awning(0,2.98,2.93,"olive",1)
            wall.ac(-w*.32,2.86)
            wall.erosion(w*.22,1.47,.65,1.44,27,True)
    a.dish(g,1.4,d*.24,3.5,160)
    a.aerial(g,-2,.6,3.48)
    if grill:
        for i in range(10):
            g.ball("olive",(-w/2+i*.68+.41,-d/2+.24,4.28),(.42,.27,.18),8)
        for i in range(4):
            g.box("metal",(-w/2, -d/2+i*d/3,4.76),(.067,.067,1.78))
        for i in range(9):
            g.box("wire",(-w/2,0,4.2+i*.15),(.015,d,.017))


def quarters(g):
    g.group = "Buildings"
    shop(g,"Laundry",8.65,6.45,"chalk",True)
    shop(g,"Workshop",9.91,8.35,"lime",False,True)
    shop(g,"Depot",6.91,9.78,"plaster",True)
    shop(g,"BackShop",9.66,6,"plaster",False,True)
    blocks.lantern_house(g)
    blocks.lantern_house(g, outside_stair=True)
    # Different footprint, shutter colour and concrete banding for each apartment.
    for name,w,d,hue in (("Balconies",13.15,13.28,"chalk"),("Flats",16.26,9.73,"lime"),
                         ("BlueHouse",9.84,9.88,"bluewash"),("Residence",13.7,10.22,"plaster")):
        p = g.parts["StairHouse" if name == "BlueHouse" else "LanternHouse"]
        rw,rd = w/12,d/10
        def fit(vec):
            return vec[0]*rw,vec[1]*rd,vec[2]
        q = dict(p,verts=[fit(v) for v in p["verts"]],
                 boxes=[(fit(c),fit(s),angle) for c,s,angle in p["boxes"]])
        remap = [hue if k=="sea_paint" else k for k in p["slots"]]
        q["slots"] = list(dict.fromkeys(remap))
        q["ids"] = [q["slots"].index(remap[i]) for i in p["ids"]]
        g.parts[name] = q
    del g.parts["LanternHouse"]
    del g.parts["StairHouse"]
    # Closed stair cores and garages adjoining the western and southern blocks.
    for key,w,d,h in (("Annex",5.15,7.56,6.42),("Garage",5.08,5.58,3.54),
                      ("Stores",3.41,5.68,3.3)):
        g.asset(key)
        blocks.solid(g,"plaster",(0,0,h/2),(w,d,h))
        g.box("cement",(0,0,h),(w+.23,d+.23,.23))
        g.box("brick",(0,0,.26),(w+.043,d+.045,.53))
        f = a.Wall(g,(0,-d/2))
        if w>4:
            f.garage(0,3.21)
        else:
            f.door(0,0)
        side = a.Wall(g,(-w/2,0),(0,-1))
        side.window(0,.84,1.42,1.73,"bars")
        if h>4:
            f.window(-1.36,4.16,1.53,1.55,"shut")
            f.window(1.39,4.16,1.53,1.55,"glass")
            side.ac(-1.46,4.23)
            a.dish(g,-1.25,2.4,h,36)
    g.asset("OutsideStair")
    for i in range(18):
        h = (i+1)*3.5/18
        blocks.solid(g,"plaster",(0,-2.61+i*.307,h/2),(2.34,.307,h))
        g.box("cement",(0,-2.61+i*.307,h-.024),(2.39,.33,.05))
        g.box("wood_dark",(1.13,-2.61+i*.307,h+.202),(.13,.31,.405))
    # Extend the left edge of the pad to the BlueHouse doorway.
    blocks.solid(g,"brick",(-.067,3.67,1.75),(2.474,1.83,3.5))
    g.asset("Gate")
    for sign in (-1,1):
        blocks.solid(g,"brick",(sign*2.08,0,2.27),(.84,1.28,4.54))
    blocks.solid(g,"brick",(0,0,4.29),(5.12,1.28,.6))
    for i in range(30):
        def arc(j,k,y):
            angle = tau*j/60
            return ((1.66+.48*k)*cos(angle),y,2.51+(1.46+.47*k)*sin(angle))
        for y in (-.652,.652):
            g.face("brick" if i%3 else "cement",
                   [arc(j,k,y) for j,k in ((i,0),(i+.99,0),(i+.99,1),(i,1))])
        g.face("cement",[arc(j,0,y) for j,y in ((i,-.64),(i,.64),(i+1,.64),(i+1,-.64))])
    g.box("chalk",(0,0,4.55),(5.34,1.42,.14))

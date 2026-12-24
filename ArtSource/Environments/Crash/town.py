"""Additional street buildings, gardens and the perimeter of the screenshot study."""
from math import atan2, cos, degrees, hypot, sin, tau
from random import Random

import architecture as a
import blocks

# Pixel coordinates of the supplied 675-pixel plan. East and north become +X and +Y.
SCALE = 4.5
# Width, depth and shutter colour of the houses made from one template.
FOOTPRINTS = {"Balconies": (13.15,13.28,"chalk"), "Flats": (16.26,9.73,"lime"),
              "BlueHouse": (9.84,9.88,"bluewash"), "Residence": (13.7,10.22,"plaster")}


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
    ([(280,216),(326,216),(326,231)],2.19), ([(384,230),(400,230)],2.04),
    ([(471,218),(486,218)],2.13), ([(440,259),(440,289)],1.15),
    ([(490,289),(494,289),(494,294)],1.99), ([(494,377),(494,312)],1.99),
    ([(453,327),(473,327)],1.14),
    ([(345,400),(411,400),(411,385)],1.52), ([(249,376),(263,346)],1.7),
    ([(218,368),(218,346)],1.68), ([(134,326),(189,326)],1.06),
    ([(133,384),(156,384)],1.3), ([(252,437),(278,437)],2.45),
    ([(155,396),(155,404)],1.39)
]


def planter(g, x, lo, hi, rng):
    """Split stone bed. A protruding plinth makes the low curb useful as a step."""
    mid, length = (lo+hi)/2, hi-lo
    blocks.solid(g,"cement",(x+.91,mid,.147),(.86,length,.294))
    blocks.solid(g,"brick",(x+.58,mid,.432),(.824,length,.864))
    g.box("bark",(x+.569,mid,.876),(.73,length-.139,.044))
    for sign in (-1,1):
        g.box("cement",(x+.58,mid+sign*(length/2-.048),.889),(.91,.093,.132))
    count = round(length/.7)
    for i in range(count):
        y = lo+(i+.5)*length/count
        g.box("cement",(x+.952,y,.889),(.161,length/count-.006,.132))
    # Keep one strip by the rim clear of tall plants.
    for i in range(round(length*7)):
        u,y = x+rng.uniform(.31,.59),rng.uniform(lo+.13,hi-.13)
        h = rng.uniform(.14,.37)
        for k in range(13):
            phase = i+k*2.39
            dx,dy = .191*cos(phase),.195*sin(phase)
            green = rng.choice(("frond","date_leaf","leaf","dry_leaf"))
            g.face(green,[(u,y,.876),(u+dx*.44-dy*.27,y+dy*.44+dx*.27,.9+h*.7),
                          (u+dx,y+dy,.88+h),(u+dx*.44+dy*.27,y+dy*.44-dx*.27,.9+h*.7)])
        if i%4==0:
            g.cyl("frond",(u,y,.87),(u,y,.909+h),.009,5)
            for j in range(5):
                angle = tau*j/5
                g.ball("cream" if i%8 else "red",(u+.04*cos(angle),y+.04*sin(angle),.914+h),
                       (.034,.031,.023),5)
            g.ball("ochre",(u,y,.921+h),(.026,.026,.026),6)


def breach(g):
    """Break through to the courtyard between the laundry and the depot."""
    rng = Random(378)
    x,y = xy(494,303)
    for sign in (-1,1):
        # Toothed edges taper up from a 2.1 m clear path at ground level.
        for row, depth in enumerate((.92,.87,.68,.73,.61,.41,.42,.29,.12,.17)):
            depth *= rng.uniform(.94,1.02)
            z = .099+row*.199
            g.box(rng.choice(("brick","brick","cement")),(x,y+sign*(2-depth/2),z),
                  (rng.uniform(.312,.333),depth+.003,.191))
        for i in range(39):
            height = rng.uniform(.017,.077)
            g.box(rng.choice(("brick","cement","chalk")),
                  (x+rng.uniform(-.68,.22),y+sign*rng.uniform(.65,1.47),height*.33),
                  (rng.uniform(.051,.177),rng.uniform(.023,.11),height),rng.randrange(180))
        g.collider((x,y+sign*1.605,.496),(.321,.79,.992))
        g.collider((x,y+sign*1.826,1.29),(.321,.348,.596))
    planter(g,x,-9.207,y-1.42,rng)
    planter(g,x,y+1.42,xy(494,289)[1],rng)


def fences(g):
    g.asset("Parcels")
    def run(p1,p2,h):
        x,y = xy(*p1)
        u,v = xy(*p2)
        w = hypot(u-x,v-y)
        yaw = degrees(atan2(v-y,u-x))
        center = ((x+u)/2,(y+v)/2,h/2)
        size = (w+.06,.32,h)
        # The coping finishes flush with the collision box, so sight and shots agree.
        if g.current is g.parts["Parcels"]:
            # Windows and roof ledges overlook the non-playable surroundings.
            g.collider((center[0],center[1],7), (size[0],size[1],14),yaw)
        else:
            g.collider(center,size,yaw)
        g.box("brick" if h<3.6 else "plaster",(*center[:2],h/2-.04),(w+.06,.32,h-.08),yaw)
        count = max(1, round(w/.64))
        for i in range(count):
            t = (i+.5)/count
            g.box("cement",(x+(u-x)*t,y+(v-y)*t,h-.052),(w/count-.006,.387,.104),yaw)
        for i in range(int(w/4)+1):
            t = i/(int(w/4)+1)
            g.box("cement",(x+(u-x)*t,y+(v-y)*t,h*.5+.01),(.45,.44,h+.02),yaw)
    for i,(p1,p2) in enumerate(zip(EDGE,EDGE[1:]+EDGE[:1])):
        run(p1,p2,4.1 if i%4==0 else 3.37)
    g.asset("Gardens")
    for chain,h in SCREENS:
        for x,y in zip(chain,chain[1:]):
            run(x,y,h)
    breach(g)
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


def shop(g,name,w,d,hue,grill=False,garage=False,terrace=False):
    """Ground shell with two through doors, optional roof and parapet."""
    g.asset(name)
    def solid(mat,pos,size):
        g.box(mat,pos,size)
        g.collider(pos,size)
    solid("cement",(0,0,.02),(w,d,.12))
    if not terrace:
        solid("cement",(0,0,3.39),(w+.27,d+.31,.22))
    for s in (-1,1):
        x,y = s*(w/2-.16),s*(d/2-.16)
        solid(hue,(x,0,1.68),(.32,d,3.2))
        if not terrace:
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
    if terrace:
        return
    a.dish(g,1.4,d*.24,3.5,160)
    a.aerial(g,-2,.6,3.48)
    if grill:
        for i in range(10):
            g.ball("olive",(-w/2+i*.68+.41,-d/2+.24,4.28),(.42,.27,.18),8)
        for i in range(4):
            g.box("metal",(-w/2, -d/2+i*d/3,4.76),(.067,.067,1.78))
        for i in range(9):
            g.box("wire",(-w/2,0,4.2+i*.15),(.015,d,.017))


def terrace_kitchen(g):
    """Dedicated corner house. Keep the second workshop at its original height."""
    import plaza
    w, d = 9.91,8.35
    shop(g,"TerraceKitchen",w,d,"lime",garage=True,terrace=True)
    # Stairs stay clear of both existing street entrances.
    plaza.flight(g,w,d,-3.39,4.62,3.5)
    for sign in (-1,1):
        g.box("cement",(0,sign*4.235,3.397),(10.16,.124,.206))
        g.box("cement",(sign*5.02,0,3.397),(.139,8.354,.206))
    front,back,left,right = plaza.walls(g,6.32,d,3.5,"lime",(
        [(-1.83,1.34,.94),(.58,1.43,1.17)],
        [(-1.62,1.59,1.04),(1.72,1.53,.91)],
        [(-1.53,1.52,1.02)], [(-1.96,1.48,1.04),(1.58,1.82,0)]),
        center=(-1.795,0))
    front.ac(2.093,5.75)
    back.awning(1.72,6.31,1.86,"olive",.76)
    back.scar(-.08,4.49,.89,1.487,301)
    left.drain(2.74,6.98)
    right.awning(1.58,6.28,2.38,"olive",.88)
    blocks.solid(g,"cement",(-1.795,0,6.81),(6.56,d+.24,.22))
    a.dish(g,-3.58,2.51,6.92,160)
    a.aerial(g,-2,.6,6.92)

    # An L-shaped countertop, deep apron sink, curved tap, hob and wall units.
    for x,y,width,depth in ((-.597,-3.66,3.27,.739),(.734,-2.61,.709,1.37)):
        blocks.solid(g,"wood_dark",(x,y,3.922),(width,depth,.844))
        g.box("chalk",(x,y,4.384),(width+.079,depth+.065,.08))
    for i in range(5):
        x = -1.902+i*.65
        g.box("teal",(x,-3.276,3.963),(.623,.055,.684))
        g.box("metal",(x,-3.225,4.173),(.229,.053,.036))
    for i in range(2):
        y = -2.95+i*.676
        g.box("teal",(.359,y,3.963),(.052,.641,.684))
        g.box("metal",(.312,y,4.173),(.054,.225,.036))
    for width,depth,mat,z in ((.89,.5,"metal",4.437),(.774,.394,"black",4.455)):
        g.box(mat,(-1.184,-3.598,z),(width,depth,.022))
    g.tube("metal",[(-1.179,-3.852,4.411),(-1.179,-3.852,4.716),(-1.179,-3.769,4.813),
                    (-1.179,-3.596,4.813),(-1.179,-3.596,4.731)],.027,8)
    g.box("metal",(.161,-3.605,4.446),(.79,.54,.057))
    for x in (-.033,.339):
        for y in (-3.72,-3.488):
            g.cyl("black",(x,y,4.471),(x,y,4.506),.096,12)
    for j in range(3):
        y = -.59+j*.547
        g.box("wood_dark",(.889,y,5.494),(.366,.539,.897))
        g.box("teal",(.689,y,5.494),(.037,.513,.864))
        g.box("metal",(.649,y+.17,5.321),(.043,.027,.194))
    g.box("cream",(-.831,-1.7,6.697),(1.26,.312,.106))

    # Open terrace faces the street and wraps around to the rear ladder.
    for sign in (-1,1):
        y = sign*4.036
        blocks.solid(g,"brick",(3.152,y,3.912),(3.616,.281,.824))
        g.box("chalk",(3.152,y,4.33),(3.657,.358,.078))
    lane = -2.86666667
    for start,end in ((-3.89,lane-.75),(lane+.75,3.89)):
        y = (start+end)/2
        blocks.solid(g,"brick",(4.814,y,3.912),(.282,end-start,.824))
        g.box("chalk",(4.814,y,4.33),(.35,end-start,.078))
    # Rails form two handholds. Capsule traversal is driven by the climb component.
    for sign in (-1,1):
        y = lane+sign*.644
        g.tube("metal",[(5.225,y,.117),(5.225,y,4.35),(5.142,y,4.43),
                       (4.856,y,4.43),(4.789,y,4.353),(4.789,y,3.5)],.033,8)
        for z in (.36,1.697,3.143):
            g.box("rust",(5.061,y,z),(.298,.071,.068))
            g.box("metal",(4.977,y,z),(.078,.154,.218))
        g.cyl("ochre",(5.225,y,3.567),(5.225,y,3.904),.036,8)
    for i in range(12):
        z = .2+i*3.2/11
        g.cyl("metal",(5.225,lane-.641,z),(5.225,lane+.641,z),.031,8)


def quarters(g):
    g.group = "Buildings"
    shop(g,"Laundry",8.65,6.45,"chalk",True)
    shop(g,"Workshop",9.91,8.35,"lime",False,True)
    terrace_kitchen(g)
    shop(g,"Depot",6.91,9.78,"plaster",True)
    shop(g,"BackShop",9.66,6,"plaster",False,True)
    blocks.lantern_house(g)
    blocks.lantern_house(g, outside_stair=True)
    # Different footprint, shutter colour and concrete banding for each apartment.
    for name,(w,d,hue) in FOOTPRINTS.items():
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

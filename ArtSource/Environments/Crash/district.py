"""Crash local study. The plan coordinates refer to the supplied 675 x 675 overview."""
from math import sin, cos, tau
from random import Random

import geometry
import streets
import town
from town import xy, point
import skyline
import street
import market
import plaza
import airframe
import dressing

STARTS = [(*xy(i,j),yaw) for i,j,yaw in (
    (64,365,0),(81,373,-25),(64,394,-12),(82,410,-16),(67,436,8),
    (581,306,211),(567,319,197),(578,352,174),(559,378,165),(580,395,159))]
CAMERAS = (
    ("01_Wreck", point(352,349,1.86), 139, 4.2, 82),
    ("02_Garden", point(253,223,2.13), -80, 3.1, 79),
    ("03_Pharmacy", point(257,297,1.76), -108, 2, 80),
    ("04_Palms", point(577,367,3.52), 154,-6,73),
    ("05_Archway", point(500,278,1.72), 107,3,83),
    ("06_Service", point(319,263,2.13), 119,1,79),
    ("07_Corner", point(124,427,2.54), 46,-1.7,81),
    ("08_Cafe", point(332,301,5.17), 16,-2,85),
    ("09_Tail", point(269,280,1.66), -26,-1,90),
    ("Aerial", point(390,534,51), 111,-43,77),
    ("Plan", point(338,327,87), 90,-90,83),
)

# Solid rooftops and crosshatched, enterable footprints use separate meshes.
HOUSES = (
    ("Cafe",355,273,0), ("Arches",308,382,166), ("Pharmacy",211,318,90),
    ("BlueHouse",288,193,0), ("Balconies",441,200,0), ("Flats",544,206,0),
    ("Depot",548,269,-90), ("Laundry",470,274,180), ("BackShop",430,314,90),
    ("TerraceKitchen",432,365,90), ("Depot",478,365,90),
    ("Residence",184,373,180), ("Workshop",114,367,-90),
    ("Flats",148,460,180), ("Laundry",241,452,180),
    ("Annex",254,395,0), ("Stores",257,186,0), ("Garage",275,450,180),
)

CARS = {
    "GoldSedan": [(352,331,-30),(426,243,-48),(237,356,-61),(207,243,37)],
    "GreenSedan": [(513,265,-48),(389,352,44),(248,424,180)],
    "RedSedan": [(266,324,-57),(196,406,14),(396,297,90),(214,196,50)],
    "GreenWreck": [(403,412,-36),(141,405,126)], "BurntWreck": [(517,333,92)]
}

WIRES = (
    ((243,175),(244,241),(246,286),(250,352),(218,398),(177,431),(134,423)),
    ((244,241),(285,233),(318,233),(321,298),(319,348),(358,363),(401,376)),
    ((246,286),(285,233)), ((250,352),(319,348)), ((246,286),(321,298)),
    ((401,376),(398,311),(399,246),(473,241),(525,238),(576,236)),
    ((525,238),(522,306),(526,371),(498,402),(432,415)),
    ((194,281),(144,281),(143,353),(143,392),(177,431))
)


def palette(g):
    for name,color,kind,scale in (
        ("silt","897761","wood",2),("lime","abae9c","plaster",4),
        ("dustyglass","776f61","glass",2),("bluewash","829394","plaster",4),
        ("dry_leaf","857352","cloth",1.6),("date_leaf","636849","cloth",1.6),
        ("clay","977e67","plaster",4),("sea_paint","718881","plaster",4)):
        g.mat(name,"#"+color,kind,scale)
    for k,color in (("plaster","aea891"),("sand","b9b59f"),("brick","938f81"),
                    ("cement","898882"),("chalk","d1cdb5"),("ochre","aa9263"),
                    ("wood","806c57"),("wire","292928"),("olive","686852"),
                    ("teal","567173"),("red","814638"),("bark","494233")):
        g.materials[k] = ("#"+color,*g.materials[k][1:])


def services(g):
    streets._checkpoint(g)
    g.parts["RoadBarrier"]["boxes"].append(((0,0,.45),(2.94,.45,.90),0))
    g.collider((0,0,.58),(1.04,1.04,1.16))
    streets._utility(g)
    del g.parts["ServiceLines"]
    g.parts["UtilityPole"]["boxes"].append(((0,0,3.5),(.31,.31,7),0))
    g.asset("Lines")
    for line in WIRES:
        for i,(p,q) in enumerate(zip(line,line[1:])):
            x,y = xy(*p)
            u,v = xy(*q)
            for offset,sag in ((-.69,1.66),(.36,2.14),(.69,1.85)):
                points = [(x+(u-x)*t+offset,y+(v-y)*t,7.17-4*(sag+.22*sin(i))*t*(1-t))
                          for t in (j/20 for j in range(21))]
                g.tube("wire",points,.026,5)
    g.asset("Lamp")
    g.cyl("cement",(0,0,0),(0,0,.76),.22,10,.16)
    g.cyl("metal",(0,0,.68),(0,0,5.5),.09,12,.05)
    g.tube("metal",[(0,0,5.5),(.12,0,5.85),(.44,0,6.12),(1.44,0,6.17)],.051)
    g.box("metal",(1.52,0,6.14),(.76,.42,.13))
    g.ball("cream",(1.52,0,6.08),(.33,.178,.117),12)
    g.collider((0,0,.38),(.34,.34,.76))
    g.collider((0,0,3.16),(.17,.17,4.8))
    g.asset("Bollard")
    g.cyl("chalk",(0,0,0),(0,0,.87),.072)
    g.cyl("metal",(0,0,.74),(0,0,.78),.081)
    g.ball("cement",(0,0,.86),(.08,.08,.063))
    g.collider((0,0,.45),(.15,.15,.9))


def plants(g):
    for model,h,lean,seed in (("TallDate",10.9,.35,102),("BentDate",9.75,2.1,606)):
        streets._palm(g,model,(0,0,0),0,h,lean,seed)
        for i in range(4):
            g.collider((lean*((i+.5)/4)**1.4,0,h*(i+.5)/4),(.52,.5,h/4))
    r = Random(606)
    g.asset("Poplar")
    g.cyl("bark",(0,0,0),(.69,-.04,11.44),.21,9,.044)
    g.collider((.1,0,2.3),(.42,.42,4.6))
    for j in range(44):
        z = 2+j*.202
        a = j*2.39
        d = (1-abs(z-6)/6)*r.uniform(1.68,2.79)
        v = (z*.06+d*cos(a),d*sin(a),z+r.uniform(1.05,2.46))
        g.cyl("bark",(z*.06,0,z),v,.056,6,.019)
        for k in range(5):
            tip = (v[0]+r.uniform(-.63,.63),v[1]+r.uniform(-.69,.69),v[2]+r.uniform(-.66,.72))
            g.cyl("bark",v,tip,.017,4,.008)
            for _ in range(17):
                x,y,h = (c+r.uniform(-.38,.38) for c in tip)
                u,t = r.uniform(-.22,.22),r.uniform(-.19,.19)
                g.face(r.choice(("leaf","frond","date_leaf")),
                       ((x-u,y-t,h),(x-t*.6,y+u*.6,h+.09),(x+u,y+t,h+.22),(x+t*.6,y-u*.6,h+.08)))
    g.asset("Weeds")
    for j in range(220):
        x,y = r.uniform(-.98,.98),r.uniform(-.63,.63)
        dx,dy,z = r.uniform(-.2,.2),r.uniform(-.18,.18),r.uniform(.12,.58)
        mat = r.choice(("frond","dry_leaf","date_leaf"))
        g.face(mat,[(x-.019,y,0),(x+.019,y,0),(x+dx,y+dy,z)])
        for k in range(4):
            v = .25+k*.18
            a = k*3+dx*4
            i,b,h = x+v*dx,y+v*dy,z*v
            g.face(mat,[(i,b,h),(i+.05*cos(a),b+.056*sin(a),h+.079),
                        (i+.135*cos(a),b+.08*sin(a),h+.075),(i+.05*cos(a),b+.043*sin(a),h+.002)])


def flame(g, mat, x, y, base, height, turn, radius):
    """Curling tongue that swells low and closes to a thin tip."""
    rows = []
    for t,w in ((0,.55),(.14,.95),(.3,1),(.48,.8),(.66,.52),(.84,.23),(1,.02)):
        lean = .32*height*t*t
        u,v = x+lean*cos(turn)+.02*sin(5*t+turn), y+lean*sin(turn)+.02*sin(4*t+2*turn)
        rows.append([(u+radius*w*cos(tau*k/7),v+radius*w*sin(tau*k/7),base+height*t) for k in range(7)])
    faces = [(mat,rows[0][::-1]),(mat,rows[-1])]
    for a,b in zip(rows,rows[1:]):
        faces.extend((mat,(a[k-1],a[k],b[k],b[k-1])) for k in range(7))
    g.closed(faces)


def impact(g):
    r = Random(612)
    g.asset("Impact")
    for side in (-1,1):
        for j in range(270):
            y = r.uniform(.97,9.98 if side>0 else 6.26)*side
            x = -.326*y+r.gauss(0,1.97)
            size = r.uniform(.039,.34)*max(.23,1-abs(x+.326*y)*.097)
            market.rubble(g,r,x,y,size)
    for i in range(340):
        x,y = r.gauss(0,7.6),r.gauss(0,8.2)
        s = r.uniform(.022,.14)
        g.ball(r.choice(("sand","wire","cement","plaster")), (x,y,.009),(s,.73*s,s*.42),5)
    g.asset("RubbleBank")
    for _ in range(100):
        x,y = r.gauss(0,.64),r.gauss(0,.69)
        market.rubble(g,r,x,y,r.uniform(.026,.42))
    g.asset("Embers")
    g.mat("coal","#ed731f","plain",1)
    g.mat("glow","#ffdd78","plain",1)
    for i in range(21):
        x,y,h = r.uniform(-.24,.24),r.uniform(-.14,.14),r.uniform(.08,.32)
        g.ball("wire",(x,y,.061),(.086,.098,.061),6)
        g.ball("coal",(x,y,.105),(.043,.036,.026),7)
        g.box("wire",(x*.9,y*1.1,.035),(r.uniform(.12,.3),.045,.05),r.uniform(0,180))
    for i in range(7):
        x,y,h = r.uniform(-.17,.17),r.uniform(-.1,.1),r.uniform(.13,.3)
        flame(g,"glow" if i%3 else "coal",x,y,.1,h,r.uniform(0,tau),r.uniform(.034,.052))


def build():
    g = geometry.Kit()
    palette(g)
    g.group = "Terrain"
    town.terrain(g)
    skyline.horizon(g)
    g.group = "Surroundings"
    skyline.frontage(g)
    town.quarters(g)
    plaza.build(g)
    g.group = "Street"
    street.build(g)
    services(g)
    market.wall(g)
    market.debris(g)
    g.group = "Planting"
    plants(g)
    g.group = "Wreckage"
    airframe.build(g)
    impact(g)
    # The asset library is now complete. Assemble the district from the plan.
    g.layout.clear()
    def place(name,*positions):
        for i,j,yaw in positions:
            g.instance(name,point(i,j),yaw)
    for name in ("Roads","Kerbs","Parcels","Gardens","Hills","Sky","Lines","Impact"):
        g.instance(name,(0,0,0))
    for name,i,j,yaw in HOUSES:
        place(name,(i,j,yaw))
    for k in ("Nose","Tail"):
        place(k,(300,308,108))
    for name,spots in CARS.items():
        place(name,*spots)
    for i,j in sorted(set(p for line in WIRES for p in line)):
        place("UtilityPole",(i,j,0))
    place("Gate",(496,218,0),(301,435,0))
    place("OutsideStair",(316,191,0))
    place("Lattice",(166,400,0),(219,400,0),(489,400,0))
    place("PhoneKiosk",(479,222,10),(527,302,90))
    place("LeaningKiosk",(241,304,87))
    place("Dumpster",(265,221,0),(236,340,86),(404,343,80),(445,239,0),(164,427,180))
    place("Pallets",(279,222,2),(239,273,84),(369,326,-13),(183,317,0),(452,334,80))
    place("WhiteDrum",(297,223,10),(300,223,10),(299,226,0),(305,249,0),(310,248,0),
          (573,270,5),(137,338,0),(445,297,0))
    place("BlueDrum",(262,259,0),(263,263,0),(184,292,0),(424,288,0),(419,288,0))
    place("Bollard",(282,241,0),(300,241,0),(253,372,0),(250,363,0))
    place("LooseTire",(324,345,0),(356,352,0),(476,236,0),(495,254,0),(146,414,0),(526,310,0))
    place("StreetLitter",(333,339,9),(273,311,21),(300,289,6),(382,336,76),
          (474,250,6),(218,409,12),(140,383,0),(423,301,89),(518,357,0))
    place("Lamp",(245,311,14),(222,394,-22),(156,418,33),(369,355,160),
          (412,239,-21),(491,229,178),(530,364,-118),(432,395,110),(311,209,94))
    place("RoadBarrier",(324,346,-23),(241,262,92),(147,353,90),(488,250,-20),(462,254,13),
          (564,330,88),(562,359,78),(534,399,-22),(386,218,93),(240,412,0),(281,352,-14))
    place("SandBasket",(407,292,7),(407,298,0),(208,268,10),(215,268,10))
    place("BrokenWall",(264,283,15),(268,268,83),(554,357,88),(539,320,0),
          (471,315,3),(235,256,80),(148,314,87),(342,188,12))
    place("Embers",(311,330,0),(318,320,0),(296,286,0))
    place("RubbleBank",(261,337,0),(245,293,0),(310,330,0),(291,300,0),(297,271,0),(170,418,0))
    place("RoadDebris",(251,302,0),(318,333,110),(300,342,-13),(293,268,0),(308,292,35),
          (166,411,39),(516,362,-18),(411,339,85),(403,287,72),(237,312,-23))
    r = Random(3123)
    for i,(x,y) in enumerate([(552,320),(555,374),(535,355),(495,209),(390,222),(153,279),
             (169,311),(83,351),(119,426),(272,422),(465,406),(365,203),(490,395),(559,392),
             (581,329),(437,254),(210,227),(240,283)]):
        place(("TallDate","BentDate")[i%2],(x,y,r.randrange(360)))
    place("Poplar",(250,280,7),(264,240,54),(227,276,40),(484,214,178),(181,414,74),
          (394,339,2),(576,404,67),(159,309,107))
    for i,j in [(241,282),(268,256),(270,276),(256,264),(225,282),(263,228),(281,223),
                (300,229),(184,304),(147,302),(139,292),(153,317),(519,337),(538,347),
                (547,371),(562,342),(544,322),(509,363),(473,213),(573,371),(284,414),
                (157,418),(393,334),(359,212),(519,310),(545,388),(402,359),(392,253)]:
        for _ in range(4):
            place("Weeds",(i+r.uniform(-5,5),j+r.uniform(-4,4),r.randrange(360)))
    # Silhouettes outside the red perimeter use no collision.
    for i,j,yaw in ([(i,167,0) for i in range(182,570,54)]+[(i,490,180) for i in range(76,306,54)]
                    +[(i,438,180) for i in range(351,610,54)]+[(i,263,0) for i in (84,140)]
                    +[(125,302,90),(184,219,90),(31,393,90),(606,326,-90),(606,386,-90)]
                    +[(i,109,0) for i in range(106,670,61)]):
        place(r.choice(skyline.ROWS)[0],(i,j,yaw))
        place("TallDate",(i+r.uniform(-9,9),j+(-9 if yaw==0 else 9),r.randrange(360)))
    dressing.build(g,HOUSES)
    assert set(g.parts)=={p[0] for p in g.layout}
    return g

"""Street props reconstructed from the supplied views, with metre-scale ground pivots."""
from math import cos, sin, tau
from random import Random

PAINTS = {"brasspaint","mintpaint","maroonpaint","firpaint"}


def wheel(g, x, s, flat):
    z = .205 if flat else .321
    for mat, y, depth, r in (("black",.645,.85,.325), ("rubber",.85,.865,.289),
                              ("black",.865,.87,.224), ("metal",.87,.878,.19),
                              ("wire",.878,.882,.117), ("black",.882,.889,.071)):
        g.cyl(mat,(x,s*y,z),(x,s*depth,z),r,20)
    for i in range(10):
        a = i*tau/10
        h,k = x+.15*cos(a),z+.15*sin(a)
        g.cyl("black",(h,s*.877,k),(h,s*.884,k),.022,7)
    for i in range(5):
        a = i*tau/5
        h,k = x+.086*cos(a),z+.086*sin(a)
        g.cyl("metal",(h,s*.882,k),(h,s*.894,k),.012,6)


def _skin(g, mat, xs, section, caps=True):
    """Join mirrored half sections, listed from the lower edge up to the centre line."""
    rows = []
    for x in xs:
        half = section(x)
        rows.append([(x,y,z) for y,z in half] + [(x,-y,z) for y,z in half[-2::-1]])
    for a,b in zip(rows,rows[1:]):
        for j in range(len(a)-1):
            g.face(mat,(b[j],a[j],a[j+1],b[j+1]))
    if caps:
        g.face(mat,rows[0][::-1])
        g.face(mat,rows[-1])


def _wing(g, paint, tail):
    """Bonnet or boot with real wheel openings and a rolled shoulder."""
    axle, radius = (1.393 if tail else -1.396), .364
    x0,x1 = (1.29,2.128) if tail else (-2.146,-.977)
    arch = [axle+radius*cos(tau*j/24) for j in range(13)]
    xs = sorted({round(min(x1,max(x0,x)),4) for x in [x0,x1,x1-.03,x0+.03,x1-.1,x0+.1,*arch]})

    def opening(x):
        span = radius**2-(x-axle)**2
        return .313+span**.5 if span > 1e-6 else .304

    def section(x):
        # Tuck the corners into the bumper and drop the panel ahead of the cabin.
        end = abs(x)-(2.128 if tail else 2.146)
        round_off = max(0,1+end/.1)**2
        reach = (abs(x)-.98)/1.16
        w = .846-.036*round_off-.012*reach
        top = .874-.028*reach**2-.026*round_off
        low = opening(x)
        return [(w-.012,low),(w,max(low+.02,.52)),(w,.71),(w-.008,.763),(w-.036,top-.043),
                (w-.092,top-.012),(w*.55,top),(0,top+.008)]

    _skin(g,paint,xs,section)
    for s in (-1,1):
        # Dark liner behind the opening.
        for a,b in zip(arch,arch[1:]):
            if x0 <= min(a,b) and max(a,b) <= x1:
                g.face("black",[(a,s*.5,opening(a)),(b,s*.5,opening(b)),
                                (b,s*.834,opening(b)),(a,s*.834,opening(a))])
    g.box("black",((x0+x1)/2,0,.55),(x1-x0-.05,1.06,.46))


def sedan(g, name, paint, wreck=False, burnt=False):
    g.asset(name)
    rng = Random(260)
    stripe = "wire" if burnt else "brightwork"
    glass = "black" if burnt else "autoglass"
    amber = "wire" if burnt else "indicator"
    g.collider((0,0,.49),(4.34,1.71,.76))
    g.collider((.115,0,1.135),(2.14,1.42,.51))
    g.box("black", (0,0,.312), (4.17,1.43,.166))
    # Split the ends from the central tub to leave genuine holes at missing doors.
    for s in (-1,1):
        _wing(g,paint,s>0)
        g.box("black", (s*2.135,0,.451), (.173,1.758,.196))
        g.box("black", (s*2.153,0,.66), (.047,1.583,.211))
        g.box("black", (s*2.148,0,.317), (.03,.491,.143))
        if not burnt:
            for i in range(7):
                g.box("paper",(s*2.166,(i-3)*.061,.321),(.009,.029,.067))
        for x in (-1.396,1.393):
            wheel(g,x,s,wreck and x>0)
            arc = [(x+.364*cos(tau*j/32),s*.838,.313+.364*sin(tau*j/32)) for j in range(17)]
            g.tube(paint, arc, .017,6)
        for y in (.491,.786):
            g.box("wire", (-2.188,s*y,.661), (.03,.019,.204))
        for z in (.564,.758):
            g.box(stripe, (-2.187,s*.641,z), (.022,.294,.015))
        for y in (.576,.704):
            g.cyl(stripe,(-2.174,s*y,.663),(-2.185,s*y,.663),.069,12)
            g.cyl(glass,(-2.185,s*y,.663),(-2.19,s*y,.663),.047,12)
        g.box(amber,(-2.141,s*.814,.657),(.053,.079,.218))
        g.box(amber,(-1.949,s*.842,.701),(.067,.016,.03))
        for j in range(3):
            lamp = "wire" if burnt else ("red","red","indicator")[j]
            g.box(lamp,(2.177,s*(.555+j*.091),.658),(.021,.079,.16))
        g.box(paint,(.161,s*.773,.349),(2.21,.13,.114))
    for k in range(8):
        g.box("wire",(-2.183,0,.582+.023*k),(.012,.944,.009))
    for k in range(-5,6):
        g.box("wire",(-2.18,.081*k,.661),(.014,.007,.176))
    # Rails over the intact pillars and the folded edge of the wreck's roof.
    for s in (-1,1):
        a=(-1.043,s*.775,.861)
        b=(-.39,s*.666,1.405)
        c=(.834,s*.666,1.405)
        d=(1.376,s*.774,.855)
        if wreck:
            b=(-.32,s*.65,1.232 if s<0 else 1.302)
            # Missing doors expose the seat backs, dashboard and steering column.
            g.box("rubber",(-.73,0,.759),(.409,1.399,.206))
            for x in (-.12,.701):
                g.box("rubber",(x,s*.376,.494),(.543,.582,.19))
                g.box("rubber",(x+.214,s*.376,.77),(.158,.586,.529))
                g.ball("wire",(x+.227,s*.376,1.056),(.108,.214,.127),8)
                for j in range(6):
                    g.box("wire",(x+.132,s*(.19+j*.073),.769),(.015,.018,.411))
            g.cyl("wire",(-.748,s*.744,.384),(-.551,s*.74,.828),.038)
            g.tube(paint,(a,(-.646,s*.57,1.011),b),.034)
            g.tube(paint,(b,(.193,s*.741,1.368),c,d),.043)
            g.cyl("black",(.18,s*.78,.361),(.11,s*.726,1.361),.032)
            g.cyl(paint,(1.24,s*.816,.363),c,.068)
        else:
            g.tube(paint,(a,b,c,d),.047,8)
            g.face(glass, (a,d,c,b) if s<0 else (a,b,c,d))
            g.cyl(paint,(.173,s*.781,.856),(.15,s*.665,1.405),.037)
            g.cyl(stripe,(.137,s*.784,.864),(.114,s*.673,1.394),.01)
            g.tube(stripe,(a,b,c),.011)
            for x in (-.914,.162,1.144):
                g.box("wire",(x,s*.841,.611),(.012,.008,.427))
            for x in (.035,1.016):
                g.box("black",(x,s*.847,.781),(.153,.032,.036))
            g.cyl("black",(-.85,s*.78,.86),(-.786,s*.913,.911),.017)
            g.box("black",(-.796,s*.93,.937),(.068,.152,.096),s*17)
            for _ in range(14):
                x = rng.uniform(-.89,1.077)
                z = rng.uniform(.386,.583)
                g.box("rust",(x,s*.84,z),(rng.uniform(.016,.095),.005,rng.uniform(.005,.019)))
    if wreck:
        g.cyl("wire",(-.742,-.376,.732),(-.442,-.376,.866),.032)
        g.tube("black",[(-.442+.064*sin(i*tau/14),-.376+.163*cos(i*tau/14),
                        .866-.15*sin(i*tau/14)) for i in range(15)],.016,6)
        for left,right in ((-.32,.095),(.095,.31),(.31,.486),(.486,.836)):
            def roof(x,s):
                h = {-.32:1.27,.095:1.322,.31:1.542,.486:1.378,.836:1.41}[x]
                return (x,s*.671,h+.032*s)
            g.face(paint,(roof(left,-1),roof(right,-1),roof(right,1),roof(left,1)))
        if not burnt:
            g.face(glass,[(-1.04,-.73,.86),(-.32,-.65,1.229),(-.32,-.24,1.26),
                          (-.563,-.335,1.124),(-.78,-.206,.991),(-1.04,.159,.86)])
            for x in (-1.998,-1.69,-1.3):
                g.tube("wire",[(x,-.822,.856),(x+.07,-.618,.869),(x+.091,-.388,.857)],.008)
        else:
            for k in range(32):
                x = rng.choice((-1.5,1.703))+rng.uniform(-.274,.278)
                g.box(rng.choice(("rubber","rust","black")),(x,rng.uniform(-.72,.72),.856),
                      (rng.uniform(.04,.235),rng.uniform(.053,.108),.011),rng.uniform(0,90))
    else:
        door = [(.835,.348),(.846,.42),(.846,.71),(.838,.763),(.81,.831),(.735,.866)]
        for s in (-1,1):
            side = [[(x,s*y,z) for y,z in door] for x in (-.977,1.29)]
            for j in range(len(door)-1):
                a,b,c,d = side[1][j],side[0][j],side[0][j+1],side[1][j+1]
                g.face(paint,(a,b,c,d) if s>0 else (d,c,b,a))
        def crown(x):
            edge = max(0,abs(x-.22)-.5)/.15
            return [(.7,1.386),(.7,1.414),(.672,1.444-.012*edge),(.5,1.468-.026*edge),
                    (.25,1.478-.03*edge),(0,1.481-.031*edge)]
        _skin(g,paint,(-.43,-.36,-.28,.22,.72,.80,.87),crown)
        for x,y in ((-1.043,-.39),(1.376,.834)):
            pts=[(x,-.775,.861),(y,-.666,1.404),(y,.666,1.404),(x,.775,.861)]
            g.face(glass,pts if x<0 else pts[::-1])
            g.tube(stripe,pts+pts[:1],.015)
        for y in (-.663,.033):
            g.cyl("black",(-1.039,y,.874),(-.966,y+.391,.951),.009)
            g.cyl("black",(-.984,y+.11,.932),(-.954,y+.611,.96),.014)
        if name=="GreenSedan":
            for x in (-.307,.724):
                g.box("metal",(x,0,1.494),(.037,1.4,.046))
                for s in (-1,1):
                    g.box("metal",(x,s*.637,1.461),(.066,.059,.104))


def kiosk(g, leaning):
    g.asset("LeaningKiosk" if leaning else "PhoneKiosk")
    mat = "oxblood"

    def panel(material, side, lower, upper, depth):
        # Extrude a trapezoid so the back and the cheeks share the same rake.
        profile = [(lower[0],1.22),(lower[1],1.22),(upper[1],1.90),(upper[0],1.90)]
        if side < 0:
            profile.reverse()
        front = [(side*x,-depth,z) for x,z in profile]
        back = [(side*x,depth,z) for x,z in profile]
        g.face(material,front)
        g.face(material,back[::-1])
        for i in range(4):
            g.face(material,[front[i-1],back[i-1],back[i],front[i]])

    g.box("wire",(0,0,.024),(.46,.421,.048))
    g.box(mat,(0,0,.583),(.227,.276,1.092))
    g.box(mat,(0,0,1.181),(.742,.577,.134))
    g.box(mat,(0,0,1.97),(1.15,.577,.166))
    g.box(mat,(0,0,1.558),(.122,.577,.74))
    for s in (-1,1):
        for k in (-1,1):
            x = s*.311
            g.box("paper",(x,k*.293,1.983),(.384,.011,.071))
            for j in range(-3,4):
                g.box("wire",(x+j*.041,k*.301,1.981),(.027,.008,.028+.007*(j%3)))
        panel("blue",s,(.052,.336),(.052,.554),.062)
        panel(mat,s,(.321,.355),(.539,.573),.28)
        for k in (-1,1):
            # Keep each handset inboard of the dial and its cord above the sill.
            x = s*.249
            g.box("black",(s*.21,k*.116,1.49),(.258,.116,.34))
            g.box("metal",(x,k*.181,1.49),(.148,.018,.304))
            g.box("black",(x,k*.192,1.598),(.111,.008,.019))
            g.box("wire",(x,k*.192,1.374),(.068,.008,.018))
            for j in range(3):
                for i in range(4):
                    g.box("black",(x+(j-1)*.034,k*.197,1.539-i*.036),(.024,.017,.024))
            grip = s*.128
            g.box("wire",(grip,k*.181,1.49),(.069,.018,.311))
            g.box("black",(grip,k*.231,1.49),(.038,.038,.216))
            for z in (1.383,1.597):
                g.cyl("black",(grip,k*.188,z),(grip,k*.246,z),.036,10,.03)
            g.tube("black",[(grip,k*.225,1.36),(grip,k*.225,1.301),
                            (s*.162,k*.216,1.27),(s*.219,k*.188,1.27),
                            (x,k*.152,1.296),(x,k*.143,1.332)],.007,6)
    if leaning:
        g.current["verts"] = [(x-.317*z,y,z) for x,y,z in g.current["verts"]]
    g.collider((-.18 if leaning else 0,0,.569),(.386,.302,1.138))
    g.collider((-.502 if leaning else 0,0,1.58),(1.064,.573,.914))


def service_yard(g):
    g.asset("Dumpster")
    g.collider((0,0,.719),(2.15,1.21,1.411))
    g.box("binsteel",(0,0,.702),(2.042,1.174,1.136))
    for z in (.162,.516,.832,1.21):
        g.box("binsteel",(0,0,z),(2.104,1.198,.047))
    for s in (-1,1):
        g.box("metal",(s*1.038,0,.844),(.074,1.218,.133))
        for t in (-1,1):
            g.cyl("rubber",(s*.743-.05,t*.476,.105),(s*.743+.05,t*.476,.105),.105)
        g.face("binsteel",[(s*1.02,-.58,1.263),(s*1.02,.58,1.263),(s*1.02,.58,1.49)])
        for j in range(10):
            x = s*(.067+.103*j)
            g.cyl("black",(x,-.613,1.263),(x,.613,1.505),.021,6)
        x0,x1 = s*.013,s*1.063
        g.face("rubber",[(x0,-.624,1.257),(x1,-.624,1.257),(x1,.621,1.503),(x0,.621,1.503)])
        g.box("black",(s*.53,-.613,1.238),(1.054,.052,.059))
    g.asset("Pallets")
    g.collider((0,0,.64),(1.396,1.06,1.28))
    for i in range(8):
        z = i*.16
        dx = .028*sin(3*i)
        for x in (-.602,0,.602):
            for y in (-.449,0,.449):
                g.box("wood_dark",(x+dx,y,z+.08),(.153,.149,.106))
        for j in range(7):
            y = (j-3)*.154
            g.box("wood_dark" if (j+i)%3 else "bark",(dx,y,z+.145),(1.36,.127,.03))
        for y in (-.449,0,.449):
            g.box("bark",(dx,y,z+.015),(1.36,.14,.03))
    for name,color in (("WhiteDrum","tinplate"),("BlueDrum","drumblue")):
        g.asset(name)
        g.collider((0,0,.46),(.553,.553,.92))
        g.cyl(color,(0,0,0),(0,0,.889),.285,32)
        for z in (.014,.31,.593,.881):
            g.cyl(color if z<.8 else "wire",(0,0,z-.013),(0,0,z+.013),.3,32)
        g.cyl("tinplate",(0,0,.894),(0,0,.899),.274,32)
        g.cyl("metal",(.18,0,.899),(.18,0,.921),.036,12)


def scatter(g):
    g.asset("LooseTire")
    # Hollow tyre with sidewall rings.
    bands=[(.184,.009),(.275,.009),(.317,.039),(.325,.073),(.325,.129),
           (.302,.164),(.276,.18),(.198,.18),(.184,.158)]
    for j in range(20):
        def point(i,k):
            r,z = bands[i]
            a = k*tau/20
            return (r*cos(a),r*sin(a),z)
        for i in range(len(bands)):
            g.face("black" if i%3 else "rubber",
                   [point(i-1,j),point(i-1,j+1),point(i,j+1),point(i,j)])
    g.asset("StreetLitter")
    x,y = -.47,-.25
    g.box("oxblood",(x,y,.019),(.412,.322,.036))
    for s in (-1,1):
        for z in (.088,.197,.229):
            g.box("oxblood",(x+s*.203,y,z),(.018,.335,.021))
            g.box("oxblood",(x,y+s*.158,z),(.414,.018,.021))
        for j in range(-4,5):
            g.box("oxblood",(x+s*.203,y+j*.039,.124),(.018,.014,.206))
            g.box("oxblood",(x+j*.051,y+s*.158,.124),(.018,.014,.206))
    rng = Random(812)
    for i in range(16):
        a = rng.uniform(0,tau)
        x,y = 1.04*cos(a),.694*sin(a)
        if i%3==0:
            g.ball("cement",(x,y,.038),(.138,.094,.069),6)
        else:
            u,v = cos(a*13),sin(a*13)
            def tip(t):
                return x+u*t,y+v*t,.042
            g.cyl("olive",tip(-.111),tip(.047),.041,8)
            g.cyl("paper",tip(-.068),tip(.018),.043,8)
            g.cyl("olive",tip(.047),tip(.092),.041,8,.019)
            g.cyl("olive",tip(.092),tip(.171),.019,8)


def build(g):
    for name,color in (("brightwork","b3b0a5"),("indicator","b67936"),("oxblood","632f29"),
                       ("binsteel","77786b"),("tinplate","c5c6b7"),("drumblue","324672"),
                       ("brasspaint","927449"),("mintpaint","739b80"),("maroonpaint","904a3c"),
                       ("firpaint","28553f"),("carbonised","3f3930")):
        g.mat(name,"#"+color,"paint" if name in PAINTS else "metal",1.3)
    g.mat("autoglass","#52605f","glass",1.55)
    sedan(g,"GoldSedan","brasspaint")
    sedan(g,"RedSedan","maroonpaint")
    sedan(g,"GreenSedan","mintpaint")
    sedan(g,"GreenWreck","firpaint",True)
    sedan(g,"BurntWreck","carbonised",True,True)
    kiosk(g,False)
    kiosk(g,True)
    service_yard(g)
    scatter(g)

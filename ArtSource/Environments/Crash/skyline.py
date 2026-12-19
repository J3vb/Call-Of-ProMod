"""Reusable facades and the background panorama for the local study."""
from math import cos, sin, tau
from random import Random

import architecture as arch


def horizon(g):
    g.asset("Hills")
    r = Random(82)
    for k in range(3):
        points = []
        for i in range(200):
            a = tau*i/200
            d = 120+22*k+6*sin(9*a)
            h = 15+8*k+6*sin(a*7+k)+4*sin(a*9)+r.uniform(-1,1)
            points.append((cos(a)*d,sin(a)*d,h))
        for i, p in enumerate(points):
            q = points[i-1]
            g.face(("sand","cement","plaster")[k], (p,q,(q[0]*.78,q[1]*.78,-1),(p[0]*.78,p[1]*.78,-1)))
    g.asset("Sky")
    def sky(i,j):
        a,b = tau*i/72, tau*(j/40-.2)*.3125
        return (215*cos(a)*cos(b),215*sin(a)*cos(b),215*sin(b))
    for i in range(72):
        for j in range(40):
            cells = [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            g.face("sky", [sky(x,y) for x,y in cells], [(x/72,y/40) for x,y in cells])


def frontage(g):
    """Individual storefronts, homes and rooftop silhouettes behind the playable area."""
    r = Random(19)
    for j,(name,wall,storeys) in enumerate(ROWS):
        f,_,_ = arch.house(g,name,(0,0),0,11.8,8,storeys,wall,"brick" if j%2 else "cement")
        f.door(-4,0,"wood" if j%2 else "teal")
        if j%2:
            f.garage(-.72,3.65)
            f.window(3.55,.65,2.4,1.97,"bars")
        else:
            f.window(0,.84,3.4,1.74,"glass","red" if j==2 else "teal")
            f.window(3.85,.94,1.48,1.54,"boards")
        for floor in range(1,storeys):
            ht = floor*3.1
            if (j+floor)%2:
                f.balcony(-1.75,ht,6.6,1.11,True)
            f.ac(2.15,ht+1.9)
            for k,x in enumerate((-3.9,-.35,3.65)):
                f.window(x,ht+.68,1.68,1.7,r.choice(["glass","half","open","shut","bars"]),
                         ("red" if j%2 else "teal") if (k+j+floor)%4==0 else None)
            f.erosion(-2.2,ht+.72,.86,1.1,floor+j,True)
        top = storeys*3.1+.56
        arch.dish(g,3.1,1.55,top,160+j*27)
        arch.aerial(g,-.7,1.55,top)
        if j%2:
            arch.tank(g,-3.3,3.7,top)
        else:
            g.box(wall,(-2.7,4.6,top+1.21),(4.5,5.4,2.42))
            g.box("chalk",(-2.7,4.6,top+2.42),(4.7,5.6,.15))
            arch.Wall(g,(-2.7,1.9)).window(0,.51+top,2.4,1.35,"glass")

ROWS = [("Coppersmith","ochre",2), ("SilkRow","chalk",3), ("SpiceShop","lime",2),
        ("Bakery","plaster",2), ("Hotel","sand",4), ("PrintShop","clay",3)]

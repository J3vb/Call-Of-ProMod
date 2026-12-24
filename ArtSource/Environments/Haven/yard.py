"""Loose cover and clutter for quays, yards and warehouses."""
from math import cos, pi, sin, tau
from random import Random

import cover


def pallet(g, x=0, y=0, z=0, w=1.2, d=.8, mats=("silt", "wood_dark")):
    for i in range(7):
        g.box(mats[i % 3 == 1], (x, y-d/2+.05+i*(d-.1)/6, z+.133), (w, .1, .022))
    for i in (-1, 0, 1):
        g.box(mats[0], (x+i*(w/2-.05), y, z+.111), (.1, d, .022))
        for j in (-1, 0, 1):
            g.box(mats[1], (x+i*(w/2-.05), y+j*(d/2-.05), z+.061), (.1, .1, .078))
    for j in (-1, 0, 1):
        g.box(mats[0], (x, y+j*(d/2-.05), z+.011), (w, .1, .022))


def sack(g, mat, x, y, z, w, d, h, yaw=0):
    """Filled bag with pinched ends."""
    a = yaw*pi/180
    n = 14
    rows = []
    for t in (-1, -.93, -.75, -.4, 0, .4, .75, .93, 1):
        s = (1-abs(t)**5)**.5 if abs(t) < 1 else 0
        ring = []
        for i in range(n):
            u, v = cos(tau*i/n), sin(tau*i/n)
            u, v = (abs(c)**.6*(1 if c >= 0 else -1) for c in (u, v))
            py, pz = u*d/2*(.8+.2*s), v*h/2*max(.08, s)
            px = t*w/2
            ring.append((x+px*cos(a)-py*sin(a), y+px*sin(a)+py*cos(a), z+h/2+pz))
        rows.append(ring)
    faces = [(mat, rows[0][::-1]), (mat, rows[-1])]
    for p, q in zip(rows, rows[1:]):
        faces += [(mat, (p[i-1], p[i], q[i], q[i-1])) for i in range(n)]
    g.closed(faces)


def pallets(g):
    g.asset("Pallet", "Cover")
    pallet(g)
    g.collider((0, 0, .072), (1.2, .8, .144))
    g.asset("PalletStack")
    for i in range(8):
        pallet(g, .02*sin(3*i), .018*cos(5*i), i*.144)
    g.collider((0, 0, .576), (1.22, .82, 1.152))
    g.asset("PalletBoxes")
    pallet(g)
    r = Random(11)
    for k in range(3):
        for i in range(3):
            for j in range(2):
                x, y, z = (i-1)*.39, (j-.5)*.385, .144+k*.36+.18
                g.box("card", (x, y, z), (.38, .375, .355), r.uniform(-1, 1))
                g.box("poly", (x, y, z+.1785), (.05, .37, .002))
                for s in (-1, 1):
                    g.box("poly", (x, y+s*.189, z+.13), (.05, .002, .09))
                    g.box("wire", (x+.1, y+s*.189, z-.08), (.1, .002, .06))
    g.collider((0, 0, .61), (1.2, .8, 1.22))
    g.asset("PalletSacks")
    pallet(g)
    for k in range(5):
        for i in range(3 if k < 4 else 2):
            if k % 2:
                sack(g, "jute", (i-1)*.39, 0, .144+k*.155, .78, .4, .175, 90+r.uniform(-3, 3))
            else:
                sack(g, "jute", 0 if k < 4 else -.1, (i-1)*.265, .144+k*.155, 1.16, .28, .175, r.uniform(-3, 3))
    g.collider((0, 0, .52), (1.2, .82, 1.04))
    g.asset("DrumPallet")
    pallet(g, w=1.24, d=1.24)
    for i, (x, y) in enumerate(((-.3, -.3), (.3, -.3), (-.3, .3), (.3, .3))):
        mat = ("drumblue", "drumblue", "oxblood", "drumblue")[i]
        g.lathe(mat, [(.0, .012), (.27, .012), (.285, 0), (.285, .29), (.3, .305), (.285, .32), (.285, .58), (.3, .595), (.285, .61),
                      (.285, .88), (.27, .868), (0, .868)], (x, y, .144), n=28)
        g.cyl("wire", (x+.17, y, 1.012), (x+.17, y, 1.03), .035, 10)
    g.cyl("wire", (0, 0, .7), (0, 0, .701), .01, 6)
    g.collider((0, 0, .51), (1.22, 1.22, 1.02))


def wooden(g):
    g.asset("CrateLarge", "Cover")
    cover._wood(g, (2.0, 1.5, 1.6), star=False)
    g.collider((0, 0, .8), (2.0, 1.5, 1.6))
    g.asset("CrateSmall")
    cover._wood(g, (1.0, .9, .9), star=False)
    g.collider((0, 0, .45), (1.0, .9, .9))
    g.asset("CableReel")
    for s in (-1, 1):
        g.lathe("silt", [(0, s*.4), (.8, s*.4), (.8, s*.47), (0, s*.47)], (0, 0, .8), "y", 36)
        for i in range(-4, 5):
            h = (.78**2-(i*.17)**2)**.5
            g.box("wood_dark", (i*.17+.085 if i < 4 else .6, s*.4715, .8), (.012, .003, 2*h*.93 if i < 4 else .9))
        g.cyl("galv", (0, s*.47, .8), (0, s*.49, .8), .12, 16)
        for i in range(6):
            a = i*tau/6
            g.cyl("wire", (.5*cos(a), s*.47, .8+.5*sin(a)), (.5*cos(a), s*.49, .8+.5*sin(a)), .025, 8)
    for i in range(16):
        y = -.375+i*.05
        g.lathe("black", [(.4, y-.025), (.545, y-.025), (.56, y), (.545, y+.025), (.4, y+.025)], (0, 0, .8), "y", 28)
    g.collider((0, 0, .8), (1.13, .96, 1.6))
    g.collider((0, 0, .8), (1.6, .96, .66))
    g.asset("TimberStack")
    r = Random(4)
    for k in range(7):
        for i in range(6):
            g.box(("pine", "silt", "wood")[(i+k) % 3], (r.uniform(-.06, .06), (i-2.5)*.205, .16+k*.155), (3.9, .195, .1))
        for x in (-1.4, 0, 1.4):
            g.box("wood_dark", (x, 0, .083+k*.155 if k else .055), (.09, 1.22, .055 if k else .11))
    for x in (-1.1, 1.1):
        g.box("wire", (x, 0, 1.143), (.03, 1.25, .004))
        for s in (-1, 1):
            g.box("wire", (x, s*.622, .6), (.03, .004, 1.08))
    g.collider((0, 0, .57), (4.0, 1.24, 1.14))


def heavy(g):
    g.asset("SteelCoil", "Cover")
    g.lathe(["wire", "sheet", "sheet", "galv", "sheet", "sheet", "wire", "black"],
            [(.3, -.6), (.34, -.62), (.79, -.62), (.8, -.6), (.8, .6), (.79, .62), (.34, .62), (.3, .6), (.3, -.6)], (0, 0, .86), "y", 40)
    for s in (-1, 1):
        g.prism("silt", [(s*.3, 0), (s*.95, 0), (s*.95, .28), (s*.6, .13)], .6, .02)
        g.box("tinplate", (0, s*.35, 1.664), (.05, .03, .01))
    for y in (-.35, .35):
        g.lathe("wire", [(.79, y-.02), (.806, y-.02), (.806, y+.02), (.79, y+.02)], (0, 0, .86), "y", 40)
    g.collider((0, 0, .83), (1.13, 1.24, 1.66))
    g.collider((0, 0, .86), (1.6, 1.24, .66))
    g.collider((0, 0, .2), (1.9, 1.24, .4))
    g.asset("PipeStack")
    for row in range(3):
        for i in range(5-row):
            y, z = (i-(4-row)/2)*.52, .37+row*.45
            g.lathe(["black", "box_rust", "box_rust", "box_rust", "black"],
                    [(.2, -2.9), (.235, -3), (.258, -3), (.258, 3), (.235, 3), (.2, 2.9)], (0, y, z), "x", 20)
    for x in (-2, 0, 2):
        g.box("wood_dark", (x, 0, .055), (.14, 2.9, .11))
        for s in (-1, 1):
            g.prism("wood_dark", [(x-.07, .11), (x+.07, .11), (x+.07, .4), (x-.07, .4)], .07, .01, s*1.38)
    g.collider((0, 0, .36), (6, 2.7, .72))
    g.collider((0, 0, .95), (6, 1.9, .5))
    g.collider((0, 0, 1.3), (6, 1.3, .5))
    g.asset("BeamStack")
    for k in range(3):
        for i in range(4-k):
            y, z = (i-(3-k)/2)*.36, .28+k*.36
            g.ibeam("box_rust" if (i+k) % 3 else "oxblood", (-2.5+.05*i, y, z), (2.5+.05*i, y, z), .3, .3)
        for x in (-1.6, 1.6):
            g.box("wood_dark", (x, 0, .1+k*.36-(.04 if not k else 0)), (.1, (4-k)*.36, .06 if k else .12))
    g.collider((0, 0, .55), (5.1, 1.42, 1.1))
    g.asset("ConcreteBlocks")
    for x, y, z, yaw in ((-.82, 0, 0, 0), (.82, .02, 0, 1), (.02, -.02, .8, -2)):
        block(g, x, y, z, yaw)
    g.collider((0, 0, .4), (3.24, .82, .8))
    g.collider((.02, -.02, 1.2), (1.6, .8, .8), -2)
    g.asset("ConcreteBlock")
    block(g, 0, 0, 0, 0)
    g.collider((0, 0, .4), (1.6, .8, .8))
    g.asset("Barrier")
    shape = [(-.3, 0), (-.3, .12), (-.17, .34), (-.1, .9), (.1, .9), (.17, .34), (.3, .12), (.3, 0)]
    ends = [[(x, y, z) for y, z in shape] for x in (-1.5, 1.5)]
    g.closed([("quay", ends[0]), ("quay", ends[1][::-1])]+[("quay", (ends[0][i-1], ends[0][i], ends[1][i], ends[1][i-1])) for i in range(8)])
    for k in range(6):
        x = -1.25+k*.5
        for s in (-1, 1):
            g.face("safety" if k % 2 else "wire", [(x-.24, s*.157, .46), (x+.0, s*.157, .46), (x+.16, s*.1205, .78), (x-.08, s*.1205, .78)][::s])
    for x in (-1.1, 1.1):
        g.tube("rust", [(x-.06, 0, .88), (x-.05, 0, .97), (x+.05, 0, .97), (x+.06, 0, .88)], .014, 6)
    g.collider((0, 0, .45), (3, .3, .9))
    g.collider((0, 0, .12), (3, .6, .24))


def block(g, x, y, z, yaw):
    """Cast stacking block with a lifting eye."""
    g.box("quay", (x, y, z+.4), (1.6, .8, .74), yaw)
    g.box("quay", (x, y, z+.4), (1.54, .74, .8), yaw)
    g.box("quay", (x, y, z+.4), (1.54, .803, .68), yaw)
    for s in (-1, 1):
        g.box("cement", (x+s*.4, y, z+.835), (.26, .26, .07), yaw)
    g.tube("rust", [(x-.05, y, z+.79), (x-.05, y, z+.86), (x+.05, y, z+.86), (x+.05, y, z+.79)], .012, 6)


def bulk(g):
    g.asset("BigBag", "Cover")
    n = 28
    rows = []
    for z, w in ((0, .84), (.05, .92), (.35, 1.0), (.7, 1.0), (.95, .92), (1.02, .8), (1.0, .4)):
        ring = []
        for i in range(n):
            a = tau*(i+.5)/n
            u, v = (abs(c)**.42*(1 if c >= 0 else -1) for c in (cos(a), sin(a)))
            k = w/2*(1+.018*sin(7*a+5*z))
            ring.append((u*k, v*k, z))
        rows.append(ring)
    g.closed([("poly", rows[0][::-1]), ("poly", rows[-1])] +
             [("poly", (a[i-1], a[i], b[i], b[i-1])) for a, b in zip(rows, rows[1:]) for i in range(n)])
    for x in (-.36, .36):
        for y in (-.36, .36):
            g.tube("drumblue", [(x-.05*x/.36, y, .97), (x*.92, y*.92, 1.22), (x*.7, y*.7, 1.24), (x*.6, y, .98)], .016, 5)
            g.box("drumblue", (x, y*1.35, .5), (.05, .012, .8))
    g.box("chalk", (0, -.507, .55), (.36, .006, .26))
    g.collider((0, 0, .51), (1.0, 1.0, 1.02))
    g.asset("LiquidTote")
    pallet(g, w=1.2, d=1.0, mats=("galv", "black"))
    g.box("poly", (0, 0, .67), (1.12, .92, 1.0))
    g.box("poly", (0, 0, .67), (1.0, .96, .94))
    g.cyl("drumblue", (0, 0, 1.17), (0, 0, 1.21), .11, 20)
    for z in (.18, .4, .62, .84, 1.06, 1.16):
        g.tube("galv", [(-.6, -.5, z), (.6, -.5, z), (.6, .5, z), (-.6, .5, z), (-.6, -.5, z)], .012, 5)
    for i in range(9):
        x = -.6+i*.15
        for s in (-1, 1):
            g.cyl("galv", (x, s*.5, .15), (x, s*.5, 1.16), .01, 5)
    for i in range(1, 7):
        y = -.5+i/7
        for s in (-1, 1):
            g.cyl("galv", (s*.6, y, .15), (s*.6, y, 1.16), .01, 5)
    g.cyl("red", (0, -.46, .25), (0, -.58, .25), .045, 12)
    g.box("sheet", (.25, -.515, .8), (.4, .008, .3))
    g.collider((0, 0, .59), (1.22, 1.02, 1.18))
    g.asset("Skip")
    side = [(-1.75, 1.35), (-1.1, .12), (1.1, .12), (1.75, 1.35)]
    for s in (-1, 1):
        g.prism("safety", side, .025, .004, s*.9)
        for x0, x1 in ((-.95, -1.25), (-.35, -.45), (.35, .45), (.95, 1.25)):
            g.strut("safety", (x0, s*.95, .12), (x1, s*.95, 1.3), .07, .07)
        g.strut("safety", (-1.79, s*.93, 1.35), (1.79, s*.93, 1.35), .09, .08)
        g.strut("safety", (s*1.76, -.93, 1.35), (s*1.76, .93, 1.35), .09, .08)
        g.strut("safety", (s*1.1, 0, .14), (s*1.73, 0, 1.33), 1.76, .04)
        for x in (-1, 1):
            g.cyl("wire", (x*.6, s*.94, 1.0), (x*.6, s*1.06, 1.0), .05, 12)
    g.box("safety", (0, 0, .12), (2.24, 1.8, .05))
    r = Random(8)
    for i in range(90):
        x, y = r.uniform(-1.3, 1.3), r.uniform(-.7, .7)
        s = r.uniform(.12, .34)
        g.box(r.choice(("cement", "kiln", "silt", "plaster", "quay")), (x*.85, y, .98+r.uniform(-.04, .3)-.18*abs(x)), (s*1.4, s, s*.7), r.uniform(0, 90))
    g.prism("cement", [(-1.42, .93), (-1.05, .16), (1.05, .16), (1.42, .93)], .85, .02)
    g.collider((0, 0, .68), (2.9, 1.92, 1.36))
    for s in (-1, 1):
        g.collider((s*1.5, 0, 1.05), (.5, 1.92, .66))


def clutter(g):
    g.asset("RopeCoil", "Clutter")
    for k in range(5):
        for j in range(3):
            r = .55-j*.1-k*.012
            g.hose("rope", [(r*cos(tau*i/32), r*sin(tau*i/32), .05+k*.085) for i in range(32)], .047, 8, True)
    g.hose("rope", [(.62+.6*t, -.5*t+.12*sin(7*t), .05) for t in (i/12 for i in range(13))], .047, 8)
    g.collider((0, 0, .22), (1.0, 1.0, .44))
    g.asset("TyreStack", "Cover")
    for k in range(4):
        x, y = .05*sin(4*k), .05*cos(3*k)
        g.lathe("black", [(.26, .02), (.44, .02), (.51, .08), (.51, .24), (.44, .3), (.26, .3), (.3, .24), (.3, .08), (.26, .02)], (x, y, k*.3), n=28)
        for i in range(28):
            a = tau*i/28
            g.box("rubber", (x+.508*cos(a), y+.508*sin(a), k*.3+.16), (.02, .05, .17), i*360/28)
    g.collider((0, 0, .6), (.95, .95, 1.2))
    g.asset("Cone", "Clutter")
    g.box("black", (0, 0, .02), (.36, .36, .04))
    g.lathe(["oxblood", "chalk", "oxblood", "chalk", "oxblood", "oxblood"],
            [(.14, .04), (.112, .22), (.09, .36), (.073, .47), (.055, .58), (.035, .7), (0, .7)], n=20)
    g.asset("Toolbox")
    g.box("oxblood", (0, 0, .47), (.7, .45, .78))
    for i in range(5):
        g.box("oxblood", (0, -.23, .19+i*.14), (.64, .02, .125))
        g.box("galv", (0, -.25, .225+i*.14), (.5, .02, .018))
    g.box("black", (0, 0, .87), (.72, .47, .025))
    for x in (-.28, .28):
        for y in (-.17, .17):
            g.cyl("black", (x-.02, y, .05), (x+.02, y, .05), .05, 12)
    g.collider((0, 0, .44), (.7, .46, .88))
    g.asset("Workbench", "Cover")
    g.box("silt", (0, 0, .92), (2.2, .8, .07))
    for x in (-1, 1):
        for y in (-.33, .33):
            g.box("teal", (x, y, .44), (.07, .07, .89))
    g.box("teal", (0, 0, .25), (2.05, .7, .04))
    g.box("teal", (.55, -.02, .72), (.9, .7, .3))
    for i in range(2):
        g.box("galv", (.33+i*.44, -.385, .74), (.2, .02, .02))
    g.box("teal", (0, .385, 1.4), (2.2, .03, .9))
    r = Random(2)
    for i in range(11):
        x, h = -.95+i*.18, r.uniform(.18, .42)
        g.box("galv" if i % 3 else "wire", (x, .362, 1.68-h/2), (.03, .015, h))
        g.box("oxblood", (x, .358, 1.68-h), (.045, .025, .12))
    g.box("wire", (-.75, -.25, 1.02), (.14, .3, .13))
    g.cyl("galv", (-.75, -.52, 1.03), (-.75, -.36, 1.03), .02, 8)
    for x, m in ((-.35, "card"), (-.1, "drumblue")):
        g.box(m, (x, .1, .36), (.3, .4, .2))
    g.collider((0, 0, .48), (2.2, .8, .96))
    g.collider((0, .385, 1.4), (2.2, .05, .9))


def rack(g, name, loaded):
    g.asset(name, "Cover")
    for x in (-1.4, 1.4):
        for y in (-.5, .5):
            g.box("drumblue", (x, y, 1.9), (.09, .08, 3.8))
            g.box("galv", (x, y, .01), (.15, .14, .02))
        for i in range(5):
            s = 1 if i % 2 else -1
            g.strut("drumblue", (x, -s*.47, .2+i*.7), (x, s*.47, .9+i*.7), .035)
        g.collider((x, 0, 1.9), (.1, 1.08, 3.8))
    for z in (1.35, 2.7):
        for y in (-.5, .5):
            g.box("safety", (0, y, z), (2.72, .06, .12))
        for i in range(12):
            g.box("silt", (-1.27+i*.231, 0, z+.07), (.2, 1.04, .025))
        g.collider((0, 0, z), (2.8, 1.08, .17))
    if loaded:
        r = Random(3)
        for z in (0, 1.435, 2.785):
            for x in (-.68, .68):
                pallet(g, x, 0, z, 1.15, .9)
                if r.random() < .35:
                    for k in range(4):
                        for i in (-1, 1):
                            sack(g, "jute", x, i*.21, z+.144+k*.16, 1.08, .42, .18, r.uniform(-2, 2))
                    top = .8
                else:
                    top = r.choice((.6, .75, .9))
                    for i in (-1, 1):
                        for j in (-1, 1):
                            g.box(r.choice(("card", "card", "poly")), (x+i*.27, j*.215, z+.144+top/2), (.525, .42, top), r.uniform(-1, 1))
                g.collider((x, 0, z+(.144+top)/2), (1.15, .9, .144+top))


def build(g):
    pallets(g)
    wooden(g)
    heavy(g)
    bulk(g)
    clutter(g)
    rack(g, "Rack", False)
    rack(g, "Rack_Loaded", True)

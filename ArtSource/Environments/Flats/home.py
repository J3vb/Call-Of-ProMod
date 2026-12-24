"""What people left behind in the flats. Pivot on the floor, back towards +Y."""
from math import cos, sin, tau
from random import Random

GROUP = "Home"


def radiator(g):
    g.new("Radiator", GROUP, "Radiator")
    for i in range(10):
        x = -.45+i*.1
        for y in (-.045, .045):
            g.block("flats_enamel", (x, y, .42), (.062, .05, .52), c=.018)
        for z in (.19, .65):
            g.block("flats_enamel", (x, 0, z), (.092, .15, .07), c=.02)
    for s in (-1, 1):
        g.block("flats_enamel", (s*.4, 0, .08), (.05, .12, .16), c=.012)
    g.tube("flats_rust", [(.5, 0, .19), (.68, 0, .19), (.68, .05, 0)], .017, 8)
    g.tube("flats_rust", [(.5, 0, .65), (.76, 0, .65), (.76, .05, 0)], .017, 8)
    g.cyl("flats_signal", (.6, 0, .65), (.6, -.07, .65), .03, 10)
    g.collider((0, 0, .36), (1.02, .16, .72))


def bath(g):
    g.new("Bathtub", GROUP, "Badkuip")

    def ring(a, b, z, n=28):
        return [(a*(abs(cos(tau*i/n))**.6)*(1 if cos(tau*i/n) >= 0 else -1), b*(abs(sin(tau*i/n))**.6)*(1 if sin(tau*i/n) >= 0 else -1), z) for i in range(n)]
    outer = [ring(.62, .24, .14), ring(.74, .32, .32), ring(.8, .36, .56), ring(.84, .4, .575), ring(.84, .4, .6)]
    inner = [ring(.76, .32, .6), ring(.72, .29, .5), ring(.62, .23, .24), ring(.5, .17, .19)]
    rows = outer+inner
    for a, b in zip(rows, rows[1:]):
        for i in range(28):
            g.face("flats_porcelain", (a[i-1], a[i], b[i], b[i-1]))
    g.face("flats_porcelain", rows[0][::-1]); g.face("flats_rust", rows[-1])
    for x in (-.5, .5):
        for y in (-.17, .17):
            g.cyl("flats_rust", (x, y, 0), (x*.95, y, .17), .03, 8, .045)
    g.cyl("flats_galv", (.6, .3, .6), (.6, .3, .78), .014, 8); g.tube("flats_galv", [(.6, .3, .76), (.5, .18, .78), (.46, .12, .73)], .014, 8)
    g.collider((0, 0, .3), (1.68, .8, .6))


def plumbing(g):
    g.new("Toilet", GROUP, "Wc")
    g.lathe("flats_porcelain", [(.1, 0), (.12, .03), (.09, .12), (.12, .24), (.19, .36), (.2, .4), (.15, .4), (.1, .3), (.05, .24)], 18, center=(0, -.12))
    g.block("flats_porcelain", (0, .1, .3), (.2, .28, .2), c=.05)
    g.block("flats_porcelain", (0, .2, .62), (.4, .17, .36), c=.035); g.block("flats_porcelain", (0, .2, .815), (.43, .2, .035), c=.012)
    with g.at((0, .02, .41), (72, 0, 0)):
        g.lathe("wood_dark", [(.13, -.01), (.205, -.01), (.205, .01), (.13, .01), (.13, -.01)], 18, False, (0, .2))
    g.collider((0, 0, .41), (.42, .6, .82))
    g.new("Washbasin", GROUP, "Wastafel")
    g.hull("flats_porcelain", [(x*s, y, z) for s in (-1, 1) for x, y, z in ((.28, .22, .84), (.28, -.1, .84), (.18, -.24, .84), (.2, .2, .66), (.1, -.12, .66))])
    g.lathe("flats_seal", [(.13, .842), (.02, .841)], 16, center=(0, -.03))
    g.lathe("flats_porcelain", [(.11, 0), (.09, .1), (.07, .4), (.1, .68)], 14, center=(0, .1))
    for s in (-1, 1):
        g.cyl("flats_galv", (s*.09, .17, .84), (s*.09, .17, .9), .018, 8); g.cyl("flats_galv", (s*.09, .17, .9), (s*.09, .17, .92), .03, 8)
    g.collider((0, 0, .43), (.56, .46, .86))


def kitchen(g):
    rng = Random(3)
    g.new("KitchenUnit", GROUP, "Keukenkast")
    g.block("flats_roomwhite", (0, 0, .47), (1.2, .54, .78), c=.006); g.box("flats_seal", (0, -.02, .05), (1.14, .46, .1))
    g.block("flats_lino", (0, -.02, .88), (1.24, .62, .035), c=.008)
    for i, a in enumerate((0, -64)):
        with g.at((-.59+i*1.18, -.285, .1), (0, 0, a if i == 0 else 58)):
            g.block("flats_mint", ((.29 if i == 0 else -.29), 0, .37), (.57, .02, .73), c=.004)
            g.box("flats_galv", ((.5 if i == 0 else -.5), -.02, .6), (.02, .025, .1))
    g.box("black", (.3, -.272, .47), (.56, .006, .72))
    g.lathe("flats_galv", [(.17, .9), (.2, .9), (.2, .905), (.17, .905)], 18, False, (.3, 0)); g.lathe("flats_seal", [(.17, .902), (.01, .901)], 18, center=(.3, 0))
    g.tube("flats_galv", [(.3, .22, .89), (.3, .22, 1.12), (.3, .1, 1.17), (.3, .04, 1.12)], .012, 8)
    g.collider((0, 0, .45), (1.24, .62, .9))
    g.new("Stove", GROUP, "Gasfornuis")
    g.block("flats_enamel", (0, 0, .46), (.5, .55, .84), c=.012)
    g.block("flats_enamel", (0, -.285, .42), (.44, .02, .46), c=.006); g.box("black", (0, -.297, .47), (.3, .006, .22))
    g.cyl("flats_galv", (-.17, -.33, .67), (.17, -.33, .67), .01, 8)
    for i in range(5):
        g.cyl("black", (-.18+i*.09, -.275, .79), (-.18+i*.09, -.31, .79), .022, 10)
    for x in (-.12, .12):
        for y in (-.12, .12):
            g.lathe("wire", [(.05, .88), (.05, .9), (.02, .905)], 12, center=(x, y))
            g.box("wire", (x, y, .915), (.17, .012, .012)); g.box("wire", (x, y, .915), (.012, .17, .012))
    with g.at((0, .26, .88), (-8, 0, 0)):
        g.block("flats_enamel", (0, 0, .2), (.5, .02, .4), c=.005)
    g.collider((0, 0, .45), (.52, .6, .9))
    g.new("Fridge", GROUP, "Koelkast")
    g.block("flats_enamel", (0, .03, .74), (.56, .52, 1.42), c=.05)
    for x in (-.22, .22):
        g.cyl("black", (x, -.15, 0), (x, -.15, .04), .025, 8); g.cyl("black", (x, .2, 0), (x, .2, .04), .025, 8)
    with g.at((-.27, -.25, .04), (0, 0, -52)):
        g.block("flats_enamel", (.27, -.03, .7), (.55, .055, 1.38), c=.025); g.box("flats_poolwhite", (.27, .002, .7), (.46, .01, 1.25)); g.box("flats_galv", (.5, -.07, .95), (.025, .03, .22))
    g.box("black", (0, -.232, .74), (.46, .006, 1.28))
    for z in (.35, .72, 1.05):
        g.box("flats_galv", (0, -.24, z), (.46, .02, .012))
    g.collider((0, 0, .73), (.58, .58, 1.46))


def seating(g):
    rng = Random(6)
    g.new("Sofa", GROUP, "Bank")
    g.block("wood_dark", (0, 0, .17), (1.85, .74, .1), c=.01)
    for x in (-.85, .85):
        for y in (-.3, .3):
            g.cyl("wood_dark", (x, y, 0), (x*.98, y, .14), .02, 8, .03)
    for i in range(3):
        with g.at((-.56+i*.56, -.05, .32), (rng.uniform(-3, 3), rng.uniform(-3, 5), 0)):
            g.block("flats_cloth", (0, 0, 0), (.55, .66, .2), c=.05)
    with g.at((0, .27, .35), (-12, 0, 0)):
        for i in range(3):
            g.block("flats_cloth", (-.56+i*.56, 0, .24), (.55, .18, .55), c=.05)
    for s in (-1, 1):
        g.block("flats_cloth", (s*.93, 0, .4), (.17, .74, .38), c=.045)
    g.block("flats_insulation", (.42, -.16, .425), (.3, .2, .03), 24, c=.014)
    g.collider((0, 0, .28), (2.02, .78, .52)); g.collider((0, .28, .65), (2.02, .22, .4))
    g.new("Mattress", GROUP, "Matras")
    # Foam sheet, one end slumped over something that is long gone.
    prof = [(.0, -.36), (-.012, -.4), (.03, -.425), (.13, -.425), (.165, -.4), (.17, -.36), (.18, -.12), (.172, 0), (.18, .12),
            (.17, .36), (.165, .4), (.13, .425), (.03, .425), (-.012, .4), (0, .36)]
    rows = []
    for i in range(25):
        x = -.95+i*1.9/24
        lift = .3*max(0, (x-.35)/.6)**2
        pinch = .86 if i in (0, 24) else 1
        rows.append([(x-.35*lift, y*pinch, .015+lift+(z-.085)*pinch*(1-.12*(i % 4 == 2)*(z > .1))+.085) for z, y in prof])
    for a, b in zip(rows, rows[1:]):
        for k in range(len(prof)):
            g.face("flats_ticking", (a[k-1], b[k-1], b[k], a[k]))
    g.face("flats_ticking", rows[0]); g.face("flats_ticking", rows[-1][::-1])
    g.collider((0, 0, .1), (1.9, .84, .2))
    g.new("BedFrame", GROUP, "Bedframe")
    for s in (-1, 1):
        for y in (-.42, .42):
            g.cyl("flats_steelblue", (s*.96, y, 0), (s*.96, y, .95 if s > 0 else .72), .02, 10)
        top = .93 if s > 0 else .7
        for z in (top, .32):
            g.cyl("flats_steelblue", (s*.96, -.42, z), (s*.96, .42, z), .017, 8)
        for k in range(5):
            g.cyl("flats_steelblue", (s*.96, -.28+k*.14, .32), (s*.96, -.28+k*.14, top), .008, 6)
    for y in (-.42, .42):
        g.block("flats_rust", (0, y, .32), (1.9, .035, .05), c=.004)
    for i in range(17):
        x = -.88+i*.11
        g.tube("flats_rust", [(x, -.42, .32), (x+.02, -.2, .29-.03*sin(i)), (x, .2, .28), (x, .42, .32)], .004, 4)
    for k in range(6):
        y = -.35+k*.14
        g.tube("flats_rust", [(-.94, y, .32), (-.3, y, .285), (.3, y, .275), (.94, y, .32)], .004, 4)
    g.collider((0, 0, .3), (1.96, .86, .08)); g.collider((.96, 0, .47), (.05, .88, .94)); g.collider((-.96, 0, .36), (.05, .88, .72))
    g.new("Chair", GROUP, "Stoel")
    g.block("flats_ply", (0, 0, .45), (.4, .4, .025), c=.01)
    for s in (-1, 1):
        g.cyl("wood_dark", (s*.18, -.17, .44), (s*.2, -.2, 0), .018, 8, .013); g.cyl("wood_dark", (s*.18, .19, .92), (s*.2, .2, 0), .014, 8, .016)
        g.cyl("wood_dark", (s*.19, -.18, .2), (s*.19, .19, .2), .01, 6)
    g.block("flats_ply", (0, .19, .8), (.37, .02, .2), c=.008)
    g.collider((0, 0, .23), (.42, .42, .46)); g.collider((0, .19, .7), (.4, .05, .46))
    g.new("Table", GROUP, "Tafel")
    g.block("flats_lino", (0, 0, .74), (1.15, .72, .03), c=.008); g.block("wood", (0, 0, .67), (1.0, .58, .09), c=.006)
    for x in (-.48, .48):
        for y in (-.28, .28):
            g.block("wood", (x, y, .34), (.055, .055, .68), c=.008)
    g.collider((0, 0, .69), (1.15, .72, .14))
    for s in (-1, 1): g.collider((s*.48, 0, .31), (.06, .6, .62))


def cabinets(g):
    rng = Random(14)
    g.new("Wardrobe", GROUP, "Kledingkast")
    for s in (-1, 1): g.block("flats_ply", (s*.58, 0, .98), (.022, .56, 1.9), c=.003)
    for z in (.06, .5, 1.94): g.block("flats_ply", (0, 0, z), (1.14, .56, .022), c=.003)
    g.block("flats_ply", (0, .27, 1), (1.16, .012, 1.9), c=.002); g.block("flats_ply", (.1, .02, 1.22), (.02, .5, 1.42), c=.003)
    g.cyl("flats_galv", (-.57, 0, 1.78), (.1, 0, 1.78), .012, 8)
    with g.at((-.58, -.29, .04), (0, 0, -70)): g.block("wood", (.28, 0, .96), (.56, .02, 1.88), c=.004)
    with g.at((.58, -.29, .04), (0, 4, 14)): g.block("wood", (-.28, 0, .95), (.56, .02, 1.88), c=.004)
    for i in range(3): g.block(("flats_cloth", "blue", "cream")[i], (.34, 0, .57+i*.06), (.4, .36, .06), rng.uniform(-8, 8), c=.02)
    g.collider((0, 0, .98), (1.2, .58, 1.96))
    g.new("Television", GROUP, "Oude tv")
    g.block("flats_ply", (0, .02, .29), (.68, .4, .5), c=.02); g.block("flats_seal", (0, .28, .29), (.44, .2, .34), c=.05)
    g.block("flats_enamel", (-.08, -.185, .3), (.47, .02, .4), c=.01)
    g.block("black", (-.08, -.19, .3), (.41, .03, .34), c=.012)
    for x0, z0, x1, z1 in ((-.18, .36, -.27, .46), (-.18, .36, -.08, .45), (-.18, .36, -.21, .18), (-.18, .36, .04, .3)):
        g.tube("flats_pane", [(x0, -.206, z0), ((x0+x1)/2+.01, -.206, (z0+z1)/2), (x1, -.206, z1)], .003, 4)
    for z in (.42, .32): g.cyl("flats_galv", (.25, -.18, z), (.25, -.22, z), .028, 12)
    for i in range(5): g.box("flats_seal", (.25, -.182, .12+i*.022), (.11, .008, .008))
    for x in (-.28, .28): g.cyl("wood_dark", (x, 0, .04), (x*1.15, 0, 0), .015, 6)
    for s in (-1, 1): g.cyl("flats_galv", (0, .1, .53), (s*.3, .14, .92), .004, 5)
    g.collider((0, .05, .28), (.7, .55, .56))
    g.new("Mailboxes", GROUP, "Brievenbussen")
    g.block("flats_steelblue", (0, .02, 1.25), (1.3, .2, .82), c=.008)
    for i in range(5):
        for j in range(4):
            x, z = -.52+i*.26, .94+j*.2
            if (i, j) in ((1, 2), (3, 0)):
                g.box("black", (x, -.0815, z), (.235, .006, .18))
                with g.at((x-.115, -.085, z), (0, 0, -75)): g.block("flats_steelblue", (.115, 0, 0), (.23, .008, .175), c=.002)
            else:
                g.block("flats_steelblue" if (i+j) % 3 else "flats_green", (x, -.087, z), (.238, .014, .18), c=.004)
                g.box("black", (x, -.095, z+.05), (.15, .004, .014)); g.cyl("flats_galv", (x+.08, -.09, z-.03), (x+.08, -.1, z-.03), .01, 8)
    g.collider((0, 0, 1.25), (1.3, .24, .82))
    g.new("Pram", GROUP, "Kinderwagen")
    for s in (-1, 1):
        for x in (-.28, .28):
            ring = [(x+.13*cos(tau*i/18), s*.23, .13+.13*sin(tau*i/18)) for i in range(19)]
            g.tube("rubber", ring, .013, 6)
            for i in range(4): g.cyl("flats_galv", (x, s*.23, .13), (x+.13*cos(tau*i/4+.3), s*.23, .13+.13*sin(tau*i/4+.3)), .004, 4)
            g.cyl("flats_galv", (x, s*.23, .13), (0 if x < 0 else .05, s*.21, .42), .01, 6)
        g.cyl("flats_galv", (.05, s*.21, .42), (.55, s*.2, .95), .01, 6)
    g.cyl("flats_ply", (.55, -.2, .95), (.55, .2, .95), .017, 8)
    for x in (-.28, .28): g.cyl("flats_galv", (x, -.23, .13), (x, .23, .13), .007, 6)
    for a, b in (((-.36, .4), (-.46, .72)), ((-.46, .72), (-.4, .74)), ((-.36, .4), (.3, .4)), ((.3, .4), (.42, .66))):
        g.hull("flats_cloth", [(x+dx, s*.2, z+dz) for x, z in (a, b) for s in (-1, 1) for dx, dz in ((0, 0), (.015, .02))])
    for s in (-1, 1): g.hull("flats_cloth", [(x, s*(.2+d), z) for x, z in ((-.36, .4), (-.46, .72), (.42, .66), (.3, .4)) for d in (0, .012)])
    for i in range(4):
        a0, a1 = tau*(.25+i*.055), tau*(.25+(i+1)*.055)
        g.hull("flats_cloth", [(-.05+.4*cos(a), s*.21, .68+.34*sin(a)) for a in (a0, a1) for s in (-1, 1)]+[(-.05+.38*cos(a), s*.21, .68+.32*sin(a)) for a in (a0, a1) for s in (-1, 1)])
    g.collider((0, 0, .45), (.95, .48, .9))


def build(g):
    g.mat("flats_cloth", "#8a7350", "cloth", .8); g.mat("flats_ticking", "#a9a08a", "cloth", .9)
    radiator(g); bath(g); plumbing(g); kitchen(g); seating(g); cabinets(g)

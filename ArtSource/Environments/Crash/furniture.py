"""Furniture, stock and ground litter of Crash. Metres, pivot on the floor, the back faces +Y.

Everything uses materials the map already has. Parts without a collider never stop a player or a bullet.
"""
from math import copysign, cos, radians, sin, tau
from random import Random


def soft(g, mat, center, size, yaw=0, n=16, power=.42):
    """Pillow-like box with a rounded outline."""
    x, y, z = center
    a, b, c = (s/2 for s in size)
    u, v = cos(radians(yaw)), sin(radians(yaw))

    def bend(t):
        return copysign(abs(t)**power, t)

    rows = []
    for j in range(1, 8):
        t = tau*(j/8-.5)/2
        ring = []
        for i in range(n):
            p, q = a*bend(cos(tau*i/n))*bend(cos(t)), b*bend(sin(tau*i/n))*bend(cos(t))
            ring.append((x+p*u-q*v, y+p*v+q*u, z+c*bend(sin(t))))
        rows.append(ring)
    faces = [(mat, rows[0][::-1]), (mat, rows[-1])]
    for lo, hi in zip(rows, rows[1:]):
        faces.extend((mat, (lo[i-1], lo[i], hi[i], hi[i-1])) for i in range(n))
    g.closed(faces)


def legs(g, mat, w, d, h, r=.022, n=8):
    for s in (-1, 1):
        for t in (-1, 1):
            g.cyl(mat, (s*w/2, t*d/2, 0), (s*w/2*.96, t*d/2*.96, h), r*.8, n, r)


def bottle(g, mat, x, y, z, h=.24, r=.034):
    g.cyl(mat, (x, y, z), (x, y, z+h*.6), r, 9)
    g.cyl(mat, (x, y, z+h*.6), (x, y, z+h*.75), r, 9, r*.4)
    g.cyl(mat, (x, y, z+h*.75), (x, y, z+h), r*.4, 7)


def loose(g):
    """Small things that fly away when they are hit. No colliders: unreal_dress.py gives them a shape of their own."""
    for name, paint in (("CanRed", "red"), ("CanBlue", "drumblue")):
        g.asset(name)
        g.cyl("tinplate", (0, 0, 0), (0, 0, .008), .026, 12, .033)
        g.cyl(paint, (0, 0, .008), (0, 0, .107), .033, 12)
        g.cyl("tinplate", (0, 0, .107), (0, 0, .116), .033, 12, .028)
    for name, mat in (("BottleGreen", "firpaint"), ("BottleClear", "glass")):
        g.asset(name)
        bottle(g, mat, 0, 0, 0, .25, .034)
        g.box("paper", (0, -.0335, .08), (.036, .003, .05))
    g.asset("FoodTin")
    g.cyl("tinplate", (0, 0, 0), (0, 0, .11), .041, 12)
    g.cyl("cream", (0, 0, .015), (0, 0, .095), .0418, 12)


def seating(g):
    for name, cloth in (("SofaRed", "red"), ("SofaGreen", "leaf")):
        g.asset(name)
        g.box("wood_dark", (0, .02, .15), (1.86, .74, .11))
        legs(g, "wood_dark", 1.7, .6, .1, .03)
        for i in (-1, 0, 1):
            soft(g, cloth, (i*.555, -.06, .31), (.56, .66, .24), i*1.4)
            soft(g, cloth, (i*.555, .27, .59), (.55, .2, .5), -i*1.8)
        for s in (-1, 1):
            soft(g, cloth, (s*.93, 0, .37), (.2, .8, .48))
        soft(g, "cream", (-.6, .06, .55), (.4, .16, .37), 17)
        g.collider((0, 0, .22), (2.04, .8, .44))
        g.collider((0, .29, .62), (2.04, .22, .42))
    g.asset("ArmChair")
    g.box("wood_dark", (0, .02, .15), (.72, .7, .1))
    legs(g, "wood_dark", .62, .58, .1, .03)
    soft(g, "leather", (0, -.05, .31), (.58, .64, .25))
    soft(g, "leather", (0, .27, .62), (.6, .19, .58))
    for s in (-1, 1):
        soft(g, "leather", (s*.36, 0, .38), (.18, .76, .46))
    g.collider((0, 0, .23), (.9, .78, .46))
    g.collider((0, .28, .66), (.8, .2, .46))

    def chair(tilt):
        def p(x, y, z):
            # The fallen chair rests on its back.
            return (x, .36-z, y+.21) if tilt else (x, y, z)

        def slab(mat, center, size):
            x, y, z = center
            g.box(mat, p(x, y, z), (size[0], size[2], size[1]) if tilt else size)

        for s in (-1, 1):
            g.cyl("wood_dark", p(s*.2, -.19, 0), p(s*.18, -.17, .44), .015, 8, .02)
            g.cyl("wood_dark", p(s*.2, .21, 0), p(s*.18, .2, .92), .018, 8, .015)
            g.cyl("wood_dark", p(s*.19, -.18, .2), p(s*.19, .2, .2), .011, 6)
        slab("wood", (0, 0, .45), (.43, .42, .03))
        for z in (.62, .74, .86):
            slab("wood", (0, .2, z), (.36, .02, .07))

    g.asset("Chair")
    chair(False)
    g.collider((0, 0, .23), (.42, .42, .46))
    g.collider((0, .2, .69), (.4, .05, .46))
    g.asset("ChairFallen")
    chair(True)
    g.collider((0, -.1, .22), (.42, .92, .44))
    g.asset("Stool")
    legs(g, "wood_dark", .28, .28, .42, .018)
    g.cyl("wood", (0, 0, .42), (0, 0, .46), .19, 18)
    g.collider((0, 0, .23), (.34, .34, .46))
    g.asset("Cushions")
    for x, y, a, mat in ((-.42, .1, 12, "red"), (.1, .16, -8, "blue"), (.55, -.05, 31, "cream")):
        soft(g, mat, (x, y, .08), (.46, .46, .16), a)


def tables(g):
    g.asset("DiningTable")
    for i in range(5):
        g.box("wood", (0, -.3+i*.15, .74), (1.36, .146, .035))
    for s in (-1, 1):
        g.box("wood_dark", (0, s*.31, .67), (1.2, .03, .1))
        g.box("wood_dark", (s*.6, 0, .67), (.03, .62, .1))
        for t in (-1, 1):
            g.box("wood_dark", (s*.59, t*.3, .36), (.065, .065, .72))
    g.cyl("chalk", (-.3, .05, .758), (-.3, .05, .772), .13, 18, .145)
    g.cyl("chalk", (.2, -.16, .758), (.2, -.16, .772), .13, 18, .145)
    g.cyl("metal", (.02, .12, .758), (.02, .12, .9), .06, 14, .045)
    g.tube("metal", [(.06, .12, .88), (.14, .12, .88), (.13, .12, .78), (.07, .12, .78)], .007, 6)
    bottle(g, "firpaint", .42, .15, .758)
    g.collider((0, 0, .7), (1.36, .76, .13))
    for s in (-1, 1):
        g.collider((s*.59, 0, .32), (.07, .66, .64))
    g.asset("LowTable")
    g.box("wood_dark", (0, 0, .36), (.95, .55, .04))
    g.box("wood", (0, 0, .15), (.8, .42, .025))
    legs(g, "wood_dark", .84, .44, .34, .025)
    g.cyl("brightwork", (0, 0, .38), (0, 0, .392), .19, 22)
    g.cyl("tinplate", (0, .02, .392), (0, .02, .5), .055, 14, .035)
    g.cyl("tinplate", (0, .02, .5), (0, .02, .53), .035, 12, .008)
    g.tube("tinplate", [(.05, .02, .42), (.1, .02, .45), (.12, .02, .5)], .009, 6)
    for a in range(4):
        g.cyl("glass", (.13*cos(a*1.5+.5), .13*sin(a*1.5+.5), .392),
              (.13*cos(a*1.5+.5), .13*sin(a*1.5+.5), .45), .017, 9, .023)
    g.collider((0, 0, .19), (.95, .55, .38))
    g.asset("Desk")
    g.box("wood", (0, 0, .75), (1.4, .7, .04))
    g.box("wood_dark", (-.67, 0, .37), (.04, .64, .73))
    g.box("wood_dark", (.48, 0, .37), (.4, .64, .73))
    g.box("wood_dark", (-.1, .3, .5), (1.12, .025, .42))
    for i in range(3):
        g.box("wood", (.48, -.325, .16+i*.225), (.36, .02, .2))
        g.box("metal", (.48, -.343, .16+i*.225), (.12, .018, .02))
    rng = Random(8)
    for i in range(6):
        g.box("paper", (rng.uniform(-.5, .5), rng.uniform(-.2, .2), .772+i*.002), (.21, .297, .002), rng.uniform(-30, 30))
    for i in range(5):
        g.box(("red", "blue", "cream")[i % 3], (-.45, .13, .785+i*.032), (.24, .18, .029), rng.uniform(-9, 9))
    g.cyl("metal", (.52, .18, .77), (.52, .18, .79), .075, 14)
    g.tube("metal", [(.52, .18, .79), (.54, .22, 1.02), (.45, .1, 1.17)], .01, 7)
    g.cyl("firpaint", (.45, .1, 1.18), (.39, .03, 1.1), .03, 14, .085)
    g.collider((0, 0, .39), (1.4, .7, .77))


def bedroom(g):
    for name, cover in (("BedBlue", "blue"), ("BedRed", "red")):
        g.asset(name)
        for s in (-1, 1):
            top = .98 if s > 0 else .66
            for x in (-.47, .47):
                g.cyl("metal", (x, s*.98, 0), (x, s*.98, top), .021, 10)
            g.cyl("metal", (-.47, s*.98, top), (.47, s*.98, top), .019, 9)
            for i in range(5):
                g.cyl("metal", (-.31+i*.155, s*.98, .3), (-.31+i*.155, s*.98, top), .009, 6)
            g.box("rust", (s*.46, 0, .3), (.03, 1.94, .05))
        soft(g, "cream", (0, 0, .42), (.94, 1.93, .2), power=.24)
        soft(g, "chalk", (.03, .7, .57), (.6, .36, .15), 6)
        # A blanket pulled half off the mattress.
        soft(g, cover, (-.04, -.38, .49), (1.03, 1.16, .13), 2, power=.3)
        soft(g, cover, (-.5, -.4, .32), (.07, .9, .4), 3, power=.4)
        g.collider((0, 0, .27), (1, 1.98, .54))
        g.collider((0, .98, .76), (.98, .05, .44))
    g.asset("MattressFloor")
    soft(g, "cream", (0, 0, .09), (.92, 1.9, .18), power=.22)
    soft(g, "blue", (.12, -.3, .2), (.8, .95, .09), 14, power=.4)
    soft(g, "chalk", (-.04, .7, .22), (.52, .34, .13), -11)
    g.collider((0, 0, .09), (.92, 1.9, .18))
    g.asset("Wardrobe")
    g.box("wood_dark", (0, .02, 1.0), (1.2, .54, 1.92))
    g.box("wood", (0, 0, 1.99), (1.28, .62, .06))
    g.box("wood_dark", (0, 0, .05), (1.24, .58, .1))
    for s in (-1, 1):
        g.box("wood", (s*.295, -.262, 1.02), (.57, .03, 1.78))
        for z, h in ((.55, .7), (1.42, .86)):
            g.box("wood_dark", (s*.295, -.28, z), (.4, .012, h))
            g.box("wood", (s*.295, -.287, z), (.34, .012, h-.07))
        g.cyl("brightwork", (s*.05, -.3, 1.02), (s*.05, -.3, 1.14), .009, 7)
    g.box("leather", (-.2, .02, 2.11), (.62, .4, .19), 5)
    g.collider((0, 0, 1.01), (1.24, .58, 2.02))
    g.asset("Nightstand")
    g.box("wood_dark", (0, 0, .25), (.42, .38, .5))
    g.box("wood", (0, 0, .51), (.46, .42, .03))
    for z in (.17, .38):
        g.box("wood", (0, -.197, z), (.36, .016, .17))
        g.ball("brightwork", (0, -.215, z), (.015, .015, .015), 8)
    g.cyl("clay", (.03, .03, .525), (.03, .03, .7), .055, 12, .03)
    g.cyl("cream", (.03, .03, .7), (.03, .03, .88), .12, 16, .07)
    g.collider((0, 0, .26), (.46, .42, .53))


def cabinets(g):
    rng = Random(41)
    g.asset("Bookcase")
    for s in (-1, 1):
        g.box("wood_dark", (s*.49, 0, .95), (.03, .3, 1.9))
    g.box("wood_dark", (0, .14, .95), (1, .018, 1.9))
    for k in range(6):
        g.box("wood", (0, 0, .04+k*.37), (.96, .3, .025))
        if k == 5:
            continue
        x = -.45
        while x < .4:
            t = rng.uniform(.02, .05)
            if rng.random() < .82:
                h = rng.uniform(.19, .29)
                g.box(rng.choice(("red", "blue", "cream", "leather", "firpaint", "paper")),
                      (x+t/2, .02, .053+k*.37+h/2), (t*.93, .2, h))
            x += t
    g.collider((0, 0, .95), (1.02, .32, 1.9))
    g.asset("Television")
    g.box("wood_dark", (0, 0, .25), (1.3, .44, .42))
    legs(g, "wood_dark", 1.16, .34, .05, .025)
    g.box("wood", (0, 0, .475), (1.36, .48, .03))
    for s in (-1, 1):
        g.box("wood", (s*.32, -.226, .25), (.6, .015, .35))
        g.ball("brightwork", (s*.07, -.242, .25), (.013, .013, .013), 8)
    g.box("black", (-.1, .02, .74), (.66, .34, .5))
    g.box("carbonised", (-.1, .22, .72), (.42, .1, .34))
    g.box("glass", (-.16, -.157, .75), (.47, .018, .4))
    for z in (.88, .78):
        g.cyl("metal", (.16, -.15, z), (.16, -.175, z), .024, 12)
    for s in (-1, 1):
        g.cyl("brightwork", (-.1, .05, .99), (-.1+s*.27, .09, 1.4), .004, 5)
    for i in range(3):
        g.box("black", (.44, .02, .51+i*.036), (.27, .2, .032), 4*i-3)
    g.collider((0, 0, .25), (1.36, .48, .5))
    g.collider((-.1, .04, .74), (.66, .4, .5))
    g.asset("Fridge")
    g.box("chalk", (0, .03, .8), (.62, .56, 1.52))
    for z, h in ((.52, .9), (1.27, .54)):
        g.box("cream", (0, -.275, z), (.615, .05, h))
        g.box("brightwork", (-.25, -.315, z+h*.22), (.025, .035, .19))
    g.box("black", (0, .02, .025), (.54, .48, .05))
    g.box("red", (.12, -.303, 1.35), (.1, .006, .07), 0)
    g.collider((0, 0, .85), (.64, .64, 1.7))
    g.asset("Sideboard")
    g.box("wood_dark", (0, 0, .42), (1.5, .42, .84))
    g.box("wood", (0, 0, .86), (1.58, .48, .04))
    for i in range(3):
        g.box("wood", (-.49+i*.49, -.215, .33), (.45, .02, .52))
        g.box("wood", (-.49+i*.49, -.215, .72), (.45, .02, .19))
        g.ball("brightwork", (-.49+i*.49, -.232, .72), (.014, .014, .014), 8)
    for x, h, r, mat in ((-.52, .29, .08, "clay"), (-.32, .2, .06, "ochre"), (.5, .34, .075, "bluewash")):
        g.cyl(mat, (x, .03, .88), (x, .03, .88+h*.55), r*.6, 14, r)
        g.cyl(mat, (x, .03, .88+h*.55), (x, .03, .88+h*.86), r, 14, r*.4)
        g.cyl(mat, (x, .03, .88+h*.86), (x, .03, .88+h), r*.4, 12, r*.55)
    g.box("wood_dark", (.1, .1, 1.02), (.3, .03, .24), 4)
    g.box("paper", (.1, .082, 1.02), (.24, .01, .18), 4)
    g.collider((0, 0, .44), (1.56, .48, .88))


def rug(g, name, w, d, mats, seed):
    """Woven stripes with a fringe. It lies flat, so nobody trips over it."""
    g.asset(name)
    base, line, accent = mats
    g.box(base, (0, 0, .006), (w, d, .012))
    for s in (-1, 1):
        g.box(line, (0, s*(d/2-.12), .0128), (w-.12, .05, .002))
        g.box(line, (s*(w/2-.1), 0, .0128), (.05, d-.2, .002))
        for i in range(round(d/.05)):
            g.box("cream", (s*(w/2+.03), -d/2+.025+i*.05, .004), (.06, .012, .005))
    for i in range(5):
        x = (i-2)*w*.17
        for j in range(9):
            r = .09*d*(1-abs(j-4)/5)
            g.box(accent if i % 2 else line, (x+(j-4)*.034, 0, .0132), (.032, 2*r*1.7, .002))


def shop(g):
    rng = Random(77)

    def goods(x0, x1, y, z, depth, room):
        x = x0
        while x < x1-.1:
            kind = rng.randrange(5)
            w = rng.uniform(.13, .3)
            if x+w > x1:
                break
            if kind == 0:
                h = min(room, rng.uniform(.12, .28))
                g.box(rng.choice(("paper", "cream", "blue", "red")), (x+w/2, y, z+h/2), (w*.93, depth*.8, h), rng.uniform(-4, 4))
            elif kind == 1:
                for i in range(2):
                    for j in range(2):
                        g.cyl(rng.choice(("tinplate", "red", "navy")), (x+.05+i*.095, y-.08+j*.12, z),
                              (x+.05+i*.095, y-.08+j*.12, z+.12), .041, 11)
                w = .21
            elif kind == 2:
                for i in range(3):
                    bottle(g, rng.choice(("firpaint", "glass", "brasspaint")), x+.04+i*.08, y-.05+.06*(i % 2), z, min(room, .25))
                w = .25
            elif kind == 3:
                soft(g, rng.choice(("cream", "ochre", "paper")), (x+w/2, y, z+.08), (w, depth*.7, .16))
            x += w+rng.uniform(.01, .09)

    g.asset("StoreShelf")
    for s in (-1, 1):
        for t in (-1, 1):
            g.box("metal", (s*.83, t*.19, .95), (.035, .035, 1.9))
    for k in range(5):
        z = .12+k*.42
        g.box("metal", (0, 0, z), (1.68, .42, .025))
        if k < 4:
            goods(-.8, .8, 0, z+.013, .36, .34)
    g.box("metal", (0, .2, .95), (1.66, .008, 1.7))
    g.collider((0, 0, .95), (1.72, .44, 1.9))
    g.asset("ShopCounter")
    g.box("silt", (0, 0, .47), (2.1, .58, .9))
    for i in range(12):
        g.box("wood_dark", (-.96+i*.175, -.295, .47), (.155, .016, .82))
    g.box("chalk", (0, 0, .95), (2.2, .68, .05))
    g.box("carbonised", (.6, .02, 1.05), (.4, .36, .15))
    g.box("black", (.6, .1, 1.2), (.32, .08, .15))
    g.box("glass", (.6, .055, 1.21), (.26, .01, .09))
    for i in range(4):
        g.box("rubber", (.47+i*.085, -.1, 1.13), (.06, .08, .015))
    for x in (-.7, -.42):
        g.cyl("glass", (x, .05, .975), (x, .05, 1.22), .09, 16)
        g.cyl("red", (x, .05, 1.22), (x, .05, 1.255), .094, 16)
        for i in range(14):
            a = i*2.4
            g.ball(rng.choice(("ochre", "red", "cream")), (x+.05*cos(a), .05+.05*sin(a), 1.0+i*.013), (.024, .024, .022), 6)
    g.box("paper", (0, -.1, .979), (.3, .21, .006), 14)
    g.collider((0, 0, .49), (2.2, .68, .97))
    g.asset("ProduceCrates")
    for k, (x, z, tone) in enumerate(((-.36, 0, "ochre"), (.36, 0, "leaf"), (0, .3, "red"))):
        for s in (-1, 1):
            for i in range(3):
                g.box("wood", (x, s*.22, z+.05+i*.1), (.62, .016, .08))
                g.box("wood", (x+s*.31, 0, z+.05+i*.1), (.016, .44, .08))
            for t in (-1, 1):
                g.box("wood_dark", (x+s*.29, t*.2, z+.14), (.035, .035, .29))
        g.box("wood_dark", (x, 0, z+.03), (.6, .43, .02))
        for i in range(40):
            g.ball(tone, (x+rng.uniform(-.25, .25), rng.uniform(-.17, .17), z+.21+rng.uniform(0, .07)), (.047, .045, .043), 7)
    g.collider((0, 0, .15), (1.36, .48, .3))
    g.collider((0, 0, .45), (.64, .48, .3))
    g.asset("Sacks")
    for x, y, z, a in ((-.38, .02, .13, 4), (.36, 0, .13, -7), (-.02, .03, .37, 9), (.7, -.34, .12, 64)):
        soft(g, ("cream", "ochre", "cream", "sand")[int(a) % 4], (x, y, z), (.72, .45, .25), a, power=.5)
    g.collider((0, 0, .13), (1.44, .48, .26))
    g.collider((0, .02, .37), (.72, .46, .24))
    g.asset("Cartons")
    for x, y, z, w, d, h, a in ((-.3, .03, 0, .6, .45, .42, 3), (.33, 0, 0, .5, .5, .5, -6), (-.27, .05, .42, .46, .4, .32, 12),
                                (.36, .02, .5, .4, .33, .25, -17)):
        g.box("clay", (x, y, z+h/2), (w, d, h), a)
        g.box("paper", (x, y, z+h+.001), (w, .055, .004), a)
        g.box("paper", (x, y, z+h/2), (.12, d+.006, .09), a)
    g.collider((0, .02, .23), (1.18, .52, .46))
    g.collider((.02, .03, .6), (1.02, .42, .28))


def workshop(g):
    rng = Random(19)
    g.asset("Workbench")
    for i in range(4):
        g.box("wood", (0, -.26+i*.17, .87), (2, .165, .06))
    for s in (-1, 1):
        for t in (-1, 1):
            g.box("wood_dark", (s*.88, t*.27, .42), (.09, .09, .84))
        g.box("wood_dark", (s*.88, 0, .22), (.05, .5, .09))
    g.box("wood", (0, 0, .28), (1.74, .56, .03))
    g.box("firpaint", (-.72, -.23, .96), (.12, .2, .12))
    g.box("metal", (-.72, -.38, .98), (.15, .05, .1))
    g.cyl("metal", (-.72, -.46, .95), (-.72, -.24, .95), .016, 8)
    g.cyl("metal", (-.82, -.46, .95), (-.62, -.46, .95), .008, 6)
    g.box("maroonpaint", (.55, .06, 1), (.46, .22, .2), 6)
    g.tube("metal", [(.4, .05, 1.1), (.4, .05, 1.16), (.7, .08, 1.16), (.7, .08, 1.1)], .01, 6)
    for i in range(6):
        x, a = -.4+i*.12, rng.uniform(-25, 25)
        g.box("brightwork", (x, -.05, .907), (.018, rng.uniform(.14, .26), .012), a)
    for i in range(5):
        g.cyl(("navy", "red", "tinplate")[i % 3], (-.7+i*.21, .12, .295), (-.7+i*.21, .12, .295+.2), .075, 14)
    # Pegboard with outlines of tools.
    g.box("silt", (0, .32, 1.5), (1.9, .025, .8))
    for i in range(8):
        x = -.8+i*.23
        h = .2+.09*(i % 3)
        g.box("metal", (x, .295, 1.6-h/2), (.022, .014, h))
        g.box(("maroonpaint", "wood", "black")[i % 3], (x, .293, 1.6-h-.05), (.036, .022, .13))
    g.collider((0, 0, .45), (2, .7, .9))
    g.collider((0, .32, 1.4), (1.9, .06, 1.0))
    g.asset("ToolCabinet")
    g.box("maroonpaint", (0, 0, .52), (.72, .46, .86))
    for i in range(6):
        g.box("maroonpaint", (0, -.236, .17+i*.135), (.68, .02, .122))
        g.box("brightwork", (0, -.252, .205+i*.135), (.6, .018, .015))
    g.box("rubber", (0, 0, .956), (.7, .44, .012))
    for s in (-1, 1):
        for t in (-1, 1):
            g.cyl("rubber", (s*.3-.02, t*.18, .05), (s*.3+.02, t*.18, .05), .05, 12)
    g.collider((0, 0, .48), (.74, .5, .96))
    g.asset("TyrePile")
    for k, (x, y) in enumerate(((0, 0), (.03, -.02), (-.02, .03), (.01, 0))):
        for i in range(24):
            def at(j, r, h):
                a = tau*j/24
                return x+r*cos(a), y+r*sin(a), .02+k*.205+h
            profile = ((.2, .02), (.29, 0), (.33, .05), (.33, .15), (.29, .2), (.2, .18))
            for (r, h), (q, v) in zip(profile, profile[1:]):
                g.face("rubber", (at(i, r, h), at(i+1, r, h), at(i+1, q, v), at(i, q, v)))
    g.collider((0, 0, .42), (.62, .62, .84))
    g.asset("EngineHoist")
    for s in (-1, 1):
        g.box("mustard", (s*.3, -.2, .09), (.07, 1.3, .08), s*4)
        for y in (-.8, .36):
            g.cyl("rubber", (s*.3-.03, y, .05), (s*.3+.03, y, .05), .05, 12)
    g.box("mustard", (0, .4, .1), (.75, .09, .09))
    g.box("mustard", (0, .4, .85), (.09, .09, 1.5))
    g.cyl("mustard", (0, .45, 1.58), (0, -.68, 1.86), .045, 10)
    g.cyl("brightwork", (0, .36, .7), (0, -.05, 1.68), .025, 10)
    g.cyl("wire", (0, -.66, 1.84), (0, -.66, 1.05), .01, 6)
    # An engine block hangs from the hook.
    g.box("carbonised", (0, -.66, .78), (.42, .56, .34))
    g.box("metal", (0, -.66, .98), (.3, .5, .09))
    for i in range(4):
        g.cyl("rust", (.22, -.85+i*.125, .84), (.31, -.85+i*.125, .78), .025, 8)
    g.cyl("metal", (0, -.95, .72), (0, -1.0, .72), .12, 16)
    g.collider((0, .4, .86), (.76, .14, 1.72))
    g.collider((0, -.66, .7), (.6, .62, .75))


def laundry(g):
    g.asset("Washer")
    g.box("chalk", (0, 0, .44), (.62, .6, .84))
    g.box("cream", (0, -.02, .875), (.64, .64, .035))
    g.box("cream", (0, -.302, .77), (.6, .012, .13))
    g.solid = True
    for i in range(20):
        def ring(j, r, d):
            return r*cos(tau*j/20), d, .42+r*sin(tau*j/20)
        g.face("brightwork", (ring(i, .21, -.302), ring(i+1, .21, -.302), ring(i+1, .19, -.335), ring(i, .19, -.335)))
        g.face("brightwork", (ring(i, .19, -.335), ring(i+1, .19, -.335), ring(i+1, .155, -.33), ring(i, .155, -.33)))
        g.face("glass", ((0, -.31, .42), ring(i, .157, -.329), ring(i+1, .157, -.329)))
    g.solid = False
    g.cyl("metal", (.21, -.305, .775), (.21, -.335, .775), .035, 14)
    for i in range(3):
        g.box("black", (-.02+i*.07, -.31, .775), (.035, .012, .02))
    g.box("navy", (-.2, -.309, .775), (.13, .008, .06))
    g.collider((0, 0, .45), (.64, .66, .89))
    g.asset("LaundryBasket")
    for k in range(6):
        for i in range(18):
            def rim(j, h):
                r = .24+.07*h/.4
                return 1.25*r*cos(tau*j/18), r*sin(tau*j/18), h
            z = .02+k*.065
            g.face("silt", (rim(i, z), rim(i+1, z), rim(i+1, z+.052), rim(i, z+.052)))
            g.face("silt", (rim(i, z+.052), rim(i+1, z+.052), rim(i+1, z), rim(i, z)))
    for x, y, z, mat, a in ((-.09, .02, .36, "cream", 20), (.12, -.04, .39, "blue", -30), (.0, .07, .45, "red", 70)):
        soft(g, mat, (x, y, z), (.36, .26, .16), a, power=.6)
    g.collider((0, 0, .21), (.68, .54, .42))
    g.asset("ClothesRail")
    for s in (-1, 1):
        g.cyl("metal", (s*.8, 0, .02), (s*.8, 0, 1.62), .016, 9)
        g.box("metal", (s*.8, 0, .015), (.04, .5, .03))
    g.cyl("metal", (-.8, 0, 1.62), (.8, 0, 1.62), .016, 9)
    rng = Random(5)
    for i in range(13):
        x = -.68+i*.112
        w, h = rng.uniform(.4, .48), rng.uniform(.62, .92)
        mat = ("cream", "blue", "red", "leather", "chalk")[rng.randrange(5)]
        g.tube("wire", [(x, 0, 1.64), (x, 0, 1.55)], .004, 5)
        g.closed([(mat, f) for f in cloth(x, w, h, rng)])
    g.collider((0, 0, .86), (1.64, .46, 1.72))


def cloth(x, w, h, rng):
    """A garment on a hanger, seen as a thin slab with sloping shoulders."""
    t = .028
    sway = rng.uniform(-.02, .02)
    side = [(0, 1.56), (-w/2, 1.46), (-w/2*.92, 1.46-h), (w/2*.92, 1.46-h), (w/2, 1.46)]
    a = [(x-t+sway*(1.5-z), y, z) for y, z in side]
    b = [(x+t+sway*(1.5-z), y, z) for y, z in side]
    return [a, b[::-1], *((a[i], a[i-1], b[i-1], b[i]) for i in range(len(side)))]


def office(g):
    g.asset("FileCabinet")
    g.box("olive", (0, .01, .67), (.47, .58, 1.32))
    for i in range(4):
        g.box("olive", (0, -.291, .18+i*.327), (.435, .02, .305))
        g.box("brightwork", (0, -.31, .23+i*.327), (.12, .022, .018))
        g.box("paper", (0, -.303, .285+i*.327), (.09, .006, .035))
    g.collider((0, 0, .67), (.48, .62, 1.34))


def upward(g, mat, points):
    """A face that only shows its top. The material keeps back-face culling."""
    (x0, y0, _), (x1, y1, _), (x2, y2, _) = points[:3]
    g.solid = True
    g.face(mat, points if (x1-x0)*(y2-y0) > (x2-x0)*(y1-y0) else points[::-1])
    g.solid = False


def grit(g, rng, x, y, size, z=0.):
    """Sharp chip of stone in the dull tones of the road."""
    mat = rng.choice(("cement", "brick", "kiln", "kiln", "brick"))
    turn, n = rng.uniform(0, tau), rng.choice((4, 5, 5))
    lo, hi = [], []
    tilt = rng.uniform(-.3, .3)
    for i in range(n):
        a = turn+tau*i/n
        r = size*rng.uniform(.65, 1.2)
        dx, dy = cos(a)*r, sin(a)*r*.75
        lo.append((x+dx, y+dy, z-.006))
        hi.append((x+dx*.66, y+dy*.7, z+size*(rng.uniform(.4, .6)+tilt*cos(a))))
    g.solid = True
    g.face(mat, hi)
    for i in range(n):
        g.face(mat, (lo[i-1], lo[i], hi[i], hi[i-1]))
    g.solid = False


def dirt(g, rng, w, d, top):
    """Thin spread of dry soil that sinks into the road along a ragged edge."""
    n = 72
    waves = [(k, rng.uniform(.05, .13), rng.uniform(0, tau)) for k in (2, 3, 5, 9)]
    edge = [.72+sum(h*sin(k*tau*i/n+p) for k, h, p in waves)+rng.uniform(-.05, .05) for i in range(n)]
    bumps = [[rng.uniform(.55, 1.) for _ in range(n)] for _ in range(5)]
    rings = (.2, .45, .7, .88, 1.)

    def spot(k, i):
        r, a = rings[k]*edge[i % n], tau*(i % n)/n
        lift = -.01 if k == 4 else top*(1-rings[k]**2)*bumps[k][i % n]
        return w/2*r*cos(a), d/2*r*sin(a), lift
    for i in range(n):
        upward(g, "kiln", ((0, 0, top*.8), spot(0, i), spot(0, i+1)))
        for k in range(4):
            upward(g, "kiln", (spot(k, i), spot(k+1, i), spot(k+1, i+1), spot(k, i+1)))


def ground(g):
    """Loose stuff on the floor and in the street. None of it has collision."""
    for name, seed, w, d, count in (("GravelA", 301, 1.6, 1.1, 380), ("GravelB", 302, 1.1, 1.3, 330)):
        g.asset(name)
        rng = Random(seed)
        for _ in range(count):
            a, r = rng.uniform(0, tau), rng.random()**.62
            grit(g, rng, w*r*cos(a), d*r*sin(a), rng.uniform(.01, .032)*(1.5-r*.7))
        for _ in range(11):
            grit(g, rng, rng.gauss(0, w*.35), rng.gauss(0, d*.35), rng.uniform(.045, .085))
    for name, seed, w, d in (("DirtWide", 305, 3.4, 2.3), ("DirtRound", 306, 1.9, 1.7)):
        g.asset(name)
        rng = Random(seed)
        dirt(g, rng, w, d, .026)
        for _ in range(round(w*d*75)):
            a, r = rng.uniform(0, tau), rng.random()**.45*1.1
            grit(g, rng, w/2*r*cos(a), d/2*r*sin(a), rng.uniform(.008, .03), .012*max(0, 1-r))
    # Soil and grit that wind and tyres leave along a wall. The wall is at +Y.
    for name, seed, length in (("DriftLong", 311, 3.2), ("DriftShort", 312, 1.7)):
        g.asset(name)
        rng = Random(seed)
        nx, ny = round(length/.16), 7
        wave = [rng.uniform(.55, 1) for _ in range(nx+1)]

        def spot(i, j):
            t, v = i/nx, j/ny
            reach = (.24+.5*wave[i])*min(1, 4*t+.12, 4*(1-t)+.12)
            top = .1*wave[(i*5+3) % (nx+1)]*min(1, 4*t, 4*(1-t))
            return (t-.5)*length, -v*reach, max(-.012, top*(1-v)**1.6-.012*v)
        for i in range(nx):
            for j in range(ny):
                upward(g, "kiln", (spot(i, j), spot(i, j+1), spot(i+1, j+1), spot(i+1, j)))
        for _ in range(round(length*60)):
            grit(g, rng, rng.uniform(-.48, .48)*length, -abs(rng.gauss(0, .3))-.02, rng.uniform(.011, .038), .01)
        for _ in range(round(length*5)):
            leaf(g, rng, rng.uniform(-.46, .46)*length, -rng.uniform(.08, .6), rng.uniform(0, tau), .03)
    g.asset("LeafScatter")
    rng = Random(320)
    for _ in range(150):
        leaf(g, rng, rng.gauss(0, .62), rng.gauss(0, .45), rng.uniform(0, tau))
    g.asset("StreetTrash")
    rng = Random(330)
    for _ in range(7):
        sheet(g, rng, rng.gauss(0, .55), rng.gauss(0, .45))
    for _ in range(5):
        x, y, a = rng.gauss(0, .5), rng.gauss(0, .4), rng.uniform(0, tau)
        dx, dy = .055*cos(a), .055*sin(a)
        g.cyl(rng.choice(("red", "navy", "tinplate")), (x-dx, y-dy, .031), (x+dx, y+dy, .031), .031, 11)
    for _ in range(3):
        x, y, a = rng.gauss(0, .5), rng.gauss(0, .4), rng.uniform(0, tau)
        g.cyl("firpaint", (x, y, .032), (x+.16*cos(a), y+.16*sin(a), .032), .032, 10)
        g.cyl("firpaint", (x+.16*cos(a), y+.16*sin(a), .032), (x+.25*cos(a), y+.25*sin(a), .026), .03, 10, .012)
    soft(g, "black", (.35, .28, .16), (.46, .4, .34), 24, power=.7)
    g.cyl("black", (.35, .28, .3), (.37, .27, .42), .03, 7, .07)
    for _ in range(60):
        grit(g, rng, rng.gauss(0, .6), rng.gauss(0, .5), rng.uniform(.01, .028))
    g.asset("PlasterFall")
    rng = Random(340)
    for _ in range(150):
        x, y, s = rng.gauss(0, .55), -abs(rng.gauss(0, .42)), rng.uniform(.012, .075)
        g.box(rng.choice(("plaster", "plaster", "lime", "cement")), (x, y, s*.13), (s*1.6, s, s*.26), rng.uniform(0, 180))
    for _ in range(60):
        grit(g, rng, rng.gauss(0, .6), -abs(rng.gauss(0, .5)), rng.uniform(.008, .03))
    g.asset("FloorPapers")
    rng = Random(350)
    for _ in range(11):
        sheet(g, rng, rng.gauss(0, .5), rng.gauss(0, .42))
    for mat in ("red", "blue", "leather", "cream"):
        g.box(mat, (rng.gauss(0, .5), rng.gauss(0, .4), .014), (.17, .23, .028), rng.uniform(0, 180))
    for _ in range(60):
        grit(g, rng, rng.gauss(0, .7), rng.gauss(0, .55), rng.uniform(.008, .022))


def leaf(g, rng, x, y, a, z=0.):
    s = rng.uniform(.035, .075)
    u, v = cos(a), sin(a)
    z += rng.uniform(.004, .012)
    g.face(rng.choice(("dry_leaf", "dry_leaf", "date_leaf")),
           ((x-s*u, y-s*v, z), (x+.4*s*v, y-.4*s*u, z+.35*s), (x+s*u, y+s*v, z+.1*s), (x-.4*s*v, y+.4*s*u, z+.35*s)))


def sheet(g, rng, x, y):
    """A sheet of paper with one lifted corner."""
    a, w, h = rng.uniform(0, tau), rng.uniform(.14, .21), rng.uniform(.2, .3)
    u, v = cos(a), sin(a)
    z = rng.uniform(.004, .009)

    def p(i, j, lift=0.):
        return x+i*w*u-j*h*v, y+i*w*v+j*h*u, z+lift
    upward(g, "paper", (p(-.5, -.5), p(.5, -.5), p(.5, .1), p(-.5, .1)))
    upward(g, "paper", (p(-.5, .1), p(.5, .1), p(.5, .5, rng.uniform(.01, .05)), p(-.5, .5, rng.uniform(0, .03))))


def build(g):
    g.group = "Furniture"
    seating(g)
    tables(g)
    bedroom(g)
    cabinets(g)
    rug(g, "RugRed", 2.4, 1.6, ("red", "cream", "navy"), 1)
    rug(g, "RugBlue", 1.9, 1.3, ("blue", "cream", "red"), 2)
    shop(g)
    workshop(g)
    laundry(g)
    office(g)
    g.group = "Litter"
    ground(g)
    g.group = "Loose"
    loose(g)

"""Row of lock-up garages, 3 x 6 metres each. Walls, roof and doors are separate pieces."""
from random import Random

from core import gravel, pierced

GROUP = "Garages"
W, D, H = 3.0, 6.0, 2.5


def ribs(g, mat, x0, x1, z0, z1, y, step=.16):
    g.box(mat, ((x0+x1)/2, y, (z0+z1)/2), (x1-x0, .018, z1-z0))
    n = round((x1-x0)/step)
    for i in range(n):
        for s in (-1, 1): g.box(mat, (x0+(i+.5)*(x1-x0)/n, y+s*.014, (z0+z1)/2), (.07, .014, z1-z0-.04))


def build(g):
    rng = Random(22)
    g.new("GarageFront", GROUP, "Garage voorkant")
    pierced(g, "flats_concrete", -W/2, W/2, 0, H, -.1, .1, [(0, .0001, 2.4, 2.1)], "flats_screed")
    b = g.parts["Flats_GarageFront"]["boxes"]; b[:] = [q for q in b if q[1][2] > .01]
    for s in (-1, 1): g.block("flats_rust", (s*1.18, -.08, 1.02), (.06, .08, 2.04), c=.006)
    g.block("flats_rust", (0, -.08, 2.075), (2.42, .08, .06), c=.006)
    g.block("flats_enamel", (0, -.108, 2.3), (.26, .012, .2), c=.004)
    g.new("GarageSide", GROUP, "Garage zijwand 6 m"); pierced(g, "flats_concrete", -D/2, D/2, 0, H, -.07, .07, [], "flats_screed")
    for i in range(5): g.box("flats_seal", (-2.4+i*1.2, -.071, H/2), (.014, .006, H))
    g.new("GarageBack", GROUP, "Garage achterwand"); pierced(g, "flats_concrete", -W/2, W/2, 0, H, -.07, .07, [(0, 1.85, .9, .3)], "flats_screed")
    for i in range(8): g.box("flats_rust", (-.39+i*.11, 0, 2.0), (.014, .014, .3))
    g.new("GarageRoof", GROUP, "Garage dak")
    g.block("flats_concrete", (0, 0, .08), (W, D+.4, .16), c=.015, hit=True); g.box("flats_roof", (0, 0, .165), (W-.02, D+.36, .014)); g.block("flats_ochre", (0, -D/2-.2, .1), (W-.02, .05, .3), c=.01)
    for name, label, mat in (("GarageDoor", "Garagedeur dicht", "flats_green"), ("GarageDoorBent", "Garagedeur verbogen", "flats_signal"), ("GarageDoorUp", "Garagedeur open", "flats_steelblue")):
        g.new(name, GROUP, label)
        up = name.endswith("Up"); bent = name.endswith("Bent")
        with g.at((0, -.02, 0) if not up else (0, .1, 2.02), (0, 0, 0) if not up else (83, 0, 0)):
            if bent:
                n = 15
                for i in range(n):
                    a, c = -1.16+i*2.32/n, -1.16+(i+1)*2.32/n
                    push = lambda x, z: .42*max(0, 1-((x-.45)**2/.55+(z-.35)**2/.7))
                    for k in range(6):
                        z0, z1 = k*2.04/6, (k+1)*2.04/6; lift = lambda x, z: z+(.32*max(0, 1-abs(x-.55)/.6) if z < .1 else 0)
                        q = [(a, push(a, z0)+.02*(i % 2), lift(a, z0)), (c, push(c, z0)+.02*((i+1) % 2), lift(c, z0)), (c, push(c, z1)+.02*((i+1) % 2), z1), (a, push(a, z1)+.02*(i % 2), z1)]
                        g.face(mat, q)
                g.collider((0, .05, 1.0), (2.32, .14, 2.0))
            else:
                ribs(g, mat, -1.16, 1.16, .03, 2.05, 0)
                for z in (.05, 1.0, 2.03): g.block(mat, (0, .03, z), (2.3, .04, .06), c=.005)
                for s in (-1, 1): g.block(mat, (s*1.13, .03, 1.03), (.05, .04, 2.0), c=.005)
                g.collider((0, 0, 1.03), (2.32, .07, 2.05))
            g.cyl("flats_galv", (0, -.02, .95), (0, -.07, .95), .02, 8); g.block("flats_galv", (0, -.075, .95), (.13, .02, .03), c=.004)
    g.new("GarageBench", GROUP, "Werkbank")
    g.block("wood", (0, 0, .87), (1.9, .62, .06), c=.008)
    for x in (-.85, .85): g.block("wood", (x, -.24, .42), (.08, .08, .84), c=.006); g.block("wood", (x, .24, .42), (.08, .08, .84), c=.006)
    g.block("silt", (0, 0, .25), (1.75, .5, .03), c=.004); g.block("flats_ply", (0, .3, 1.35), (1.9, .02, .8), c=.004)
    g.block("flats_steelblue", (.6, -.2, .97), (.12, .26, .13), c=.02); g.block("flats_grey", (.6, -.35, 1.0), (.16, .04, .09), c=.01); g.cyl("flats_galv", (.6, -.36, .96), (.6, -.5, .96), .012, 8); g.cyl("flats_galv", (.52, -.48, .96), (.68, -.48, .96), .007, 6)
    for i, l in enumerate((.3, .26, .22, .34, .18)): g.block("flats_rust", (-.7+i*.17, .28, 1.45-l/2), (.028, .014, l), c=.004); g.block("flats_galv", (-.7+i*.17, .28, 1.47), (.06, .014, .05), c=.004)
    for i in range(3): g.cyl(("flats_signal", "flats_enamel", "flats_yellow")[i], (-.5+i*.4, .05, .265), (-.5+i*.4, .05, .48), .085, 14)
    g.collider((0, 0, .45), (1.9, .62, .9)); g.collider((0, .3, 1.35), (1.9, .05, .85))
    g.new("TyreStack", GROUP, "Stapel banden")
    for k in range(4):
        with g.at((rng.uniform(-.05, .05), rng.uniform(-.05, .05), .1+k*.19), (rng.uniform(-3, 3), rng.uniform(-3, 3), 0)): g.lathe("rubber", [(.2, -.07), (.27, -.095), (.32, -.06), (.325, .06), (.27, .095), (.2, .07), (.18, 0), (.2, -.07)], 22, False)
    with g.at((.52, -.1, .3), (74, 0, 70)): g.lathe("rubber", [(.2, -.07), (.27, -.095), (.32, -.06), (.325, .06), (.27, .095), (.2, .07), (.18, 0), (.2, -.07)], 22, False)
    g.collider((0, 0, .39), (.62, .62, .78))
    g.new("JerryCans", GROUP, "Jerrycans")
    for x, y, a, m in ((-.2, 0, 8, "flats_green"), (.08, .05, -5, "flats_green"), (.4, -.1, 40, "flats_signal")):
        with g.at((x, y, 0), (0, 0, a)):
            g.block(m, (0, 0, .2), (.15, .33, .4), c=.03); g.tube(m, [(0, -.1, .39), (0, -.09, .45), (0, .05, .45), (0, .06, .39)], .012, 8); g.cyl(m, (0, .11, .38), (0, .15, .45), .025, 8)
            for s in (-1, 1): g.hull(m, [(s*(.075+d), y0, z0) for d in (0, .008) for y0, z0 in ((-.1, .08), (.1, .08), (.1, .32), (-.1, .32))])
    g.collider((.08, 0, .2), (.75, .42, .4))

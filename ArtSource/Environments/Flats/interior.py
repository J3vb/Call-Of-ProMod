"""Inside of the block: partitions, floors and the stairwell, on the same 3 metre grid.

Walls stand on the grid line. Floors have their pivot in the middle, top side at z = 0.
"""
from random import Random

from core import BAY, INNER, breach, gravel, pierced, ragged

W, H, T = BAY, 3.0, INNER/2
GROUP = "Interior"


def skirting(g, spans, mat="flats_frame"):
    for a, b in spans:
        for s in (-1, 1):
            g.box(mat, ((a+b)/2, s*(T+.009), .045), (b-a, .018, .09))


def doorway(g, w=1.1, h=2.2, mat="flats_frame"):
    for s in (-1, 1):
        g.block(mat, (s*(w/2-.02), 0, h/2), (.06, INNER+.05, h), c=.008)
        for k in (-1, 1):
            g.block(mat, (s*(w/2+.03), k*(T+.012), h/2), (.085, .026, h), c=.006)
    g.block(mat, (0, 0, h-.02), (w-.08, INNER+.05, .06), c=.008)
    for k in (-1, 1):
        g.block(mat, (0, k*(T+.012), h+.045), (w+.145, .026, .085), c=.006)


def leaf(g, w=.94, h=2.12, mat="flats_roomwhite"):
    """Door on its hinge line, extending along +X."""
    g.block(mat, (w/2, 0, h/2+.01), (w, .042, h), c=.006, hit=True)
    for s in (-1, 1):
        for z, k in ((.55, .75), (1.5, .86)):
            g.box(mat, (w/2, s*.024, z), (w-.26, .012, k))
            g.box("flats_seal", (w/2, s*.0215, z), (w-.23, .006, k+.03))
        g.box("flats_galv", (w-.075, s*.026, 1.05), (.045, .012, .2))
        g.cyl("flats_galv", (w-.075, s*.03, 1.08), (w-.075, s*.075, 1.08), .01, 8)
        g.cyl("flats_galv", (w-.075, s*.07, 1.08), (w-.19, s*.07, 1.075), .01, 8)


def shell(g, name, label, front, back, holes=()):
    g.new(name, GROUP, label)
    pierced(g, front, -W/2, W/2, 0, H, -T, T, holes, back)


def outlet(g, x, z, side=-1):
    g.block("flats_enamel", (x, side*(T+.008), z), (.08, .018, .08), c=.005)


def walls(g):
    shell(g, "RoomWall", "Kamerwand", "flats_paper_a", "flats_paper_b")
    skirting(g, [(-W/2, W/2)])
    outlet(g, .9, .32); outlet(g, -.8, .32, 1)
    # Pale patches where frames used to hang.
    g.box("flats_roomwhite", (-.45, -T-.002, 1.72), (.62, .006, .44))
    g.box("wire", (-.45, -T-.006, 1.97), (.01, .012, .02))

    shell(g, "RoomWallDoor", "Kamerwand met deurgat", "flats_paper_a", "flats_paper_b", [(0, .0001, 1.1, 2.2)])
    boxes = g.parts["Flats_RoomWallDoor"]["boxes"]
    boxes[:] = [b for b in boxes if b[1][2] > .01]
    doorway(g); skirting(g, [(-W/2, -.63), (.63, W/2)]); outlet(g, .82, 1.15)

    rng = Random(21)
    g.new("RoomWallBreach", GROUP, "Kamerwand met gat")
    breach(g, "flats_paper_a", rng, -W/2, W/2, 0, H, -T, T, ragged(rng, -.1, 1.15, 1.7, 2.1, 20, .4), "flats_paper_b")
    gravel(g, rng, 40, (-1.1, 1.0, -.8, -.1), (.05, .22)); gravel(g, rng, 20, (-.8, .8, .1, .7), (.04, .16))

    shell(g, "BathWall", "Badkamerwand", "flats_bathtile", "flats_roomwhite")
    g.box("flats_blue", (0, -T-.002, 2.45), (W, .006, 1.1))
    g.block("flats_poolblue", (0, -T-.004, 1.86), (W, .02, .08), c=.004)
    g.tube("flats_rust", [(-1.2, -T-.05, 0), (-1.2, -T-.05, 3)], .025, 10)
    g.tube("flats_galv", [(-1.05, -T-.04, 0), (-1.05, -T-.04, 1.1), (.4, -T-.04, 1.1)], .013, 8)

    shell(g, "HallWall", "Trappenhuiswand", "flats_roomwhite", "flats_roomwhite")
    for s in (-1, 1):
        g.box("flats_blue", (0, s*(T+.002), .75), (W, .006, 1.5))
        g.box("flats_seal", (0, s*(T+.005), 1.51), (W, .006, .025))

    for name, label, mat in (("HallDoor", "Voordeur flat", "flats_doorred"), ("HallDoorOpen", "Voordeur flat open", "flats_ply")):
        shell(g, name, label, "flats_roomwhite", "flats_paper_a", [(0, .0001, 1.1, 2.2)])
        boxes = g.parts["Flats_"+name]["boxes"]
        boxes[:] = [b for b in boxes if b[1][2] > .01]
        for s in (-1, 1):
            g.box("flats_blue", (s*1.06, -T-.002, .75), (.87, .006, 1.5))
            g.box("flats_seal", (s*1.06, -T-.005, 1.51), (.87, .006, .025))
        doorway(g)
        with g.at((-.48, -.02, 0) if name == "HallDoor" else (-.46, T+.03, 0), (0, 0, 0 if name == "HallDoor" else 78)):
            leaf(g, mat=mat)
        if name == "HallDoor":
            for i in range(3):
                for j in range(6):
                    g.cyl("flats_galv", (-.3+i*.3, -.052, .3+j*.32), (-.3+i*.3, -.06, .3+j*.32), .016, 8)
        g.block("flats_grey", (.75, -T-.03, 1.75), (.16, .06, .22), c=.01)
        g.cyl("black", (.75, -T-.06, 1.7), (.75, -T-.068, 1.7), .025, 10)

    shell(g, "LiftDoor", "Liftdeuren", "flats_roomwhite", "flats_concrete", [(0, .0001, 1.2, 2.2)])
    boxes = g.parts["Flats_LiftDoor"]["boxes"]
    boxes[:] = [b for b in boxes if b[1][2] > .01]
    for s in (-1, 1):
        g.block("flats_grey", (s*.64, -T-.02, 1.14), (.13, .06, 2.28), c=.01)
        g.box("flats_blue", (s*1.1, -T-.002, .75), (.8, .006, 1.5))
    g.block("flats_grey", (0, -T-.02, 2.24), (1.15, .06, .13), c=.01)
    g.block("flats_green", (-.42, 0, 1.09), (.6, .04, 2.17), c=.008, hit=True)
    with g.at((.44, .015, 0), (0, 3, 0)):
        g.block("flats_green", (0, 0, 1.08), (.6, .04, 2.14), c=.008, hit=True)
    g.block("flats_galv", (.9, -T-.015, 1.15), (.12, .03, .24), c=.005)
    for z in (1.1, 1.2):
        g.cyl("black", (.9, -T-.03, z), (.9, -T-.04, z), .022, 10)


def deck(g, x0, x1, y0, y1, top, skin, thick=.2, under="flats_screed"):
    v = [(p, q, r) for r in (top-thick, top) for p, q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    idx = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    g.convex([under, skin]+["flats_break"]*4, [[v[i] for i in f] for f in idx])
    g.collider(((x0+x1)/2, (y0+y1)/2, top-thick/2), (x1-x0, y1-y0, thick))


def floors(g):
    a = W/2
    for name, label, skin in (("Floor", "Betonvloer", "flats_screed"), ("FloorLino", "Vloer zeil", "flats_lino"),
                              ("FloorParquet", "Vloer parket", "flats_parquet"), ("FloorTile", "Vloer tegels", "flats_bathtile")):
        g.new(name, GROUP, label)
        deck(g, -a, a, -a, a, 0, skin)
        rng = Random(name)
        if name == "FloorParquet":
            for _ in range(9):
                with g.at((rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), .012), (0, 0, rng.uniform(0, 180))):
                    g.block("wood", (0, 0, 0), (.4, .06, .02), c=.003)
        if name == "FloorLino":
            # Curled corner of the sheet.
            pts = [(1.5, -1.5+k*.12) for k in range(8)]
            for i in range(6):
                x0, x1 = 1.5-i*.1, 1.4-i*.1
                z = [max(0, .5-j*.1)**1.7*.6 for j in (i, i+1)]
                g.face("flats_lino", [(x1, 1.5, z[1]+.004), (x1, .7+i*.12, z[1]+.004), (x0, .6+i*.12, z[0]+.004), (x0, 1.5, z[0]+.004)])
    rng = Random(31)
    g.new("FloorHole", GROUP, "Vloer met gat")
    with g.at((0, 0, -.1), (90, 0, 0)):
        breach(g, "flats_screed", rng, -a, a, -a, a, -.1, .1, ragged(rng, .1, .05, 2.0, 1.9, 20, .35), "flats_lino")
    g.new("FloorEdge", GROUP, "Vloer afgebroken")
    with g.at((0, 0, -.1)):
        g.prism("flats_lino", [(-1.5, 1.5), (-1.5, -.2), (-1.12, -.42), (-.8, -.12), (-.5, -.2), (-.22, .3), (.2, .22), (.55, -.35), (.9, -.6), (1.2, -.5), (1.5, -.9), (1.5, 1.5)],
                .2, rng, "flats_break")
    for x, y in ((-1.3, -.3), (-.95, -.25), (-.4, 0), (0, .27), (.4, -.1), (.75, -.5), (1.35, -.7)):
        g.bent((x, y, -.1), (rng.uniform(-.2, .2), -1, .1), rng.uniform(.3, .9), rng, .009, .6)
    g.collider((-1.0, .65, -.1), (1.0, 1.7, .2)); g.collider((0, .9, -.1), (1, 1.2, .2)); g.collider((1.0, .4, -.1), (1.0, 2.2, .2))


def stairs(g):
    """Two flights with a half landing. Stack one per storey: the top landing is the next floor."""
    g.new("Stairs", GROUP, "Trap met bordes")
    n, rise, tread, y0 = 8, H/16, .28, -.9
    y1 = y0+7*tread
    x0, x1 = .08, 1.4
    for side, base, way in ((1, 0, 1), (-1, H/2, -1)):
        for i in range(1, n):
            y = y0+(i-.5)*tread if way > 0 else y1-(i-.5)*tread
            top = base+i*rise
            g.block("flats_screed", (side*(x0+x1)/2, y, top-.1), (x1-x0, tread+.012, .2), c=.012)
            g.collider((side*(x0+x1)/2, y, top-.1), (x1-x0, tread, .2))
            g.box("flats_grey", (side*(x0+x1)/2, y-way*(tread/2-.012), top+.002), (x1-x0-.02, .035, .008))
        # Sloping soffit
        a, b = (y0, y1) if way > 0 else (y1, y0)
        pts = []
        for x in (side*(x0+.03), side*(x1-.03)):
            pts += [(x, a, base-.02), (x, a, base+.08), (x, b, base+H/2-.1), (x, b, base+H/2-.26)]
        g.hull("flats_concrete", pts)
        # Rail along the well, some spindles are missing
        x = side*(x0+.03)
        lo, hi = (x, a, base+1.0), (x, b, base+H/2+1.0)
        g.tube("flats_steelblue", [lo, hi], .017, 8)
        g.block("wood_dark", (x, a, base+1.03), (.05, .07, .05), c=.008)
        dx = (hi[1]-lo[1])/10
        with_top = [(x+s*.024, a+k*(b-a), base+1.02+k*H/2+t) for s in (-1, 1) for k in (0, 1) for t in (0, .035)]
        g.hull("wood_dark", with_top)
        for i in range(11):
            if i in ((4, 7) if side > 0 else (2,)):
                continue
            t = (i+.5)/11
            z = base+t*H/2
            g.box("flats_steelblue", (x, a+t*(b-a), z+.52), (.014, .014, .98))
        for i in range(1, n):
            y = y0+(i-.5)*tread if way > 0 else y1-(i-.5)*tread
            g.collider((x, y, base+i*rise+.92), (.05, tread, .12))
    deck(g, -W/2+.02, W/2-.02, y1, 2.9, H/2, "flats_screed")
    deck(g, -W/2, W/2, -3, y0, H, "flats_screed")
    g.box("flats_blue", (-.7, y0-.004, H-.1), (1.32, .012, .2))
    # The top flight ends in a guard of its own, so storeys stack without closing the way up
    g.new("StairRail", GROUP, "Hek boven aan de trap")
    for x in (.11, 1.36):
        g.cyl("flats_steelblue", (x, y0-.05, 0), (x, y0-.05, 1.02), .018, 8)
    g.block("wood_dark", (.735, y0-.05, 1.04), (1.3, .05, .045), c=.008)
    for i in range(9):
        g.box("flats_steelblue", (.22+i*.128, y0-.05, .5), (.014, .014, 1.0))
    g.collider((.735, y0-.05, .53), (1.3, .05, 1.06))


def loose(g):
    rng = Random(2)
    g.new("DoorLeaf", GROUP, "Losse deur, open"); leaf(g)
    g.new("DoorFallen", GROUP, "Deur op de grond")
    with g.at((-.5, 1.0, .045), (88, 2, 8)):
        leaf(g, mat="flats_doorblue")
    gravel(g, rng, 8, (-.6, .8, -1, 1), (.03, .1))


def build(g):
    walls(g); floors(g); stairs(g); loose(g)

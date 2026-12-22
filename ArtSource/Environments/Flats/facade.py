"""Outside of a prefabricated housing block: panels of 3 x 3 metres that click together.

Pivot at the bottom centre on the grid line. The outer skin lies at y = -0.1.
"""
from random import Random

from core import BAY, OUTER, breach, gravel, pierced, ragged

W, H = BAY, 3.0
F, B = -OUTER/2, OUTER/2
GROUP = "Facade"


def glass(g, x0, x1, z0, z1, y, state, rng):
    """Whole pane, or the splinters that stay behind in the putty."""
    if state == "whole":
        g.box("flats_pane", ((x0+x1)/2, y, (z0+z1)/2), (x1-x0, .008, z1-z0))
        return
    if state == "gone":
        return
    w, h = x1-x0, z1-z0
    for along, across, base, spot in ((w, h, z0, 0), (w, h, z1, 1), (h, w, x0, 2), (h, w, x1, 3)):
        p = 0
        while p < along-.03:
            q = min(along, p+rng.uniform(.06, .24))
            deep = across*rng.uniform(.04, .34 if state == "broken" else .12)
            tip = p+(q-p)*rng.uniform(.1, .9)
            if rng.random() < .8:
                s = -1 if spot in (1, 3) else 1
                tri = [(p, base), (q, base), (tip, base+s*deep)]
                d = y+spot*.0015
                g.face("flats_pane", [(x0+u, d, v) if spot < 2 else (v, d, z0+u) for u, v in tri])
            p = q


def sash(g, x, z, w, h, y, states, rng, mat="flats_frame", split=(0, 1)):
    """Painted wooden window with a side vent. `states` holds one glass state per light."""
    t = .062
    for s in (-1, 1):
        g.block(mat, (x+s*(w/2-t/2), y, z+h/2), (t, .09, h), c=.008)
        g.block(mat, (x, y, z+h/2+s*(h/2-t/2)), (w-2*t, .09, t), c=.008)
    lights = [-w/2+t] + [x0*w for x0 in split if 0 < x0 < 1 or x0 < 0] + [w/2-t]
    for m in lights[1:-1]:
        g.block(mat, (x+m, y, z+h/2), (.07, .085, h-2*t), c=.008)
    for k, state in enumerate(states):
        a, b = x+lights[k]+.015, x+lights[k+1]-.015
        if state == "open":
            continue
        for u in (a+.03, b-.03):
            g.block(mat, (u, y-.012, z+h/2), (.045, .05, h-2*t-.02), c=.006)
        for v in (z+t+.03, z+h-t-.03):
            g.block(mat, ((a+b)/2, y-.012, v), (b-a-.09, .05, .045), c=.006)
        glass(g, a+.05, b-.05, z+t+.05, z+h-t-.05, y-.012, state, rng)


def dressing(g, x, z, w, h, sill=True):
    """Cast surround and a tin sill with a drip edge."""
    for s in (-1, 1):
        g.block("flats_concrete", (x+s*(w/2+.045), F-.012, z+h/2), (.09, .06, h+.18), c=.012)
    g.block("flats_concrete", (x, F-.012, z+h+.045), (w, .06, .09), c=.012)
    if sill:
        g.box("flats_galv", (x, F-.02, z+.012), (w+.1, .2, .014))
        g.box("flats_galv", (x, F-.118, z-.012), (w+.1, .012, .05))


def joints(g, band=True):
    """Mastic in the side joints, the floor band and the lifting eyes of the panel."""
    for s in (-1, 1):
        g.box("flats_seal", (s*(W/2-.008), F-.002, H/2), (.016, .012, H))
    if band:
        a = W/2-.015
        for lo, hi in ((-a, a),) if band is True else ((-a, -band), (band, a)):
            g.block("flats_concrete", ((lo+hi)/2, F-.014, .11), (hi-lo, .06, .2), c=.018)


def panel(g, name, label, holes=(), skin="flats_pebble", inner="flats_roomwhite", band=True):
    g.new(name, GROUP, label)
    pierced(g, skin, -W/2, W/2, 0, H, F, B, holes, inner)
    joints(g, band)


def spandrel(g, x, w, top, mat="flats_ochre"):
    """Coloured field under the window with shallow vertical flutes."""
    z0, h = .24, top-.24-.1
    g.block(mat, (x, F-.01, z0+h/2), (w, .05, h), c=.012)
    n = round(w/.16)
    for i in range(1, n):
        g.box("flats_seal", (x-w/2+i*w/n, F-.0365, z0+h/2), (.012, .004, h-.06))



def windows(g):
    size = (0, .95, 1.7, 1.42)
    for name, label, states, tone in (
            ("WallWindow", "Gevel met raam", ("whole", "broken"), "flats_ochre"),
            ("WallWindowTeal", "Gevel met raam, groen", ("broken", "whole"), "flats_teal"),
            ("WallWindowSmashed", "Gevel, ruit kapot", ("broken", "stub"), "flats_ochre"),
            ("WallWindowOpen", "Gevel, raam eruit", None, "flats_teal"),
            ("WallWindowBoarded", "Gevel, raam dichtgetimmerd", ("stub", "gone"), "flats_ochre")):
        rng = Random(name)
        panel(g, name, label, [size])
        x, z, w, h = size
        dressing(g, x, z, w, h)
        spandrel(g, x, w+.18, z, tone)
        if states:
            sash(g, x, z, w, h, .02, states, rng, split=(.14,))
        else:
            for s in (-1, 1):
                g.block("flats_frame", (s*(w/2-.03), .02, z+h/2), (.05, .08, h), c=.006)
            g.block("flats_frame", (-.2, .02, z+.03), (w*.7, .08, .05), c=.006)
        g.block("flats_frame", (x, B+.09, z-.02), (w+.16, .2, .045), c=.01)
        if name == "WallWindowBoarded":
            for i in range(6):
                with g.at((0, F-.055, z+.13+i*.235), (0, rng.uniform(-3, 3), 0)):
                    g.block(rng.choice(("wood", "flats_ply", "silt")), (rng.uniform(-.05, .05), 0, 0),
                            (w+.2+rng.uniform(-.1, .12), .028, .19), c=.004)
                    for s in (-1, 1):
                        g.cyl("wire", (s*.83, -.014, .04), (s*.83, -.022, .04), .009, 6)
            g.collider((x, F-.04, z+h/2), (w, .06, h))
        elif states:
            g.collider((x, .02, z+h/2), (w, .05, h))


def solid_panels(g):
    panel(g, "WallPlain", "Gevel dicht")
    g.block("flats_concrete", (0, F-.01, 1.62), (2.5, .04, .12), c=.012)
    for s in (-1, 1):
        g.cyl("flats_rust", (s*.9, F, 2.72), (s*.9, F-.03, 2.72), .035, 10)

    # The stair column carries a folded relief, the recurring mark of this estate.
    panel(g, "WallStair", "Gevel trappenhuis", [(0, .55, .62, 2.1)], "flats_concrete", "flats_mint")
    for s in (-1, 1):
        for k in range(4):
            x0, x1 = s*(.42+k*.255), s*(.42+(k+1)*.255)
            lo, hi = .24+k*.16, 2.96-k*.16
            mid, d = (x0+x1)/2, .1
            mat = "flats_teal" if k % 2 else "flats_concrete"
            ring = [(x0, lo), (x1, lo+.16), (x1, hi-.16), (x0, hi)]
            ridge = [(mid, F-d, lo+.08), (mid, F-d, hi-.08)]
            a, b, c, e = [(p, F, q) for p, q in ring]
            faces = [[a, ridge[0], ridge[1], e], [ridge[0], b, c, ridge[1]], [a, b, ridge[0]], [e, ridge[1], c],
                     [a, e, c, b]]
            g.convex(mat, faces)
    for i in range(7):
        z = .55+i*.3
        g.block("flats_concrete", (0, F+.07, z), (.62, .13, .05), c=.01)
    rng = Random(8)
    for i in range(7):
        if i not in (1, 4):
            glass(g, -.31, .31, .575+i*.3, .825+i*.3, .03, "whole" if i % 3 else "broken", rng)
    g.collider((0, 0, 1.6), (.62, .08, 2.1))

    panel(g, "WallDoor", "Gevel met deuropening", [(0, .0001, 1.3, 2.35)], "flats_concrete", "flats_mint", band=.74)
    dressing(g, 0, 0, 1.3, 2.35, sill=None)
    g.parts["Flats_WallDoor"]["boxes"] = [b for b in g.parts["Flats_WallDoor"]["boxes"] if b[1][2] > .01]


def balcony_front(g):
    rng = Random(41)
    g.new("WallBalcony", GROUP, "Gevel met balkondeur")
    pierced(g, "flats_pebble", -W/2, W/2, 0, H, F, B, [(-.62, .0001, .98, 2.37), (.55, .95, 1.2, 1.42)], "flats_roomwhite")
    g.parts["Flats_WallBalcony"]["boxes"] = [b for b in g.parts["Flats_WallBalcony"]["boxes"] if b[1][2] > .01]
    joints(g, band=False)
    dressing(g, .55, .95, 1.2, 1.42)
    for s in (-1, 1):
        g.block("flats_concrete", (-.62+s*.535, F-.012, 1.2 if s < 0 else .42), (.09, .06, 2.46 if s < 0 else .84), c=.012)
        g.block("flats_frame", (-.62+s*.46, .02, 1.18), (.06, .09, 2.36), c=.008)
    g.block("flats_concrete", (-.62, F-.012, 2.415), (.98, .06, .09), c=.012)
    g.block("flats_frame", (-.62, .02, 2.33), (.86, .09, .06), c=.008)
    sash(g, .55, .95, 1.2, 1.42, .02, ("broken",), rng, split=())
    g.collider((.55, .02, 1.66), (1.2, .05, 1.42))
    # The door hangs open into the room on its last hinge.
    with g.at((-.62-.42, .1, .03), (0, 2.5, 74)):
        for x in (.04, .8):
            g.block("flats_frame", (x, 0, 1.14), (.09, .045, 2.26), c=.006)
        for z in (.09, .92, 2.2):
            g.block("flats_frame", (.42, 0, z), (.68, .045, .13), c=.006)
        g.box("flats_ply", (.42, 0, .5), (.68, .015, .74))
        glass(g, .09, .75, .98, 2.13, 0, "broken", rng)


def blown(g):
    rng = Random(77)
    g.new("WallBreach", GROUP, "Gevel met gat")
    breach(g, "flats_pebble", rng, -W/2, W/2, 0, H, F, B, ragged(rng, .15, 1.35, 2.2, 2.2, 20, .42), "flats_roomwhite")
    joints(g)
    gravel(g, rng, 34, (-1.1, 1.3, -.9, -.12), (.05, .2))
    g.new("WallCollapsed", GROUP, "Gevel ingestort")
    rng = Random(12)
    left = [(-1.5, 0), (-.3, 0), (-.42, .35), (-.66, .5), (-.6, .88), (-.95, 1.3), (-1.02, 1.75), (-1.22, 1.9), (-1.28, 2.6), (-1.5, 2.72)]
    right = [(1.5, 0), (1.5, 1.42), (1.22, 1.3), (1.12, .92), (.8, .8), (.66, .42), (.3, .3), (.12, 0)]
    for outline in (left, right):
        with g.at((0, 0, 0), (90, 0, 0)):
            g.prism("flats_pebble", outline, OUTER, rng, "flats_break")
    for x, z, dx in ((-.62, .62, 1), (-.95, 1.3, 1), (-1.05, 1.7, 1), (-1.25, 2.2, 1), (1.15, 1.0, -1), (.78, .75, -1), (.4, .34, -1), (1.3, 1.38, -.2)):
        g.bent((x, 0, z), (dx, rng.uniform(-.5, .1), .35), rng.uniform(.35, .95), rng, .009, .5)
    g.block("flats_concrete", (-.92, F-.014, .11), (1.1, .06, .2), c=.018)
    g.collider((-1.18, 0, .65), (.64, OUTER, 1.3))
    g.collider((-1.36, 0, 1.95), (.28, OUTER, 1.3))
    g.collider((.85, 0, .2), (1.3, OUTER, .4))
    g.collider((1.2, 0, .8), (.6, OUTER, .9))
    for _ in range(5):
        g.shard("flats_pebble", (rng.uniform(-.9, 1), rng.uniform(-.9, -.35), .12), (.7, .5), .16, rng, 22)
    gravel(g, rng, 45, (-1.3, 1.35, -1.1, -.1), (.04, .2))


def edges(g):
    g.new("Corner", GROUP, "Hoekpaal")
    g.block("flats_concrete", (0, 0, H/2), (.32, .32, H), c=.03, hit=True)
    for z in (.62, 1.5, 2.38):
        g.box("flats_seal", (0, 0, z), (.324, .324, .014))
    g.new("Plinth", GROUP, "Kelderrand met rooster")
    pierced(g, "flats_concrete", -W/2, W/2, 0, .75, F-.04, B, [(0, .28, .8, .28)])
    for i in range(9):
        g.box("flats_rust", (-.36+i*.09, F+.02, .42), (.014, .014, .3))
    g.box("black", (0, .05, .42), (.8, .02, .28))
    g.collider((0, 0, .42), (.8, .1, .28))
    g.new("Parapet", GROUP, "Dakrand")
    g.block("flats_concrete", (0, 0, .33), (W-.012, OUTER, .66), hit=True)
    g.block("flats_ochre", (0, F-.012, .3), (W-.2, .04, .36), c=.01)
    g.box("flats_galv", (0, 0, .675), (W, .3, .02))
    for s in (-1, 1):
        g.box("flats_galv", (0, s*.15, .65), (W, .012, .07))
    rng = Random(4)
    g.new("ParapetBroken", GROUP, "Dakrand kapot")
    with g.at((0, 0, 0), (90, 0, 0)):
        g.prism("flats_concrete", [(-1.494, 0), (1.494, 0), (1.494, .66), (1.02, .66), (.86, .5), (.62, .47), (.5, .24),
                                   (.08, .19), (-.2, .28), (-.38, .52), (-.7, .58), (-.82, .66), (-1.494, .66)], OUTER, rng, "flats_break")
    for x, z in ((.75, .46), (.42, .22), (0, .18), (-.28, .35)):
        g.bent((x, 0, z), (rng.uniform(-.5, .5), -.2, 1), .5, rng, .009, .3)
    g.box("flats_galv", (1.26, 0, .675), (.47, .3, .02)); g.box("flats_galv", (-1.17, 0, .675), (.64, .3, .02))
    g.collider((-1.1, 0, .33), (.8, OUTER, .66)); g.collider((1.25, 0, .33), (.5, OUTER, .66)); g.collider((.15, 0, .12), (1.7, OUTER, .24))


def balcony(g, rng, front, side=True, broken=False):
    """Slab hangs under z = 0 and projects 1.2 metres."""
    d = 1.2
    y = F-d/2
    if broken:
        with g.at((0, F, -.09)):
            g.prism("flats_screed", [(-1.42, 0), (1.42, 0), (1.42, -1.2), (.7, -1.2), (.52, -.86), (.16, -.74), (-.1, -.42), (-.62, -.36), (-.8, -.55), (-1.42, -.62)],
                    .18, rng, "flats_break")
        for x, yy in ((.45, -.8), (.1, -.65), (-.2, -.4), (-.6, -.38), (-1.0, -.58), (-1.3, -.62)):
            g.bent((x, F+yy, -.09), (rng.uniform(-.2, .2), -1, .05), rng.uniform(.3, .8), rng, .009, .6)
        g.collider((1.0, y, -.09), (.84, d, .18)); g.collider((-.4, F-.2, -.09), (2, .4, .18))
    else:
        g.block("flats_screed", (0, y, -.09), (W-.16, d, .18), hit=True)
    for s in ((1,) if broken else (-1, 1)):
        g.cyl("flats_rust", (s*1.38, F-d+.04, 0), (s*1.38, F-d+.04, 1.05), .024, 8)
        g.cyl("flats_rust", (s*1.38, F-.03, 1.02), (s*1.38, F-d+.04, 1.02), .02, 8)
        if side:
            g.box(front, (s*1.38, y, .52), (.02, d-.12, .74)); g.collider((s*1.38, y, .52), (.05, d, 1.05))


def balconies(g):
    rng = Random(9)
    g.new("Balcony", GROUP, "Balkon"); balcony(g, rng, "flats_teal")
    g.cyl("flats_rust", (-1.38, F-1.16, 1.02), (1.38, F-1.16, 1.02), .022, 8)
    for k in range(18):   # Folded sheet front
        x = -1.36+k*.16
        for a, b, p, q in ((0, .05, 0, .03), (.05, .11, .03, .03), (.11, .16, .03, 0)):
            pts = [(x+a, F-1.19-p, .12), (x+b, F-1.19-q, .12), (x+b, F-1.19-q, .9), (x+a, F-1.19-p, .9)]
            g.face("flats_teal", pts); g.face("flats_teal", [(u, v+.004, w) for u, v, w in pts[::-1]])
    g.collider((0, F-1.18, .52), (2.8, .07, 1.05))
    for s in (-.9, 0, .9):
        g.cyl("flats_rust", (s, F-1.16, 0), (s, F-1.16, 1.02), .018, 6)
    # Forgotten washing line and a flower box.
    g.block("flats_ply", (.55, F-1.0, .12), (.8, .2, .2), c=.01); g.box("flats_earth", (.55, F-1.0, .215), (.74, .15, .02))
    g.new("BalconyBars", GROUP, "Balkon met spijlen"); balcony(g, rng, "flats_ochre", side=False)
    for z in (.1, 1.02):
        g.cyl("flats_rust", (-1.38, F-1.16, z), (1.38, F-1.16, z), .02, 8)
    for i in range(24):
        x = -1.32+i*.115
        if i in (7, 8, 15):
            continue
        with g.at((x, F-1.16, .1), (0, rng.choice((0, 0, 0, 5, -6)), 0)):
            g.box("flats_rust", (0, 0, .46), (.013, .013, .92))
    for s in (-1, 1):
        g.cyl("flats_rust", (s*1.38, F-.03, .1), (s*1.38, F-1.16, .1), .016, 6)
        for k in range(1, 10):
            g.box("flats_rust", (s*1.38, F-k*.115, .56), (.013, .013, .92))
        g.collider((s*1.38, F-.6, .52), (.05, 1.2, 1.05))
    g.collider((0, F-1.16, .52), (2.8, .05, 1.05))
    g.new("BalconyGlazed", GROUP, "Balkon dichtgebouwd"); balcony(g, rng, "flats_ply")
    g.collider((0, F-1.16, 1.35), (2.8, .08, 2.7))
    for i in range(12):
        g.block(("flats_ply", "silt", "wood")[i % 3], (-1.28+i*.233, F-1.17, .53), (.222, .025, .86), c=.004)
    for k, state in enumerate(("whole", "broken", "gone", "whole")):
        sash(g, -1.05+k*.7, .97, .7, 1.6, F-1.15, (state,), rng, split=())
    for s in (-1, 1):
        for yy in (-.32, -.86):
            with g.at((s*1.38, F+yy, 0), (0, 0, 90)):
                sash(g, 0, .97, .54, 1.6, 0, ("broken" if s > 0 else "whole",), rng, split=())
        g.collider((s*1.38, F-.6, 1.8), (.06, 1.2, 1.7))
    g.block("flats_galv", (0, F-.62, 2.62), (2.95, 1.3, .03), c=.005)
    for i in range(15):
        g.box("flats_galv", (-1.4+i*.2, F-.62, 2.645), (.03, 1.3, .022))
    g.new("BalconyBroken", GROUP, "Balkon afgebroken"); balcony(g, rng, "flats_ochre", broken=True)
    g.tube("flats_rust", [(1.38, F-1.16, 1.02), (.75, F-1.2, .94), (.35, F-1.38, .5), (.12, F-1.5, -.3)], .02, 8)


def entrance(g):
    rng = Random(5)
    g.new("Entrance", GROUP, "Portiekingang")
    for s in (-1, 1):
        g.block("flats_concrete", (s*1.36, F-.75, 1.27), (.2, 1.5, 2.54), c=.03, hit=True)
        for k in range(5):
            g.block("flats_teal", (s*1.36, F-.2-k*.28, 1.3), (.24, .14, 1.9), c=.03)
    with g.at((0, F-.85, 2.66), (-3, 0, 0)):
        g.block("flats_concrete", (0, 0, 0), (3.0, 1.95, .2), c=.03, hit=True)
        g.box("flats_roof", (0, 0, .106), (2.9, 1.85, .014))
    g.block("flats_screed", (0, F-.8, -.07), (2.5, 1.6, .18), c=.02, hit=True)
    g.block("flats_screed", (0, F-1.78, -.14), (2.5, .36, .1), c=.02, hit=True)
    g.block("flats_grey", (.95, F-.03, 1.45), (.42, .05, .62), c=.008)
    for i in range(4):
        for j in range(3):
            g.box("black", (.83+j*.12, F-.058, 1.25+i*.12), (.07, .008, .05))
    g.cyl("flats_grey", (0, F-.8, 2.56), (0, F-.8, 2.5), .14, 14); g.lathe("flats_pane", [(.12, 2.42), (.13, 2.5)], 14, center=(0, F-.8))


def build(g):
    solid_panels(g); windows(g); balcony_front(g); blown(g); edges(g); balconies(g); entrance(g)

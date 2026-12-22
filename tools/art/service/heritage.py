"""Older service weapons: blued steel, dark bakelite and oiled wood."""

import alder

# The Field Alder keeps its shape. Its bright varnish becomes oiled walnut.
OILED = {"walnut": "wood", "steel": "blued", "edge": "worn", "black": "black", "brass": "bead"}


def rifle(g):
    """Alder."""
    paint = g.mesh
    g.mesh = lambda mat, *args, **kw: paint(OILED[mat], *args, **kw)
    alder.build(g)
    del g.mesh


def sparrow(g):
    """Sparrow. Plain tube receiver, bakelite frame, straight magazine and strut stock."""
    P = g.panel
    g.part("Sparrow", "root")
    g.tube("blued", [(-9.2, 1.3), (-8.9, 1.75), (-6, 1.75), (-5.8, 1.62), (31, 1.62), (31.6, 1.85), (34.4, 1.85),
                     (34.7, 1.4)], 7, 28)
    g.tube("worn", [(-9.6, .5), (-9.5, .9), (-9.1, 1.0)], 7, 18)
    for x in (-7.8, -7.1, -6.5):
        g.tube("blued", [(x, 1.72), (x + .1, 1.85), (x + .3, 1.85), (x + .4, 1.72)], 7, 28)
    # Bakelite lower frame. The support hand rests ahead of the guard at X 21.
    P("umber", [(-5.6, 5.9), (25.2, 5.9), (25.2, 4.0), (23.8, 3.1), (9, 2.6), (-2.6, 2.6), (-5.6, 3.8)], 3.3, lip=.5)
    for s in (-1, 1):
        P("umber", [(10.2, 5.2), (23.6, 5.2), (22.6, 3.8), (10.6, 3.5)], .22, 1.68 * s, .08)
        for x, z in ((-3.8, 4.8), (8.2, 4.2), (24.2, 4.8)):
            g.pin(x, 1.66 * s, z)
        for i in range(3):
            g.box("void", (12 + i * 5.2, 1.56 * s, 8.2), (1.4, .3, .5), .08, rot=(30 * s, 0, 0))
    g.grip("umber", half=1.4)
    for s in (-1, 1):
        for i in range(4):
            g.box("umber", (-2.0 + i * .55, 1.42 * s, -5.6 + i * 1.5), (2.6, .16, .45), .06, rot=(0, -16, 0))
    # Magazine housing in front of the hand.
    P("blued", [(25.6, 5.8), (31.2, 5.8), (31.0, 1.0), (25.8, 1.0)], 3.3, lip=.25)
    g.box("blued", (28.4, 0, .9), (6.0, 3.6, .5), .14)
    g.rod("blued", (28.4, -1.5, 3.4), (28.4, -2.1, 3.4), .8, 14)
    g.box("black", (28.4, 1.6, 7.5), (4.6, .5, 1.3), .1, rot=(-12, 0, 0))
    g.part("Sparrow", "bolt")
    g.box("worn", (14.6, -1.62, 7.5), (13, .12, .55), .04)
    g.rod("blued", (9.4, -1.5, 7.5), (9.4, -3.2, 7.9), .4, 12)
    g.oval("blued", (9.4, -3.3, 7.95), (.55, .4, .55), 12, 7)
    g.part("Sparrow", "root")
    # Barrel, resting bar, hooded post.
    g.tube("blued", [(34.4, 1.15), (40, 1.05), (52, .9)], 7, 24)
    P("umber", [(35, 5.9), (50, 6.2), (50, 5.4), (48.8, 4.9), (36, 4.6)], .9, lip=.12)
    g.tube("blued", [(52, 1.0), (52.2, 1.2), (55.4, 1.2), (56, 1.0)], 7, 20)
    g.rod("void", (55.9, 0, 7), (56.02, 0, 7), .5, 14)
    P("blued", [(50.4, 7.6), (53.8, 7.6), (53, 11), (51.4, 11)], 1.2, lip=.14)
    g.rim("blued", 51.2, 53.4, 12, 1.12, .92, 20)
    g.rod("black", (52.3, 0, 10.8), (52.3, 0, 12), .18, 8, .1)
    # Rear notch with folding leaf.
    P("blued", [(-1.8, 8.3), (5.4, 8.3), (4.2, 10.4), (-.6, 10.4)], 1.7, lip=.18)
    for s in (-1, 1):
        g.box("black", (.4, .62 * s, 11.1), (.5, .8, 1.8), .08)
        P("blued", [(-.4, 10.2), (3.6, 10.2), (2.6, 11.5), (-.2, 11.7)], .24, .98 * s, .05)
    g.box("black", (.4, 0, 10.6), (.5, 1.4, .8), .08)
    # Under-folding strut stock, open.
    for s in (-1, 1):
        g.sweep_side("blued", [(-4.4, 4.4), (-10, 4.9), (-25.6, 4.0)], 2.0 * s, .42, 1.0)
        g.rod("blued", (-4.4, 1.6 * s, 4.4), (-4.4, 2.4 * s, 4.4), 1.05, 16)
    P("blued", [(-26.6, 7.4), (-25.7, 7.6), (-25.1, 5.6), (-25.1, 2.0), (-25.7, -3.2), (-26.6, -3.0)], 4.2, lip=.2)
    g.guard("blued", 1.8, 7.6, -1.1, 2.7)
    g.trigger("Sparrow")
    g.part("Sparrow", "magazine")
    g.box("blued", (28.4, 0, -7.4), (4.6, 2.3, 17.6), .22)
    for s in (-1, 1):
        g.box("worn", (28.4, 1.14 * s, -8), (1.2, .14, 14.6), .05)
    g.box("black", (28.4, 0, -16.3), (5.0, 2.7, .5), .14)
    g.part("Sparrow", "root")

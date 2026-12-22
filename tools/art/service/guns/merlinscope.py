"""Rifle scope for Merlin: low rings on the rail, three big turrets, wide objective. A separate static mesh."""

from math import cos, radians, sin

from solid import ring

NAME = "MerlinScope"
STATIC = True
AXIS = 12.7
SIGHT = AXIS


def build(g):
    at = (0, 0, AXIS)
    # One continuous body from the eyepiece to the objective.
    body = g.lathe([(-.1, 2.12), (0, 2.25), (1.6, 2.25), (1.75, 2.18), (4.9, 2.18), (5.0, 2.25), (5.5, 2.25), (5.6, 2.12), (6.4, 1.95), (8.2, 1.52),
                    (18.6, 1.52), (19.2, 1.6), (24.6, 2.75), (25.2, 2.82), (31.6, 2.82), (31.8, 2.92), (32.4, 2.92), (32.5, 2.85)], at, 48)
    g.cut(body, g.lathe([(-1, 1.92), (.9, 1.72)], at, 40), g.lathe([(29.8, 2.5), (33, 2.62)], at, 40))
    g.add(body, "black", bevel=.05)
    g.add(g.lathe([(.55, .0), (.6, .9), (.75, 1.78), (.95, 1.78)], at, 36), "glass", bevel=0)
    g.add(g.lathe([(29.7, 2.52), (29.9, 2.52), (30.15, 1.4), (30.25, 0)], at, 40), "glass", bevel=0)
    # Zoom ring with a small lever.
    zoom = g.lathe([(5.7, 2.2), (6.9, 2.2)], at, 48)
    g.cut(zoom, *[g.box((6.3, 2.2 * a, AXIS + 2.2 * b), (1.5, .12, .12)) for a, b in ring(30, 1)])
    g.add(zoom, "black", bevel=.04)
    g.add(g.plate([(6.0, AXIS + 2.0), (6.0, AXIS + 2.65, .2), (6.6, AXIS + 2.65, .2), (6.6, AXIS + 2.0)], .5), "black", bevel=.1)
    # Turret block and the three turrets.
    block = g.box((12.3, 0, AXIS), (4.2, 3.5, 3.6))
    g.meet(block, g.lathe([(9.6, 1.6), (10.4, 2.35), (14.2, 2.35), (15.0, 1.6)], at, 48))
    g.add(block, "black", bevel=.25, segments=4)
    knobs = (((12.3, 0, AXIS + 1.6), (0, -90, 0), 1.75), ((12.3, -1.6, AXIS), (0, 0, -90), 1.5), ((12.3, 1.6, AXIS), (0, 0, 90), 1.5))
    for place, turn, r in knobs:
        g.add(g.lathe([(-.1, 1.15), (.35, 1.15), (.4, r * .82), (.95, r * .82), (1.0, r * .7)], place, 32, turn), "black", bevel=.03)
        cap = g.extrude([(r * cos(radians(a)), r * sin(radians(a)), .28) for a in range(0, 360, 45)], 1.0, 2.1, "x")
        g.cut(cap, *[g.lathe([(1.0, .32), (2.3, .32)], (0, r * 1.02 * cos(radians(a + 22.5)), r * 1.02 * sin(radians(a + 22.5))), 14) for a in range(0, 360, 45)])
        g.add(g.move(cap, place, turn), "black", bevel=.09)
        for i in range(24):
            # Index marks around the skirt.
            a = radians(i * 15)
            mark = g.box((.66, r * .82 * cos(a), r * .82 * sin(a)), (.36 if i % 4 == 0 else .2, .05, .05))
            g.add(g.move(mark, place, turn), "white", bevel=0)
    # Two split rings, clamped on the rail.
    for x in (8.6, 17.0):
        band = g.lathe([(x - 1.05, 1.95), (x + 1.05, 1.95)], at, 40)
        foot = g.extrude([(-1.35, 9.35, .1), (1.35, 9.35, .1), (1.35, 10.2, .2), (.95, 10.9, .5), (.95, 11.8), (-.95, 11.8), (-.95, 10.9, .5), (-1.35, 10.2, .2)],
                         x - 1.05, x + 1.05, "x")
        g.join(band, foot, g.box((x, 0, AXIS), (2.1, 4.8, 1.1)))
        g.cut(band, g.box((x, 2.4, AXIS), (3, 1.2, .1)), g.box((x, -2.4, AXIS), (3, 1.2, .1)))
        g.add(band, "black", bevel=.09, segments=3)
        claw = g.extrude([(-1.55, 8.55, .1), (-1.0, 8.75), (-1.0, 9.5), (1.0, 9.5), (1.0, 8.75), (1.55, 8.55, .1), (1.6, 9.9, .2), (-1.6, 9.9, .2)], x - .9, x + .9, "x")
        g.add(claw, "black", bevel=.08)
        g.add(g.lathe([(0, .5), (.45, .5), (.5, .42)], (x, 1.5, 9.25), 6, (0, 0, 90)), "worn", bevel=.03)
        for dx in (-.55, .55):
            for s in (-1, 1):
                g.add(g.lathe([(0, .22), (.1, .22), (.12, .1), (-.02, .09)], (x + dx, 2.15 * s, AXIS + .54), 14, (0, -90, 0)), "worn", bevel=0)

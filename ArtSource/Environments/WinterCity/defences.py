"""Anti-tank obstacles and barricades. Shapes are generic, sizes our own."""
from math import cos, radians, sin
from random import Random

import masonry as m
import snow


def angle_beam(g, a, b, up, w=.16, t=.018, mat="iron"):
    """Steel angle between two points: two flanges along the edges of `up` and its normal."""
    from geometry import cross, sub, unit
    d = unit(sub(b, a))
    p = unit(cross(d, up))
    q = cross(p, d)
    for u, v in ((p, q), (q, p)):
        pts = []
        for e in (a, b):
            for i, j in ((0, 0), (w, 0), (w, t), (0, t)):
                pts.append(tuple(e[k]+u[k]*i+v[k]*j for k in range(3)))
        g.closed([(mat, [pts[i] for i in f]) for f in
                  ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))])


def hedgehog(g):
    from geometry import cross
    r3 = 3**-.5
    # Three beams at right angles, stood on their three lowest ends.
    lean = 35.2644
    c, s = cos(radians(lean)), sin(radians(lean))
    half = 1.05
    for k in range(3):
        a = radians(120*k+15)
        d = (c*cos(a), c*sin(a), s)
        mid = (-.09*sin(a), .09*cos(a), half*s+.02)
        lo, hi = [tuple(mid[i]+e*half*d[i] for i in range(3)) for e in (-1, 1)]
        side = (-sin(a), cos(a), 0)
        up = cross(d, side)
        angle_beam(g, lo, hi, side, .17, .02)
        angle_beam(g, lo, hi, tuple(-i for i in side), .17, .02)
        # Snow lies on the high side of every beam.
        def place(x, y, z, mid=mid, d=d, side=side):
            return tuple(mid[i]+d[i]*x+side[i]*y for i in range(2))+(mid[2]+d[2]*x+z,)
        snow.cap(g, place, -.2, half*.93, -.1, .1, .17, .05, k, over=0)
    # Gusset plates and rivets hold the crossing.
    m.chunk(g, "rusty", (0, 0, half*s+.06), (.52, .52, .025), (18, 12, 40))
    m.chunk(g, "rusty", (.04, 0, half*s+.02), (.46, .025, .46), (4, 28, 65))
    m.chunk(g, "rusty", (0, .05, half*s), (.025, .44, .46), (20, 8, 20))
    for i in range(8):
        a = i*.785
        g.ball("iron", (.19*cos(a), .19*sin(a), half*s+.09+.05*sin(a+1)), (.022, .022, .018), 6)
    snow.heap(g, (.1, 0, 0), .95, .85, .16, 5, rings=6, segments=26)
    g.collider((0, 0, .6), (1.15, 1.15, 1.2), 20)


def block(g):
    """Cast concrete pyramid with a lifting eye, chipped by fire."""
    r = Random(7)
    b, t, h = .72, .3, 1.15
    lo = [(-b, -b), (b, -b), (b, b), (-b, b)]
    g.box("concrete", (0, 0, .1), (1.56, 1.56, .2))
    rows = [(b, .2), (t, h-.06), (t-.06, h)]
    ring = lambda q, z: [(x/b*q, y/b*q, z) for x, y in lo]
    faces = [("concrete", ring(*rows[0])[::-1]), ("concrete", ring(*rows[-1]))]
    for a, c in zip(rows, rows[1:]):
        p, q = ring(*a), ring(*c)
        for k in range(4):
            faces.append(("concrete", (p[k], p[(k+1) % 4], q[(k+1) % 4], q[k])))
    g.closed(faces)
    for i in range(9):
        a = r.choice((0, 90, 180, 270))
        z, u = r.uniform(.3, 1), r.uniform(-.35, .35)
        d = b-(z-.2)*.472+.004
        x, y = cos(radians(a))*d-sin(radians(a))*u, sin(radians(a))*d+cos(radians(a))*u
        m.chunk(g, "curb", (x, y, z), (.03, r.uniform(.06, .19), r.uniform(.05, .14)), (r.uniform(0, 90), 22, a))
    g.tube("rusty", [(-.09, 0, h-.02), (-.08, 0, h+.11), (0, 0, h+.16), (.08, 0, h+.11), (.09, 0, h-.02)], .016, 6)
    place = lambda x, d, z: (x, d, z)
    snow.cap(g, place, -.25, .25, -.24, .24, h, .1, 3, over=0)
    for s in (-1, 1):
        snow.cap(g, place, -.77, .77, s*.74-.045, s*.74+.045, .2, .07, 5+s, over=0)
    snow.heap(g, (.1, -.05, 0), 1.45, 1.35, .3, 6, rings=8, segments=40, ragged=.12)
    g.collider((0, 0, .3), (1.5, 1.5, .6))
    g.collider((0, 0, .86), (.95, .95, .58))


def barricade(g):
    """Street barricade of rails, doors, paving stones and furniture."""
    r = Random(17)
    m.pile(g, (0, 0, 0), 2.7, .95, .7, 19, 90, 2, 0, .45, "curb", 0)
    for i in range(3):
        x = -1.7+i*1.65
        m.chunk(g, "wood_dark", (x, .28, .82), (.17, 1.9, .17), (52, 0, r.uniform(-8, 8)))
        m.chunk(g, "wood_dark", (x+.15, .1, .75), (.15, 1.8, .15), (128, 0, r.uniform(-8, 8)))
    for z, tilt in ((.62, 2), (1.0, -3), (1.34, 2)):
        m.chunk(g, "silt", (0, -.42+z*.12, z), (4.9, .06, .27), (-14, tilt, r.uniform(-2, 2)))
    # A room door and a table top were dragged in front.
    m.chunk(g, "enamel_green", (-1.45, -.62, .92), (.92, .06, 1.95), (-16, 7, 4))
    for z in (.5, 1.25):
        m.chunk(g, "enamel_green", (-1.45, -.665+(z-.92)*.29, z), (.62, .03, .56), (-16, 7, 4))
    m.chunk(g, "brass", (-1.1, -.71, .93), (.05, .06, .16), (-16, 7, 4))
    m.chunk(g, "wood_dark", (1.25, -.55, .75), (1.5, .06, .95), (-20, -5, -6))
    for i in range(2):
        z = .3+i*.55
        g.cyl("rusty", (-2.6, -.1-i*.1, z+.75), (2.7, .1, z+.42), .05, 8)
    for x in (-.4, .15, 2.0):
        for k in range(4):
            m.chunk(g, "curb", (x+r.uniform(-.06, .06), -.95, .09+k*.17), (.34, .26, .16), (0, 0, r.uniform(-15, 15)))
    place = lambda x, d, z: (x, d, z)
    snow.cap(g, place, -2.2, 2.3, -.33, -.16, 1.47, .08, 3, over=0)
    snow.dusting(g, lambda x, y: .72-.55*(x/2.7)**2-.5*y*y, -2.4, 2.4, -.8, .85, .5, .1, 4)
    g.collider((0, -.1, .7), (4.7, .95, 1.4))

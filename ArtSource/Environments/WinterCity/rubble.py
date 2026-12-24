"""Heaps of masonry, fallen floors and other cover left by the shelling."""
from math import cos, radians, sin
from random import Random

import masonry as m
import snow


def small(g):
    m.pile(g, (0, 0, 0), 1.7, 1.3, .55, 101, 60, 3, 1, .5, "render_ochre", 1)
    m.pile_blocks(g, (0, 0, 0), 1.7, 1.3, .55, 2)


def medium(g):
    m.pile(g, (0, 0, 0), 3, 2.2, 1.25, 107, 130, 8, 5, .52, "render_grey", 3)
    m.pile_blocks(g, (0, 0, 0), 3, 2.2, 1.25, 3)


def large(g):
    m.pile(g, (0, 0, 0), 5.4, 4, 2.5, 113, 300, 17, 11, .55, "render_rose", 7)
    m.pile_blocks(g, (0, 0, 0), 5.4, 4, 2.5, 5)


def floor_slab(g):
    """A concrete floor that slid down and came to rest on rubble. You can walk up it."""
    r = Random(121)
    w, long, t, a = 4.2, 6, .26, radians(21)
    def put(x, s, h):
        return x, -2.7+s*cos(a)-h*sin(a), .02+s*sin(a)+h*cos(a)
    n = 24
    lines = []
    for i in range(n+1):
        x = -w/2+w*i/n
        lines.append((x, .15+.28*abs(snow.bump(x*2.2, 1, 5)), long-.5-.75*abs(snow.bump(x*1.7, 4, 8))-.2*r.random()))
    faces = []
    for (x, s0, s1), (u, q0, q1) in zip(lines, lines[1:]):
        faces += [("concrete", (put(x, s0, t), put(u, q0, t), put(u, q1, t), put(x, s1, t))),
                  ("concrete", (put(x, s1, 0), put(u, q1, 0), put(u, q0, 0), put(x, s0, 0))),
                  ("concrete", (put(x, s0, 0), put(u, q0, 0), put(u, q0, t), put(x, s0, t))),
                  ("concrete", (put(u, q1, 0), put(x, s1, 0), put(x, s1, t), put(u, q1, t)))]
    for (x, s0, s1), flip in ((lines[0], 1), (lines[-1], -1)):
        faces.append(("concrete", (put(x, s1, 0), put(x, s0, 0), put(x, s0, t), put(x, s1, t))[::flip]))
    g.closed(faces)
    for x, _, s1 in lines[1:-1:2]:
        p = put(x, s1-.1, .13)
        q = r.uniform(.35, .95)
        side = r.uniform(-.25, .25)
        g.tube("rusty", [p, (p[0]+side*.3, p[1]+q*.5, p[2]+q*.17), (p[0]+side, p[1]+q, p[2]+q*r.uniform(-.35, .2))], .012, 5)
    # The slab still carries a few floor tiles and a strip of wall at its foot.
    for i in range(9):
        for j in range(12):
            if snow.rough(i*.5, j*.5, 9) > .08:
                x, s = -1.6+i*.4, .8+j*.38
                q = [put(x+c*.19, s+d*.18, t+h) for h in (0, .016) for c, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                g.closed([("tile_dark" if (i+j) % 2 else "enamel_white", [q[k] for k in f]) for f in
                          ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))])
    top = lambda x, y: .02+(y+2.7)*sin(a)/cos(a)+t/cos(a)
    snow.dusting(g, top, -w/2+.1, w/2-.1, -2.2, 2.0, .5, .06, 14)
    for i in range(8):
        s = .35+i*.68
        c = put(0, s, t/2)
        g.collider((0, c[1], c[2]-.06), (w-.2, .72, .36))
    m.pile(g, (.2, 1.75, 0), 2.3, 1.35, 1.75, 123, 120, 5, 4, .5, "render_grey", 3)
    m.pile_blocks(g, (.2, 1.9, 0), 2.1, 1.1, 1.5, 3)
    m.pile(g, (-1.9, -1.7, 0), 1.0, .9, .4, 125, 30, 1, 1, .5, "render_grey", 0)


def beams(g):
    """Charred roof timber, tumbled on top of each other."""
    r = Random(131)
    m.pile(g, (0, 0, 0), 2.1, 1.5, .5, 133, 50, 1, 0, .5, "chalk", 0)
    for i in range(15):
        long = r.uniform(2, 3.9)
        x, y, yaw = r.uniform(-.7, .7), r.uniform(-.6, .6), r.gauss(0, 34)
        z, pitch = .38+i*.05, r.uniform(-19, 19)
        mat = r.choice(("charred", "charred", "wood_dark"))
        m.chunk(g, mat, (x, y, z), (long, .17, .21), (r.uniform(-15, 15), pitch, yaw))
        if abs(pitch) < 14:
            c, s = cos(radians(yaw)), sin(radians(yaw))
            slope = sin(radians(-pitch))
            place = lambda u, d, h, x=x, y=y, c=c, s=s, slope=slope: (x+u*c-d*s, y+u*s+d*c, h+u*slope)
            snow.cap(g, place, -long*.42, long*r.uniform(.1, .42), -.08, .08, z+.105, .05, i, over=0)
    for _ in range(12):
        m.chunk(g, "boards", (r.uniform(-1.9, 1.9), r.uniform(-1.2, 1.2), r.uniform(.3, .6)),
                (r.uniform(.7, 1.6), .16, .03), (r.uniform(-20, 20), r.uniform(-20, 20), r.uniform(0, 180)))
    g.collider((0, 0, .42), (3, 1.5, .84))


def crater(g):
    """Shell hole with a raised rim. It lies on the street, so the middle is filled with ice."""
    r = Random(141)
    def ground(x, y):
        q = (x*x+y*y)**.5*(1+.13*snow.rough(x*.9, y*.9, 6))/2.5
        rim = .46*2.718**(-((q-.72)/.2)**2)
        return rim+(.03 if q < .6 else 0)-(.08 if q > 1.12 else 0)+.05*snow.rough(x*3, y*3, 8)*min(1, max(0, 1.2-q)*4)
    n, s = 46, 6.4/46
    for i in range(n):
        for j in range(n):
            q = [(-3.2+(i+a)*s, -3.2+(j+b)*s) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            z = [ground(*p) for p in q]
            if max(z) > -.05:
                g.face("gravel", [(*p, h) for p, h in zip(q, z)])
    pts = [(1.42*(1+.1*snow.bump(k, 1, 3))*cos(k*.2618), 1.42*(1+.1*snow.bump(k, 1, 3))*sin(k*.2618), .085) for k in range(24)]
    for a, b in zip(pts, pts[1:]+pts[:1]):
        g.face("ice", [(0, 0, .085), a, b])
    snow.dusting(g, ground, -3, 3, -3, 3, .56, .06, 9)
    for _ in range(70):
        a, q = r.uniform(0, 6.283), r.gauss(2, .5)
        x, y = q*cos(a), q*sin(a)
        m.chunk(g, r.choice(("curb", "brick_red", "cement", "curb")), (x, y, max(0, ground(x, y))+.03),
                (r.uniform(.12, .24), .16, .11), (r.gauss(0, 25), r.gauss(0, 25), r.uniform(0, 180)))
    for k in range(10):
        a = k*.6283
        g.collider((1.85*cos(a), 1.85*sin(a), .19), (.85, 1.2, .38), a*57.2958)

"""Loose pieces of ruined street wall, to close gaps and give cover."""
from random import Random

import masonry as m
import snow


def broken(g):
    r = Random(11)
    f = m.Face(g)
    top = lambda x: 2.75-.23*(x+3)+.75*snow.bump(x*.9, 1, 4)-1.1*max(0, x-1.3)
    p = m.Panel(f, 6, 3.6, .36, top, holes=[(-1.1, 1.5, .34)], seed=11)
    p.plaster("render_ochre", .42)
    p.plaster("paper_green", .3, back=True, z0=.24)
    p.band("stone", 0, .48, .07, crown="curb")
    p.snowline()
    p.collide()
    m.pile(g, (2.1, .1, 0), 1.7, 1.25, .62, 5, 46, 2, 1, .5, "render_ochre", 1)
    m.pile(g, (-1.6, -.75, 0), 1.15, .6, .24, 9, 24, 1, 0, .5, "render_ochre", 0)
    snow.drift(g, f.point, -3, -.2, .75, .4, 3)


def windowed(g):
    r = Random(23)
    f = m.Face(g)
    opens = [(-1.68, .96, 1.2, 1.8), (1.2, .96, 1.2, 1.8)]
    top = lambda x: 3.95-.55*max(0, x-.4)**1.35+.5*snow.bump(x*1.1, 2, 8)
    p = m.Panel(f, 6.24, 4.2, .36, top, opens, seed=23)
    p.plaster("render_rose", .36)
    p.plaster("paper_blue", .3, back=True, z0=.24)
    p.soot(1.1)
    p.band("stone", 0, .6, .08, crown="curb")
    for i, (x, z, w, h) in enumerate(opens):
        m.window(p, x, z, w, h, r, "broken")
    p.snowline()
    p.collide()
    m.pile(g, (2.3, -.5, 0), 1.7, 1.2, .55, 15, 44, 3, 1, .5, "render_rose", 0)
    snow.drift(g, f.point, -3.1, .9, .7, .36, 13)


def corner(g):
    r = Random(37)
    a = m.Face(g, (0, -1.8), (1, 0))
    b = m.Face(g, (2.4, 0), (0, 1))
    pa = m.Panel(a, 4.8, 4.2, .36, lambda x: 1.1+.95*(x+2.4)*.72+.5*snow.bump(x*1.3, 3, 2),
                 [(.6, .96, 1.2, 1.8)], seed=37)
    pb = m.Panel(m.Face(g, (2.4, .18), (0, 1)), 3.24, 4.2, .36, lambda x: 4-1.05*(x+1.62)+.4*snow.bump(x*1.5, 3, 5), seed=39)
    for p, paper in ((pa, "paper_rose"), (pb, "paper_rose")):
        p.plaster("render_grey", .38)
        p.plaster(paper, .3, back=True, z0=.24)
        p.band("stone", 0, .6, .08, crown="curb")
    m.quoins(g, 2.4, -1.8, 1, -1, [(pa, 2.2), (pb, -1.5)], 0, .72)
    g.box("stone", (2.17, -1.57, .3), (.66, .66, .6))
    g.box("curb", (2.17, -1.57, .63), (.72, .72, .06))
    m.window(pa, .6, .96, 1.2, 1.8, r, "frame")
    for p in (pa, pb):
        p.snowline()
        p.collide()
    m.pile(g, (.4, .2, 0), 1.9, 1.6, .7, 25, 50, 3, 2, .5, "render_grey", 1)
    m.pile(g, (-2.2, -1.9, 0), 1.1, .9, .35, 27, 26, 1, 0, .5, "render_grey", 0)

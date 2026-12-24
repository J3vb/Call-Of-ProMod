"""Collapsed concrete in several sizes, meant to be combined."""
from math import atan2, cos, degrees, exp, hypot, pi, sin, tau
from random import Random

from core import gravel, pierced

GROUP = "Rubble"


def mound(g, rng, rx, ry, h, n=22, m=9):
    """Dusty core so the lumps never float."""
    ph = [rng.uniform(0, tau) for _ in range(4)]
    def height(x, y):
        r = min(1, hypot(x/rx, y/ry)); a = atan2(y, x)
        return max(0, h*(.5+.5*cos(pi*r))*(1+.22*sin(2*a+ph[0])*r+.14*sin(5*a+ph[1])*r)+.06*h*sin(x*3+ph[2])*cos(y*4+ph[3])*(1-r))
    def p(i, j): a = tau*i/n; r = j/m; x, y = rx*r*cos(a), ry*r*sin(a); return x, y, height(x, y) if j < m else -.04
    for j in range(m):
        for i in range(n): g.face("flats_dust", [p(i, j), p(i, j+1), p(i+1, j+1)]+([p(i+1, j)] if j else []))
    return height


def pile(g, name, label, rx, ry, h, big, small, seed, slabs=("flats_pebble", "flats_concrete", "flats_screed", "flats_mint", "flats_blue")):
    rng = Random(seed); g.new(name, GROUP, label); top = mound(g, rng, rx, ry, h)
    def spot(k=1): a, r = rng.uniform(0, tau), rng.random()**.5*k; return rx*r*cos(a), ry*r*sin(a)
    for i in range(big):
        x, y = spot(.86); s = rng.uniform(.5, 1.15)*min(1.0, .5+h*.6)
        g.shard(rng.choice(slabs), (x, y, top(x, y)+s*.04), (s*1.25, s*.85), rng.uniform(.1, .2), rng, 34)
    for i in range(small):
        x, y = spot(1.08); s = rng.uniform(.08, .3); g.chunk(rng.choice(("flats_break", "flats_screed", "flats_break", "brick", "flats_brickred")), (x, y, top(x, y)+s*.12), (s*1.4, s, s*.8), rng, 9)
    for i in range(round(big*.4)+2):
        x, y = spot(.8); g.bent((x, y, top(x, y)), (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(.5, 1.4)), rng.uniform(.5, 1.2), rng, .009, .45)
    for i in range(max(1, big//9)):
        x, y = spot(.7)
        with g.at((x, y, top(x, y)+.08), (rng.uniform(-20, 20), rng.uniform(-25, 25), rng.uniform(0, 180))): g.block(rng.choice(("wood", "silt")), (0, 0, 0), (rng.uniform(1, 1.9), .1, .07), c=.006)
    steps = max(1, round(h/.3))
    for k in range(steps):
        z0, z1 = h*k/steps, h*(k+1)/steps
        r = [q/40 for q in range(41) if .5+.5*cos(pi*q/40) >= (k+.55)/steps]; f = max(r) if r else .1
        g.collider((0, 0, (z0+z1)/2), (2*rx*f*.86, 2*ry*f*.86, z1-z0));
    return rng, top


def build(g):
    g.mat("flats_dust", "#8c8575", "earth", 1.8)
    pile(g, "RubbleSmall", "Puin klein", .9, .7, .28, 8, 70, 60); pile(g, "RubbleMedium", "Puin middel", 1.8, 1.4, .75, 34, 170, 61)
    pile(g, "RubbleLarge", "Puinberg", 3.2, 2.6, 1.7, 105, 420, 62); pile(g, "RubbleLong", "Puinrand 4 m", 2.1, .8, .55, 26, 150, 63)
    rng = Random(64)
    g.new("SlabLeaning", GROUP, "Schuin gevallen vloer")
    n, L = 14, 4.2; ang = 27
    with g.at((0, 0, .06), (ang, 0, 0)):
        g.prism("flats_lino", [(-1.5, 0), (-1.5, L-.4), (-1.0, L-.1), (-.6, L-.5), (-.1, L-.2), (.4, L), (.8, L-.6), (1.5, L-.3), (1.5, .2), (.9, 0), (.4, .22), (-.3, .05)], .2, rng, "flats_break")
        for x in (-1.2, -.7, 0, .5, 1.1): g.bent((x, L-.35, 0), (rng.uniform(-.2, .2), 1, .1), rng.uniform(.4, .9), rng, .01, .4)
    for i in range(n): y = (i+.5)*(L-.35)/n; g.collider((0, y*cos(ang*pi/180), .06+y*sin(ang*pi/180)), (3, (L-.35)/n*cos(ang*pi/180)+.01, .26))
    g.new("PanelFallen", GROUP, "Omgevallen gevelplaat")
    with g.at((0, .05, .15), (-88.5, 1.2, 12)):
        pierced(g, "flats_pebble", -1.5, 1.5, 0, 3, -.1, .1, [(0, .95, 1.7, 1.42)], "flats_roomwhite"); g.block("flats_ochre", (0, -.11, .55), (1.88, .05, .6), c=.012)
        for s in (-1, 1): g.block("flats_frame", (s*.82, 0, 1.66), (.06, .09, 1.42), c=.008); g.block("flats_frame", (0, 0, 1.66+s*.68), (1.58, .09, .06), c=.008)
    g.parts["Flats_PanelFallen"]["boxes"].clear(); g.collider((.25, 1.5, .2), (3.0, 3.0, .3), 12)
    gravel(g, rng, 30, (-1.6, 1.8, -.4, 3.2), (.05, .18))
    g.new("StairFallen", GROUP, "Trapdeel gevallen")
    with g.at((0, 0, .1), (0, 9, 20)):
        for i in range(7): g.block("flats_screed", (0, -.84+i*.28, .1+i*.1875), (1.3, .29, .2), c=.012)
        g.hull("flats_concrete", [(s*.62, y, z) for s in (-1, 1) for y, z in ((-1.0, -.1), (-1.0, .1), (1.0, 1.05), (1.0, 1.25))])
        for i in range(5): g.bent((-.5+i*.25, .98, 1.2), (0, 1, .3), .6, rng, .01, .4)
        for i in range(7): g.collider((0, -.84+i*.28, .1+i*.1875-.1*(i > 0)), (1.3, .3, .3))
    for x, y, z, k in ((-.55, .62, .3, .75), (.05, .75, .34, .8), (-.25, .2, .18, .6), (.35, 1.0, .25, .6), (-.7, 1.0, .2, .55), (.1, .55, .62, .55)): g.chunk(rng.choice(("flats_break", "flats_screed")), (x, y, z), (k, k*.9, k*.9), rng, 22)
    gravel(g, rng, 50, (-1.2, 1.2, -1.3, 1.5), (.06, .26)); g.collider((-.2, .7, .3), (1.2, 1.0, .6))
    g.new("ColumnBroken", GROUP, "Gebroken kolom")
    g.block("flats_concrete", (0, 0, .5), (.4, .4, 1.0), c=.02)
    for _ in range(5): g.chunk("flats_break", (rng.uniform(-.1, .1), rng.uniform(-.1, .1), 1.05+rng.uniform(0, .18)), (.3, .28, .34), rng, 10)
    for x in (-.14, .14):
        for y in (-.14, .14): g.bent((x, y, .98), (rng.uniform(-.5, .5), rng.uniform(-.5, .5), 1.2), rng.uniform(.6, 1.1), rng, .012, .35)
    gravel(g, rng, 22, (-.7, .7, -.7, .7), (.06, .22)); g.collider((0, 0, .6), (.4, .4, 1.2))
    g.new("RebarTangle", GROUP, "Kluwen betonijzer")
    for _ in range(26): a = rng.uniform(0, tau); g.bent((rng.uniform(-.5, .5), rng.uniform(-.4, .4), rng.uniform(.02, .35)), (cos(a), sin(a), rng.uniform(.1, .9)), rng.uniform(.7, 1.6), rng, .009, .5)
    for _ in range(5): g.chunk("flats_break", (rng.uniform(-.5, .5), rng.uniform(-.4, .4), .1), (.3, .24, .22), rng, 9)
    g.new("DebrisScatter", GROUP, "Los gruis"); gravel(g, rng, 110, (-1.4, 1.4, -1.2, 1.2), (.03, .17), ("flats_break", "flats_screed", "flats_brickred", "flats_break"))
    for _ in range(6): g.shard(rng.choice(("flats_mint", "flats_bathtile", "flats_pebble")), (rng.uniform(-1.2, 1.2), rng.uniform(-1, 1), .03), (.35, .25), .05, rng, 6)
    g.new("BlockChunk", GROUP, "Groot betonbrok"); g.chunk("flats_break", (0, 0, .42), (1.8, 1.35, 1.05), rng, 15); g.chunk("flats_screed", (-.5, .25, .55), (1.0, .9, .95), rng, 13); g.chunk("flats_break", (.55, -.35, .22), (.9, .7, .6), rng, 20)
    g.shard("flats_pebble", (.15, -.05, .93), (1.25, .95), .18, rng, 5)
    for i in range(5): g.bent((.6, -.3+i*.13, .93), (1, 0, .3), .55, rng, .01, .4)
    g.collider((0, 0, .5), (1.4, 1.05, 1.05)); gravel(g, rng, 14, (-1, 1, -.9, .9), (.06, .2))

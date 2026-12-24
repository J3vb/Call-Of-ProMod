"""Flat roof of the block. Pivot at roof level."""
from math import cos, sin, tau
from random import Random

from core import gravel, pierced
from interior import deck

GROUP = "Roof"


def build(g):
    rng = Random(8)
    g.new("RoofSlab", GROUP, "Dakvlak")
    deck(g, -1.5, 1.5, -1.5, 1.5, 0, "flats_roof")
    for x in (-.5, .5): g.box("flats_seal", (x, 0, .003), (.05, 3, .008))
    g.new("RoofHouse", GROUP, "Dakuitgang")
    w, d, h, t = 3.0, 5.0, 2.5, .2   # Covers the well and the last landing of Stairs
    with g.at((0, -d/2+t/2, 0)):
        pierced(g, "flats_concrete", -w/2, w/2, 0, h, -t/2, t/2, [(-.4, .0001, 1.1, 2.1)], "flats_mint")
    with g.at((0, d/2-t/2, 0)): pierced(g, "flats_mint", -w/2, w/2, 0, h, -t/2, t/2, [], "flats_concrete")
    for s in (-1, 1):
        with g.at((s*(w/2-t/2), 0, 0), (0, 0, s*90)): pierced(g, "flats_concrete", -d/2+t, d/2-t, 0, h, -t/2, t/2, [], "flats_mint")
    b = g.parts["Flats_RoofHouse"]["boxes"]; b[:] = [q for q in b if q[1][2] > .01]
    with g.at((0, 0, h+.09), (2, 0, 0)):
        g.block("flats_concrete", (0, 0, 0), (w+.4, d+.4, .18), c=.02, hit=True); g.box("flats_roof", (0, 0, .095), (w+.36, d+.36, .012))
    g.block("flats_grey", (-.4, -d/2-.03, 2.16), (1.3, .1, .1), c=.01)
    for s in (-1, 1): g.block("flats_grey", (-.4+s*.58, -d/2-.02, 1.05), (.08, .08, 2.1), c=.01)
    with g.at((-.95, -d/2-.06, .02), (0, 1.5, -118)): g.block("flats_grey", (.52, 0, 1.03), (1.02, .05, 2.04), c=.008, hit=True)
    for k in range(9): g.box("flats_rust", (1.62, .3, .35+k*.3), (.05, .42, .025))
    for s in (-1, 1): g.box("flats_rust", (1.62, .3+s*.21, 1.6), (.04, .03, 3.1))
    for z in (.5, 2.2):
        for s in (-1, 1): g.box("flats_rust", (1.56, .3+s*.21, z), (.12, .03, .03))
    g.new("VentShaft", GROUP, "Ventilatieschacht")
    g.block("brick", (0, 0, .55), (1.1, .7, 1.1), c=.012, hit=True); g.block("flats_concrete", (0, 0, 1.33), (1.35, .95, .1), c=.02, hit=True)
    for x in (-.45, .45):
        for y in (-.27, .27): g.block("flats_concrete", (x, y, 1.19), (.14, .12, .2), c=.01)
    for y in (-.3, .3):
        for i in range(10): g.box("flats_rust", (-.36+i*.08, y, 1.19), (.01, .01, .18))
    g.box("black", (0, 0, 1.12), (.9, .5, .03))
    g.new("VentPipe", GROUP, "Dakpijp")
    g.cyl("flats_galv", (0, 0, 0), (0, 0, 1.1), .16, 16); g.lathe("flats_seal", [(.26, 0), (.18, .12), (.165, .14)], 16)
    for i in range(3): a = tau*i/3; g.cyl("flats_galv", (.14*cos(a), .14*sin(a), 1.08), (.18*cos(a), .18*sin(a), 1.3), .008, 5)
    g.lathe("flats_galv", [(.27, 1.28), (.27, 1.3), (.03, 1.42)], 16); g.collider((0, 0, .6), (.34, .34, 1.2))
    g.new("AntennaMast", GROUP, "Antennes")
    g.block("flats_concrete", (0, 0, .1), (.6, .6, .2), c=.02, hit=True); g.cyl("flats_rust", (0, 0, .2), (0, 0, 4.4), .03, 10); g.collider((0, 0, 2.2), (.07, .07, 4.4))
    for z, yaw, n, span in ((4.2, 15, 9, .5), (3.55, -40, 6, .9), (2.95, 70, 4, 1.3)):
        with g.at((0, 0, z), (0, rng.uniform(-6, 6), yaw)):
            g.cyl("flats_galv", (-.7, 0, 0), (.8, 0, 0), .012, 6)
            for i in range(n): x = -.65+i*1.4/(n-1); s = span*(1-.25*i/n)/2; g.cyl("flats_galv", (x, -s, .012), (x, s, .012), .006, 5)
    for a in (.4, 2.5, 4.6): g.cyl("wire", (0, 0, 2.6), (1.6*cos(a), 1.6*sin(a), 0), .005, 4)
    g.tube("wire", [(.03, 0, 4.1), (.04, .02, 2), (.04, .03, .25), (.4, .3, .02), (1.0, .4, .02)], .008, 5)
    g.new("RoofBox", GROUP, "Liftmachinekamer")
    with g.at((0, -1.4, 0)): pierced(g, "flats_pebble", -2, 2, 0, 2.9, -.1, .1, [(1.0, 1.6, 1.0, .6)], "flats_screed")
    with g.at((0, 1.4, 0)): pierced(g, "flats_screed", -2, 2, 0, 2.9, -.1, .1, [], "flats_pebble")
    for s in (-1, 1):
        with g.at((s*1.9, 0, 0), (0, 0, s*90)): pierced(g, "flats_pebble", -1.3, 1.3, 0, 2.9, -.1, .1, [], "flats_screed")
    g.block("flats_concrete", (0, 0, 2.99), (4.3, 3.3, .18), c=.02, hit=True); g.box("flats_roof", (0, 0, 3.085), (4.24, 3.24, .012))
    for i in range(6):
        with g.at((1.0, -1.46, 1.66+i*.1), (35, 0, 0)): g.box("flats_rust", (0, 0, 0), (1.0, .09, .01))
    g.collider((1.0, -1.4, 1.9), (1, .1, .6))
    g.block("flats_grey", (-.8, -1.52, 1.05), (.95, .06, 2.08), c=.01); g.box("flats_signal", (-.8, -1.555, 1.6), (.28, .008, .24)); g.box("flats_galv", (-.45, -1.57, 1.05), (.03, .05, .16))

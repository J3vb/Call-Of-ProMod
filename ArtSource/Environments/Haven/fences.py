"""Fences, gates and yard walls. Panels are three metres and stand on Y zero."""
from math import ceil
from random import Random

import blocks


def mesh(g, x0, x1, z0, z1, hole=None):
    """Diamond mesh wires, clipped to the frame and to a torn hole."""
    pitch = .16
    for sign in (-1, 1):
        for i in range(-ceil((x1-x0)/pitch), ceil((z1-z0)/pitch)):
            z = z0+i*pitch
            a, b = max(0, z0-z), min(x1-x0, z1-z)
            if b-a < .03:
                continue
            spans = [(a, b)]
            if hole:
                cx, cz, rx, rz = hole
                inside = [t for t in (a+(b-a)*k/60 for k in range(61))
                          if (((x0+t if sign > 0 else x1-t)-cx)/rx)**2+((z+t-cz)/rz)**2 < 1]
                if inside:
                    spans = [(a, inside[0]), (inside[-1], b)]
            for u, v in spans:
                if v-u > .03:
                    p = lambda t: (x0+t if sign > 0 else x1-t, sign*.004, z+t)
                    g.cyl("galv", p(u), p(v), .0045, 4)


def post(g, x, h=2.4):
    g.cyl("galv", (x, 0, 0), (x, 0, h), .035, 12)
    g.cyl("galv", (x, 0, h), (x, 0, h+.03), .04, 12, .02)
    g.strut("galv", (x, 0, h), (x, -.3, h+.32), .035)
    g.box("cement", (x, 0, .03), (.26, .26, .06))


def barbed(g, x0, x1, h=2.4):
    r = Random(5)
    for k in range(3):
        y, z = -.08-k*.1, h+.09+k*.105
        g.cyl("wire", (x0, y, z), (x1, y, z), .005, 4)
        for i in range(int((x1-x0)/.2)):
            x = x0+.1+i*.2
            a = r.uniform(-.02, .02)
            g.cyl("wire", (x-.012, y-.022, z+a), (x+.012, y+.022, z-a), .0035, 4)


def panel(g, name, hole=None):
    g.asset(name, "Fences")
    for x in (-1.5, 1.5):
        post(g, x)
    for z in (.1, 2.36) if not hole else (2.36,):
        g.cyl("galv", (-1.5, 0, z), (1.5, 0, z), .018, 8)
    mesh(g, -1.47, 1.47, .1, 2.35, hole)
    barbed(g, -1.5, 1.5)
    if hole:
        r = Random(9)
        for i in range(9):
            x = .1+r.uniform(-.5, .55)
            z = r.uniform(.15, 1.0)
            g.hose("galv", [(x, 0, z), (x+r.uniform(-.1, .1), -.12, z-.08), (x+r.uniform(-.15, .15), -.2, z-.2)], .0045, 4)
        g.collider((-1.05, 0, 1.2), (.9, .06, 2.4))
        g.collider((1.15, 0, 1.2), (.7, .06, 2.4))
        g.collider((.1, 0, 1.95), (1.4, .06, .9))
    else:
        g.collider((0, 0, 1.2), (3, .06, 2.4))


def build(g):
    panel(g, "Fence_3m")
    # The hole is 1.4 wide and 1.5 high: crouch to pass.
    panel(g, "Fence_3m_Hole", (.1, .55, .72, 1.0))
    g.asset("Fence_Gate", "Fences")
    # Sliding gate for trucks, five metres wide.
    for x in (-2.5, 2.5):
        g.box("teal", (x, 0, 1.1), (.08, .08, 2.0))
    for z in (.18, 1.15, 2.1):
        g.box("teal", (0, 0, z), (5.0, .07, .08))
    for i in range(33):
        g.box("teal", (-2.4+i*.15, 0, 1.14), (.025, .025, 1.95))
    g.strut("teal", (-2.45, 0, .2), (2.45, 0, 1.15), .05)
    for x in (-2.0, 2.0):
        g.cyl("wire", (x, -.03, .09), (x, .03, .09), .09, 16)
    g.box("safety", (0, -.045, 1.62), (1.0, .02, .36))
    g.text("wire", "KADE 4", lambda u, v: (u, -.061, 1.54+v), .17)
    g.collider((0, 0, 1.1), (5.06, .08, 2.1))
    g.asset("Fence_GatePost")
    g.mass("quay", (0, 0, 1.25), (.5, .5, 2.5))
    g.box("cement", (0, 0, 2.54), (.6, .6, .1))
    for i in range(3):
        g.box("safety" if i % 2 else "wire", (0, 0, .45+i*.22), (.506, .506, .22))
    g.asset("Wall_Concrete_3m")
    # Precast panels slid between posts.
    for x in (-1.5, 1.5):
        g.box("quay", (x, 0, 1.4), (.22, .26, 2.8))
    for i in range(5):
        g.box("quay", (0, 0, .275+i*.55), (2.78, .12, .535))
    g.collider((0, 0, 1.4), (3.2, .22, 2.8))
    g.asset("Wall_Concrete_3m_Broken")
    for x in (-1.5, 1.5):
        g.box("quay", (x, 0, 1.4 if x < 0 else 1.1), (.22, .26, 2.8 if x < 0 else 2.2))
    for i in range(2):
        g.box("quay", (0, 0, .275+i*.55), (2.78, .12, .535))
    shard = [(-1.39, 1.1), (.55, 1.1), (.35, 1.28), (-.2, 1.42), (-.35, 1.7), (-.8, 1.86), (-.95, 2.3), (-1.39, 2.5)]
    g.prism("quay", shard, .06, .012)
    for x, z, a, b in ((.5, 1.12, .75, 1.35), (-.3, 1.5, .05, 1.85), (-.9, 2.0, -.55, 2.4)):
        g.tube("rust", [(x, 0, z), ((x+a)/2, -.03, z+.18), (a, -.12, b)], .008, 5)
    r = Random(3)
    for i in range(16):
        s = r.uniform(.08, .28)
        g.box("quay", (r.uniform(-.3, 1.2), r.uniform(-.8, .8), s*.3), (s*1.4, s, s*.6), r.uniform(0, 180))
    g.collider((0, 0, .55), (3.2, .22, 1.1))
    g.collider((-1.1, 0, 1.7), (.9, .22, 1.4))
    g.collider((1.5, 0, 1.6), (.22, .26, 1.2))
    g.asset("Wall_Brick_4m")
    g.mass("kiln", (0, 0, 1.2), (4, .24, 2.4))
    g.box("cement", (0, 0, 2.44), (4.02, .34, .08))
    g.box("cement", (0, 0, .15), (4, .27, .3))
    g.box("kiln", (-1.88, 0, 1.27), (.36, .36, 2.54))
    front = blocks.Elevation(g, (0, -.12), (1, 0))
    front.width = 4
    front.chips(.7, 1.5, 6)
    g.asset("BarrierGate")
    # Lifting barrier for a gatehouse, pivot at -X.
    g.mass("safety", (-2.6, 0, .52), (.42, .36, 1.04))
    g.box("wire", (-2.6, 0, 1.06), (.46, .4, .05))
    g.box("wire", (-2.6, -.185, .6), (.3, .02, .4))
    for i in range(10):
        g.box("chalk" if i % 2 else "oxblood", (-2.05+i*.5, -.02, .98), (.5, .07, .12))
    g.box("wire", (-2.95, -.02, .98), (.5, .1, .26))
    g.box("galv", (2.75, 0, .46), (.07, .07, .92))
    g.box("galv", (2.75, -.0, .9), (.16, .16, .04))
    g.collider((.2, -.02, .98), (5.1, .08, .14))
    g.asset("Sign_Harbour")
    for x in (-1, 1):
        g.box("galv", (x, 0, 1.2), (.07, .07, 2.4))
    g.box("drumblue", (0, -.05, 1.85), (2.5, .04, 1.0))
    for z in (1.4, 2.3):
        g.box("chalk", (0, -.071, z), (2.36, .004, .03))
    g.text("chalk", "KADE 4", lambda u, v: (u, -.074, 1.87+v), .32)
    g.text("chalk", "LOODS 12", lambda u, v: (u, -.074, 1.52+v), .2)
    g.collider((0, -.02, 1.85), (2.5, .1, 1.0))
    for x in (-1, 1):
        g.collider((x, 0, .7), (.08, .08, 1.4))

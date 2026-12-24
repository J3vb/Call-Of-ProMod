"""Wrecked vehicles of no particular make. Nose towards -X, pivot on the ground."""
from math import cos, pi, sin, tau
from random import Random

from core import gravel

GROUP = "Wrecks"


def side_shell(g, mat, outline, w, tuck, holes=(), thick=.03):
    """Mirrored body sides: a list of (x, z) polygons per panel, leaned in above the belt line."""
    for s in (-1, 1):
        for poly in outline:
            def p(q, inner):
                x, z = q
                y = w-tuck(z)-(thick if inner else 0)
                return x, s*y, z
            a, b = [p(q, 0) for q in poly], [p(q, 1) for q in poly]
            if s > 0: a, b = a[::-1], b[::-1]
            g.face(mat, a); g.face("black", b[::-1])
            for i in range(len(a)): g.face(mat, [a[i-1], b[i-1], b[i], a[i]][::1])


def band(g, mat, line, y0, y1=None, inner="black", thick=.02):
    """Sheet across the car following an (x, z) line. y0 may be a list, one half width per point."""
    ys = y0 if isinstance(y0, (list, tuple)) else [y0]*len(line)
    for k in range(len(line)-1):
        (a, b), (c, d) = line[k], line[k+1]
        q = [(a, -ys[k], b), (c, -ys[k+1], d), (c, ys[k+1], d), (a, ys[k], b)]
        up = (c-a) > 0 or (c == a and d < b)
        g.face(mat, q if up else q[::-1]); lower = [(x, y, z-thick) for x, y, z in q]
        g.face(inner, lower[::-1] if up else lower)


def arch(cx, r, z, n=10):
    return [(cx-r*cos(pi*i/n), max(z, r*sin(pi*i/n)+.3)) for i in range(n+1)]


def rim(g, x, y, z, s, r=.3, tyre=True, w=.18):
    with g.at((x, y, z), (90 if s < 0 else -90, 0, 0)):
        if tyre: g.lathe("rubber", [(r*.62, -w/2), (r*.9, -w/2), (r, -w/3), (r, w/3), (r*.9, w/2), (r*.62, w/2)], 22, False)
        g.lathe("flats_rust", [(r*.64, -w/2+.02), (r*.64, w/2-.02), (r*.5, w/2-.03), (r*.42, w/2-.07), (r*.18, w/2-.06), (r*.16, w/2-.03)], 18)
        for i in range(6): a = tau*i/6; g.cyl("black", (r*.33*cos(a), r*.33*sin(a), w/2-.075), (r*.33*cos(a), r*.33*sin(a), w/2-.055), r*.055, 6)


def seat(g, x, y, tilt=12, burnt=False):
    if burnt:
        for k in range(5): g.tube("flats_rust", [(x-.22, y-.2+k*.1, .52), (x+.2, y-.2+k*.1, .5), (x+.3, y-.2+k*.1, 1.02)], .008, 5)
        for z, xx in ((1.02, .3), (.51, -.2)): g.cyl("flats_rust", (x+xx, y-.22, z), (x+xx, y+.22, z), .012, 6)
        return
    g.block("flats_cloth", (x, y, .47), (.48, .48, .16), c=.04)
    with g.at((x+.24, y, .5), (0, tilt, 0)): g.block("flats_cloth", (0, 0, .28), (.13, .48, .58), c=.045)


def smash(g, rng, x0, x1, y0, y1, z=.012, n=30):
    for _ in range(n): g.shard("flats_pane", (rng.uniform(x0, x1), rng.uniform(y0, y1), z), (.05, .04), .008, rng, 6)


def hatchback(g):
    """Small three-door, stripped and left on bricks."""
    rng = Random(33); P = "flats_mintcar"; g.new("CarStripped", GROUP, "Auto leeggehaald")
    w = .78; lift = .12
    tuck = lambda z: .02*max(0, .5-z)+(.02 if z < .82 else .02+.24*(z-.82)/.55)
    fa, ra = -1.15, 1.12
    with g.at((0, 0, lift)):
        front = [(-1.78, .32)]+arch(fa, .34, .3)+[(-.72, .3), (-.72, .86), (-1.7, .8), (-1.79, .6)]
        sill = [(-.72, .3), (.42, .3), (.42, .42), (-.72, .42)]
        rear = [(.42, .3)]+arch(ra, .34, .3)+[(1.68, .32), (1.7, .84), (1.0, .88), (.42, .88)]
        side_shell(g, P, [front, sill, rear], w, tuck)
        for s in (-1, 1):   # pillars and cant rail
            t = lambda x, z: (x, s*(w-tuck(z)-.02), z)
            g.tube(P, [t(-.74, .86), t(-.28, 1.33), t(1.05, 1.35), t(1.52, .87)], .03, 8); g.cyl(P, t(.44, .86), t(.42, 1.34), .032, 8)
            for a, r in ((fa, .33), (ra, .33)):
                for i in range(10):
                    p, q = [(a-r*cos(pi*j/10), max(.3, r*sin(pi*j/10)+.3)) for j in (i, i+1)]
                    g.face("black", [(p[0], s*(w-.03), p[1]), (q[0], s*(w-.03), q[1]), (q[0], s*.5, q[1]), (p[0], s*.5, p[1])]); g.face("black", [(p[0], s*.5, p[1]), (q[0], s*.5, q[1]), (q[0], s*(w-.03), q[1]), (p[0], s*(w-.03), p[1])])
                g.cyl("flats_rust", (a, s*.45, .3), (a, s*.7, .3), .07, 10)
                with g.at((a, s*.66, .3), (90, 0, 0)): g.lathe("flats_rust", [(.12, -.012), (.12, .012)], 16)
                for k in range(3 if a < 0 else 2): g.block("flats_brickred", (a+.16, s*.55, -lift+.034+k*.07), (.215, .1, .066), rng.uniform(-15, 15), c=.004)
            g.block("black", (-.1, s*.6, .2), (1.3, .12, .1), c=.01)
        band(g, P, [(-.28, 1.35), (.4, 1.385), (1.05, 1.37)], [.5, .51, .5]); band(g, P, [(1.68, .5), (1.7, .84)][::-1], .74)
        band(g, "black", [(-1.7, .28), (1.65, .28)], .72)   # floor
        band(g, P, [(-.72, .87), (-.82, .87)][::-1], .74)
        # Empty engine bay behind the open bonnet
        g.block("flats_rust", (-1.72, 0, .5), (.05, 1.3, .1), c=.01); g.block("black", (-.74, 0, .55), (.04, 1.36, .55), c=.006); g.block("flats_rust", (-1.2, 0, .36), (.7, .1, .08), c=.01); g.tube("wire", [(-.76, .3, .6), (-1.0, .35, .5), (-1.2, .2, .55), (-1.3, .3, .42)], .012, 5)
        with g.at((-.78, 0, .89), (0, 48, 0)): g.block(P, (-.46, 0, 0), (.92, 1.42, .025), c=.008); g.box("flats_rust", (-.46, 0, -.02), (.75, .08, .02)); [g.box("flats_rust", (-.46, q, -.02), (.8, .05, .02)) for q in (-.5, .5)]
        g.block("flats_grey", (-1.84, 0, .42), (.1, 1.5, .12), c=.02); g.block("flats_grey", (1.76, .1, .4), (.1, 1.4, .12), 4, c=.02)
        for s in (-1, 1): g.cyl("black", (-1.76, s*.55, .66), (-1.8, s*.55, .66), .085, 14); g.box("flats_signal", (1.715, s*.62, .68), (.02, .18, .14))
        seat(g, .2, .33); g.block("black", (-.5, 0, .72), (.24, 1.36, .22), c=.04)
        g.tube("black", [(-.32+.05*sin(tau*i/14), -.33+.17*cos(tau*i/14), .84+.16*sin(tau*i/14)) for i in range(15)], .012, 6)
        g.block("flats_cloth", (1.0, 0, .52), (.5, 1.15, .16), c=.04)
        # Door hangs open
        with g.at((-.72, -w+.02, .3), (0, 3, -48)):
            g.block(P, (.55, 0, .28), (1.1, .05, .56), c=.015); g.tube(P, [(.03, 0, .55), (.4, .02, 1.0), (1.08, .02, 1.02), (1.08, 0, .55)], .018, 6); g.box("black", (.55, .028, .28), (.9, .008, .44))
    smash(g, rng, -.9, 1.2, -1.2, -.85)
    g.collider((0, 0, .62), (3.5, 1.5, .66)); g.collider((.4, 0, 1.2), (1.5, 1.15, .6))


def sedan(g):
    """Big family car that burnt out."""
    rng = Random(35); P = "flats_burnt"; g.new("CarBurnt", GROUP, "Auto uitgebrand")
    w = .86; tuck = lambda z: (.01 if z < .8 else .01+.26*(z-.8)/.55)
    fa, ra = -1.4, 1.36
    front = [(-2.25, .22)]+[(x, z-.08) for x, z in arch(fa, .36, .3)]+[(-.9, .22), (-.9, .83), (-2.2, .76), (-2.27, .5)]
    sill = [(-.9, .2), (.98, .2), (.98, .33), (-.9, .33)]
    rear = [(.98, .22)]+[(x, z-.08) for x, z in arch(ra, .36, .3)]+[(2.2, .24), (2.24, .8), (.98, .84)]
    side_shell(g, P, [front, sill, rear], w, tuck);
    for s in (-1, 1):
        t = lambda x, z: (x, s*(w-tuck(z)-.02), z)
        g.tube(P, [t(-.92, .83), t(-.3, 1.24), t(.95, 1.2 if s > 0 else 1.27), t(1.55, .82)], .032, 8); g.cyl(P, t(.06, .3), t(.08, 1.25), .035, 8)
        for a in (fa, ra):
            rim(g, a, s*.76, .19, s, .3, tyre=(a, s) == (ra, 1))
            for i in range(10):
                p, q = [(a-.35*cos(pi*j/10), .35*sin(pi*j/10)+.22) for j in (i, i+1)]
                f = [(p[0], s*(w-.03), p[1]), (q[0], s*(w-.03), q[1]), (q[0], s*.5, q[1]), (p[0], s*.5, p[1])]; g.face("black", f); g.face("black", f[::-1])
        for a in (-2.26, 2.24): g.cyl("black", (a, s*.6, .6), (a*1.004, s*.6, .6), .09, 14)
    band(g, P, [(-2.24, .74), (-1.6, .8), (-.95, .84)], .8); band(g, P, [(1.55, .82), (2.22, .78)], .8); band(g, P, [(2.23, .78), (2.26, .3)], .8); band(g, P, [(-2.27, .3), (-2.24, .74)], .8)
    band(g, P, [(-.3, 1.27), (.1, 1.2), (.5, 1.17), (.95, 1.25)], [.58, .56, .56, .57]); band(g, "black", [(-2.2, .2), (2.2, .2)], .8)
    g.block("black", (-.98, 0, .55), (.2, 1.5, .5), c=.03)
    for x, y in ((-.05, -.36), (-.05, .36), (.85, 0)): seat(g, x, y, burnt=True)
    with g.at((-2.33, 0, .36), (0, 0, 3)): g.block("flats_rust", (0, 0, 0), (.1, 1.7, .13), c=.02)
    g.block("flats_rust", (2.32, 0, .38), (.1, 1.66, .13), c=.02); g.block("flats_rust", (-1.4, 0, .5), (.6, .5, .4), c=.05)
    with g.at((.9, -1.35, .03), (4, 0, 22)): g.block(P, (0, 0, 0), (1.0, .62, .04), c=.012)
    for _ in range(36): s = rng.uniform(.03, .1); g.chunk(rng.choice(("black", "flats_rust", "black")), (rng.uniform(-2.3, 2.3), rng.uniform(-1.3, 1.3), .015), (s*1.5, s, s*.5), rng, 7)
    g.collider((0, 0, .5), (4.5, 1.66, .64)); g.collider((.3, 0, 1.05), (1.7, 1.3, .45))


def boxy(g, name, label, paint, length, width, height, floor, wheels, r, windows, seed, trim, dead=()):
    """Van and bus body: slab sides with real window openings, open at the doors."""
    rng = Random(seed); g.new(name, GROUP, label); L, w = length/2, width/2
    x = -L
    for s in (-1, 1):
        cuts = [q for q in windows if s in q[4]]
        def part(a, b, lo, hi, m=paint):
            if b-a > .01 and hi-lo > .01: g.box(m, ((a+b)/2, s*(w-.03), (lo+hi)/2), (b-a, .06, hi-lo))
        cur = -L+.1
        for a, b, lo, hi, _ in sorted(cuts):
            part(cur, a, floor+.5, height-.12); part(a, b, floor+.5, lo); part(a, b, hi, height-.12)
            for u in (a, b): g.box("flats_seal", (u, s*(w-.03), (max(lo, floor)+hi)/2), (.035, .075, hi-max(lo, floor)))
            for v in (lo, hi):
                if v > floor+.1: g.box("flats_seal", ((a+b)/2, s*(w-.03), v), (b-a, .075, .035))
            state = "door" if lo <= floor+.1 else rng.choice(("broken", "broken", "gone", "whole"))
            if state != "door":
                from facade import glass
                with g.at((0, s*(w-.03), 0)): glass(g, a+.02, b-.02, lo+.02, hi-.02, 0, state, rng)
            cur = b
        part(cur, L-.05, floor+.5, height-.12)
        cur = -L+.1
        gaps = sorted([(c-r*1.28, c+r*1.28) for c in wheels]+[(a, b) for a, b, lo, hi, _ in cuts if lo <= floor+.1])
        for a, b in gaps: part(cur, a, floor-.18, floor+.5, trim); cur = b
        part(cur, L-.05, floor-.18, floor+.5, trim)
        for c in wheels:
            n = 10; R = r*1.24; zc = r-.03
            for i in range(n):
                p, q = [(c-R*cos(pi*j/n), zc+R*sin(pi*j/n)) for j in (i, i+1)]
                top = floor+.5
                g.face(trim, ([(p[0], s*w, min(top, p[1])), (q[0], s*w, min(top, q[1])), (q[0], s*w, top), (p[0], s*w, top)])[::1 if s < 0 else -1])
                f = [(p[0], s*w, p[1]), (q[0], s*w, q[1]), (q[0], s*(w-.4), q[1]), (p[0], s*(w-.4), p[1])]; g.face("black", f); g.face("black", f[::-1])
            if (c, s) not in dead: rim(g, c, s*(w-.16), r-.04, s, r, w=.22)
            else: g.cyl("flats_rust", (c, s*(w-.4), r), (c, s*(w-.15), r), .11, 12)
    g.block("flats_rust", (0, 0, floor), (2*L-.1, 2*w-.12, .07), c=.01); g.block(paint, (0, 0, height-.06), (2*L-.02, 2*w, .14), c=.055)
    g.collider((0, 0, floor), (2*L-.1, 2*w, .08)); g.collider((0, 0, height-.06), (2*L, 2*w, .14))
    return rng, L, w


def van(g):
    P = "flats_enamel"
    rng, L, w = boxy(g, "Van", "Bestelbus", P, 4.6, 1.8, 2.1, .5, (-1.35, 1.3), .33,
                     ((-1.45, -.7, 1.2, 1.78, (-1, 1)), (-.35, .75, .5, 1.85, (-1,)), (.95, 1.9, 1.25, 1.75, (1,))), 40, "flats_doorblue", ((1.3, -1),))
    # Flat, slightly raked face
    for s in (-1, 1): g.hull(P, [(-L+x, s*(w-y), z) for x, z in ((.0, 1.0), (.2, 1.98), (.12, 1.0), (.3, 1.98)) for y in (0, .1)])
    g.hull("flats_doorblue", [(-L+x, s*w, z) for s in (-1, 1) for x, z in ((-.08, .4), (.05, 1.08), (.12, .4), (.15, 1.08))]); g.box("black", (-L-.04, 0, .78), (.08, .9, .2))
    from facade import glass
    with g.at((-L+.12, 0, 1.05), (0, 11, 90)): glass(g, -w+.1, w-.1, .02, .92, 0, "broken", rng)
    for s in (-1, 1): g.cyl("flats_galv", (-L-.05, s*.64, .78), (-L-.1, s*.64, .78), .11, 16); g.cyl("flats_pane", (-L-.09, s*.64, .78), (-L-.105, s*.64, .78), .09, 16); g.tube("black", [(-L+.3, s*w, 1.3), (-L+.1, s*(w+.18), 1.35), (-L+.1, s*(w+.18), 1.55)], .014, 6); g.block("black", (-L+.1, s*(w+.2), 1.45), (.04, .14, .24), c=.01)
    g.block("flats_grey", (-L-.1, 0, .42), (.12, 1.84, .16), c=.03); g.block("flats_grey", (L+.03, 0, .42), (.12, 1.84, .16), c=.03)
    # Rear: one leaf shut, one gone
    g.block(P, (L-.05, .44, 1.2), (.06, .86, 1.5), c=.01); g.box("flats_pane", (L-.012, .44, 1.55), (.012, .55, .4)); g.collider((L-.05, .44, 1.2), (.06, .86, 1.5))
    with g.at((L-.03, -w+.02, .47), (0, 0, -20)): g.block(P, (.43, 0, .74), (.86, .05, 1.48), c=.01); g.collider((.43, 0, .74), (.86, .05, 1.48))
    seat(g, -1.1, -.45); seat(g, -1.1, .45); g.block("black", (-1.7, 0, .95), (.35, 1.6, .3), c=.05)
    for x, y, a in ((.9, .4, 10), (1.3, .1, -20)): g.block("flats_ply", (x, y, .78), (.5, .4, .45), a, c=.01); g.collider((x, y, .78), (.5, .4, .45), a)
    smash(g, rng, -2.9, -2.4, -.8, .8)
    g.collider((-1.95, 0, .75), (.8, 1.8, .7)); g.collider((-.9, .87, 1.2), (2.7, .06, 1.5)); g.collider((1.4, .87, 1.2), (1.8, .06, 1.5)); g.collider((1.5, -.87, 1.2), (1.5, .06, 1.5)); g.collider((-1.0, -.87, .85), (1.2, .06, .7))


def bus(g):
    side = [(-3.0+i*1.32, -3.0+i*1.32+1.16, 1.45, 2.35, (1,)) for i in range(6)]+[(-3.05, -2.05, 1.45, 2.35, (-1,)), (-1.9, -.7, 1.45, 2.35, (-1,)), (.95, 2.15, 1.45, 2.35, (-1,)), (3.45, 4.6, 1.45, 2.35, (-1,)), (-.5, .75, .7, 2.45, (-1,)), (-4.35, -3.3, .7, 2.45, (-1,)), (2.3, 3.3, 1.45, 2.35, (-1,)), (-4.4, -3.2, 1.45, 2.35, (1,))]
    P = "flats_ochrebus"; rng, L, w = boxy(g, "Bus", "Stadsbus", P, 9.6, 2.5, 2.95, .7, (-2.45, 2.6), .48, side, 44, "flats_enamel", ((2.6, -1),))
    for s in (-1, 1): g.box("flats_steelblue", (0, s*(w+.003), 1.3), (2*L-.3, .008, .09)) if s > 0 else [g.box("flats_steelblue", ((a+b)/2, -w-.003, 1.3), (b-a, .008, .09)) for a, b in ((-3.28, -.52), (.77, 4.7))]
    from facade import glass
    for e in (-1, 1):
        g.hull("flats_enamel", [(e*(L+d), s*(w-.03), z) for s in (-1, 1) for d, z in ((.0, .5), (.1, .8), (.08, 1.4), (-.12, 1.4), (-.12, .5))]); g.hull(P, [(e*(L+d), s*(w-.03), z) for s in (-1, 1) for d, z in ((.0, 2.6), (-.02, 2.9), (-.2, 2.9), (-.14, 2.6))]); g.collider((e*L, 0, 1.0), (.2, 2*w, .8))
        for y in ((-w+.05, w-.05) if e > 0 else (-w+.05, 0, w-.05)): g.hull(P, [(e*(L+d), y+q, z) for q in (-.04, .04) for d, z in ((.08, 1.38), (-.02, 1.38), (.0, 2.62), (-.1, 2.62))])
        for a, b in (((-w+.1, -.05), (.05, w-.1)) if e < 0 else ((-w+.1, w-.1),)):
            with g.at((e*(L+.02), 0, 0), (0, 0, 90)): glass(g, a, b, 1.42, 2.58, 0, "broken" if e < 0 else "stub", rng)
        for s in (-1, 1): g.cyl("flats_galv" if e < 0 else "flats_signal", (e*(L+.09), s*.95, .92), (e*(L+.13), s*.95, .92), .12, 16)
        g.block("flats_grey", (e*(L+.08), 0, .55), (.14, 2.5, .2), c=.03)
    g.block("black", (-L-.0, 0, 2.77), (.06, 1.5, .24), c=.01)
    for x in (-1.2, 1.4, 2.2, 3.0, 3.9):
        for s in (-1, 1):
            if (x, s) in ((-1.2, -1), (3.0, 1)): continue
            with g.at((x, s*.91, .72)):
                g.block("flats_doorblue", (0, 0, .42), (.42, .58, .07), c=.02); g.block("flats_doorblue", (.22, 0, .75), (.05, .58, .62), c=.02); g.tube("flats_galv", [(.22, -.27, 1.0), (.22, -.27, 1.14), (.22, .27, 1.14), (.22, .27, 1.0)], .013, 6); g.cyl("flats_galv", (0, 0, .03), (0, 0, .4), .025, 8); g.collider((.1, 0, .55), (.4, .6, 1.0))
    for x in (-.55, .8, -3.2): g.cyl("flats_yellow", (x, -w+.2, .73), (x, -w+.2, 2.85), .02, 8)
    for s in (-1, 1): g.cyl("flats_yellow", (-3, s*.5, 2.7), (4.4, s*.5, 2.7), .016, 8)
    g.block("black", (-4.3, .5, 1.2), (.4, 1.3, .3), c=.05); g.block("flats_doorblue", (-3.6, .65, 1.15), (.45, .48, .1), c=.03); g.block("flats_doorblue", (-3.36, .65, 1.5), (.08, .48, .7), c=.03)
    g.tube("black", [(-4.02+.05*sin(tau*i/16), .65+.24*cos(tau*i/16), 1.42+.2*sin(tau*i/16)) for i in range(17)], .015, 6)
    smash(g, rng, -5.4, -4.95, -1.2, 1.2, n=40)
    g.collider((0, w-.03, 1.0), (2*L, .06, .9)); g.collider((-1.9, -w+.03, 1.0), (2.8, .06, .9)); g.collider((2.8, -w+.03, 1.0), (4.0, .06, .9))
    for x in (-4.75, 4.75):
        for s in (-1, 1): g.collider((x, s*(w-.06), 2.0), (.12, .12, 1.7))
    # A concrete step makes the doors reachable
    for x in (.12, -3.82): g.block("flats_rust", (x, -w+.16, .4), (1.05, .3, .05), c=.006); g.collider((x, -w-.02, .38), (1.1, .4, .08))


def truck(g):
    """Tipper with its load bed half raised."""
    rng = Random(50); P = "flats_green"; g.new("Tipper", GROUP, "Kiepwagen")
    for s in (-1, 1): g.block("flats_rust", (.1, s*.42, .85), (6.0, .1, .22), c=.012)
    for x in (-1.1, .3, 1.6, 2.9): g.block("flats_rust", (x, 0, .85), (.1, .84, .16), c=.01)
    for x in (-2.05, 1.35, 2.5):
        g.cyl("flats_rust", (x, -.85, .5), (x, .85, .5), .08, 10)
        for s in (-1, 1):
            if (x, s) == (1.35, -1): continue
            rim(g, x, s*.98, .5, s, .5, w=.26)
            if x > 0: rim(g, x, s*.66, .5, s, .5, w=.26)
    w = 1.15   # cab
    for s in (-1, 1):
        for a, b, lo, hi in ((-3.15, -2.95, .75, 2.35), (-1.72, -1.5, .75, 2.35), (-2.95, -1.72, 1.05, 1.52), (-2.95, -1.72, 2.2, 2.35)):
            if s < 0 and lo == 1.05: continue
            g.box(P, ((a+b)/2, s*(w-.03), (lo+hi)/2), (b-a, .06, hi-lo))
        g.block("black", (-2.05, s*1.02, 1.08), (1.3, .3, .06), c=.012); g.collider((-2.35, s*(w-.03), 1.2), (1.6, .06, .85))
        g.cyl("flats_galv", (-3.24, s*.8, .95), (-3.3, s*.8, .95), .13, 16); g.block("black", (-3.05, s*1.36, 1.75), (.05, .2, .36), c=.012); g.tube("black", [(-3.0, s*1.15, 1.95), (-3.05, s*1.36, 1.95)], .012, 6)
    with g.at((-2.95, -w+.03, 1.05), (0, 0, -62)): g.block(P, (.6, 0, .24), (1.2, .06, .5), c=.012); g.tube(P, [(.03, 0, .48), (.06, 0, 1.12), (1.17, 0, 1.12), (1.17, 0, .48)], .022, 6)
    g.block(P, (-3.17, 0, 1.13), (.09, 2.3, .8), c=.03); g.block(P, (-3.15, 0, 2.28), (.09, 2.3, .16), c=.02); g.block(P, (-1.53, 0, 1.55), (.06, 2.24, 1.6), c=.01); g.block(P, (-2.33, 0, 2.39), (1.72, 2.3, .1), c=.04)
    for y in (-1.1, 0, 1.1): g.block(P, (-3.15, y, 1.87), (.07, .08, .72), c=.01)
    from facade import glass
    with g.at((-3.15, 0, 0), (0, 0, 90)): glass(g, -1.05, -.05, 1.54, 2.2, 0, "broken", rng); glass(g, .05, 1.05, 1.54, 2.2, 0, "whole", rng)
    for i in range(7): g.box("black", (-3.222, 0, .92+i*.075), (.01, 1.2, .035))
    g.block("flats_grey", (-3.25, 0, .62), (.16, 2.36, .24), c=.03); g.block("black", (-2.3, 0, .98), (1.5, 2.1, .08), c=.01)
    with g.at((0, 0, .62)): seat(g, -2.05, -.55); seat(g, -2.05, .55)
    g.block("black", (-2.9, 0, 1.45), (.35, 2.1, .25), c=.05)
    with g.at((3.05, 0, 1.0), (0, 17, 0)):   # bed hinges at the tail
        g.block(P, (-2.1, 0, .06), (4.2, 2.3, .1), c=.012, hit=False)
        for s in (-1, 1):
            g.block(P, (-2.1, s*1.13, .46), (4.2, .06, .7), c=.01); g.block(P, (-2.1, s*1.15, .82), (4.2, .11, .09), c=.012)
            for i in range(7): g.block(P, (-4.1+i*.67, s*1.18, .44), (.08, .06, .68), c=.008)
        g.block(P, (-4.18, 0, .56), (.07, 2.3, .95), c=.01); g.box("flats_earth", (-2.1, 0, .115), (4.1, 2.2, .01))
        for _ in range(16): g.shard(rng.choice(("flats_screed", "flats_pebble")), (rng.uniform(-1.8, -.2), rng.uniform(-.8, .8), .22), (rng.uniform(.3, .7), .4), .13, rng, 25)
    with g.at((3.07, 0, .98), (0, -12, 0)): g.block(P, (0, 0, -.3), (.06, 2.28, .66), c=.01)
    g.cyl("flats_galv", (-.4, 0, .9), (-.9, 0, 2.15), .07, 12); g.cyl("flats_rust", (-.35, 0, .85), (-.62, 0, 1.5), .1, 12)
    g.collider((-2.35, 0, 2.39), (1.72, 2.3, .1)); g.collider((-3.17, 0, 1.0), (.2, 2.3, 1.0)); g.collider((-1.53, 0, 1.55), (.06, 2.24, 1.6)); g.collider((-2.3, 0, .95), (1.6, 2.2, .12)); g.collider((.8, 0, .85), (4.6, .95, .24))
    for i in range(5): x = 2.62-i*.84; g.collider((x, 0, 1.2+i*.257), (.86, 2.35, .3)); [g.collider((x, s*1.14, 1.55+i*.257), (.86, .1, .75)) for s in (-1, 1)]
    for x in (-2.05, 1.9): [g.collider((x, s*.95, .5), (1.0 if x < 0 else 2.1, .3, 1.0)) for s in (-1, 1)]


def build(g):
    g.mat("flats_burnt", "#5b4c43", "corroded", 1.3); g.mat("flats_mintcar", "#8b9f8b", "corroded", 2.6); g.mat("flats_ochrebus", "#b49654", "corroded", 3.4)
    hatchback(g); sedan(g); van(g); bus(g); truck(g)
    rng = Random(51)
    g.new("CarParts", GROUP, "Losse auto-onderdelen")
    g.block("flats_rust", (-.5, 0, .22), (.6, .42, .4), 12, c=.05); g.block("flats_grey", (-.5, 0, .45), (.52, .2, .1), 12, c=.02)
    for i in range(4): g.cyl("black", (-.68+i*.12, -.06+i*.025, .48), (-.68+i*.12, -.06+i*.025, .54), .02, 8)
    rim(g, .35, -.35, .3, -1, .3)
    with g.at((.55, .35, .09)): g.lathe("rubber", [(.19, -.08), (.27, -.09), (.3, -.05), (.3, .05), (.27, .09), (.19, .08), (.19, -.08)], 20, False); g.lathe("flats_rust", [(.19, -.06), (.19, .05), (.1, .0)], 16)
    with g.at((-.1, .75, .05), (4, 0, -14)): g.block("flats_mintcar", (0, 0, 0), (1.1, .75, .035), c=.012)
    g.collider((-.5, 0, .25), (.6, .45, .5), 12)

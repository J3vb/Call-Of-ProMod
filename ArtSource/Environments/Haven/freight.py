"""Containers and the vehicles that move them. The front of a vehicle faces -X."""
from math import cos, pi, sin, tau

HALF, TALL = 1.22, 2.59


def _side(s, y=HALF):
    return lambda u, d, z: (-s*u, s*(y-.05+d), z)


def container(g, name, length, mat, number, ends="shut"):
    """Steel box with folded sides. Ends: shut, open (doors at +X swung back) or tunnel."""
    g.asset(name, "Containers")
    L = length/2
    post, dark = .15, "wire"
    for x in (-1, 1):
        for y in (-1, 1):
            g.box(mat, (x*(L-post/2), y*(HALF-post/2), TALL/2), (post, post, TALL))
            for z in (.06, TALL-.06):
                g.box("galv" if mat != "box_rust" else mat, (x*(L-.089), y*(HALF-.081), z), (.186, .17, .124))
                g.box("black", (x*(L+.0045), y*(HALF-.08), z), (.001, .06, .05))
                g.box("black", (x*(L-.09), y*(HALF+.0045), z), (.08, .001, .05))
        for z, h in ((.08, .13), (TALL-.06, .11)):
            g.box(mat, (x*(L-.07), 0, z), (.12, 2*HALF-.3, h))
    for s in (-1, 1):
        for z, h in ((.085, .15), (TALL-.05, .09)):
            g.box(mat, (0, s*(HALF-.05), z), (length-.3, .07, h))
        g.ribbed(mat, _side(s, HALF-.01), -L+.15, L-.15, .15, TALL-.09, .278, .038)
        for k in (-1, 1):
            g.box("black", (k*L*.33, s*(HALF-.012), .085), (.34, .004, .105))
        at = lambda u, v, s=s: (-s*u+s*L*.42, s*(HALF+.004), 1.78+v)
        g.text("chalk", number, at, .36)
        g.box("chalk", (-s*L*.45, s*(HALF+.001), 1.95), (.55, .003, .3))
        g.box("red", (-s*L*.45, s*(HALF+.003), 1.87), (.55, .003, .07))
        g.collider((0, s*(HALF-.05), TALL/2), (length, .1, TALL))
    g.ribbed(mat, lambda u, d, y: (u, -y, TALL-.045+d*.6), -L+.15, L-.15, -HALF+.05, HALF-.05, .3, .036)
    g.collider((0, 0, TALL-.04), (length, 2*HALF, .08))
    g.box("silt", (0, 0, .15), (length-.12, 2*HALF-.13, .03))
    for i in range(int(length/.6)):
        g.box(dark, (-L+.4+i*.6, 0, .07), (.05, 2*HALF-.14, .12))
    g.collider((0, 0, .085), (length, 2*HALF, .16))
    if ends == "tunnel":
        doors = (-1, 1)
    else:
        doors = (1,)
        g.ribbed(mat, lambda u, d, z: (-L+.06-d, -u, z), -HALF+.14, HALF-.14, .14, TALL-.1, .3, .034)
        g.collider((-L+.05, 0, TALL/2), (.1, 2*HALF, TALL))
    for x in doors:
        for s in (-1, 1):
            leaf(g, mat, x, s, L, ends)
        if ends == "shut":
            g.collider((x*(L-.03), 0, TALL/2), (.08, 2*HALF, TALL))


def leaf(g, mat, x, s, L, ends):
    """One cargo door. An open leaf is folded back flat along the side."""
    w, lo, hi = HALF-.09, .16, TALL-.13
    if ends == "shut":
        def p(u, d, z):
            return x*(L-.04+d), s*(.012+u), z
    else:
        def p(u, d, z):
            return x*(L-.02-u), s*(HALF+.085-d), z
        g.collider((x*(L-.02-w/2), s*(HALF+.07), (lo+hi)/2), (w, .08, hi-lo))

    def box(m, u, d, z, a, b, c):
        g.box(m, p(u, d, z), (b, a, c) if ends == "shut" else (a, b, c))
    box(mat, w/2, 0, (lo+hi)/2, w, .035, hi-lo)
    for z in (lo+.08, lo+.72, (lo+hi)/2, hi-.72, hi-.08):
        box(mat, w/2, .027, z, w-.06, .03, .1)
    for u in (.02, w-.02):
        box("black", u, .012, (lo+hi)/2, .035, .04, hi-lo)
    for u in (.29, .78):
        g.cyl("galv", p(u, .07, lo-.05), p(u, .07, hi+.05), .019, 10)
        for z in (lo+.03, lo+.62, hi-.62, hi-.03):
            box("galv", u, .06, z, .11, .055, .07)
        box("galv", u+.13, .085, 1.12, .3, .02, .04)
        box("wire", u+.24, .085, 1.12, .06, .05, .09)
    for z in (lo+.2, lo+.9, hi-.9, hi-.2):
        box("wire", w+.01, .02, z, .07, .06, .16)


def tank_container(g):
    g.asset("TankContainer", "Containers")
    L = 3.03
    for x in (-1, 1):
        for y in (-1, 1):
            g.box("box_blue", (x*(L-.07), y*(HALF-.07), TALL/2), (.14, .14, TALL))
            for z in (.06, TALL-.06):
                g.box("galv", (x*(L-.085), y*(HALF-.08), z), (.18, .165, .12))
            g.strut("box_blue", (x*(L-.07), y*(HALF-.1), .35), (x*(L-.07), y*.3, .12), .09)
            g.strut("box_blue", (x*(L-.07), y*(HALF-.1), TALL-.7), (x*(L-.07), y*.45, TALL-.1), .09)
        for z in (.08, TALL-.07):
            g.box("box_blue", (x*(L-.07), 0, z), (.12, 2*HALF-.28, .12))
    for y in (-1, 1):
        g.box("box_blue", (0, y*(HALF-.07), .09), (2*L-.28, .12, .14))
        g.box("box_blue", (0, y*(HALF-.07), TALL-.07), (2*L-.28, .09, .09))
    g.lathe("tinplate", [(0, -2.88), (.55, -2.8), (.92, -2.62), (1.06, -2.42), (1.06, 2.42), (.92, 2.62), (.55, 2.8), (0, 2.88)],
            (0, 0, 1.33), "x", 32)
    for x in (-2.3, -1.15, 0, 1.15, 2.3):
        g.lathe("galv", [(1.0, x-.03), (1.085, x-.03), (1.085, x+.03), (1.0, x+.03)], (0, 0, 1.33), "x", 32)
    for x in (-1.9, 1.9):
        for y in (-1, 1):
            g.strut("box_blue", (x, y*(HALF-.1), .16), (x, y*.62, .52), .1, .2)
    g.box("galv", (0, 0, 2.43), (3.6, .52, .03))
    g.lathe("galv", [(0, 0), (.27, 0), (.27, .1), (.31, .1), (.31, .15), (0, .15)], (.4, 0, 2.38), n=20)
    g.cyl("wire", (2.7, 0, .42), (2.95, 0, .42), .09, 12)
    g.box("safety", (-1.2, -1.078, 1.4), (.34, .01, .34))
    g.collider((0, 0, 1.33), (5.8, 2.0, 2.2))
    for x in (-1, 1):
        g.collider((x*(L-.07), 0, TALL/2), (.14, 2*HALF, TALL))


def truck(g, name, paint, burnt=False):
    """Own cab-over tractor unit."""
    g.asset(name, "Vehicles")
    glass, dark = ("black", "burnt") if burnt else ("autoglass", "wire")
    lamp, amber = ("burnt", "burnt") if burnt else ("lampglass", "indicator")
    steel = "rust" if burnt else "galv"
    arch = [(-2.02+.62*cos(pi*j/12), .52+.62*sin(pi*j/12)) for j in range(13)]
    cab = [(-2.95, .62), (-2.98, 1.62), (-2.8, 2.82), (-2.6, 3.06), (-2.2, 3.16), (-1.02, 3.2), (-.95, 3.1), (-.95, .74), (-1.39, .62)]
    g.prism(paint, [*cab[:-1], *[(x, z) for x, z in arch if z > .7], (-2.66, .62)], 1.22, .07)
    # Windscreen, following the rake of the cab.
    def screen(t, y, d=.012):
        return -2.98+.18*t-d, y, 1.62+1.2*t
    g.face(glass, [screen(.06, 1.08), screen(.06, -1.08), screen(.93, -1.04), screen(.93, 1.04)])
    for y in (-1.1, 1.1):
        g.strut("black", screen(.04, y, .008), screen(.95, y*.965, .008), .03, .03)
    for t in (.04, .95):
        g.strut("black", screen(t, -1.1, .008), screen(t, 1.1, .008), .03, .03)
    for y in (-.7, .05):
        g.cyl("black", screen(.05, y, .035), screen(.42, y+.62, .035), .013, 6)
    g.prism("wire" if not burnt else paint, [(-2.98, 2.83), (-2.72, 3.0), (-2.72, 2.96), (-2.96, 2.78)], 1.02, .01)
    for k in range(6):
        g.box("black", (-2.985, 0, 1.02+k*.085), (.02, 1.5, .05))
    g.box(steel, (-2.99, 0, 1.52), (.012, 1.6, .03))
    g.prism("black" if burnt else "binsteel", [(-3.1, .36), (-3.12, .68), (-3.04, .86), (-2.72, .86), (-2.72, .36)], 1.24, .06)
    for s in (-1, 1):
        g.box(lamp, (-3.105, s*.92, .65), (.03, .42, .17))
        g.box(amber, (-3.08, s*1.17, .65), (.05, .05, .15))
        g.box("wire", (-3.1, s*.92, .65), (.028, .47, .22))
        side = [(-2.72, 1.72), (-2.58, 2.66), (-1.72, 2.7), (-1.72, 1.72)]
        g.face(glass, [(x, s*1.224, z) for x, z in side][::-s])
        g.tube("black", [(x, s*1.224, z) for x, z in [*side, side[0]]], .014, 5)
        for a, b in (((-2.76, 1.0), (-2.76, 1.7)), ((-1.62, 1.1), (-1.62, 2.76)), ((-2.6, 1.13), (-1.62, 1.1)), ((-2.55, 2.76), (-1.62, 2.76))):
            g.strut("wire", (a[0], s*1.221, a[1]), (b[0], s*1.221, b[1]), .01, .012)
        g.box("black", (-1.8, s*1.24, 1.5), (.2, .04, .045))
        for z in (.45, .78):
            g.box("black", (-2.78, s*1.17, z), (.38, .16, .05))
        for x, z in ((-2.9, 2.35), (-2.9, 1.75)):
            g.tube("black", [(-2.74, s*1.2, z+.15), (x, s*1.42, z+.1)], .018, 6)
        g.box("black", (-2.92, s*1.46, 2.05), (.1, .22, .56))
        g.box("galv", (-2.866, s*1.46, 2.05), (.006, .17, .48))
        g.tube("black", [(-2.02+.65*cos(pi*j/12), s*1.2, .52+.65*sin(pi*j/12)) for j in range(13)], .045, 6)
        g.wheel(-2.02, s*1.06, .52, .3, steel)
        for y in (.76, 1.09):
            g.wheel(1.35, s*y, .52, .29, steel)
        g.tube("black", [(1.35+.66*cos(pi*(j+1)/12), s*.93, .5+.66*sin(pi*(j+1)/12)) for j in range(11)], .03, 5)
        for j in range(10):
            a, b = pi*(j+1)/12, pi*(j+2)/12
            g.face("black", [(1.35+.66*cos(a), s*.62, .5+.66*sin(a)), (1.35+.66*cos(b), s*.62, .5+.66*sin(b)),
                             (1.35+.66*cos(b), s*1.24, .5+.66*sin(b)), (1.35+.66*cos(a), s*1.24, .5+.66*sin(a))])
        g.box(dark, (.3, s*.42, .82), (5.2, .09, .26))
        g.box("red" if not burnt else "burnt", (2.93, s*.85, .75), (.04, .36, .13))
        g.box("black", (2.62, s*.93, .5), (.02, .5, .5))
    g.cyl(steel, (-.75, -.93, .68), (.45, -.93, .68), .33, 24)
    for x in (-.5, .2):
        g.cyl("wire", (x-.03, -.93, .68), (x+.03, -.93, .68), .338, 24)
    g.box("black", (-.25, .93, .68), (.9, .5, .5))
    g.box("galv", (-.1, 0, .975), (1.7, 1.1, .03))
    for x in (-1.2, 1.35):
        g.cyl(dark, (x, -.9, .52), (x, .9, .52), .09, 10)
    g.cyl(dark, (-2.02, -.9, .52), (-2.02, .9, .52), .08, 10)
    g.cyl(steel, (-.78, .82, .8), (-.78, .82, 3.05), .085, 14)
    g.cyl("wire", (-.78, .82, 1.5), (-.78, .82, 2.6), .11, 14)
    g.box("black", (-.72, -.3, 1.9), (.12, .7, 1.2))
    g.prism("wire", [(.85, 1.0), (.95, 1.12), (1.75, 1.12), (2.1, 1.0)], .45, .04)
    g.box(dark, (2.88, 0, .74), (.08, 2.1, .16))
    g.collider((-1.98, 0, 1.75), (2.1, 2.44, 2.9))
    g.collider((-1.98, 0, .4), (2.2, 2.44, .3))
    g.collider((1, 0, .74), (3.9, 1.1, .76))
    for s in (-1, 1):
        g.collider((1.35, s*.92, .56), (1.2, .64, 1.12))


def trailer(g):
    g.asset("FlatTrailer", "Vehicles")
    L = 6.2
    g.box("silt", (0, 0, 1.24), (2*L-.1, 2.36, .06))
    for i in range(41):
        g.box("wood_dark", (-L+.3+i*.295, 0, 1.2705), (.012, 2.34, .002))
    for s in (-1, 1):
        g.box("oxblood", (0, s*1.21, 1.2), (2*L, .07, .16))
        g.ibeam("oxblood", (-L+.2, s*.5, .98), (L, s*.5, .98), .16, .4)
        g.box("galv", (.7, s*1.12, .72), (3.6, .04, .1))
        g.box("galv", (.7, s*1.12, .98), (3.6, .04, .1))
        for x in (-1, 2.4):
            g.box("oxblood", (x, s*1.08, .95), (.06, .06, .5))
        for k in range(9):
            g.box("wire", (-L+.7+k*1.35, s*1.25, 1.18), (.1, .03, .09))
            g.box("indicator", (-L+1.3+k*1.35, s*1.248, 1.2), (.09, .012, .045))
        for x in (3.3, 4.55, 5.8):
            g.wheel(x-.1, s*1.02, .5, .36)
            g.cyl("wire", (x-.1, 0, .5), (x-.1, s*.9, .5), .07, 10)
        g.box("black", (5.95, s*.95, .62), (.02, .42, .6))
        g.box("red", (6.22, s*.95, 1.05), (.03, .38, .14))
        g.box("galv", (-3.4, s*.78, .62), (.13, .13, .94))
        g.box("galv", (-3.4, s*.78, .13), (.36, .28, .05))
    for i in range(10):
        g.box("oxblood", (-L+.5+i*1.27, 0, 1.12), (.08, 2.36, .14))
    g.box("oxblood", (-L+.04, 0, 1.75), (.08, 2.42, 1.0))
    for k in range(-3, 4):
        g.box("oxblood", (-L-.02, k*.38, 1.75), (.06, .06, 1.0))
    g.box("box_grey", (6.2, 0, 1.0), (.05, 2.3, .16))
    g.text("chalk", "14", lambda u, v: (6.226, u, .94+v), .11)
    g.collider((0, 0, 1.12), (2*L, 2.44, .32))
    g.collider((-L+.04, 0, 1.75), (.1, 2.44, 1.0))
    for s in (-1, 1):
        g.collider((4.45, s*1.02, .5), (3.6, .4, 1.0))
        g.collider((-3.4, s*.78, .55), (.16, .16, 1.1))


def van(g):
    """Closed delivery truck with a box body."""
    g.asset("BoxTruck", "Vehicles")
    p = "truck_white"
    arch = [(-2.45+.5*cos(pi*j/10), .42+.5*sin(pi*j/10)) for j in range(11)]
    g.prism(p, [(-3.35, .5), (-3.42, 1.12), (-3.2, 1.36), (-2.62, 2.28), (-2.3, 2.4), (-1.5, 2.42), (-1.5, .5),
                *[q for q in arch if q[1] > .55]], 1.0, .09)
    def screen(t, y):
        return -3.215+.585*t, y, 1.385+.9*t
    g.face("autoglass", [screen(.05, .88), screen(.05, -.88), screen(.93, -.8), screen(.93, .8)])
    g.tube("black", [screen(.05, .88), screen(.05, -.88), screen(.93, -.8), screen(.93, .8), screen(.05, .88)], .016, 5)
    for k in range(4):
        g.box("black", (-3.405, 0, .78+k*.075), (.03, 1.1, .04))
    g.box("binsteel", (-3.42, 0, .5), (.18, 2.02, .24))
    for s in (-1, 1):
        g.box("lampglass", (-3.39, s*.76, .88), (.05, .3, .2))
        g.box("indicator", (-3.36, s*.95, .88), (.09, .07, .18))
        side = [(-2.98, 1.42), (-2.5, 2.16), (-1.78, 2.2), (-1.78, 1.42)]
        g.face("autoglass", [(x, s*1.005, z) for x, z in side][::-s])
        g.tube("black", [(x, s*1.005, z) for x, z in [*side, side[0]]], .013, 5)
        for x in (-3.02, -1.7):
            g.box("wire", (x, s*1.001, 1.2 if x < -2 else 1.45), (.01, .008, .85 if x < -2 else 1.6))
        g.box("black", (-1.88, s*1.02, 1.28), (.17, .035, .04))
        g.tube("black", [(-2.98, s*.98, 1.5), (-3.08, s*1.16, 1.55)], .016, 6)
        g.box("black", (-3.1, s*1.2, 1.62), (.08, .16, .32))
        g.wheel(-2.45, s*.9, .42, .24)
        for y in (.72, .97):
            g.wheel(1.85, s*y, .42, .22)
        g.box("wire", (.6, s*.42, .72), (4.6, .08, .2))
        g.box("galv", (-.05, s*1.05, .62), (2.6, .04, .3))
        g.box("red", (3.31, s*.93, .72), (.03, .16, .2))
        for z in (.95, 2.93):
            g.box("galv", (.95, s*1.1, z), (4.72, .05, .07))
        for x in (-1.39, 3.29):
            g.box("galv", (x, s*1.1, 1.94), (.06, .05, 2.05))
        # Plain stripe of an invented haulier.
        g.box("drumblue", (.95, s*1.092, 1.45), (4.6, .006, .34))
        g.text("chalk", "HAVEN", lambda u, v, s=s: (.95-s*u, s*1.0965, 2.0+v), .5)
    g.box("box_grey", (.95, 0, 1.94), (4.68, 2.17, 2.0))
    g.box("box_grey", (.95, 0, 2.96), (4.7, 2.2, .04))
    g.box("wire", (1.0, 0, .87), (4.5, 1.9, .1))
    for s in (-1, 1):
        g.box("box_grey", (3.3, s*.53, 1.93), (.03, 1.02, 1.92))
        g.cyl("galv", (3.34, s*.16, .98), (3.34, s*.16, 2.9), .016, 8)
        g.box("galv", (3.34, s*.3, 1.5), (.03, .26, .04))
        for z in (1.2, 1.95, 2.7):
            g.box("galv", (3.325, s*1.0, z), (.03, .14, .07))
    g.box("binsteel", (3.38, 0, .5), (.1, 2.1, .16))
    g.collider((-2.4, 0, 1.4), (1.95, 2.0, 2.0))
    g.collider((-2.45, 0, .45), (1.9, 2.0, .5))
    g.collider((.95, 0, 1.9), (4.75, 2.24, 2.14))
    g.collider((1.85, 0, .45), (1.0, 2.1, .8))


def forklift(g):
    g.asset("Forklift", "Vehicles")
    b = "safety"
    g.prism(b, [(-.75, .3), (-.75, .82), (-.2, .82), (-.1, .62), (.15, .62), (.25, 1.02), (1.0, 1.06), (1.16, .92), (1.2, .4), (1.05, .28)], .52, .06)
    g.prism("wire", [(.72, .3), (.72, 1.0), (1.14, .94), (1.24, .72), (1.24, .34), (1.1, .26)], .535, .06)
    for s in (-1, 1):
        g.wheel(-.52, s*.5, .33, .24, "chalk")
        g.wheel(.82, s*.46, .27, .2, "chalk")
        g.tube("wire", [(-.7, s*.47, .8), (-.52, s*.45, 2.02), (-.42, s*.45, 2.12), (.62, s*.45, 2.12), (.92, s*.47, 1.04)], .034, 8)
        g.box("wire", (-.98, s*.36, 1.14), (.12, .07, 2.12))
        g.box("galv", (-1.0, s*.27, 1.2), (.08, .05, 2.1))
        g.box("galv", (-1.68, s*.24, .1), (1.16, .12, .04))
        g.box("galv", (-1.12, s*.24, .38), (.045, .12, .6))
        g.cyl("galv", (-.86, s*.32, .5), (-.55, s*.4, .95), .035, 10)
        g.box("lampglass", (-.72, s*.4, 1.6), (.07, .13, .13))
        for z in range(18):
            g.box("wire", (-.99, 0, .2+z*.11), (.03, .05, .06))
    for i in range(7):
        g.box("wire", (-.35+i*.155, 0, 2.12), (.035, .88, .03))
    for z in (.22, .62):
        g.box("wire", (-1.09, 0, z), (.05, .9, .09))
    for z in (.12, 1.3, 2.16):
        g.box("wire", (-.98, 0, z), (.1, .72, .09))
    for y in (-.36, -.12, .12, .36):
        g.box("wire", (-1.09, y, .95), (.03, .03, .62))
    g.box("wire", (-1.09, 0, 1.26), (.03, .76, .04))
    g.box("black", (.28, 0, 1.0), (.46, .46, .14))
    g.box("black", (.52, 0, 1.28), (.12, .44, .5))
    g.cyl("wire", (-.5, 0, .82), (-.24, 0, 1.18), .025, 8)
    g.tube("black", [(-.24+.08*sin(i*tau/16), .17*cos(i*tau/16), 1.18+.12*sin(i*tau/16)) for i in range(17)], .015, 6)
    g.cyl("indicator", (.6, 0, 2.13), (.6, 0, 2.25), .055, 12)
    g.text("wire", "07", lambda u, v: (.35+u, -.5215, .72+v), .16)
    g.collider((.22, 0, .62), (2.0, 1.14, .9))
    g.collider((.1, 0, 1.6), (1.15, .96, 1.14))
    g.collider((-1.0, 0, 1.1), (.2, .9, 2.2))
    g.collider((-1.65, 0, .1), (1.2, .66, .1))


def build(g):
    for name, mat, number in (("Red", "box_red", "HVN 204"), ("Blue", "box_blue", "HVN 371"),
                              ("Green", "box_green", "HVN 118"), ("Ochre", "box_ochre", "HVN 562")):
        container(g, "Container20_"+name, 6.06, mat, number.replace("HVN ", ""))
    container(g, "Container20_Open", 6.06, "box_blue", "640", "open")
    container(g, "Container20_Tunnel", 6.06, "box_rust", "093", "tunnel")
    container(g, "Container40_Grey", 12.19, "box_grey", "4077")
    container(g, "Container40_Red", 12.19, "box_red", "4215")
    container(g, "Container40_Tunnel", 12.19, "box_green", "4380", "tunnel")
    tank_container(g)
    truck(g, "Truck", "truck_green")
    truck(g, "Truck_White", "truck_white")
    truck(g, "Truck_Burnt", "burnt", True)
    trailer(g)
    van(g)
    forklift(g)

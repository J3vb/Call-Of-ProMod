"""Original Osprey prop. Shape language is a swept notch with paired gold tips."""

from math import cos, sin, tau

from mathutils import Vector

from geometry import _bands

MUZZLE = (60, 0, 7)
SIDES = (-1, 1)


def panel(g, mat, outline, depth, y=0, bevel=.08):
    """Sweep an XZ outline with a constant-width chamfer at either cheek."""
    pts = [Vector(p) for p in outline]
    edges = [(p - pts[i - 1]).normalized() for i, p in enumerate(pts)]
    normals = [Vector((-e.y, e.x)) for e in edges]
    if sum(p.dot(n) for p, n in zip(pts, normals)) > 0:
        normals = [-n for n in normals]
    inside = []
    for p, a, b in zip(pts, normals, normals[1:] + normals[:1]):
        inside.append(p + (a + b) * (bevel / (1 + a.dot(b))))
    half = depth / 2
    rings = [(-half, inside), (-half + bevel, pts), (half - bevel, pts), (half, inside)]
    g.mesh(mat, [(x, y + d, z) for d, ring in rings for x, z in ring], _bands(4, len(pts)))


def tube(g, mat, z, profile, n=24):
    g.loft(mat, 'x', [(x, 0, z, r, r) for x, r in profile], n=n)


def disc(g, x, y, z, r=.29):
    sign = 1 if y > 0 else -1
    for mat, start, end, size, sides in [
        ('rubber', -.09, .04, 1.18, 12), ('steel', .03, .11, 1, 12),
        ('black', .10, .125, .54, 6)
    ]:
        g.rod(mat, (x, y + sign * start, z), (x, y + sign * end, z), r * size, n=sides)


def shoulder(g):
    # A tall sloping heel with a scalloped edge visible in the rear view.
    g.loft('rubber', 'z', [
        (-4.2, -26.6, 0, .54, 1.22), (-3.82, -26.54, 0, 1, 1.77),
        (-1.6, -26.11, 0, 1.07, 2.12), (3, -25.86, 0, 1.12, 2.29),
        (6.74, -26.14, 0, 1.15, 2.16), (7.4, -26.2, 0, .92, 1.82)
    ], n=20, power=.58)
    for i in range(13):
        z = -3.32 + .805 * i
        x = -26.92 - .017 * (z - 2.1)**2
        w = 3.75 - .028 * (z - 2.1)**2
        g.box('polymer', (x, 0, z), (.43, w, .4), .11)
    panel(g, 'tan', [(-26.24, 7.07), (-23, 7.3), (-21.58, 4), (-22.44, .1),
                     (-20.7, -1.68), (-23.56, -3.9), (-26.5, -3.85),
                     (-25.5, 1)], 3.91, bevel=.21)
    # Negative space cuts into the upper beam as well as the lower strut.
    panel(g, 'black', [(-25.5, 6.7), (-5.85, 7.3), (-3.36, 6.6),
                       (-4.24, 4.65), (-14, 3.35), (-16.45, 2.06), (-24.63, 2.03)],
          3.7, bevel=.23)
    panel(g, 'tan', [(-25.74, 7.55), (-23.55, 8.18), (-14.5, 8.18),
                     (-10.9, 6.37), (-12.66, 4.31), (-17.09, 3.21), (-24.8, 3.21)],
          4.35, bevel=.3)
    g.loft('polymer', 'x', [
        (-25.67, 0, 7.24, 1.68, .47), (-24.46, 0, 7.55, 2.26, .91),
        (-15.59, 0, 7.56, 2.28, .96), (-12.32, 0, 6.8, 2.09, .7),
        (-12, 0, 6.64, 1.92, .4)], power=.49)
    panel(g, 'polymer', [(-25.87, -3.35), (-22, -3.96), (-17.55, -3.4),
                         (-6.11, 4.66), (-9.76, 5.55), (-18.67, -.89), (-24.66, -1.2)],
          2.88, bevel=.2)
    for s in SIDES:
        panel(g, 'black', [(-23.76, 5.52), (-14.43, 5.52), (-15.59, 4.45),
                            (-19.03, 3.83), (-23.49, 3.83)], .14, s * 2.195, .045)
        panel(g, 'tan', [(-22.8, -3.27), (-17.85, -2.72), (-9.6, 3.11),
                          (-11.55, 3.11), (-18.4, -1.77), (-21.2, -1.86)],
              .16, s * 1.47, .061)
        disc(g, -22.55, 2.25 * s, 4.64, .44)
        disc(g, -24.23, 1.96 * s, -.41, .5)
        for i in range(4):
            g.box('steel' if i < 3 else 'brass', (-20.8 + i * .85, s * 2.29, 4.67),
                  (.32, .1, .87), .04, (0, 34, 0))
    panel(g, 'steel', [(-8.63, 7.53), (-3.4, 8.05), (-1.3, 5.73), (-4.05, 2.94),
                       (-8.63, 4.19)], 3.94, bevel=.28)
    for x in (-7.81, -6.94, -6.07):
        g.box('black', (x, 0, 5.96), (.52, 4.13, 3.83), .24)


def grip(g):
    g.loft('polymer', 'z', [
        (z, z * .29, 0, a, b) for z, a, b in [
            (-8.2, 2.43, 1.54), (-7.86, 2.49, 1.82), (-7.32, 2.34, 1.74),
            (-5.93, 2.22, 1.68), (-2.82, 2.28, 1.68), (.6, 1.97, 1.61),
            (1.84, 2.36, 1.69), (3.02, 3.33, 1.86), (4.12, 3.76, 1.91)
        ]], n=20, power=.57)
    g.box('rubber', (-2.37, 0, -8.14), (4.75, 3.16, .64), .26)
    for s in SIDES:
        panel(g, 'rubber', [(-3.59, -7.41), (-1.55, -7.41), (.97, -.17),
                            (-.98, .44), (-2.1, -3.85)], .36, 1.56 * s, .09)
        for i in range(8):
            z = -6.93 + i * .86
            g.box('polymer', (.306 * z - .43, 1.76 * s, z),
                  (1.6, .14, .26), .057, (0, -16, 0))
    panel(g, 'black', [(1.26, -.4), (6.65, -.4), (8.19, 1.12), (8.73, 3.23),
                       (6.66, 3.21), (6.91, 1.54), (6.12, .27), (1.26, .27)], 1.6, bevel=.13)
    g.part("Osprey", "trigger")
    panel(g, 'steel', [(4.18, 3.4), (5.5, 3.4), (4.49, 1.89), (4.81, .78),
                       (4.06, 1.16), (3.84, 1.94)], .74)
    g.part("Osprey", "root")

def casing(g):
    g.loft('black', 'x', [
        (-5, 0, 5.84, 1.86, 2.13), (-4.65, 0, 5.8, 2.16, 2.44),
        (-1.9, 0, 5.76, 2.32, 3.36), (13.5, 0, 5.76, 2.32, 3.36),
        (15.5, 0, 6.12, 2.14, 2.86), (15.85, 0, 6.1, 2, 2.51)
    ], n=24, power=.46)
    panel(g, 'polymer', [(-4.24, 4.77), (-.4, 5.49), (14, 5.15),
                         (14.84, 3.04), (12.36, 1.66), (8.18, 1.66),
                         (6.59, 2.72), (-1.22, 2.39)], 4.4, bevel=.22)
    # A shallow raised dorsal channel catches the two long reflections in first person.
    panel(g, 'steel', [(-4.86, 8.44), (-2.07, 9.36), (14.17, 9.36),
                       (14.7, 8.47), (12.2, 8.16), (-1.64, 8.2), (-4.86, 7.3)],
          3.39, bevel=.16)
    g.box('rubber', (6, 0, 9.325), (14.46, 1.91, .24), .095)
    panel(g, 'black', [(-4.59, 8.59), (-2.12, 9.44), (-1.68, 9.44), (-1.68, 9.21),
                       (-4.59, 8.24)], 1.91, bevel=.04)
    for i in range(3):
        g.box('polymer', (-4 + i * .63, 0, 8.82 + .215 * i), (.28, 1.62, .14),
              .052, (0, -18, 0))
    for i in range(10):
        g.box('black', (-.92 + i * .46, 0, 9.48), (.22, 1.59, .12), .041)
    for s in SIDES:
        y = 2.32 * s
        panel(g, 'steel', [(-4.73, 7.16), (-1.76, 8.64), (13.75, 8.64),
                           (15.18, 7.85), (15.18, 6.11), (12.89, 4.86),
                           (1.36, 4.86), (-1.04, 5.63), (-4.51, 5.63)], .38, 2.2 * s, .12)
        panel(g, 'tan', [(-4.3, 5.08), (-1.53, 5.09), (.69, 4.24), (10.4, 4.24),
                         (8.62, 3.17), (1.14, 3.17), (-.67, 3.78), (-3.19, 3.78)],
              .26, y * .955, .08)
        disc(g, -1.6, y + .07 * s, 6.98, .36)
        disc(g, 11.57, y, 3.59, .26)
        g.box('polymer', (14.06, 2.41 * s, 7.15), (.95, .29, 2.51), .13)
        g.box('brass', (14.06, 2.566 * s, 6.63), (.63, .064, .33), .025)
        g.box('black', (4.11, 1.42 * s, 9.26), (8.71, .21, .22), .076)
    # The two faces have different relief. These are closed decorative skins.
    panel(g, 'black', [(-.42, 5.7), (1.38, 7.94), (12.87, 7.94), (11.26, 5.7)],
          .18, 2.45, .05)
    panel(g, 'tan', [(2.69, 6.07), (3.97, 7.61), (11.78, 7.61), (10.72, 6.07)],
          .13, 2.56, .046)
    for i in range(2):
        g.box('brass', (1.06 + .86 * i, 2.564, 6.8), (.44, .11, 1.86), .042, (0, 38, 0))
    for i in range(5):
        g.box('black', (6.99 + i * .71, 2.64, 6.88), (.27, .09, 1.13), .04, (0, 38, 0))
    g.box('rubber', (7.36, -2.42, 6.92), (9.74, .23, 2.74), .09)
    g.part("Osprey", "bolt")
    panel(g, 'edge', [(3.12, 6.1), (3.12, 7.54), (3.62, 7.99), (11.67, 7.99),
                      (11.67, 6.65), (10.96, 5.93), (3.35, 5.93)], .18, -2.56, .066)
    g.box('steel', (7.58, -2.65, 6.29), (6.59, .06, .28), .021)
    g.part("Osprey", "root")
    for x in (.12, .91):
        g.box('brass', (x, -2.43, 6.87), (.36, .12, 1.53), .049, (0, 31, 0))


def foregrip(g):
    g.part("Osprey", "pump")
    # Broad flared ends, stepped side pads and a dark rubber belly.
    g.loft('tan', 'x', [
        (15.65, 0, 3.36, 2.08, 2.06), (16.15, 0, 3.36, 2.38, 2.42),
        (17.59, 0, 3.38, 2.38, 2.49), (19.57, 0, 3.56, 2.14, 2.15),
        (27.8, 0, 3.56, 2.14, 2.15), (30.63, 0, 3.32, 2.43, 2.51),
        (32.73, 0, 3.29, 2.56, 2.62), (33.17, 0, 3.36, 2.3, 2.39)
    ], n=20, power=.54)
    g.loft('rubber', 'x', [
        (16.34, 0, 2.4, 2.23, 1.79), (17.23, 0, 2.38, 2.48, 1.87),
        (20, 0, 2.79, 2.19, 1.75), (27, 0, 2.79, 2.19, 1.75),
        (31.46, 0, 2.42, 2.44, 1.9), (32.58, 0, 2.38, 2.35, 1.8)
    ], n=20, power=.53)
    for s in SIDES:
        panel(g, 'polymer', [(16.46, 2.52), (16.46, 4.91), (17.04, 5.47),
                             (29.32, 5.47), (31.42, 3.2), (31.42, 1.62),
                             (26.08, 1.83), (20.36, 1.83), (17.26, 1.28)],
              .46, 2.17 * s, .14)
        for i in range(8):
            x = 17.14 + i * 1.64
            d = abs(3.5 - i) / 3.5
            z = 2 - .51 * d
            panel(g, 'black', [(x, z + .34), (x, 4.58), (x + .42, 5.08), (x + 1.13, 5.08),
                               (x + 1.13, 3.3), (x + .84, 2.84), (x + .84, z)],
                  .4, (2.43 + .09 * d) * s, .118)
            g.box('steel', (x + .53, (2.64 + .09 * d) * s, 4.54),
                  (.54, .08, .17), .03)
        disc(g, 32, 2.53 * s, 3.74, .32)
        g.box('brass', (31.39, 2.49 * s, 4.79), (1.88, .22, .37), .09, (0, 0, 0))
    for i in range(8):
        d = (abs(3.5 - i) / 3.5)**2
        g.box('polymer', (17.58 + 1.64 * i, 0, 1.1 - .5 * d), (.92, 3.65, .49), .192)
    g.part("Osprey", "root")


def nose(g):
    tube(g, 'black', 7, [(13, 1.47), (43, 1.47), (44.2, 1.38), (58, 1.38)], 32)
    tube(g, 'steel', 3.78, [(14, 1.24), (53.29, 1.24), (53.44, 1.12)], 28)
    tube(g, 'black', 3.78, [(34.67, 1.27), (49.43, 1.27)])
    for x in (35, 36.12, 48, 48.77):
        tube(g, 'steel', 3.78, [(x, 1.27), (x + .15, 1.36), (x + .42, 1.36), (x + .52, 1.27)])
    panel(g, 'polymer', [(49.82, 3), (50.64, 2.33), (52.78, 2.33), (53.49, 3.03),
                         (53.49, 7.84), (52.82, 8.55), (50.43, 8.55), (49.82, 7.85)],
          3.13, bevel=.32)
    for s in SIDES:
        disc(g, 51.62, s * 1.57, 5.34, .51)
    tube(g, 'black', 3.78, [(53.42, 1.4), (53.61, 1.52), (55.51, 1.52), (55.93, 1.2)])
    tube(g, 'brass', 3.78, [(53.84, 1.55), (54.21, 1.55)])
    tube(g, 'steel', 3.78, [(55.84, 1.22), (56, 1.14), (56.11, .77)])
    tube(g, 'rubber', 3.78, [(56.08, .72), (56.15, .68)])
    # Closed, recessed face on the end of the upper silhouette.
    tube(g, 'steel', 7, [(56.74, 1.38), (57.05, 1.63), (59.62, 1.63),
                         (60, 1.4), (60, 1.16), (59.78, 1.09), (58.51, 1.09)], 32)
    tube(g, 'rubber', 7, [(58.39, 1.12), (58.55, 1.12)])
    for i in range(16):
        a = tau * i / 16
        g.box('black', (58.3, 1.608 * cos(a), 7 + 1.608 * sin(a)),
              (1.71, .17, .27), .05, (360 * i / 16, 0, 0))

def crown(g):
    # Three stepped shells over the long spine. Open gaps separate the shoulders.
    for i, (start, end) in enumerate([(15.23, 24.36), (24.74, 34.05), (34.43, 43.81)]):
        h = 9.02 - i * .14
        panel(g, 'polymer', [(start, 7.6), (start + .66, h), (end, h),
                             (end - .47, h - 1.18), (end - 1.95, 6.42), (start, 6.42)],
              3.64 - i * .09, bevel=.34)
        for s in SIDES:
            y = s * (1.825 - i * .045)
            panel(g, 'rubber', [(start + .55, 6.88), (start + 1.09, h - .64),
                                (end - .8, h - .64), (end - 2.26, 6.88)],
                  .14, y, .047)
            for x in (start + 2.08, start + 3.69, start + 5.3):
                g.box('steel', (x, y + s * .081, (h + 6.24) / 2),
                      (.55, .22, 1.71 - .12 * i), .094, (0, 29, 0))
            g.box('tan', ((start + end) / 2, 1.14 * s, h),
                  (end - start - 1.51, .38, .16), .068)
        for j in range(3):
            g.box('black', (start + 2 + j * 2.43, 0, h + .022), (1.76, 1, .14), .06)
    # A fork instead of a ring. The middle of the image stays open above the post.
    g.box('black', (5.66, 0, 9.56), (4.38, 3.74, .57), .24)
    g.box('steel', (5.43, 0, 9.94), (3.62, 3.24, .38), .14)
    g.box('polymer', (5.29, 0, 10.36), (3.61, 2.82, .73), .22)
    g.box('rubber', (4.62, 0, 10.77), (2.36, 1.69, .46), .15)
    for s in SIDES:
        g.box('black', (4.97, .98 * s, 11.03), (2.54, .71, 2.15), .22, (-17 * s, 0, 0))
        g.box('brass', (3.677, 1.122 * s, 11.66), (.16, .276, .53), .054, (-17 * s, 0, 0))
        g.box('edge', (3.596, 1.078 * s, 11.51), (.05, .2, .089), .014, (-17 * s, 0, 0))
        panel(g, 'steel', [(3.67, 9.99), (3.67, 10.72), (4.19, 11.76),
                           (5.79, 11.76), (7.41, 9.99)], .42, s * 1.492, .102)
        disc(g, 4.98, 1.73 * s, 10.85, .355)
    g.box('black', (51.72, 0, 8.82), (4.16, 2.74, .86), .27)
    for s in SIDES:
        panel(g, 'black', [(49.94, 8.82), (50.85, 11.91), (51.19, 12.32),
                           (51.97, 12.32), (53.39, 8.87)], .41, s * 1.01, .12)
        disc(g, 51.62, s * 1.23, 9.75, .257)
    g.box('steel', (51.49, 0, 10.29), (.94, .46, 2.41), .13)
    g.box('brass', (51.43, 0, 11.63), (.9, .397, .74), .08)
    g.box('edge', (50.965, 0, 11.88), (.075, .288, .144), .031)


def build(g):
    g.part("Osprey", "root")
    for section in (shoulder, grip, casing, foregrip, nose, crown):
        section(g)
        parts = g.parts["Osprey"]
        tris = sum(len(f) - 2 for _, faces, *_ in parts for f in faces)
        print(section.__name__, tris, flush=True)

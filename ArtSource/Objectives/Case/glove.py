"""Original right-hand model for the case. Dimensions are centimetres in the contact pose."""

from math import copysign, cos, radians, sin, tau


LINER = "#23272a"
RUBBER = "#373d3e"
CANVAS = "#515c56"
SAGE = "#738074"
EDGE = "#a9af97"
SIGNAL = "#ff6933"


def build(emit):
    """Keep the two moving sections separate and overlap the fabric at each pivot."""
    def skin(rings, color, part="Glove", smooth=True):
        size = len(rings[0])
        end = (len(rings) - 1) * size
        faces = [list(reversed(range(size))), list(range(end, end + size))]
        for offset in range(0, end, size):
            for i in range(size):
                a, b = offset + i, offset + (i + 1) % size
                faces.append([a, b, b + size, a + size])
        emit(part, [v for ring in rings for v in ring], faces, color, smooth)

    def tube(profile, color, part="Glove", count=12, power=.78):
        # A tilted cross section follows the curled digits past vertical.
        def rounded(n):
            return copysign(abs(n) ** power, n)

        rings = []
        for x, y, z, width, depth, angle in profile:
            tilt = radians(angle)
            ring = []
            for i in range(count):
                phase = tau * i / count
                side = width * rounded(cos(phase))
                up = depth * rounded(sin(phase))
                ring.append((x - up * sin(tilt), y + side, z + up * cos(tilt)))
            rings.append(ring)
        skin(rings, color, part)

    def pad(x, y, z, length, width, height, color, rise=0, drift=0, part="Glove"):
        # z is the top centre. The two bevels catch a narrow rim of light.
        rings = []
        for scale, level in ((.93, -height), (1, -.4 * height), (.85, 0)):
            ring = []
            for u, v in ((-4, -5), (4, -5), (5, -3), (5, 3), (4, 5), (-4, 5), (-5, 3), (-5, -3)):
                t = u * .1 * scale
                ring.append((x + t * length, y + v * .1 * scale * width + drift * t, z + level + t * rise))
            rings.append(ring)
        skin(rings, color, part, False)

    # Gathered sleeve, wrist seal and adjustable band.
    tube([
        (-44, 14, 11.6, 6.3, 5.9, -10),
        (-37, 11.4, 10.1, 5.8, 5.3, -18),
        (-34, 10.4, 9.8, 6.2, 5.5, 1),
        (-32.8, 10, 9.6, 6, 5.1, 4),
        (-32.1, 9.8, 9.6, 5, 4.5, 4),
        (-30, 9.3, 9.3, 5.8, 5.4, -16),
        (-27.7, 8.3, 8.8, 5.4, 5, -16),
        (-26.5, 8, 8.5, 4.7, 4.6, -8),
        (-25.3, 7.6, 8.3, 5.3, 4.9, 0),
        (-24.5, 7.2, 8.2, 5, 4.8, 0),
        (-23.6, 7, 7.9, 4, 3.9, 0),
        (-22, 6.6, 7.5, 4.8, 4.2, -10),
        (-20.7, 6.1, 7.2, 4.4, 3.8, -10),
        (-19, 5.7, 6.7, 3.4, 3, 0),
    ], CANVAS, count=20, power=.9)

    def cuff(start, end, width, depth, color):
        tube([(x, 5.2 - .32 * (x + 17), 6.2 - .25 * (x + 17), width * s, depth * s, 0)
              for x, s in ((start, .93), (.9 * start + .1 * end, 1), (.1 * start + .9 * end, 1),
                           (end, .93))], color, count=16)

    cuff(-21, -16.3, 4.25, 3.55, LINER)
    cuff(-20.1, -17.3, 4.37, 3.68, RUBBER)
    for pos in (-19.95, -17.63):
        cuff(pos, pos + .16, 4.42, 3.72, SAGE)
    pad(-18.75, 4.9, 10.52, 2.45, 4.9, .86, LINER, -.61, -.8)
    pad(-18.75, 4.85, 10.65, 1.65, 4.2, .28, CANVAS, -.41, -.53)
    for i in range(5):
        pad(-18.75, 3.65 + .52 * i, 10.71, 1.28, .2, .12, SIGNAL if i == 0 else RUBBER, -.32, -.41)

    # Palm. The prominent radial side rolls under the thumb.
    tube([
        (-18, 5.4, 6.25, 3.6, 3.1, 0),
        (-16.4, 5, 5.85, 3.78, 3, 0),
        (-15.7, 4.72, 5.68, 3.76, 2.72, 0),
        (-14.6, 4.15, 5.45, 4.04, 2.7, 0),
        (-12, 3.4, 4.82, 4.44, 2.42, 0),
        (-10, 3.05, 4.65, 4.55, 2.12, 0),
        (-8.4, 3.05, 4.36, 4.48, 1.82, 0),
        (-7.35, 3, 4.08, 3.93, 1.46, 0),
        (-6.85, 3, 4, 3.15, .95, 0),
    ], RUBBER, count=20, power=.7)
    pad(-13.1, 3.8, 7.88, 6, 6.85, 1.8, LINER, -2.22, -1.96)
    pad(-13.1, 3.8, 8.02, 5.55, 6.28, .52, CANVAS, -2.05, -1.81)
    for side in (-1, 1):
        for i in range(9):
            d = (i - 4) * .46
            pad(-13.1 + d, 3.8 + side * 2.49 - .326 * d, 8.05 - .37 * d,
                .32, .073, .08, EDGE, -.118, -.104)

    # Split flight mark on the back of the hand.
    pad(-13.55, 3.95, 8.34, 3.5, 3.85, .42, RUBBER, -1.295, -1.14)
    for d, color in ((-.53, EDGE), (.46, SIGNAL)):
        for side in (-1, 1):
            pad(-13.55 + d, 3.95 + side * .69 - .326 * d, 8.41 - .37 * d,
                .86, .59, .12, color, -.318, -.28 - side * .94)

    # Thumb and a reinforced saddle between the palm and first joint.
    tube([
        (-15.8, 3.2, 5.22, 1.35, 2, 0),
        (-14, 1.25, 4.74, 2, 2.3, -10),
        (-12, -.46, 4.37, 1.92, 1.93, -10),
        (-11, -1.37, 4.08, 1.58, 1.61, -12),
        (-10.2, -2.03, 3.88, 1.39, 1.35, -18),
        (-8.8, -2.76, 3.46, 1.3, 1.31, -23),
        (-8.25, -2.94, 3.08, 1.17, 1.21, -32),
        (-7.1, -3.25, 2.46, 1.13, 1.15, -28),
        (-6.46, -3.25, 2.22, 1, .99, -25),
        (-6.1, -3.25, 2.1, .67, .7, -22),
        (-5.93, -3.25, 2.05, .32, .33, -22),
    ], LINER)
    pad(-12.2, -.28, 6.67, 3.96, 2.4, 1.1, CANVAS, -2.1, -3.42)
    pad(-9.24, -2.48, 5.04, 2.04, 1.94, .72, SAGE, -.7, -1.02)
    pad(-7.12, -3.18, 3.89, 1.66, 1.64, .69, RUBBER, -.97, -.43)

    # Four floating knuckle guards, offset along the arc of the metacarpals.
    for x, y, z in ((-8.8, .03, 6.37), (-8.45, 2.12, 6.67), (-8.9, 4.31, 6.71), (-9.72, 6.42, 6.62)):
        pad(x, y, z, 2.97, 2.06, 1.4, LINER, -1.1, -.46)
        pad(x, y, z + .18, 2.61, 1.81, .58, SAGE, -.97, -.41)
        pad(x + .42, y - .06, z + .09, .54, 1.31, .12, CANVAS, -.2, -.08)

    # Three flexed fingers. Shorten the outer digits and roll the tips inwards.
    for x, y, scale in ((-7.5, 2.13, 1), (-7.96, 4.28, .96), (-8.87, 6.3, .84)):
        profile = [
            (-1.36, 4.41, 1.13, 1.32, 4), (0, 4.43, 1.06, 1.15, 10),
            (1, 4.61, 1, 1.02, 12), (2.43, 4.94, .98, 1, 9),
            (3.3, 5.02, 1, 1.03, -5), (3.76, 4.89, .99, 1, -25),
            (4.28, 4.45, .96, .94, -53), (4.62, 3.75, .91, .9, -77),
            (4.66, 3.12, .89, .86, -97), (4.5, 2.64, .88, .85, -120),
            (4, 2.21, .89, .85, -150), (3.24, 2.04, .85, .82, -176),
            (2.72, 2.1, .71, .71, -190), (2.46, 2.16, .43, .46, -195),
            (2.33, 2.21, .2, .2, -200),
        ]
        tube([(x + dx * scale, y, 4.43 + (z - 4.43) * scale, w * scale, h * scale, a)
              for dx, z, w, h, a in profile], LINER)
        pad(x + 1.53 * scale, y, 4.43 + 1.49 * scale, 2.11 * scale, 1.62 * scale,
            .51, CANVAS, .42 * scale)
        pad(x + 3.55 * scale, y, 4.43 + 1.77 * scale, 1.62 * scale, 1.68 * scale,
            .73, RUBBER, -.32 * scale)
        for d in (-.32, 0, .32):
            pad(x + (3.55 + d) * scale, y, 4.43 + (1.84 - d * .2) * scale, .17, 1.27 * scale,
                .14, SAGE, -.034)

    # Extended forefinger. MCP (-7.5, 0, 3.8), PIP (-3.5, 0, 2.4).
    tube([
        (-8.55, 0, 4.08, 1.05, 1.27, -16), (-7.5, 0, 3.8, 1.12, 1.23, -18),
        (-6.4, 0, 3.46, 1.02, 1.09, -19), (-4.65, 0, 2.82, .97, .99, -20),
        (-3.61, 0, 2.45, 1, 1.03, -22), (-3.14, 0, 2.24, .93, .97, -25),
        (-2.81, 0, 2.11, .65, .71, -26), (-2.66, 0, 2.04, .31, .34, -26),
    ], LINER, "Index")
    pad(-5.65, 0, 4.47, 2.72, 1.72, .6, CANVAS, -1.04, part="Index")
    pad(-5.03, 0, 4.29, .45, 1.5, .15, SIGNAL, -.17, part="Index")
    tube([
        (-4.26, 0, 2.68, .68, .75, -24), (-3.5, 0, 2.4, 1.01, 1.05, -24),
        (-2.21, 0, 1.78, .95, .96, -25), (-1.75, 0, 1.57, .87, .87, -25),
        (-.8, 0, 1.16, .94, .92, -20), (-.37, 0, 1.02, .94, .93, -10),
        (0, 0, .92, .91, .92, 0), (.44, 0, .9, .8, .83, 0),
        (.76, 0, .89, .56, .57, 0), (.94, 0, .89, .23, .26, 0),
    ], RUBBER, "Tip")
    for d in (-.42, 0, .42):
        pad(-3.23 + d, 0, 3.6 - .46 * d, .27, 1.54, .38, SAGE, -.124, part="Tip")
    pad(-1.02, 0, 2.37, 1.95, 1.48, .64, LINER, -.95, part="Tip")

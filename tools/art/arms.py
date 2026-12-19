"""Ambidextrous operator skeleton and fitted gloves in the shared rifle pose."""

from math import atan2, cos, exp, sin, sqrt, tau


def _offset(point, direction, length=1):
    return tuple(a + b * length for a, b in zip(point, direction))


def _diff(a, b):
    return _offset(a, b, -1)


def _dot(a, b):
    return sum(i * j for i, j in zip(a, b))


def _unit(a):
    length = sqrt(_dot(a, a))
    return tuple(i / length for i in a)


def _cross(a, b):
    x, y, z = a
    i, j, k = b
    return y * k - z * j, z * i - x * k, x * j - y * i


def _mix(a, b, t):
    return _offset(a, _diff(b, a), t)


def _frame(axis, hint):
    v = _unit(_cross(axis, hint))
    return _unit(_cross(v, axis)), v


def _shell(g, mat, rows):
    """Stitch equally sampled rings with closed ends."""
    n = len(rows[0])
    faces = [tuple(reversed(range(n)))]
    for j in range(len(rows) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range((len(rows) - 1) * n, len(rows) * n)))
    g.mesh(mat, [p for row in rows for p in row], faces, smooth=True, ring_size=n)


def _sweep(g, mat, path, hint, n=12, power=1.0, fixed_axis=None):
    """Sweep padded panels and joint envelopes. Each station carries two radii."""
    rows = []
    for j, (center, width, depth) in enumerate(path):
        axis = fixed_axis or _unit(_diff(path[min(j + 1, len(path) - 1)][0], path[max(j - 1, 0)][0]))
        u, v = _frame(axis, hint)
        ring = []
        for i in range(n):
            angle = tau * (i + .5) / n
            ca, sa = cos(angle), sin(angle)
            x = width * (1 if ca > 0 else -1) * abs(ca) ** power
            y = depth * (1 if sa > 0 else -1) * abs(sa) ** power
            ring.append(_offset(_offset(center, u, x), v, y))
        rows.append(ring)
    _shell(g, mat, rows)


# Finger paths are relative to the grip socket. Joint heads define the flexion
# creases, the fourth point sets the distal direction and fingertip envelope.
_GRIP = (33, -12, 134)
_ARMS = {
    'l': ((3, 19, 141), (25, 14, 119), (48, -7, 132), (54, -12, 135)),
    'r': ((3, -19, 141), (7, -27, 112), (27, -15, 130), (33, -15, 134)),
}
_PATHS = {
    # Sweep the firing thumb under the stock wrist before curling it up.
    # The supporting thumb lies along the far side of the handguard.
    'thumb_l': [(16.51, 4.12, .31), (18.2, 4.01, 3.58), (20.89, 3.57, 5.03), (23.55, 3.22, 5.34)],
    'thumb_r': [(-5.07, -1.02, -2.6), (-4.65, 1.89, -1.97), (-2.67, 2.78, .31), (.44, 2.55, 1.14)],
    'index_r': [(.62, -3.17, 1.81), (4.17, -3.27, 2.2), (6.64, -3.45, 2.31), (8.85, -3.13, 1.88)],
}
for _i, _finger in enumerate(('index', 'middle', 'ring', 'pinky')):
    _x = (24.26, 22.04, 19.92, 17.95)[_i]
    _h = (6.27, 6.98, 6.3, 5.19)[_i]
    _fan = (.47, .12, -.04, -.32)[_i]
    _PATHS[_finger + '_l'] = [
        (_x, -.67, 1.02), (_x + .38 * _fan, -3.32, 1.77),
        (_x + .77 * _fan, -3.58, _h - 1.8), (_x + _fan, -3.08, _h)
    ]
    if _i:
        _z = (0, -1.16, -3.21, -5.13)[_i]
        _x = .28 * _z
        _PATHS[_finger + '_r'] = [
            (_x + .35, -2.81, _z + .55), (_x + 3.31, -1.91, _z),
            (_x + 3.31, 1.68, _z - .09), (_x + .48, 2.68, _z + .12)
        ]


def _finger_names(key):
    name, side = key.split('_')
    return [f'{name}_{i:02}_{side}' for i in (1, 2, 3)]


def _bones():
    bones = {}
    for side, (s, e, w, p) in _ARMS.items():
        bones['upperarm_' + side] = s, e, 'clavicle_' + side
        bones['lowerarm_' + side] = e, w, 'upperarm_' + side
        bones['hand_' + side] = w, p, 'lowerarm_' + side
    for key, path in _PATHS.items():
        parent = 'hand_' + key[-1]
        for name, a, b in zip(_finger_names(key), path, path[1:]):
            bones[name] = _offset(_GRIP, a), _offset(_GRIP, b), parent
            parent = name
    return bones


BONES = _bones()


def _blend(a, b, t):
    if t >= 1:
        return {b: 1.0}
    if t <= 0:
        return {a: 1.0}
    return {a: 1.0 - t, b: t}


def _sleeve(g, side, modern):
    shoulder, elbow, wrist, _ = _ARMS[side]
    upper, fore = _diff(elbow, shoulder), _diff(wrist, elbow)
    a, b = _unit(upper), _unit(fore)
    tangent, outside = _unit(_offset(a, b)), _unit(_diff(a, b))
    width = _unit(_cross(b, a))
    na, nb = _cross(width, a), _cross(width, b)
    mat = 'twill' if modern else 'wool'

    def weights(x, y, z):
        point = x, y, z
        along = _dot(_diff(point, shoulder), a)
        if along < 5 and _dot(_diff(point, elbow), tangent) < 0:
            return _blend('clavicle_' + side, 'upperarm_' + side, .65 + along * .07)
        return _blend('upperarm_' + side, 'lowerarm_' + side,
                      .5 + _dot(_diff(point, elbow), tangent) / 17)

    g.part('Arms', weights)
    rows = []
    segments = 24
    sign = 1 if side == 'l' else -1

    def section(center, normal, radius):
        return [_offset(_offset(center, normal, radius * cos(tau * i / segments)),
                        width, .95 * radius * sin(tau * i / segments)) for i in range(segments)]

    # Round the shoulder into a set-in sleeve. Leave extra cloth below the
    # deltoid and through the elbow, then gather it into the glove cuff.
    for d, r in [(-7.3, 2.9), (-6.14, 5.26), (-4.65, 7.07), (-2.72, 8.29),
                 (-1.24, 8.87), (0, 9.16), (1.72, 9.03), (3.4, 8.84),
                 (5.16, 8.53), (7.21, 8.31), (9.1, 8.12), (11.4, 7.94), (13.19, 7.82)]:
        rows.append(section(_offset(shoulder, a, d), na, r))

    # Contract the inside of the miter on the bent arm. The outer side has
    # a longer arc, with room for an inset reinforcement across the point.
    start = section(_offset(elbow, a, -15.85), na, 7.51)
    end = section(_offset(elbow, b, 15.15), nb, 6.62)
    miter = section(elbow, outside, 7.14)
    for i, p in enumerate(miter):
        radial = _dot(_diff(p, elbow), outside)
        gain = 1.94 if radial > 0 else .7
        miter[i] = _offset(p, outside, radial * (1 / _dot(na, outside) - 1) * gain)
    for j in range(23):
        t = j / 22
        rows.append([_mix(_mix(p, m, t), _mix(m, q, t), t) for p, q, m in zip(start, end, miter)])
    for t, r in [(.11, 6.51), (.22, 6.43), (.33, 6.3), (.43, 6.18), (.54, 6.02),
                 (.63, 5.92), (.74, 5.79), (.84, 5.64), (.9, 5.55), (.95, 4.93), (1, 4.21)]:
        along = 15.15 + (sqrt(_dot(fore, fore)) - 21.60) * t
        rows.append(section(_offset(elbow, b, along), nb, r))

    # Each dart takes up fabric on one side, then spills it over a lip.
    # Steer these independently so compression radiates from the inside of
    # the elbow and steepens at the cuff instead of forming concentric bands.
    darts = (
        # row, rake around bend, skew across arm, depth, width in rows
        (8.3, 2.6, 1.1, .61, 1.20), (12.8, -2.9, -.8, .83, 1.21),
        (16.7, 2.15, -.41, 1.19, 1.05), (20.6, -2.84, 1.18, 1.03, .92),
        (24.3, .46, -1.6, .88, 1.02), (27.7, 3.27, .7, 1.14, 1.18),
        (31.8, -2.58, -.5, 1.18, 1.02), (34.6, .81, -1.21, .94, .94),
        (38.2, 1.96, .7, .81, .94), (42.5, -.8, .6, .78, 1.09),
    )
    centers = []
    for j, row in enumerate(rows):
        center = tuple(sum(axis) / segments for axis in zip(*row))
        centers.append(center)
        for i, p in enumerate(row):
            theta = tau * i / segments
            x, y = cos(theta), sign * sin(theta)
            drape = sin(6 * theta + j * .21 + sign) * .27 + sin(9 * theta - j * .33) * .13
            drape += sin(3 * theta + j * .33) * .24
            for index, (at, rake, skew, depth, span) in enumerate(darts):
                phase = index * 2.13 + sign * .52
                d = (j - at - rake * x - skew * y - .48 * sin(2 * theta + phase)) / span
                if abs(d) < 4:
                    strength = depth * (.61 + .39 * cos(theta * 2 + phase))
                    drape += strength * (exp(-.65 * (d - 1.13)**2) - 1.21 * exp(-1.26 * d**2))
            radial = _unit(_diff(p, center))
            # A fully contracted inside bend takes up slack along the
            # seam. Excess relief here would invert the innermost quads.
            bend = exp(-((j - 24) / 8)**2)
            tension = 1 - bend * (max(0, -x)**.7 + .73 * max(0, x)**3)
            drape *= tension * min(1, j / 4, (len(rows) - j - 1) / 3)
            row[i] = _offset(p, radial, drape)
    _shell(g, mat, rows)

    def cloth(j, index, lift):
        # Sample the finished sleeve so tailoring follows the same skin
        # weights and folds at both ends of a moving joint.
        i = int(index // 1)
        k = int(j)

        def ring(r):
            return _mix(rows[r][i % segments], rows[r][(i + 1) % segments], index - i)

        p = _mix(ring(k), ring(k + 1), j - k)
        axis = _mix(centers[k], centers[k + 1], j - k)
        return _offset(p, _unit(_diff(p, axis)), lift)

    # Narrow scuff panel across the outside bend. Round its corners and
    # topstitch the reinforced edges without flattening the fabric underneath.
    panel = []
    for j in range(16, 34):
        half = (1.4, 2.37, 2.88, 3.32)[min(j - 16, 33 - j, 3)]
        bias = sign * (.67 + .31 * sin(.49 * j))
        panel.append([cloth(j, bias + k * half / 4, .24) for k in range(-4, 5)] +
                     [cloth(j, bias + k * half / 4, -.31) for k in range(4, -5, -2)])
    _shell(g, 'canvas' if modern else 'wool', panel)
    for k in (0, 8):
        _sweep(g, mat, [(p[k], .093, .093) for p in panel], width, 4)

    # Side seam from the sleeve cap to the padded wrist. Turn the seam
    # forward at the elbow with the twist of the forearm.
    line = [cloth(j, sign * (6.56 + .75 * sin(.145 * j)), .06) for j in range(4, 46)]
    _sweep(g, mat, [(p, .117, .117) for p in line], width, 4)
    crown = [cloth(4.5 + .68 * cos(tau * i / segments), i, .06) for i in range(segments + 1)]
    _sweep(g, mat, [(p, .12, .12) for p in crown], a, 4)

    # Bias-cut bellows pocket. Its body billows between stitched edges, the
    # free lower edge of the flap stands proud over a shadowed return.
    bearing = atan2(width[1] * sign, na[1] * sign) * segments / tau

    def pocket(j, u, lift):
        slope = (.61 + sign * .13) * u
        offset = (j - 10) * .082 + 2.54 * u
        bulge = (1 - u*u) * (.36 + .14 * sin(j * .92 + u * 3))
        return cloth(j + slope, bearing + sign * offset, lift + bulge)

    def layer(material, contour, border):
        patch = []
        for j, span, height in contour:
            top = [pocket(j, span * i / 4, height) for i in range(-4, 5)]
            back = [pocket(j, span * i / 4, border) for i in range(4, -5, -2)]
            patch.append(top + back)
        _shell(g, material, patch)

    layer(mat, [(6.27, .9, .18), (6.6, 1, .51), (8, 1, .58), (9, 1, .72),
                (10, 1, .65), (11, 1, .61), (12, 1, .66), (13, .96, .54),
                (13.52, .78, .29)], -.61)
    layer(mat, [(5.9, .89, .25), (6.16, 1.03, .77), (7.6, 1.06, 1.11),
                (8.38, 1, 1.24), (8.63, .85, 1.16)], .07)
    if modern:
        layer('canvas', [(9, .62, .81), (9.25, .71, .91), (10.24, .71, .88),
                         (11.38, .68, .86), (11.65, .61, .8)], .29)
    for u in (-.68, .68):
        g.rod('black' if modern else 'brass', pocket(7.91, u, 1.12),
              pocket(7.91, u, 1.32), .36, 8)
    for i in range(-7, 7):
        g.rod('canvas' if modern else 'webbing', pocket(8.27, i / 8, 1.25),
              pocket(8.27, (i + .67) / 8, 1.25), .053, 4)
    for u in (-.92, .92):
        for j in range(8):
            station = 8.88 + j * .49
            g.rod('webbing' if modern else 'leather', pocket(station, u, .69),
                  pocket(station + .27, u, .69), .058, 4)


def _watch(g, wrist, axis, modern):
    normal, lateral = _frame(axis, (0, 0, 1))
    pivot = _offset(_offset(wrist, axis, -5.42), normal, 4.36)
    bezel = 'polymer' if modern else 'edge'

    def face(height, angle=0, radius=0):
        p = _offset(pivot, normal, height)
        p = _offset(p, axis, radius * sin(angle))
        return _offset(p, lateral, radius * cos(angle))

    for lo, hi, r, mat in ((-.35, .59, 2.08, bezel), (.58, .83, 2.02, 'steel'),
                           (.82, .96, 1.85, bezel), (.94, .985, 1.68, 'black')):
        g.rod(mat, face(lo), face(hi), r, 24)
    for i in range(12):
        t = tau * i / 12
        g.rod('brass' if i % 3 == 0 else 'edge', face(.99, t, 1.16),
              face(.99, t, 1.52), .087 if i % 3 == 0 else .052, 4)
    for angle, r, mat in ((-.85, .86, 'edge'), (.98, 1.25, 'edge'), (2.85, 1.48, 'brass')):
        g.rod(mat, face(1.05, angle, -.25), face(1.05, angle, r), .065, 6)
    g.rod('brass', face(.97), face(1.17), .155, 10)
    g.rod(bezel, face(.28, -tau / 4, 1.9), face(.28, -tau / 4, 2.38), .32, 12)


def _cuff(g, side, modern):
    _, elbow, wrist, _ = _ARMS[side]
    axis = _unit(_diff(wrist, elbow))

    def weights(x, y, z):
        d = _dot(_diff((x, y, z), wrist), axis)
        return _blend('lowerarm_' + side, 'hand_' + side, (d + 2.4) / 5.2)

    g.part('Arms', weights)
    band = 'rubber' if modern else 'leather'
    base = 'glove' if modern else 'leather'

    def cuff(mat, sections):
        # Pinch the gathered leather toward the fastener. Keep the strap
        # and watch seat smooth, varying the creases either side of them.
        up, across = _frame(axis, (0, 0, 1))
        rows = []
        for d, r in sections:
            gather = min(1, max(0, abs(d + 5.43) - 1.2) / 1.3)
            row = []
            for i in range(16):
                theta = (i + .5) * tau / 16
                radius = r + gather * (.18 * sin(5 * theta - .9 * d) + .09 * cos(3 * theta + d))
                station = d + gather * (.24 * cos(theta + .32 * d) + .13 * sin(3 * theta))
                p = _offset(wrist, axis, station)
                row.append(_offset(_offset(p, up, radius * cos(theta)), across, radius * .96 * sin(theta)))
            rows.append(row)
        _shell(g, mat, rows)

    cuff(base, [(-8.8, 4.5), (-8.15, 5.31), (-7.3, 5.12), (-6.9, 4.78),
                (-4.2, 4.38), (-3.3, 4.49), (-2.85, 4.14), (-1.35, 3.94),
                (-.81, 3.77), (.38, 3.49), (1.47, 3.11), (2.48, 2.35), (3.15, 1.72)])
    cuff(band, [(-6.83, 4.78), (-6.63, 4.97), (-4.23, 4.69), (-4.13, 4.32)])
    for d, r in ((-7.42, 5.19), (-3.33, 4.57), (-1.4, 4.04)):
        cuff('canvas' if modern else 'webbing', [(d - .13, r - .14), (d, r), (d + .15, r - .15)])
    if side == 'l':
        _watch(g, wrist, axis, modern)

    # A short overlapping tab on the outside of each wrist.
    out, tangent = _frame(axis, (0, 1 if side == 'l' else -1, 0))

    def closure(d, angle, r):
        p = _offset(wrist, axis, d)
        return _offset(_offset(p, out, cos(angle) * r), tangent, sin(angle) * r)

    tab = []
    for i in range(-4, 5):
        angle, half = i * .145, 1.17 if abs(i) < 4 else .86
        tab.append([closure(-5.45 + sign * half, angle, r - sign * .12)
                    for sign, r in ((-1, 4.26), (-1, 4.96), (1, 4.96), (1, 4.26))])
    _shell(g, 'canvas' if modern else 'leather', tab)
    for angle in (-.31, .31):
        g.rod('black', closure(-5.45, angle, 4.88), closure(-5.45, angle, 5.08), .45, 10)
        g.rod('steel' if modern else 'brass', closure(-5.45, angle, 5.05),
              closure(-5.45, angle, 5.14), .29, 10)


def _palm(g, side, modern):
    across = (0, 0, 1) if side == 'r' else (1, 0, 0)
    base = 'glove' if modern else 'leather'
    patch = 'polymer' if modern else 'leather'

    def section(mat, path):
        _sweep(g, mat, [(_offset(_GRIP, (x, y, z)), w, d) for x, y, z, w, d in path],
               across, 16, .69, (1, 0, 0) if side == 'r' else (0, -1, 0))

    g.part('Arms', 'hand_' + side)
    if side == 'r':
        section(base, [
            (-7, -3.4, -4.8, 2.45, 2.2), (-5.3, -3.1, -3.61, 3.51, 2.5),
            (-4.2, -3.1, -2.7, 4.16, 2.43), (-3.15, -3.17, -1.95, 4.51, 1.99),
            (-2.2, -3.22, -1.16, 4.64, 1.8), (-1.2, -3.32, -.95, 4.55, 1.69),
            (-.45, -3.14, -1.1, 4.32, 1.4), (.57, -3.1, -.28, 3.58, 1.21),
            (1.45, -2.9, 1.5, 1.16, .94)
        ])
        section(patch, [
            (-5.15, -5.0, -3, 1.8, .36), (-4.6, -5.18, -2.9, 2.48, .64),
            (-2.9, -4.76, -1.54, 3.35, .63), (-2.21, -4.59, -.92, 3.19, .52),
            (-1.73, -4.51, -.7, 2.43, .39)
        ])
        for i in range(3):
            z = -4.6 + i * 1.84
            g.rod('rubber' if modern else 'webbing', _offset(_GRIP, (-4.7, -5.7, z)),
                  _offset(_GRIP, (-2.39, -5.19, z + 1.25)), .1, 7)
    else:
        section(base, [
            (14.08, 6, -2.55, 2.45, 2.45), (15.8, 4.92, -1.57, 3.11, 2.44),
            (17.57, 3.98, -.67, 3.64, 2.39), (18.95, 3.1, -.02, 4.12, 2.21),
            (20.36, 2.1, .35, 4.53, 1.82), (20.8, 1.16, .62, 4.55, 1.61),
            (21.05, .1, .89, 4.45, 1.38), (21.15, -1.12, 1.03, 4.24, 1.24),
            (21.2, -1.71, 1.37, 3.61, .87)
        ])
        section(patch, [
            (17, 4.56, -2.89, 1.49, .19), (17.81, 3.95, -2.53, 2.35, .66),
            (19, 3.14, -2, 3.23, .62), (20.1, 1.9, -1.26, 3.41, .72),
            (20.86, 1.02, -.79, 3.1, .46)
        ])
    # Four individually fitted ribs sit on the back of the hand. They end
    # before the flexion line so the index can extend without dragging them.
    ribs = ([(-.92, -4.78, 1.73), (-.97, -4.95, -.26),
             (-1.34, -4.96, -2.29), (-1.88, -4.78, -4.02)] if side == 'r' else
            [(24.12, 1.27, -.61), (22.15, 1.15, -1.03),
             (20.15, 1.17, -1.14), (18.23, 1.33, -.77)])
    direction = (.94, .31, .46) if side == 'r' else (.03, -.94, .63)
    for position in ribs:
        center = _offset(_GRIP, position)
        path = [(_offset(center, direction, d), w, h)
                for d, w, h in ((-.95, .58, .22), (-.37, .82, .46),
                                (.25, .79, .41), (.69, .6, .18))]
        _sweep(g, 'rubber' if modern else 'leather', path, across, 6, .64)
    # A tapered thenar pad joins the base of each thumb into the palm.
    heel = ([(-6.21, -2.62, -4.04, 2.15, 2.03), (-5.49, -1.8, -3.82, 2.11, 2.44),
             (-4.91, -.55, -3.46, 1.68, 2.52), (-4.8, .83, -2.91, 1.53, 2.06),
             (-4.38, 1.89, -2.31, 1.26, 1.43)] if side == 'r' else
            [(15.19, 5.23, -2.21, 2.21, 2.07), (16.66, 4.71, -.66, 2.49, 2.43),
             (17.42, 4.48, .82, 2.38, 2.01), (18.16, 4.2, 2.22, 1.98, 1.46),
             (18.7, 3.96, 3.68, 1.38, 1.14)])
    path = [(_offset(_GRIP, (x, y, z)), w, d) for x, y, z, w, d in heel]
    _sweep(g, base, path, (1, 0, 0), 12, .87)
    # Follow the outer edge of the thumb gusset with a bound seam.
    seam = []
    for i, (p, width, depth) in enumerate(path):
        axis = _unit(_diff(path[min(i + 1, len(path) - 1)][0], path[max(i - 1, 0)][0]))
        u, v = _frame(axis, (1, 0, 0))
        along, across = (-.97, -.31) if side == 'r' else (-.31, .97)
        seam.append(_offset(_offset(p, u, width * along), v, depth * across))
    for p, q in zip(seam, seam[1:]):
        g.rod('canvas' if modern else 'webbing', p, q, .078, 4)


def _digit(g, key, path, modern):
    joints = [_offset(_GRIP, p) for p in path]
    axis = [_unit(_diff(b, a)) for a, b in zip(joints, joints[1:])]
    thumb, left = key.startswith('thumb'), key.endswith('_l')
    scale = 1.14 if thumb else .90 if key.startswith('pinky') else 1.0
    base = 'glove' if modern else 'leather'
    tread = 'rubber' if modern else 'leather'
    # Vector along the line of knuckles, orthogonal to the flexion plane.
    hint = (0, 1, 0) if thumb and left else (1, 0, 0) if left else (0, 0, 1)
    names = _finger_names(key)
    parent = 'hand_' + key[-1]

    def weights(x, y, z):
        p = x, y, z
        candidates = []
        for i in range(3):
            length = _dot(_diff(joints[i + 1], joints[i]), axis[i])
            d = _dot(_diff(p, joints[i]), axis[i])
            to_segment = _diff(p, _offset(joints[i], axis[i], min(max(0, d), length)))
            candidates.append((_dot(to_segment, to_segment), i, d, length))
        _, i, d, length = min(candidates)
        if d < .77:
            return _blend(names[i - 1] if i else parent, names[i], .5 + d / 1.54)
        if i < 2:
            return _blend(names[i], names[i + 1], .5 + (d - length) / 1.54)
        return {names[i]: 1.0}

    def linear(t):
        i = min(max(int(t), 0), 2)
        return _mix(joints[i], joints[i + 1], t - i)

    def sample(t):
        # Round the outside of each knuckle as the sleeve of the glove
        # stretches over the joint. The joint itself stays on its rig pivot.
        joint = round(t)
        if joint not in (1, 2) or abs(t - joint) >= .42:
            return linear(t)
        u = .5 + (t - joint) / .84
        a = _mix(linear(joint - .42), joints[joint], u)
        b = _mix(joints[joint], linear(joint + .42), u)
        return _mix(a, b, u)

    g.part('Arms', weights)
    profile = [(-.32, .82), (-.11, 1.1), (.12, 1.09), (.54, .99), (.78, .97),
               (1, 1.02), (1.24, .97), (1.56, .93), (1.81, .9), (2, .95), (2.24, .92),
               (2.64, .89), (2.84, .82), (3, .56), (3.09, .25)]
    _sweep(g, base, [(sample(t), r * scale, r * 1.045 * scale) for t, r in profile], hint, 12, .78)

    # Joint pads, grip texture and seams follow the same articulated surface.
    for i, t in enumerate((0, 1, 2)):
        if thumb:
            normal = (0, 1, 0) if left else ((-1, 0, 0), (-.54, .84, 0), (0, 1, 0))[i]
        elif left:
            normal = (0, -.38, -.93) if i == 0 else (0, -1, 0)
        elif key == 'index_r':
            normal = (0, -1, 0)
        else:
            normal = ((.32, -.95, 0), (1, 0, 0), (.44, .9, 0))[i]
        normal, transverse = _frame(axis[i], normal)
        center = _offset(sample(t + .43), normal, (.94 - .067 * i) * scale)
        length = .33 * _dot(_diff(joints[i + 1], joints[i]), axis[i])
        patch = [(_offset(center, axis[i], length * d), w * scale, h * scale)
                 for d, w, h in ((-1, .53, .13), (-.66, .78, .27), (.57, .76, .25), (1, .51, .12))]
        _sweep(g, tread, patch, transverse, 8, .57)
        for k in (-1, 1):
            stitch = _offset(_offset(center, normal, .24 * scale), axis[i], .34 * length * k)
            g.rod('canvas' if modern else 'webbing', _offset(stitch, transverse, -.46 * scale),
                  _offset(stitch, transverse, .46 * scale), .051, 4)


def build(g, modern: bool):
    for side in ('l', 'r'):
        _sleeve(g, side, modern)
        _cuff(g, side, modern)
        _palm(g, side, modern)
    for key, path in _PATHS.items():
        _digit(g, key, path, modern)

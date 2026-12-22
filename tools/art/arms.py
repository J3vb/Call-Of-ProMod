"""Ambidextrous operator skeleton and fitted gloves in the shared rifle pose."""

from math import atan2, cos, exp, sin, sqrt, tau

import digits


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


_GRIP = (33, -12, 134)
_ARMS = {
    'l': ((3, 19, 141), (25, 14, 119), (48, -7, 132), (54, -12, 135)),
    'r': ((3, -19, 141), (7, -27, 112), (27, -15, 130), (33, -15, 134)),
}

def _bones():
    bones = {}
    for side, (s, e, w, p) in _ARMS.items():
        bones['upperarm_' + side] = s, e, 'clavicle_' + side
        bones['lowerarm_' + side] = e, w, 'upperarm_' + side
        bones['hand_' + side] = w, p, 'lowerarm_' + side
    bones.update(digits.bones())
    return bones


BONES = _bones()


def _blend(a, b, t):
    if t >= 1:
        return {b: 1.0}
    if t <= 0:
        return {a: 1.0}
    return {a: 1.0 - t, b: t}


def _sleeve(g, side, modern, rolled=False):
    shoulder, elbow, wrist, _ = _ARMS[side]
    upper, fore = _diff(elbow, shoulder), _diff(wrist, elbow)
    a, b = _unit(upper), _unit(fore)
    tangent, outside = _unit(_offset(a, b)), _unit(_diff(a, b))
    width = _unit(_cross(b, a))
    na, nb = _cross(width, a), _cross(width, b)
    mat = g.cloth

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

    if rolled:
        # Stop just below the bend, where the turned cloth grips the forearm.
        rows = rows[:31]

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

    if rolled:
        _roll(g, rows, centers, side)

    # Side seam from the sleeve cap to the padded wrist. Turn the seam
    # forward at the elbow with the twist of the forearm.
    line = [cloth(j, sign * (6.56 + .75 * sin(.145 * j)), .06) for j in range(4, len(rows) - 1)]
    _sweep(g, mat, [(p, .117, .117) for p in line], width, 4)
    crown = [cloth(4.5 + .68 * cos(tau * i / segments), i, .06) for i in range(segments + 1)]
    _sweep(g, mat, [(p, .12, .12) for p in crown], a, 4)

    if rolled:
        return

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


def _roll(g, rows, centers, side):
    """Three uneven turns of the shirt sleeve above the bare forearm."""
    _, elbow, wrist, _ = _ARMS[side]
    axis = _unit(_diff(wrist, elbow))
    sign = 1 if side == 'l' else -1
    ring, middle = rows[-2], centers[-2]
    n = len(ring)
    profile = [(-2.4, -.9), (-2.5, .1), (-1.9, .5), (.6, .42), (1.7, .3), (2, .02), (2.4, .26),
               (4.4, .16), (5.6, .02), (5.9, -.4), (5.5, -.95), (3, -1.3)]
    turns = []
    for k, (along, lift) in enumerate(profile):
        row = []
        for i, p in enumerate(ring):
            t = tau * i / n
            sag = .75 * sin(t + sign) + .3 * sin(3 * t + k * .3) + .13 * sin(7 * t - k)
            pinch = .2 * sin(5 * t + k * .9 + sign) + .12 * sin(8 * t - k * .7)
            q = _offset(p, axis, along + sag)
            row.append(_offset(q, _unit(_diff(p, middle)), lift + (pinch if lift > 0 else 0)))
        turns.append(row)
    _shell(g, g.cloth, turns)


def _button_cuff(g, side):
    """Plain shirt cuff that stops at the wrist bone."""
    _, elbow, wrist, _ = _ARMS[side]
    axis = _unit(_diff(wrist, elbow))
    up, across = _frame(axis, (0, 0, 1))
    g.part('Arms', 'lowerarm_' + side)
    rows = []
    for d, r in ((-6.6, 4.1), (-6.4, 4.75), (-5.9, 4.95), (-3.4, 4.6), (-2.8, 4.45),
                 (-2.65, 4.1), (-3.2, 3.6)):
        rows.append([_offset(_offset(_offset(wrist, axis, d + .16 * sin(2 * a + 1)),
                                     up, (r * .92 + .08 * sin(5 * a + d)) * cos(a)),
                             across, (r + .08 * sin(4 * a - d)) * sin(a))
                     for a in (tau * i / 20 for i in range(20))])
    _shell(g, g.cloth, rows)
    sign = 1 if side == 'l' else -1
    a = sign * 2.2
    for lift, r, mat in ((4.7, .55, 'black'),):
        p = _offset(_offset(_offset(wrist, axis, -4.5), up, lift * .92 * cos(a)), across, lift * sin(a))
        out = _unit(_offset(_offset((0, 0, 0), up, cos(a)), across, sin(a)))
        g.rod(mat, p, _offset(p, out, .28), r, 10)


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
                (-4.2, 4.38), (-3.3, 4.49), (-2.85, 4.14), (-1.35, 3.8),
                (-.8, 3.5), (0, 3.0), (.8, 2.3), (1.4, 1.5)])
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


def _hand(g, side, modern):
    """Skin or glove from hand_skin.py, bound to the fingers of digits.py."""
    import hand_skin

    bare = g.hands
    # A bare arm runs on to the rolled sleeve or to the button cuff.
    fore = _diff(_ARMS[side][2], _ARMS[side][1])
    reach = sqrt(_dot(fore, fore)) * (.8 if g.rolled else .4)
    base = bare or ('glove' if modern else 'leather')
    shape, points, faces, local = hand_skin.sculpt(side, _ARMS[side][1], 0. if bare else .09, reach if bare else 8.5,
                                                  (3200 if bare else 2500) if g.reduced else 4700 if bare and g.rolled else 3300)

    def lay(mat, spots, polygons, weights, colors=None):
        spots = [tuple(map(float, p)) for p in spots]
        rows = dict(zip(spots, weights))
        g.part('Arms', lambda *p: rows[p])
        keep = g.paint
        if colors is not None:
            tones = dict(zip(spots, colors))
            g.paint = lambda *p: tones[p]
        g.mesh(mat, spots, polygons, True)
        g.paint = keep

    turned = side == 'r'
    skin = [g.skin(*p) for p in points] if bare and g.skin else None
    lay(base, points, faces, shape.weights(local), shape.shade(local, skin).tolist() if skin else None)
    if bare:
        for digit in digits.DIGITS:
            plate, polygons, along = shape.nail(digit)
            spots = digits.to_rig(side, plate)
            tone = g.skin(*spots[0]) if g.skin else (1, 1, 1)
            colors = [(tone[0] * 1.25, tone[1] * (1.3 + .3 * (t > .9)), tone[2] * (1.35 + .4 * (t > .9))) for t in along]
            lay(base, spots, [f[::-1] for f in polygons] if turned else polygons,
                [{digits.names(digit, side)[2]: 1.0}] * len(spots), colors if g.skin else None)
        return
    for plate, polygons in () if g.reduced else shape.guards():
        lay('rubber' if modern else 'leather', digits.to_rig(side, plate),
            [f[::-1] for f in polygons] if turned else polygons, shape.weights(plate))


def build(g, modern: bool):
    rolled = g.rolled
    for side in ('l', 'r'):
        _sleeve(g, side, modern, rolled)
        if g.hands:
            if not rolled:
                _button_cuff(g, side)
        else:
            _cuff(g, side, modern)
        _hand(g, side, modern)

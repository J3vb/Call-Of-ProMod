"""Alder field rifle. Exterior meshes in the operator's right-hand grip space."""

from math import copysign, cos, sin, tau


MUZZLE = (81, 0, 7)

# Along-stock stations (x, half breadth, lower contour, upper contour).
_STOCK = [
    (-26.4, 2.26, -3.4, 8.6),
    (-25.8, 2.30, -3.36, 8.65),
    (-24.0, 2.34, -3.08, 8.68),
    (-20.0, 2.36, -2.35, 8.68),
    (-16.0, 2.26, -1.50, 8.45),
    (-14.0, 2.17, -1.08, 8.30),
    (-13.0, 2.07, -0.91, 8.16),
    (-12.0, 2.02, -0.75, 7.92),
    (-11.6, 1.97, -0.67, 7.32),
    (-11.0, 1.88, -0.60, 6.14),
    (-10.0, 1.80, -0.48, 5.09),
    (-8.0, 1.77, -0.42, 4.52),
    (-6.2, 1.72, -0.75, 4.10),
    (-5.2, 1.68, -1.02, 3.72),
    (-4.2, 1.61, -1.20, 3.55),
    (-3.0, 1.56, -1.43, 3.57),
    (-2.0, 1.53, -1.55, 3.63),
    (-1.0, 1.52, -1.51, 3.75),
    (0.0, 1.54, -1.14, 4.10),
    (1.5, 1.65, 0.02, 4.93),
    (2.7, 1.86, 1.12, 5.86),
    (3.8, 2.01, 1.95, 6.37),
    (5.0, 2.13, 2.20, 6.58),
    (8.0, 2.21, 2.31, 6.64),
    (13.0, 2.26, 2.38, 6.64),
    (16.0, 2.31, 2.33, 6.59),
    (19.0, 2.39, 2.20, 6.54),
    (24.0, 2.37, 2.26, 6.49),
    (28.0, 2.31, 2.49, 6.42),
    (29.0, 2.30, 2.56, 6.40),
    (30.0, 2.27, 2.63, 6.38),
    (32.0, 2.22, 2.78, 6.36),
    (41.0, 2.02, 3.19, 6.33),
    (48.0, 1.93, 3.64, 6.30),
    (49.0, 1.92, 3.66, 6.30),
    (50.0, 1.90, 3.69, 6.29),
    (52.0, 1.86, 3.71, 6.28),
    (58.0, 1.77, 3.81, 6.24),
    (61.0, 1.73, 3.90, 6.17),
    (61.5, 1.65, 4.01, 6.05),
    (61.8, 1.36, 4.19, 5.78),
]


def _signed_power(value, exponent):
    return copysign(abs(value) ** exponent, value)


def _shell(g, mat, rings, closed=False):
    """Stitch polygonal sections and cap solid ends or wrap a continuous lip."""
    n = len(rings[0])
    verts = [point for ring in rings for point in ring]
    faces = []
    for i in range(len(rings) if closed else len(rings) - 1):
        next_ring = (i + 1) % len(rings)
        for j in range(n):
            k = (j + 1) % n
            faces.append((i * n + j, i * n + k, next_ring * n + k, next_ring * n + j))
    if not closed:
        faces.extend((tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))))
    g.mesh(mat, verts, faces, smooth=True)


def _carve(g):
    # A scallop along the fore-end interrupts the otherwise rounded section.
    rings = []
    n = 32
    for x, ry, lo, hi in _STOCK:
        ring = []
        depth = max(0, min(1, (x - 28) / 2, (50 - x) / 2))
        for j in range(n):
            angle = tau * j / n
            y, z = cos(angle), sin(angle)
            power = 0.86 if x < 0 else 0.7
            cut = [0.18, 0.32, 0.18, 0.02, 0][min(abs(j - 1), abs(j - 15), 4)]
            ring.append((x, (ry - depth * cut) * _signed_power(y, power),
                         (hi + lo + (hi - lo) * _signed_power(z, power)) / 2))
        rings.append(ring)
    _shell(g, "walnut", rings)


def _checkered_grip(g):
    # Alternate peaks and troughs in the grip itself so the checkering follows the swell.
    rings = []
    n = 48
    levels = [(-6.15, -1.72, 2.02, 1.41), (-5.85, -1.61, 2.20, 1.62)]
    for j in range(21):
        z = -5.5 + j * 0.21
        levels.append((z, z * 0.28, 2.21, 1.64 + 0.08 * cos((z + 4.65) * 0.64)))
    levels.extend([(-0.5, -0.24, 2.51, 1.63), (0.55, -0.23, 2.98, 1.61),
                   (1.45, -0.14, 3.30, 1.59), (2.1, 0, 3.02, 1.30)])
    for i, (z, x, rx, ry) in enumerate(levels):
        ring = []
        for j in range(n):
            angle = tau * j / n
            u, v = _signed_power(cos(angle), 0.83), _signed_power(sin(angle), 0.83)
            inset = 0.0
            if (i + j) % 2 and abs(u) * 0.84 + abs(z + 3.5) * 0.17 < 0.79 and 2 <= i <= 22:
                inset = 0.093
            ring.append((x + u * (rx - inset), v * (ry - inset), z))
        rings.append(ring)
    _shell(g, "walnut", rings)


def _pin(g, x, y, z, r, angle=35):
    """Slotted screw with a contrasting countersink."""
    s = 1 if y > 0 else -1
    g.rod("black", (x, y - s * 0.21, z), (x, y, z), r, 12)
    g.rod("edge", (x, y - s * 0.03, z), (x, y + s * 0.046, z), 0.75 * r, 12)
    g.box("black", (x, y + s * 0.05, z), (r * 1.24, 0.02, 0.14 * r), rot=(0, angle, 0))


def _stock(g):
    _carve(g)
    g.loft("steel", "x", [
        (-27, 0, 2.58, 2.00, 5.84), (-26.86, 0, 2.58, 2.27, 6.05),
        (-26.48, 0, 2.58, 2.31, 6.07), (-26.35, 0, 2.60, 2.26, 6.01),
    ], n=24, power=0.86)
    for z in (-1.6, 6.7):
        g.rod("edge", (-27.07, 0, z), (-26.9, 0, z), 0.32)
        g.box("black", (-27.07, 0, z), (0.03, 0.54, 0.07), rot=(25, 0, 0))
    _checkered_grip(g)
    g.loft("steel", "z", [
        (-6.50, -1.72, 0, 1.76, 1.2), (-6.31, -1.72, 0, 2.04, 1.43),
        (-6.08, -1.72, 0, 2.08, 1.47),
    ], n=20)
    g.rod("brass", (-1.72, 0, -6.54), (-1.72, 0, -6.4), 0.63)
    # Raised cheek weld, a blind brass escutcheon on the opposite face.
    g.loft("walnut", "x", [
        (-24.1, 1.63, 4.65, 0.29, 1.98), (-23, 1.67, 4.71, 0.70, 2.83),
        (-21.4, 1.68, 4.90, 1.12, 3.14), (-16.8, 1.59, 5.46, 1.04, 2.50),
        (-14.6, 1.40, 5.76, 0.87, 2.06), (-13.5, 1.05, 5.79, 0.49, 1.43),
    ], n=20, power=0.76)
    g.rod("steel", (-18, -2.22, 3.35), (-18, -2.38, 3.35), 1.16, 24)
    g.rod("brass", (-18, -2.36, 3.35), (-18, -2.405, 3.35), 0.97, 24)
    _pin(g, -18, -2.42, 3.35, 0.38, -20)
    for s in (-1, 1):
        _pin(g, 9.40, 2.24 * s, 4.55, 0.55)
        _pin(g, 15.8, 2.35 * s, 4.54, 0.35, 60)
    # Butt and fore-end sling swivels.
    for x, z in ((-21, -2.3), (55.9, 3.72)):
        g.box("steel", (x, 0, z), (2.5, 1.3, 0.67), 0.14)
        g.rod("edge", (x, -1.41, z - 0.33), (x, 1.41, z - 0.33), 0.27)
        for s in (-1, 1):
            g.rod("steel", (x, s * 1.24, z - 0.33), (x + 0.89, s * 1.58, z - 1.48), 0.16, 8)
        g.rod("steel", (x + 0.89, -1.66, z - 1.48), (x + 0.89, 1.66, z - 1.48), 0.17, 8)


def _fore_end(g):
    g.loft("walnut", "x", [
        (16.6, 0, 6.77, 1.7, 1.21), (17.2, 0, 6.75, 2.23, 1.75),
        (18.6, 0, 6.75, 2.27, 1.86), (25.5, 0, 6.75, 2.19, 1.75),
        (28.3, 0, 6.75, 2.06, 1.63), (37, 0, 6.75, 1.91, 1.49),
        (47.5, 0, 6.75, 1.81, 1.38), (53, 0, 6.75, 1.75, 1.30),
        (57, 0, 6.75, 1.49, 1.12),
    ], n=24, power=0.79)
    for x, z, w, h, length in ((26.6, 5.45, 2.45, 3.17, 1.87),
                               (55.9, 5.9, 1.92, 2.29, 2.63)):
        g.loft("steel", "x", [(ax, 0, z, w - inset, h - inset) for ax, inset in (
            (x - length / 2, 0.12), (x - length / 2 + 0.13, 0),
            (x + length / 2 - 0.13, 0), (x + length / 2, 0.12)
        )], n=24, power=0.72)
        for s in (-1, 1):
            _pin(g, x, s * (w + 0.03), z - 0.28, 0.36)
    g.loft("steel", "x", [
        (60.3, 0, 5.65, 1.84, 1.81), (60.45, 0, 5.65, 1.89, 1.90),
        (61.8, 0, 5.65, 1.85, 1.84), (62.3, 0, 5.72, 1.58, 1.63),
        (62.5, 0, 5.73, 1.45, 1.51),
    ], n=20, power=0.74)
    g.rod("steel", (54, 0, 7), (79.81, 0, 7), 1.28, 32, 0.97)
    g.rod("edge", (62.5, 0, 7), (62.79, 0, 7), 1.31, 32)
    g.rod("black", (79.70, 0, 7), (79.92, 0, 7), 0.79, 32)
    crown = [(79.6, 0.69), (79.6, 1.02), (79.71, 1.09), (80.77, 1.09),
             (80.90, 1.05), (MUZZLE[0], 0.96), (MUZZLE[0], 0.77), (80.91, 0.69)]
    rings = [[(x, r * cos(tau * j / 32), 7 + r * sin(tau * j / 32)) for j in range(32)]
             for x, r in crown]
    _shell(g, "steel", rings, closed=True)


def _action(g):
    g.loft("steel", "x", [
        (-2.2, 0, 4.05, 0.98, 0.63), (0, 0, 4.76, 1.19, 1.23),
        (3.4, 0, 6.13, 1.76, 1.72), (5.5, 0, 6.29, 1.94, 1.54),
        (13.7, 0, 6.38, 2.03, 1.35), (17.1, 0, 6.66, 1.96, 1.45),
    ], n=20, power=0.60)
    for x, length, r in ((3.8, 2.24, 1.98), (13.9, 3.67, 2.11)):
        g.loft("steel", "x", [(ax, 0, 7, rad, rad) for ax, rad in (
            (x, r - 0.16), (x + 0.15, r), (x + length - 0.15, r), (x + length, r - 0.16)
        )], n=24)
    g.box("black", (9.96, 0, 7.52), (8.19, 2.91, 0.38), 0.09)
    g.box("steel", (9.97, 1.46, 7.36), (8.25, 0.62, 1.3), 0.14)
    g.box("edge", (9.95, 1.65, 7.84), (7.5, 0.38, 0.15), 0.06)
    g.box("steel", (3.46, 1.76, 6.61), (5.75, 0.84, 1.47), 0.22, (0, -14, 0))
    _pin(g, 2.52, 2.19, 6.31, 0.44, 32)
    g.part("Alder", "bolt")
    g.rod("edge", (1.1, 0, 7), (15.8, 0, 7), 1.34, 24)
    g.loft("steel", "x", [
        (-2.7, 0, 7, 0.94, 0.94), (-2.39, 0, 7, 1.31, 1.31),
        (-1.2, 0, 7, 1.39, 1.39), (-0.88, 0, 7, 1.46, 1.46),
        (0.93, 0, 7, 1.46, 1.46), (1.23, 0, 7, 1.36, 1.36),
    ], n=24)
    g.rod("brass", (-1.1, 0, 7), (-0.95, 0, 7), 1.49, 24)
    # Fluted thumb cap and index pip read clearly in the first-person view.
    for i in range(18):
        t = i * tau / 18
        g.box("black", (-1.88, 1.33 * cos(t), 7 + 1.33 * sin(t)),
              (0.82, 0.15, 0.19), 0.032, (20 * i, 0, 0))
    g.rod("black", (-2.86, 0, 7), (-2.62, 0, 7), 0.74, 16)
    g.rod("edge", (-2.97, 0, 7), (-2.81, 0, 7), 0.54, 16)
    g.rod("black", (-2.99, 0, 7), (-2.92, 0, 7), 0.31, 16)
    g.rod("brass", (-3.04, 0, 7), (-2.97, 0, 7), 0.21, 16)
    g.rod("steel", (1.16, 0, 7), (1.16, -3.21, 7), 0.81, 16, 0.59)
    g.oval("steel", (1.16, -3.13, 6.98), (0.6, 0.63, 0.61), 12, 7)
    g.rod("steel", (1.16, -3.18, 7), (1.71, -5.38, 4.21), 0.58, 16, 0.44)
    g.oval("steel", (1.81, -5.64, 3.89), (1.22, 1.25, 1.43), 20, 12, (0, -9, 0))
    g.rod("edge", (1.81, -6.85, 3.89), (1.81, -6.91, 3.89), 0.33)
    g.part("Alder", "root")


def _strap(g, path, width, thickness):
    # Sweep a strip with rolled edges around each bend.
    rings = []
    section = ((1, 0.6), (0.9, 1), (-0.9, 1), (-1, 0.6),
               (-1, -0.6), (-0.9, -1), (0.9, -1), (1, -0.6))
    for i, (x, z) in enumerate(path):
        ax, az = path[max(i - 1, 0)]
        bx, bz = path[min(i + 1, len(path) - 1)]
        scale = thickness / (2 * ((bx - ax) ** 2 + (bz - az) ** 2) ** 0.5)
        rings.append([(x + (bz - az) * scale * v, width * u / 2, z - (bx - ax) * scale * v)
                      for u, v in section])
    _shell(g, "steel", rings)


def _guard(g):
    g.box("steel", (8.5, 0, 2.26), (12.50, 2.75, 0.71), 0.19)
    _strap(g, [(2.5, 2.11), (2.47, 1.49), (2.35, 0.62), (2.25, -0.26),
               (2.33, -0.91), (2.64, -1.38), (3.15, -1.61), (4.17, -1.72),
               (5.92, -1.68), (6.64, -1.55), (7.12, -1.19), (7.45, -0.65),
               (7.68, 0.25), (7.90, 2.14)], 1.56, 0.31)
    g.part("Alder", "trigger")
    _strap(g, [(4.97, 2.48), (4.93, 1.78), (4.76, 1.38), (4.58, 1.05),
               (4.54, 0.52), (4.66, 0.06), (4.93, -0.34), (5.38, -0.63)], 0.77, 0.46)
    g.part("Alder", "magazine")
    g.loft("steel", "z", [
        (0.38, 11.59, 0, 2.83, 1.23), (0.65, 11.59, 0, 3.16, 1.48),
        (2.61, 11.29, 0, 3.27, 1.55),
    ], n=20, power=0.36)
    g.box("black", (11.57, 0, 0.48), (6.17, 3.01, 0.44), 0.15)
    for s in (-1, 1):
        for x in (10.13, 11.14, 12.15, 13.16):
            g.box("black", (x, s * 1.49, 1.41), (0.34, 0.13, 1.05), 0.055, rot=(0, -9, 0))
    g.part("Alder", "root")


def _sights(g):
    # Leaf with a central daylight notch. A pair of rounded cheeks protects the brass bead.
    g.box("steel", (14.63, 0, 9.16), (5.3, 3.41, 1.03), 0.22)
    g.box("steel", (11.84, 0, 10.02), (9.94, 2.64, 0.59), 0.17, rot=(0, 8, 0))
    g.box("black", (7.26, 0, 10.97), (0.83, 3.63, 1.00), 0.13)
    for s in (-1, 1):
        g.box("black", (7.28, 1.12 * s, 11.63), (0.76, 1.41, 0.79), 0.11)
        g.box("brass", (6.90, 0.80 * s, 11.83), (0.05, 0.30, 0.11), 0.016)
        g.box("steel", (13.19, 1.44 * s, 9.97), (2.18, 0.51, 0.89), 0.11)
        _pin(g, 13.19, 1.73 * s, 9.96, 0.33)
        for j in range(7):
            g.box("edge", (9.01 + j * 0.42, 0.94 * s, 10.72 - j * 0.059),
                  (0.08, 0.52 if j % 3 == 0 else 0.34, 0.06), rot=(0, 8, 0))
    g.rod("steel", (74.7, 0, 7), (77.55, 0, 7), 1.31, 24)
    g.loft("steel", "z", [
        (7.84, 76.09, 0, 1.87, 0.97), (8.28, 76.09, 0, 1.90, 1.07),
        (9.55, 76.09, 0, 1.24, 1.29), (9.94, 76.09, 0, 1.15, 1.35),
    ], power=0.42)
    g.rod("black", (76.09, 0, 9.82), (76.09, 0, 11.86), 0.37, 12, 0.14)
    g.oval("brass", (76.09, 0, 11.8), (0.26, 0.2, 0.2), 12, 7)
    for s in (-1, 1):
        g.loft("steel", "z", [
            (9.63, 76.1, 1.12 * s, 0.96, 0.23),
            (10.24, 76.1, 1.14 * s, 0.79, 0.18),
            (11.79, 76.1, 1.35 * s, 0.56, 0.17),
            (12.24, 76.1, 1.48 * s, 0.33, 0.15),
        ], n=12, power=0.66)


def build(g):
    g.part("Alder", "root")
    _stock(g)
    _fore_end(g)
    _action(g)
    _guard(g)
    _sights(g)

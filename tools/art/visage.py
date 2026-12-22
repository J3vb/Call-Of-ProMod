"""Sculpted bare head with a painted plate. Centimetres, facing +X.

The head is a blend of simple volumes. Rays from the neck axis turn it into an even grid
whose rows follow the eyelids and the mouth. The plate is wrapped around the same axis and
holds colour, relief and roughness for the "face" finish in outfit_skin.py.
"""

from functools import lru_cache
from math import pi

import bpy
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, zoom

EYE = np.array((6.62, 3.15, 165.2))
BALL = 1.24
MOUTH = 157.72
LOW, HIGH = 145.0, 177.0
PLATE = 3072, 1536
KEYS = ("jaw", "chin", "cheek", "nose", "bridge", "wing", "brow", "lips", "hollow", "tache", "age")


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bell(x, at, width):
    return np.exp(-((x - at) / width) ** 2)


# ---- Volumes ----------------------------------------------------------------

def _oval(p, c, r):
    q = [(a - b) / k for a, b, k in zip(p, c, r)]
    near = np.sqrt(q[0]**2 + q[1]**2 + q[2]**2)
    slope = np.sqrt(sum((a / k)**2 for a, k in zip(q, r)))
    return near * (near - 1) / np.maximum(slope, 1e-6)


def _limb(p, a, b, ra, rb):
    ab = [j - i for i, j in zip(a, b)]
    ap = [k - i for i, k in zip(a, p)]
    t = np.clip(sum(i * j for i, j in zip(ab, ap)) / sum(i * i for i in ab), 0, 1)
    return np.sqrt(sum((i - t * j)**2 for i, j in zip(ap, ab))) - (ra + (rb - ra) * t)


def _chain(p, points):
    out = None
    for (a, ra), (b, rb) in zip(points, points[1:]):
        d = _limb(p, a, b, ra, rb)
        out = d if out is None else np.minimum(out, d)
    return out


def _add(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def _cut(a, b, k):
    h = np.maximum(k - np.abs(a + b), 0) / k
    return np.maximum(a, -b) + h * h * k / 4


def volume(x, y, z, f):
    """Signed distance to the closed-eyed head. f holds the changes of one face."""
    s = np.sqrt(y * y + .0004)
    p = x, s, z
    jaw, chin, cheek, nose = f["jaw"], f["chin"], f["cheek"], f["nose"]
    d = _oval(p, (-.5, 0, 167.6), (9.75, 7.35, 9.35))
    d = _add(d, _oval(p, (2.2, 0, 161.2), (6.35, 5.9 + .3 * cheek - .25 * f["hollow"], 8.0)), 1.6)
    d = _add(d, _oval(p, (2.9, 3.9, 159.8), (3.9, 2.35 - .5 * f["hollow"], 3.6)), 1.6)
    # Mandible from the ear down to the angle and forward to the chin.
    corner = (1.1, 4.6 + .55 * jaw, 157.3)
    d = _add(d, _limb(p, (-.4, 6.0, 163.4), corner, .7, .8), 1.4)
    d = _add(d, _limb(p, corner, (7.2 + .6 * chin, 1.5 + .25 * jaw, 154.55), .85, 1.05), 2)
    d = _add(d, _oval(p, (7.75 + .8 * chin, 0, 154.75), (1.45, 1.75 + .3 * jaw, 1.4)), 1.1)
    # Cheekbone and its arch.
    d = _add(d, _chain(p, [((6.55, 3.7 + .3 * cheek, 162.75), 1.02), ((4.6, 5.45 + .45 * cheek, 163.2), .8),
                           ((.9, 6.05 + .3 * cheek, 163.8), .4)]), 1.7)
    # Brow ridge and the socket below it.
    b = .3 * f["brow"]
    d = _add(d, _chain(p, [((8.45 + b, .9, 167.15), .62), ((8.2 + b, 2.9, 167.55), .72),
                           ((6.35 + b, 5.0, 166.95), .62)]), .9)
    d = _cut(d, _oval(p, (8.75, 3.1, 165.35), (1.95, 1.75, 1.2)), .8)
    # Muzzle and lips.
    d = _add(d, _oval(p, (6.9, 0, 158.1), (2.45, 3.1, 2.6)), 1.2)
    # Nose: bone, cartilage, tip, wings and columella.
    n, h = .8 * nose, .55 * f["bridge"]
    d = _add(d, _chain(p, [((8.25, 0, 166.9), .55), ((8.95 + h, 0, 165), .6), ((9.85 + .5 * h + .5 * n, 0, 163.2), .68),
                           ((10.62 + n, 0, 161.75), .66)]), .85)
    d = _add(d, _limb(p, (7.6, .55, 165.2), (8.7 + .3 * n, .6, 161.7), .8, 1.05), 1.7)
    d = _add(d, _oval(p, (10.72 + n, 0, 161.4 - .1 * nose), (.86, .84, .74)), .45)
    w = .35 * f["wing"]
    d = _add(d, _oval(p, (9.5 + .5 * n, 1.16 + w, 160.95), (.98, .55, .6)), .7)
    d = _add(d, _limb(p, (10.75 + n, 0, 160.85), (9.2, 0, 160.2), .3, .34), .3)
    d = _cut(d, _oval(p, (10.05 + .7 * n, .62 + .6 * w, 160.3), (.5, .28, .36)), .25)
    q = .3 * f["lips"]
    d = _add(d, _chain(p, [((9.3 + q, 0, 158.3), .4), ((9.27 + q, .55, 158.42), .43 + .2 * q), ((8.55 + .7 * q, 1.7, 158.1), .34),
                           ((7.6, 2.65, 157.78), .14)]), .42)
    d = _add(d, _chain(p, [((9.18 + q, 0, 157.12), .5 + .2 * q), ((8.8 + q, 1.05, 157.12), .46), ((7.6, 2.6, 157.68), .14)]), .42)
    if f["tache"]:
        t = f["tache"]
        d = _add(d, _chain(p, [((9.55, .1, 159.25), .5 * t), ((9.1, 1.3, 159.0), .52 * t), ((8.0, 2.7, 158.35), .3 * t)]), .3)
    # Eyelids hug the eyeball, with the soft fold of the brow over the outer half.
    d = _add(d, _oval(p, EYE, (1.4, 1.55, 1.38)), .32)
    d = _add(d, _chain(p, [((8.05 + b, 1.9, 166.5), .3), ((7.75 + b, 3.4, 166.45), .42), ((6.7 + b, 4.75, 165.95), .42)]), .5)
    # Neck with its two cords and the larynx.
    q = x + 1.4 - .14 * (z - 150), s
    d = _add(d, np.sqrt((q[0] / 1.03)**2 + q[1]**2) - 5.15 - .1 * np.maximum(0, 150 - z) + .5 * step(z, 154, 160) + .9 * np.maximum(0, z - 159), 2.2)
    d = _add(d, _limb(p, (-2, 5.2, 161), (3.6, 1.5, 145.5), .95, .85), .8)
    d = _add(d, _oval(p, (4.05, 0, 150.7), (.75, .95, 1.5)), .7)
    return d


def _relief(s, z, f):
    """Small forms cut or raised along the normal."""
    r = -.3 * bell(z, MOUTH + .02 * s * s, .11) * step(s, 2.75, 2.1)
    r -= .1 * bell(s, 0, .24) * bell(z, 159.25, .6)
    fold = 1.85 + .33 * np.maximum(0, 160.9 - z)
    r -= (.16 + .1 * f["age"]) * bell(s, fold, .22) * step(z, 161.5, 160.8) * step(z, 156.7, 157.9)
    r += .12 * bell(s, fold + .55, .5) * step(z, 161.5, 160.6) * step(z, 156.7, 158.2)
    r -= .12 * bell(z, 155.95, .35) * bell(s, 0, 1.6)
    r -= .1 * bell(s, 0, .22) * bell(z, 154.6, .7) * (f["jaw"] > .3)
    # Bag under the eye and the fold above the lid.
    under = z - 163.75 - .1 * (s - 3.1)**2
    r -= (.07 + .07 * f["age"]) * bell(under, 0, .16) * bell(s, 2.9, 1.3)
    crease = z - 166.02 + .13 * (s - 3.1)**2
    r -= .13 * bell(crease, 0, .11) * bell(s, 3.05, 1.35)
    return r


def cast(a, z, f):
    """Distance from the axis to the skin for angles a and heights z."""
    ca, sa = np.cos(a), np.sin(a)
    r = np.full(np.broadcast(a, z).shape, 14.5)
    z = np.broadcast_to(z, r.shape)
    for _ in range(46):
        r = r - .82 * volume(r * ca, r * sa, z, f)
    front = step(ca, .1, .45)
    return r + front * _relief(np.abs(r * sa), z, f)


# ---- Eyes -------------------------------------------------------------------

def aperture(s, f):
    """Upper and lower lid edge above the eye centre at a distance from the middle."""
    v = (s - EYE[1]) / 1.42
    span = np.maximum(0, 1 - np.abs(v) ** 2.3)
    tilt = .1 * v
    # The upper lid peaks toward the nose and hangs over the outer corner.
    top = (.42 - .05 * f["age"]) * span * (1 - .18 * v) + tilt
    low = -.36 * span * (1 + .2 * v) + tilt
    return top, low


def _rows():
    head = [145, 147, 149, 150.4, 151.3, 152, 152.6, 153.05, 153.5, 154, 154.6, 155.2, 155.7, 156.1, 156.5, 156.85,
            157.15, 157.4, 157.6, 157.72, 157.84, 158.05, 158.3, 158.55, 158.8, 159.15, 159.6, 159.95, 160.2, 160.42, 160.65,
            160.95, 161.3, 161.7, 162.2, 162.75, 163.3, 163.7, 164.05, 164.4, 164.72]
    eye = [164.94, 164.99, 165.2, 165.41, 165.46]
    rest = [165.72, 165.94, 166.06, 166.25, 166.6, 167, 167.5, 168.1, 169, 170.2, 171.6, 173, 174.2, 175.3, 176.1, 176.6]
    return head + eye + rest


def _columns():
    half = [0, .028, .056, .084, .112, .142, .175, .205, .235, .265, .295, .325, .355, .385, .415, .445, .475, .505, .54,
            .585, .64, .71, .8, .9, 1.02, 1.16, 1.32, 1.5, 1.72, 2.0, 2.35, 2.74]
    return np.array([-a for a in reversed(half[1:])] + half + [pi])


def grid(f):
    a = _columns()
    rows = np.array(_rows())
    v, a = np.meshgrid(rows, a, indexing="ij")
    s = 7.75 * np.abs(np.tan(np.clip(a, -1.2, 1.2)))
    top, low = aperture(s, f)
    # Keep the rows apart where the lids meet, so no face folds flat.
    middle = (top + low) / 2
    side = np.where(v > EYE[2], np.maximum(top, middle + .08), np.minimum(low, middle - .08))
    h = v - EYE[2]
    # Rows at .26 lie on the lid edges, the others ease back to level.
    ratio = np.clip(np.abs(h) / .26, 0, 1)
    fade = step(np.abs(h), 1.7, .26)
    near = step(np.abs(s - EYE[1]), 2.6, 1.3)
    lids = np.sign(h) * .26
    z = v + near * np.where(np.abs(h) <= .27, side * ratio - h, (side - lids) * fade)
    r = cast(a, z, f)
    # Inside the lids the skin turns in behind the eyeball.
    inside = (np.abs(h) < .23) & (np.abs(s - EYE[1]) < 1.4)
    x, y = r * np.cos(a), r * np.sin(a)
    # Close the eye corners softly and sink the rest.
    x = np.where(inside, np.minimum(x, 6.75 + .9 * np.abs((s - EYE[1]) / 1.42) ** 3), x)
    y = np.where(inside, x * np.tan(np.clip(a, -1.2, 1.2)), y)
    return x, y, z


def _ball(iris):
    """Eyeball turned around X, with rings on the pupil and iris edges."""
    rings = [(.0, "p"), (.2, "p"), (.23, "i"), (.42, "i"), (.55, "l"), (.62, "l"), (.66, "w"), (.85, "w"), (1.05, "w"), (1.2, "v")]
    n = 20
    rim = tuple(c * .22 for c in iris)
    white = (.30, .245, .205)
    shades = {"p": (.004, .004, .004), "i": iris, "l": rim, "w": white, "v": (.25, .15, .12)}
    verts, tint, faces = [(BALL + .05, 0, 0)], [shades["p"]], []
    for r, key in rings[1:]:
        x = np.sqrt(max(0, BALL**2 - r * r)) + .05 * step(r, .64, .3)
        for i in range(n):
            t = 2 * pi * i / n
            verts.append((x, r * np.cos(t), r * np.sin(t)))
            # Fibres in the iris and the shadow that the lid throws on the ball.
            vary = 1 + (.22 * np.sin(5 * t) + .15 * np.sin(9 * t + 1) if key == "i" else 0)
            shade = vary * (1 - .55 * step(r * np.sin(t), .08, .42))
            tint.append(tuple(c * shade for c in shades[key]))
    verts.append((-BALL, 0, 0))
    tint.append(white)
    count = len(rings) - 1
    for i in range(n):
        faces.append((0, 1 + i, 1 + (i + 1) % n))
        for j in range(count - 1):
            a, b = 1 + j * n + i, 1 + j * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
        faces.append((1 + (count - 1) * n + i, len(verts) - 1, 1 + (count - 1) * n + (i + 1) % n))
    return verts, tint, faces


# ---- Plate ------------------------------------------------------------------

def _noise(rng, size, blur, shape=None):
    """Soft noise from 0 to 1 with features of the given pixel size."""
    w, h = shape or PLATE
    k = max(1, int(blur / 2))
    small = rng.random((h // k + 4, w // k + 4)).astype(np.float32)
    small = gaussian_filter(small, blur / k, mode="wrap")
    big = zoom(small, k, order=1)[:h, :w] if k > 1 else small[:h, :w]
    if big.shape != (h, w):
        big = np.pad(big, ((0, h - big.shape[0]), (0, w - big.shape[1])), mode="edge")
    big = (big - big.mean()) / (big.std() + 1e-9)
    return np.clip(.5 + size * big, 0, 1)


class Canvas:
    """Hair strokes in centimetres on the unrolled head."""

    def __init__(self):
        from PIL import Image, ImageDraw
        w, h = PLATE
        self.image = Image.new("L", (w * 2, h * 2), 0)
        self.pen = ImageDraw.Draw(self.image)

    @staticmethod
    def spot(angle, z):
        w, h = PLATE
        return (angle / (2 * pi) + .5) * w * 2, (HIGH - z) / (HIGH - LOW) * h * 2

    def hair(self, angle, z, lean, length, radius=9.5, bow=.25, width=3, value=255):
        """lean 0 points up and pi/2 toward +Y."""
        points = []
        for i in range(5):
            t = i / 4
            turn = lean + bow * t
            points.append(self.spot(angle + np.sin(turn) * length * t / radius, z + np.cos(turn) * length * t))
        self.pen.line(points, fill=int(value), width=width)

    def done(self):
        from PIL import Image
        return np.asarray(self.image.resize(PLATE, Image.LANCZOS), dtype=np.float32) / 255


def paint_plate(name, f, tone, hair, stubble, moustache, grime, seed):
    """Colour, relief and roughness of the whole head, wrapped around the axis."""
    w, h = PLATE
    rng = np.random.default_rng(seed)
    a = (np.arange(w) + .5) / w * 2 * pi - pi
    z = HIGH - (np.arange(h) + .5) / h * (HIGH - LOW)
    ca = np.linspace(-pi, pi, 721)
    cz = np.linspace(HIGH, LOW, 385)
    rough_r = cast(*np.meshgrid(ca, cz), f)
    at = np.meshgrid((cz[0] - z) / (cz[0] - cz[1]), (a + pi) / (ca[1] - ca[0]), indexing="ij")
    r = map_coordinates(rough_r, at, order=1, mode="nearest").astype(np.float32)
    a, z = np.meshgrid(a, z)
    a, z = a.astype(np.float32), z.astype(np.float32)
    x, y = r * np.cos(a), r * np.sin(a)
    s = np.abs(y)
    front = step(x, 1, 5)
    tone, hair = np.array(tone), np.array(hair)
    color = np.ones((h, w, 3), np.float32) * tone
    relief = np.zeros((h, w), np.float32)

    def mix(other, share):
        nonlocal color
        share = np.clip(share, 0, 1)[..., None]
        color = color * (1 - share) + np.asarray(other, np.float32) * share

    def gain(values, share):
        nonlocal color
        share = np.clip(share, 0, 1)[..., None]
        color = color * (1 - share + np.asarray(values, np.float32) * share)

    broad, patch, fine = _noise(rng, .2, 60), _noise(rng, .2, 16), _noise(rng, .22, 3)
    pores = _noise(rng, .25, 1.4)
    # Skin is never one colour: blood in the cheeks, nose and ears, sallow temples and jaw.
    gain((1.12, .86, .78), .75 * front * (bell(s, 4.6, 1.7) * bell(z, 162, 1.5) + .9 * bell(s, 0, 1.4) * bell(z, 161.3, 1.1)
                                           + .5 * bell(s, .9, .8) * bell(z, 155, 1.1)))
    gain((.9, .93, .92), .6 * front * step(z, 159.5, 157) * step(z, 151, 153))
    gain((1.08, 1.03, .96), .6 * front * (bell(z, 169, 1.6) + bell(s, 5.2, .9) * bell(z, 163.6, .7)))
    gain((.80, .70, .68), .8 * front * bell(s, 3, 1.6) * bell(z, 165.25, 1.15))
    gain((.76, .64, .62), .55 * front * bell(z - .1 * (s - 3)**2, 163.95, .4) * bell(s, 2.7, 1.1))
    gain((.8, .75, .72), .8 * step(z, 153.6, 151.6))
    color *= (.86 + .28 * broad)[..., None]
    color *= (.90 + .20 * patch)[..., None]
    gain((1.12, .9, .84), .55 * step(patch, .55, .8) * front)
    # Hollows and creases collect sweat and dust, ridges catch the sun.
    level = gaussian_filter(rough_r, (3, 3)) - gaussian_filter(rough_r, (11, 11))
    small = rough_r - gaussian_filter(rough_r, (3.2, 3.2))
    for form, low, high, dark in ((level, .02, .34, .42), (small, .01, .13, .5)):
        form = map_coordinates(form, at, order=1, mode="nearest")
        gain((1 - dark, 1 - 1.2 * dark, 1 - 1.25 * dark), step(-form, low, high) * front)
        gain((1.13, 1.1, 1.06), step(form, low, high) * front)
    # Lips.
    line = MOUTH + .02 * s * s
    upper = line + .72 * np.maximum(0, 1 - (s / 2.62)**2)**.75 - .13 * bell(s, 0, .25)
    lower = line - .95 * np.maximum(0, 1 - (s / 2.35)**2)**.65
    lips = step(z, lower - .06, lower + .1) * step(z, upper + .06, upper - .08) * step(s, 2.62, 2.45) * front
    ribs = _noise(rng, .25, 2)
    gain((.80, .60, .56), .8 * lips)
    color *= (1 - .16 * lips * (ribs > .5))[..., None]
    gain((.16, .1, .09), .95 * bell(z, line, .07) * step(s, 2.8, 2.4) * front)
    gain((.6, .5, .48), .7 * bell(z, line - .02, .2) * bell(s, 2.65, .28) * front)
    gain((.62, .55, .53), .55 * bell(z, lower - .2, .2) * step(s, 2.1, .6) * front)
    # Nostrils.
    gain((.1, .06, .05), .97 * step(np.hypot((s - .68 - .2 * f["wing"]) / .34, (z - 160.33) / .22), 1.2, .65) * front)
    gain((.6, .48, .45), .6 * bell(s, 1.85 + .35 * f["wing"], .16) * bell(z, 160.95, .55) * front)
    # Lids: lashes, wet rim and the shadow of the fold.
    top, low = aperture(s, f)
    near = step(np.abs(s - EYE[1]), 1.62, 1.4) * front
    gain((.1, .08, .08), .95 * near * bell(z, EYE[2] + top + .05, .085))
    gain((.42, .3, .28), .8 * near * bell(z, EYE[2] + low - .03, .07))
    gain((.45, .36, .34), .75 * bell(z - 166.02 + .13 * (s - 3.1)**2, 0, .1) * bell(s, 3.05, 1.3) * front)
    # Wrinkles as thin wandering lines.
    wander = _noise(rng, .2, 34) - .5
    lines = np.zeros((h, w), np.float32)
    for k, high in enumerate((168.6, 169.5, 170.4)):
        lines += bell(z + wander * .8 - .05 * s, high, .06) * step(s, 5, 2.5) * .6
    for lean in (-.55, -.1, .35, .75):
        lines += .7 * bell(z - 165.15 - lean * (s - 4.55) + wander * .3, 0, .045) * step(s, 4.65, 5) * step(s, 6, 5.3)
    for off in (.45, .8):
        lines += .5 * bell(s - 1.85 - .33 * np.maximum(0, 160.9 - z) - off + wander * .4, 0, .05) * bell(z, 158.6, .9) * f["age"]
    for off in (0, .32):
        lines += .7 * bell(z - 163.5 + off - .13 * (s - 3)**2 + wander * .3, 0, .05) * bell(s, 2.9, 1)
    lines += .8 * bell(s, .55 + .3 * wander, .06) * bell(z, 167.2, .6)
    for high in (148.4, 150.1):
        lines += .8 * bell(z + wander - .1 * x, high, .07) * step(x, 0, 3)
    lines *= front * (.55 + .6 * f["age"])
    gain((.62, .52, .5), .75 * lines)
    relief -= .05 * lines
    # Shaved beard: a cool shadow with separate hairs in it.
    beard = step(z, 160.3 - .12 * s, 159.2 - .12 * s) * step(z, 151.4, 153.2) * step(s, .15, .6 + 0 * s)
    beard = np.maximum(beard, step(z, 159.6, 158.6) * step(z, 151.4, 153.2))
    beard = np.maximum(beard * step(x, .5, 2.5), step(s, 5.3, 6.2) * step(z, 163.8, 161.5) * step(z, 153, 155) * step(x, -.6, .6))
    cheeks = 1 - .9 * bell(s, 4.2, 1.5) * step(z, 157, 158.6)
    beard = beard * cheeks * (1 - lips) * (.75 + .5 * patch)
    shade = tone * np.array((.36, .39, .46))
    mix(shade, stubble * .62 * beard)
    dots = step(_noise(rng, .25, 1.1), .62, .8) * beard
    mix(hair * .5, min(1, stubble * 1.1) * .7 * dots)
    relief += .012 * dots * stubble
    # Eyebrows grow up from the nose and lie down toward the temple.
    pen = Canvas()
    for side in (-1, 1):
        for _ in range(1500):
            t = rng.beta(1.15, 1.35)
            away = 1.0 + 4.1 * t
            thick = .34 * (1 - .72 * t**2) * step(t, -.12, .16)
            high = 166.75 + .85 * np.sin(min(1, t * 1.25) * pi * .62) - .95 * step(t, .6, 1.05) + rng.normal(0, .5) * thick - .12 * f["brow"]
            reach = 9.2 if t < .5 else 9.2 - 1.2 * (t - .5) * 2
            lean = side * (.45 + 1.35 * min(1, t * 1.6) + rng.normal(0, .18))
            pen.hair(side * np.arcsin(min(.8, away / reach)), high, lean, rng.uniform(.35, .62), bow=side * .3, value=rng.uniform(150, 255))
    brows = pen.done()
    soft = gaussian_filter(brows, 5)
    mix(hair * .9, .4 * step(soft, .05, .5))
    mix(hair * .6, .75 * brows)
    relief += .05 * brows
    if moustache:
        pen = Canvas()
        for side in (-1, 1):
            for _ in range(2600):
                t = rng.random() ** .9
                away = .06 + 2.85 * t
                high = 159.75 - .22 * away - .12 * max(0, away - 1.5)**2 - rng.random() ** 1.5 * (.75 - .25 * t)
                lean = side * (pi - .35 - .85 * t + rng.normal(0, .13))
                pen.hair(side * away / 9.6, high, lean, rng.uniform(.45, .85), bow=-side * .25, value=rng.uniform(110, 255))
        tache = pen.done()
        mix(hair * .4, .95 * moustache * step(gaussian_filter(tache, 6) * (.6 + .8 * fine), .15, .75))
        mix(hair * 1.15, .75 * moustache * tache * step(fine, .3, .6))
        relief += .09 * moustache * tache
    # Cropped scalp. The hairline breaks up in single hairs.
    edge = np.where(np.abs(a) < 1.06, 170.9 - 2.6 * step(np.abs(a), .62, 1.04), 168.3 - 6.4 * step(np.abs(a), 1.06, 1.2))
    edge = np.where(np.abs(a) > 1.62, 160.6 - 3.2 * step(np.abs(a), 1.7, 2.3), edge)
    edge = np.where((np.abs(a) > 1.36) & (np.abs(a) <= 1.62), 165.5, edge)
    scalp = step(z + (patch - .5) * .7 + (fine - .5) * .8, edge - .25, edge + .45)
    strands = map_coordinates(_noise(rng, .3, 2, (w, h // 6)), (np.indices((h, w)) / np.array((6., 1.))[:, None, None]), order=1, mode="wrap")
    mix(hair * .8, .96 * scalp)
    color *= (1 - scalp * .5 * (strands - .3))[..., None]
    relief += .06 * scalp * strands
    # Freckles, a graze, sweat streaks and the dirt of the field.
    spots = step(_noise(rng, .25, 3.5), .86, .97) * front * bell(z, 162.5, 2.5)
    gain((.72, .58, .5), .55 * spots)
    smear = step(_noise(rng, .22, 26) * .65 + patch * .35, .52, .78)
    mix((.055, .038, .026), grime * .85 * smear * (.6 + .4 * fine) * (1 - .6 * lips))
    dust = step(broad * .5 + patch * .3 + fine * .2, .42, .72)
    mix((.16, .115, .075), grime * .45 * dust)
    color *= (.93 + .14 * pores)[..., None]
    relief += .02 * (pores - .5) * front * (1 + bell(s, 1.5, 1.6) * bell(z, 162, 1.6)) + .012 * (fine - .5)
    shine = front * (bell(s, 0, .9) * step(z, 160, 161.5) + bell(s, 4.6, 1.2) * bell(z, 163, .9) + step(z, 167.8, 169) + .8 * lips)
    rough = .60 + .1 * (patch - .5) - .15 * np.clip(shine, 0, 1) + .12 * beard * stubble + .2 * scalp + .15 * grime * smear
    color, relief, rough = color[::-1], relief[::-1], rough[::-1]
    for tag, planes in (("C", color), ("H", np.stack((relief + .5, rough, rough), -1))):
        old = bpy.data.images.get("Plate_" + tag)
        if old:
            bpy.data.images.remove(old)
        image = bpy.data.images.new("Plate_" + tag, w, h, alpha=False, float_buffer=True, is_data=True)
        pixels = np.ones((h, w, 4), np.float32)
        pixels[..., :3] = planes
        image.pixels.foreach_set(pixels.ravel())
        image.update()


# ---- Assembly ---------------------------------------------------------------

@lru_cache(maxsize=8)
def _radius(values):
    f = dict(zip(KEYS, values))
    a, z = np.linspace(-pi, pi, 361), np.linspace(LOW, HIGH, 193)
    return cast(*np.meshgrid(a, z), f)


def features(shape, moustache=0):
    out = {key: float((shape or {}).get(key, 0)) for key in KEYS}
    out["tache"] = moustache
    out["age"] = float((shape or {}).get("age", .4))
    return out


def face(a, z, lift, f):
    """Point on the head at a polar angle, pushed out along the level normal."""
    a = (a + pi) % (2 * pi) - pi
    table = _radius(tuple(f[k] for k in KEYS))
    r = map_coordinates(table, [[(z - LOW) / (HIGH - LOW) * 192], [(a + pi) / (2 * pi) * 360]], order=1, mode="nearest")[0] + lift
    return r * np.cos(a), r * np.sin(a), z


def mesh(f):
    """Vertices and faces of the closed head."""
    x, y, z = grid(f)
    rows, n = x.shape
    verts = [tuple(map(float, v)) for v in zip(x.ravel(), y.ravel(), z.ravel())]
    faces = [tuple(reversed(range(n)))]
    for j in range(rows - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(range((rows - 1) * n, rows * n)))
    return verts, faces


def eyes(iris):
    """Both eyeballs as vertices, tints and faces."""
    verts, tint, faces = _ball(iris)
    for side in (-1, 1):
        # The ball turns a touch outward so both eyes look into the distance.
        yield [(x + EYE[0], y + side * EYE[1], z + EYE[2]) for x, y, z in verts], tint, faces

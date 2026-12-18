"""Generate the Field material atlas from original analytic surfaces.

Tiles run left to right, starting at the top of the PNG. The Blender UV
mapper inverts the row index. Source relief is measured in texels at 4K.
Requires NumPy, Pillow and SciPy in the external Python interpreter.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

TILES = (
    "wool", "twill", "webbing", "canvas",
    "leather", "glove", "rubber", "lens",
    "walnut", "oak", "steel", "edge",
    "polymer", "tan", "brass", "black",
)
OUTPUT = Path(__file__).resolve().parents[2] / "ArtSource" / "Materials"
N = 1024
Y, X = np.indices((N, N), dtype=np.float32) / N
TAU = np.float32(2 * np.pi)


def saturate(value):
    return np.clip(value, 0, 1)


def tint(rgb, gain):
    return np.asarray(rgb, dtype=np.float32) * gain[..., None]


def noise(rng, nx, ny=None, x=X, y=Y):
    """Cubic value noise with independent thread or grain directions."""
    ny = ny or nx
    grid = rng.standard_normal((ny, nx), dtype=np.float32)
    return map_coordinates(grid, (ny * y, nx * x), mode="grid-wrap", order=3)


def scuffs(rng):
    # Mostly fine hairlines with a few clusters of parallel abrasion.
    mask = Image.new("L", (N * 2, N * 2))
    draw = ImageDraw.Draw(mask)
    for _ in range(230):
        x, y = rng.uniform(0, 2 * N, 2)
        theta = rng.normal(0, .6)
        dx, dy = np.cos(theta), np.sin(theta)
        for _ in range(rng.geometric(.68)):
            length = min(320, rng.exponential(48))
            draw.line((x, y, x + length * dx, y + length * dy),
                      fill=int(rng.uniform(65, 255)), width=int(rng.choice([1, 2, 2, 3])))
            x, y = x - 5 * dy, y + 6 * dx
    return np.asarray(mask.resize((N, N), Image.Resampling.LANCZOS), dtype=np.float32) / 255


def textile(name, rng, mottling):
    color, roughness, count = {
        "wool": ((103, 101, 73), .84, 85),
        "twill": ((137, 133, 107), .76, 110),
        "webbing": ((136, 110, 75), .79, 74),
        "canvas": ((68, 79, 65), .81, 92),
        "glove": ((57, 57, 54), .74, 106),
    }[name]
    # Two interlaced sets of yarn. Offset the repeat to create a twill wale.
    u = count * X + .085 * noise(rng, 28, 8)
    v = count * Y + .085 * noise(rng, 8, 28)
    if name == "webbing":
        u *= 2
        v *= .72
    warp = np.cos(u * TAU)
    weft = np.cos(v * TAU)
    over = np.cos((u - v) * TAU / (4 if name == "twill" else 2))
    braid = .25 * (warp + weft + (warp - weft) * over) + .25 * over
    if name == "webbing":
        braid += .25 * np.cos(v * TAU / 3)
    if name == "canvas":
        # Heavier ripstop reinforcement at regular intervals.
        braid += .55 * ((np.cos(u * TAU / 12) > .94) | (np.cos(v * TAU / 12) > .94))
    fuzz = noise(rng, 490, 380)
    relief = .32 * braid + (.07 if name == "wool" else .028) * fuzz
    gain = 1 + .065 * mottling + .115 * braid + .024 * fuzz
    return tint(color, gain), relief, roughness - .035 * braid + .027 * mottling, 0


def timber(name, rng, mottling):
    dark = name == "walnut"
    # Bend the grain around two pin knots. Radius is anisotropic along the cut.
    y = Y + .014 * noise(rng, 4, 6) + .007 * noise(rng, 7, 17)
    burl = np.zeros_like(y)
    for cx, cy in ((.33, .71), (.81, .26)):
        radius = np.hypot((X - cx) * .46, Y - cy)
        y += (Y - cy) * np.exp(-17 * radius) * .93
        burl += np.exp(-36 * radius) * (.4 + .25 * np.cos(340 * radius))
    rings = 29 * y + .17 * noise(rng, 4, 24)
    latewood = (.5 + .5 * np.cos(TAU * rings)) ** 6
    fiber = noise(rng, 16, 215, y=y)
    pore = saturate(noise(rng, 90, 468, y=y) - 1.18)
    tone = (.115 * noise(rng, 5, 37, y=y) + .055 * mottling + .071 * fiber
            - .17 * latewood - .22 * pore - .88 * burl)
    color = (141, 78, 42) if dark else (178, 116, 62)
    gain = np.maximum(.25, 1 + tone)
    base = tint(color, gain)
    base[:, :, 1] *= gain ** .28
    base[:, :, 2] *= gain ** .45
    relief = .049 * fiber - .19 * pore + .055 * latewood
    return base, relief, .43 - .1 * tone + .13 * pore, 0


def finish(name, rng, mottling):
    color, roughness, metal = {
        "steel": ((87, 97, 108), .385, .91),
        "edge": ((180, 183, 184), .31, .98),
        "brass": ((193, 145, 78), .34, .96),
        "black": ((49, 53, 56), .49, .60),
        "rubber": ((39, 39, 38), .78, 0),
        "polymer": ((66, 69, 68), .59, 0),
        "tan": ((155, 130, 93), .62, 0),
        "leather": ((95, 60, 42), .57, 0),
        "lens": ((91, 56, 27), .15, .38),
    }[name]
    if name == "lens":
        # Opaque amber mirror coating. Lighting supplies the reflection.
        return tint(color, 1 + .034 * mottling), .009 * mottling, .15 + .014 * mottling, metal
    abrasion = scuffs(rng)
    stipple = noise(rng, 390)
    if metal:
        brushing = noise(rng, 12, 432)
        pitting = saturate(1.7 * noise(rng, 65) + stipple - 3.8)
        patina = saturate(mottling - .8)
        bare = saturate(abrasion + .85 * pitting)
        exposed = (225, 190, 121) if name == "brass" else (196, 198, 197)
        gain = 1 + .044 * brushing + .054 * mottling - .15 * patina
        base = tint(color, gain * (1 - bare)) + tint(exposed, bare)
        relief = .034 * brushing - .32 * bare - .045 * patina
        rough = roughness + .05 * mottling + .10 * patina - .13 * bare
        return base, relief, rough, metal + (1 - metal) * bare - .14 * patina
    grain = noise(rng, 156)
    if name == "leather":
        # Collagen creases with fine pores and pale, rubbed ridges.
        crease = np.exp(-5 * abs(noise(rng, 54, 80) + .16 * grain))
        relief = .28 * grain - .58 * crease + .071 * stipple
        gain = 1 + .12 * mottling + .07 * grain - .19 * crease + .22 * abrasion
    else:
        relief = .036 * grain + .063 * stipple - .14 * abrasion
        gain = 1 + .037 * mottling + .035 * stipple + .24 * abrasion
    return tint(color, gain), relief, roughness + .044 * mottling - .097 * abrasion, 0


def maps(index, name, size):
    rng = np.random.default_rng(815 + index)
    mottling = (.65 * noise(rng, 6) + .45 * noise(rng, 19)
                + .27 * noise(rng, 54) + .19 * noise(rng, 132))
    if name in ("walnut", "oak"):
        shader = timber
    elif name in ("wool", "twill", "canvas", "webbing", "glove"):
        shader = textile
    else:
        shader = finish
    base, height, roughness, metallic = shader(name, rng, mottling)
    cavity = np.maximum(gaussian_filter(height, 2) - height, 0)
    # The PNG's increasing row direction opposes the texture's +V direction.
    dy, dx = np.gradient(height)
    normal = np.stack((-dx, dy, np.ones_like(height)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    orm = np.empty_like(normal)
    orm[..., 0] = 1 - .55 * cavity
    orm[..., 1] = roughness
    orm[..., 2] = metallic
    for pixels in (base, normal, 255 * orm):
        values = pixels
        if size != N:
            # Keep each surface isolated during filtering. A filtered vector
            # must be normalized again before it is encoded for the GPU.
            values = np.stack([
                np.asarray(Image.fromarray(channel).resize((size, size), Image.Resampling.LANCZOS))
                for channel in np.moveaxis(pixels, -1, 0)
            ], axis=-1)
            if pixels is normal:
                values /= np.linalg.norm(values, axis=-1, keepdims=True)
        if pixels is normal:
            values = 127.5 * (1 + values)
        yield Image.fromarray(np.rint(values.clip(0, 255)).astype(np.uint8))


def generate(out, size):
    out.mkdir(parents=True, exist_ok=True)
    sheets = {key: Image.new("RGB", (size, size)) for key in ("BC", "N", "ORM")}
    step = size // 4
    for index, name in enumerate(TILES):
        print(f"Painting {name}", flush=True)
        for sheet, tile in zip(sheets.values(), maps(index, name, step), strict=True):
            sheet.paste(tile, (index % 4 * step, index // 4 * step))
    for key, sheet in sheets.items():
        sheet.save(out / f"T_Field_{key}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, choices=(2048, 4096), default=4096)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    options = parser.parse_args()
    generate(options.out, options.size)

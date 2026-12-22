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
    "walnut", "scarf", "steel", "edge",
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


# Woven tiles stay pale. wardrobe.py dyes them per team.
FABRICS = {
    # Dyed sRGB, dry roughness, warp and weft counts, raised nap.
    "wool": ((150, 146, 136), .86, 108, 126, .12),
    "twill": ((176, 158, 128), .74, 154, 168, .053),
    "webbing": ((152, 135, 104), .77, 148, 58, .062),
    "canvas": ((158, 142, 112), .76, 104, 110, .074),
    "glove": ((112, 100, 80), .72, 112, 90, .064),
    "scarf": ((178, 162, 140), .85, 112, 100, .095),
}


def camouflage(rng):
    """Original blocky desert print with sand, clay and shadow tones."""
    cells = 128
    block = N // cells
    y, x = (np.indices((cells, cells), dtype=np.float32) + .5) / cells
    field = noise(rng, 15, 23, x=x, y=y) + .5 * noise(rng, 41, 53, x=x, y=y)
    clay = noise(rng, 19, 13, x=x, y=y) + .5 * noise(rng, 47, 37, x=x, y=y)
    print_ = np.ones((cells, cells, 3), dtype=np.float32)
    print_[field > .5] = (1.14, 1.15, 1.18)
    print_[clay > .62] = (.84, .80, .74)
    print_[(field < -.62) & (clay < .3)] = (.68, .64, .59)
    return print_.repeat(block, 0).repeat(block, 1)


def textile(name, rng, mottling):
    color, roughness, nx, ny, nap = FABRICS[name]
    # Slow lateral drift follows tension in each yarn. The slubs run along
    # threads and stay visible where the fine weave fades into the mips.
    u = nx * X + .14 * noise(rng, 28, 8)
    v = ny * Y + .14 * noise(rng, 8, 28)
    warp = np.cos(u * TAU)
    weft = np.cos(v * TAU)
    over = np.cos((u - v) * TAU / (4 if name == "twill" else 2))
    braid = .25 * (warp + weft + (warp - weft) * over) + .21 * over
    slub = .5 * (noise(rng, 246, 30) + noise(rng, 29, 232))
    fuzz = noise(rng, 490, 380)
    grit = noise(rng, 98)
    # The darkest tones hold moisture. The dry peaks catch warm flecks of
    # pale earth and expose a little undyed cotton around individual knots.
    wet = saturate(.34 - .41 * mottling + .17 * noise(rng, 17, 7))
    dust = saturate(.52 * grit + .37 * mottling + .14 * fuzz - .66) * (1 - wet)
    knots = saturate(slub + .31 * grit - 1.15)
    yarn = .16 * braid + .069 * slub + .05 * fuzz + .28 * knots
    gain = 1 + .098 * mottling + yarn - .13 * wet
    base = tint(color, gain) + tint((45, 37, 27), dust)
    relief = .32 * braid + nap * fuzz + .085 * slub + .17 * knots + .20 * dust
    rough = roughness + .048 * grit - .043 * braid + .09 * dust - .19 * wet
    if name == "webbing":
        ribs = np.cos(v * TAU / 3)
        relief += .22 * ribs
        base *= (1 + .106 * ribs)[..., None]
    if name in ("twill", "canvas"):
        # A doubled pick across the bias weave, plus a broken olive/slate dye.
        pitch = 16 if name == "twill" else 12
        pick = np.maximum(np.cos(u * TAU / pitch), np.cos(v * TAU / pitch))
        cord = saturate(12 * (pick - .91)) * (.75 + .25 * braid)
        relief += .22 * cord
        base *= (1 + .124 * cord)[..., None]
        dye = np.tanh(1.45 * noise(rng, 7, 11) + .61 * noise(rng, 23) + .23 * grit)
        base += tint((7, 3, -6), dye)
    if name == "twill":
        base *= camouflage(rng)
    if name == "scarf":
        # Lozenge checks woven into a loose dark ground. Vary the width
        # and path of the crossing threads as the cloth stretches.
        a = 23 * (X + Y) + .074 * noise(rng, 9)
        b = 23 * (X - Y) + .074 * noise(rng, 8)
        line = np.maximum(np.cos(a * TAU), np.cos(b * TAU))
        check = saturate(5.5 * (line - .42))
        red = tint((118, 27, 25), 1 + yarn)
        base += (red - base) * (.94 * check)[..., None]
        relief += .49 * check
    return base, relief, rough, 0


def timber(name, rng, mottling):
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
    color = (141, 78, 42)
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
        "rubber": ((35, 36, 35), .73, 0),
        "polymer": ((55, 59, 58), .55, 0),
        "tan": ((105, 92, 73), .58, 0),
        "leather": ((83, 55, 41), .58, 0),
        "lens": ((64, 44, 28), .14, .29),
    }[name]
    if name == "lens":
        # Opaque amber mirror coating. Lighting supplies the reflection.
        haze = saturate(.31 * mottling + .24 * noise(rng, 29) - .31)
        return tint(color, 1 + .1 * haze), .009 * mottling, roughness + .09 * haze, metal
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
    wet = saturate(.28 - .44 * mottling)
    wear = saturate(.43 * grain + .4 * mottling + .31 * stipple - .65)
    if name == "leather":
        # Cross-scale creases, fine pores and polished ridges.
        crease = np.exp(-5 * abs(noise(rng, 54, 80) + .16 * grain))
        grain_fold = np.exp(-6 * abs(noise(rng, 9, 20) + .05 * grain))
        relief = .22 * grain - .52 * crease + .084 * stipple - .6 * grain_fold
        gain = 1 + .14 * mottling + .075 * grain - .18 * crease - .15 * grain_fold
        gain += .36 * abrasion + .075 * stipple
    else:
        relief = .055 * grain + .08 * stipple - .21 * abrasion
        gain = 1 + .068 * mottling + .046 * stipple + .38 * abrasion
    base = tint(color, gain - .11 * wet) + tint((39, 32, 24), wear)
    rough = roughness + .053 * mottling - .15 * abrasion + .024 * grain - .12 * wet
    return base, relief, rough, 0


def droplets(rng, count):
    """Sparse sub-centimetre rain beads held by the more water-resistant finishes."""
    bead = np.zeros_like(X)
    cx, cy = rng.uniform(0, N, (2, count, 1, 1)).astype(np.float32)
    radius = 1.1 + 3.1 * rng.random(cx.shape, dtype=np.float32) ** 3
    dy, dx = np.mgrid[-5:6, -5:6]
    x = cx.astype(int) + dx
    y = cy.astype(int) + dy
    dome = np.maximum(0, 1 - ((x - cx) ** 2 + .84 * (y - cy) ** 2) / radius ** 2)
    np.maximum.at(bead, (y % N, x % N), .52 * radius * dome)
    return bead


def maps(index, name, size):
    rng = np.random.default_rng(815 + index)
    mottling = (.65 * noise(rng, 6) + .45 * noise(rng, 19)
                + .27 * noise(rng, 54) + .19 * noise(rng, 132))
    if name == "walnut":
        shader = timber
    elif name in FABRICS:
        shader = textile
    else:
        shader = finish
    base, height, roughness, metallic = shader(name, rng, mottling)
    count = {"twill": 1280, "canvas": 1110, "tan": 765, "polymer": 960,
             "leather": 540, "lens": 154, "rubber": 450}.get(name)
    if count:
        bead = droplets(rng, count)
        cover = saturate(3 * bead)
        height += bead
        roughness += (.075 - roughness) * cover
        base *= (1 - .09 * cover)[..., None]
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

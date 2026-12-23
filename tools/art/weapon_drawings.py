"""Draw every playable weapon for the menus and the kill list from its own model.

Run with Python that has bpy, numpy, pillow and scipy, with the weapon FBX files and base color maps
hydrated by Git LFS:

    python tools/art/weapon_drawings.py [Name ...]

Without names it draws all rows of Equipment/FieldWeapons.h. It writes one tonal drawing per weapon to
Resources/FrontEnd/Weapons, two sheets with a cell per weapon ID, and UI/WeaponMarks.h with the size of
each mark. With names it only replaces those drawings and leaves the sheets alone.
"""

from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Weapons"
MODULE = ROOT / "CallOfProMod/Source/CallOfProMod"
OUT = ROOT / "CallOfProMod/Resources/FrontEnd"
SETS = ("Service", "Service4", "Heritage", "AlderScope")

WIDTH, HEIGHT = 1024, 512   # Largest drawing.
FINE = 3                    # Samples per pixel along each axis.
COLUMNS = 5
MARK = (160, 40)            # Kill list cells, two pixels per HUD unit at 1280 x 720.
SMALL = (176, 112)          # The sidearm on the class page, two pixels per unit.
# Their wear is large and dark enough to pass for a second material.
WORN = {"Pipit", "Linnet"}
STEEL = (0x18262F, 0x3A505E, 0x618091, 0x9FB7C3, 0xDCE9EE)
WOOD = (0x2B1F18, 0x6E4A33, 0x97694A, 0xBF8B62, 0xE8BC8C)


def roster():
    """Name and scope of each weapon in the order of the IDs."""
    text = (MODULE / "Equipment/FieldWeapons.h").read_text(encoding="utf-8")
    rows = re.findall(r'\.Slot = FieldWeapon::\w+,.*?\.Model = TEXT\("(\w+)"\)(.*?)\.Standard',
                      text[text.index("Weapons[] = {"):], re.S)
    scopes = [re.search(r'\.ScopePart = TEXT\("(\w+)"\)', rest) for _, rest in rows]
    return [(model, scope and scope[1]) for (model, _), scope in zip(rows, scopes, strict=True)]


def find(relative):
    for folder in SETS:
        path = SOURCE / folder / relative
        if path.is_file():
            return path
    raise SystemExit(f"Missing {relative}")


def load(name, kind):
    """Corners, normals, texture coordinates and base color of one model, in centimetres."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(find(f"{kind}_{name}.fbx")))
    parts = []
    for item in bpy.data.objects:
        if item.type != "MESH":
            continue
        mesh = item.data
        mesh.calc_loop_triangles()

        def read(owner, field, width, dtype=np.float64):
            values = np.empty(len(owner) * width, dtype)
            owner.foreach_get(field, values)
            return values.reshape(-1, width)

        world = np.array(item.matrix_world)
        points = read(mesh.vertices, "co", 3) @ world[:3, :3].T + world[:3, 3]
        normals = read(mesh.corner_normals, "vector", 3) @ np.linalg.inv(world[:3, :3])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        uv = read(mesh.uv_layers[0].data, "uv", 2)
        corners = read(mesh.loop_triangles, "vertices", 3, np.int32)
        loops = read(mesh.loop_triangles, "loops", 3, np.int32)
        parts.append((points[corners] * 100, normals[loops], uv[loops]))
    points, normals, uv = (np.concatenate(group) for group in zip(*parts))
    try:
        with Image.open(find(f"Textures/T_{name}_BC.png")) as image:
            color = np.asarray(image.convert("RGB").resize((1024, 1024), Image.BOX), np.float32) / 255
    except SystemExit:
        color = np.full((1, 1, 3), .12, np.float32)  # The first scope has no maps of its own.
    return points, normals, uv, color


def rasterize(parts):
    """Right side of the weapon, muzzle to the right: depth in cm, normal and base color per sample."""
    every = np.concatenate([part[0] for part in parts])
    low, high = every.min((0, 1)), every.max((0, 1))
    size = high - low
    scale = min((WIDTH - 8) / size[0], (HEIGHT - 8) / size[2]) * FINE
    w, h = WIDTH * FINE, HEIGHT * FINE
    middle = (low + high) / 2
    depth = np.full((h, w), np.inf, np.float32)
    normal = np.zeros((h, w, 3), np.float32)
    color = np.zeros((h, w, 3), np.float32)
    for points, normals, uv, texture in parts:
        side = len(texture)
        xs = (points[..., 0] - middle[0]) * scale + w / 2
        ys = h / 2 - (points[..., 2] - middle[2]) * scale
        zs = points[..., 1]
        for i, (x, y, z) in enumerate(zip(xs, ys, zs)):
            area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
            left, right = int(np.ceil(x.min() - .5)), int(np.floor(x.max() - .5)) + 1
            top, bottom = int(np.ceil(y.min() - .5)), int(np.floor(y.max() - .5)) + 1
            if abs(area) < 1e-6 or right <= left or bottom <= top:
                continue
            px = np.arange(left, right) + .5
            py = (np.arange(top, bottom) + .5)[:, None]
            a = ((x[1] - px) * (y[2] - py) - (x[2] - px) * (y[1] - py)) / area
            b = ((x[2] - px) * (y[0] - py) - (x[0] - px) * (y[2] - py)) / area
            c = 1 - a - b
            near = a * z[0] + b * z[1] + c * z[2]
            box = np.s_[top:bottom, left:right]
            hit = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6) & (near < depth[box])
            if not hit.any():
                continue
            weights = np.stack((a[hit], b[hit], c[hit]), 1)
            depth[box][hit] = near[hit]
            normal[box][hit] = weights @ normals[i]
            at = weights @ uv[i] % 1
            row = np.minimum(((1 - at[:, 1]) * side).astype(int), side - 1)
            column = np.minimum((at[:, 0] * side).astype(int), side - 1)
            color[box][hit] = texture[row, column]
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-6)
    return depth, normal, color, scale, size[0]


def soften(values, solid, radius):
    """Blur inside the weapon without mixing in the background."""
    weight = ndimage.uniform_filter(solid.astype(np.float32), 2 * radius + 1)
    return ndimage.uniform_filter(np.where(solid, values, 0).astype(np.float32), 2 * radius + 1) / np.maximum(weight, 1e-3)


def without_specks(mask, solid, smallest):
    """Turn wear and dirt back into the surrounding material."""
    for wanted in (True, False):
        labels, count = ndimage.label((mask == wanted) & solid)
        sizes = ndimage.sum_labels(np.ones_like(labels), labels, np.arange(count + 1))
        mask = np.where((sizes < smallest)[labels] & (labels > 0), not wanted, mask)
    return mask


def darker_part(albedo, considered):
    """Split a weapon in a light and a dark material, if it has both."""
    counts, edges = np.histogram(albedo[considered], 64)
    centers = (edges[1:] + edges[:-1]) / 2
    below, sums = np.cumsum(counts), np.cumsum(counts * centers)
    best, limit = 0, 0
    for i in range(1, 62):
        above = below[-1] - below[i]
        if min(below[i], above) < .06 * below[-1]:
            continue
        dark, light = sums[i] / below[i], (sums[-1] - sums[i]) / above
        score = below[i] * above * (light - dark) ** 2
        if light > dark * 1.3 and score > best:
            best, limit = score, edges[i + 1]
    return albedo < limit


def palette(colors):
    return np.array([(c >> 16 & 255, c >> 8 & 255, c & 255) for c in colors], np.float32)


def shade(depth, normal, color, scale, worn=False):
    """Flat tones, dark inner contours and warm wood. Returns premultiplied samples and coverage."""
    solid = np.isfinite(depth)
    high, low = color.max(2), color.min(2)
    # Real size decides what counts as a speck, up to a share of a small weapon.
    speck = min(1.6 * scale ** 2, .012 * solid.sum())
    warm = (color[..., 0] > low * 1.45) & (color[..., 0] >= color[..., 1] * 1.08) & (high > .14)
    warm = without_specks(soften(warm, solid, 6) > .5, solid, speck)

    light = np.clip(color @ np.array((.3, .59, .11), np.float32), 0, .4)
    dark = darker_part(soften(light, solid, max(4, int((1.6 if worn else .35) * scale))), solid & ~warm)
    dark = without_specks(soften(dark, solid, 5) > .5, solid, speck)

    recess = np.where(solid, depth, 0) - soften(np.where(solid, depth, 0), solid, max(3, int(.6 * scale)))
    base = np.where(warm, 2., np.where(dark, 1.75, 2.65))
    value = base - .75 * normal[..., 1] + 1.35 * normal[..., 2] - np.clip(1.3 * recess, -.35, 1.8)
    tone = np.clip(np.floor(soften(value, solid, 4)), 0, 4).astype(int)

    behind = np.where(solid, depth, 1e5)
    nearest = ndimage.minimum_filter(behind, footprint=ndimage.generate_binary_structure(2, 1), mode="nearest")
    for _ in range(2):
        nearest = ndimage.minimum_filter(nearest, footprint=ndimage.generate_binary_structure(2, 1), mode="nearest")
    line = solid & (behind - nearest > .35)
    tone[line] = 0
    return np.where(warm[..., None], palette(WOOD)[tone], palette(STEEL)[tone]), solid, line


def resize(channels, size):
    """Area average of premultiplied RGBA, then straight alpha with the color bled outwards."""
    planes = [np.asarray(Image.fromarray(channels[..., i]).resize(size, Image.BOX)) for i in range(4)]
    alpha = planes[3]
    rgb = np.stack(planes[:3], 2) / np.maximum(alpha, 1e-4)[..., None]
    nearest = ndimage.distance_transform_edt(alpha < .02, return_distances=False, return_indices=True)
    rgb = rgb[tuple(nearest)]
    return Image.fromarray(np.clip(np.dstack((rgb, alpha * 255)) + .5, 0, 255).astype(np.uint8), "RGBA")


def fit(size, box):
    ratio = min(box[0] / size[0], box[1] / size[1])
    return max(1, round(size[0] * ratio)), max(1, round(size[1] * ratio))


def draw(row):
    model, scope = row
    parts = [load(model, "SKM")]
    if scope:
        parts.append(load(scope, "SM"))
    depth, normal, color, scale, length = rasterize(parts)
    tones, solid, line = shade(depth, normal, color, scale, model in WORN)
    rows, columns = np.flatnonzero(solid.any(1)), np.flatnonzero(solid.any(0))
    crop = np.s_[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
    solid, line, tones = solid[crop], line[crop], tones[crop]
    pixels = np.dstack((tones * solid[..., None], solid)).astype(np.float32)
    size = solid.shape[1], solid.shape[0]

    # The clear border keeps a filtered edge from picking up the opposite side.
    drawing = ImageOps.expand(resize(pixels, (round(size[0] / FINE), round(size[1] / FINE))), 2)
    small = resize(pixels, fit(size, (SMALL[0] - 4, SMALL[1] - 4)))

    # A pistol is a third of a rifle. Show the difference, but keep it readable.
    span = min(MARK[0] - 8, 144 * (length / 85) ** .55)
    mark_size = fit(size, (span, MARK[1] - 2))
    step = size[0] / mark_size[0]
    # Thin barrels and stocks would fade at this size, so widen the shape a little.
    grown = ndimage.binary_dilation(np.pad(solid, 1), iterations=max(1, round(.22 * step)))[1:-1, 1:-1]
    cut = ndimage.binary_dilation(line, iterations=max(1, round(.12 * step)))
    mark = np.asarray(Image.fromarray((grown & ~cut).astype(np.float32)).resize(mark_size, Image.BOX))
    return scope or model, drawing, small, np.clip(mark * 1.1, 0, 1)


def main(names):
    rows = [row for row in roster() if not names or (row[1] or row[0]) in names]
    if not rows:
        raise SystemExit("No such weapon")
    (OUT / "Weapons").mkdir(exist_ok=True)
    lines = -(-len(rows) // COLUMNS)
    marks = np.zeros((lines * MARK[1], COLUMNS * MARK[0]), np.float32)
    sheet = Image.new("RGBA", (COLUMNS * SMALL[0], lines * SMALL[1]), (*palette(STEEL)[3].astype(int), 0))
    sizes = []
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("spawn")) as pool:
        for index, (name, drawing, small, mark) in enumerate(pool.map(draw, rows)):
            drawing.save(OUT / f"Weapons/{name}.png", optimize=True)
            column, line = index % COLUMNS, index // COLUMNS
            sheet.paste(small, (column * SMALL[0] + (SMALL[0] - small.width) // 2,
                                line * SMALL[1] + (SMALL[1] - small.height) // 2))
            # Marks start at the left of the cell, one pixel in.
            top = line * MARK[1] + (MARK[1] - mark.shape[0]) // 2
            left = column * MARK[0] + 1
            marks[top:top + mark.shape[0], left:left + mark.shape[1]] = mark
            sizes.append(mark.shape[1])
            print(name, drawing.size, mark.shape[1], flush=True)
    if names:
        return
    sheet.save(OUT / "WeaponSmall.png", optimize=True)
    white = np.full((*marks.shape, 4), 255, np.uint8)
    white[..., 3] = marks * 255 + .5
    Image.fromarray(white, "RGBA").save(OUT / "WeaponMarks.png", optimize=True)
    table = "\n".join("\t" + ", ".join(map(str, sizes[i:i + 10])) + "," for i in range(0, len(sizes), 10))
    (MODULE / "UI/WeaponMarks.h").write_text(f"""#pragma once

// Written by tools/art/weapon_drawings.py. Cells of the two weapon sheets, in the order of the weapon IDs.
namespace ProMod
{{
struct FWeaponSheet
{{
	static constexpr int Columns = {COLUMNS}, Rows = {lines};
	// Both sheets hold two pixels per HUD unit at 1280 x 720.
	static constexpr float MarkWidth = {MARK[0] / 2:g}, MarkHeight = {MARK[1] / 2:g};
	static constexpr float SmallWidth = {SMALL[0] / 2:g}, SmallHeight = {SMALL[1] / 2:g};
}};

// Pixels from the left of the cell to the muzzle.
inline constexpr unsigned char WeaponMarkSpans[] = {{
{table}
}};

inline constexpr int WeaponMarkCount = sizeof(WeaponMarkSpans);

constexpr bool HasWeaponMark(int Id)
{{
	return Id >= 0 && Id < WeaponMarkCount;
}}

constexpr float WeaponMarkSpan(int Id)
{{
	return HasWeaponMark(Id) ? (WeaponMarkSpans[Id] + 2) * .5f : 0.f;
}}
}}
""", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(set(sys.argv[1:]))

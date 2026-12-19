"""Original seamless environment finishes. Uses the NumPy bundled with Blender."""
from pathlib import Path
import struct
import zlib

import numpy as np


# sRGB swatch, roughness, metallic, tile width in metres. Painted steel is dielectric.
FINISHES = {
    "Lime":  ("D6C6A7", .84, 0., 2.),
    "Dado":  ("326B70", .73, 0., 2.),
    "Stone": ("A69E8F", .81, 0., 1.),
    "Iron":  ("303C46", .53, 0., 1.),
    "Ocher": ("E5A32C", .54, 0., 1.),
    "Zinc":  ("B7BEC1", .46, 1., 1.),
}


def _png(path, rgb):
    """Write 8-bit RGB in top-down scanlines with PNG's Sub filter."""
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    h, w, _ = rgb.shape
    header = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    pixels = np.rint(rgb.clip(0, 255)).astype(np.uint8)
    pixels[:, 1:] -= pixels[:, :-1]
    rows = np.ones((h, 1 + w * 3), dtype=np.uint8)
    rows[:, 1:] = pixels.reshape(h, -1)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows.tobytes())) + chunk(b"IEND", b""))


def _normal(height_mm):
    # 512 texels/metre. PNG rows increase downward, as does tangent Y in DirectX.
    def slope(axis):
        return (np.roll(height_mm, 1, axis) - np.roll(height_mm, -1, axis)) * (.512 / 2)

    normal = np.stack((slope(1), slope(0), np.ones_like(height_mm)), axis=-1)
    return 127.5 + 127.5 * normal / np.linalg.norm(normal, axis=-1, keepdims=True)


def write_maps(folder: Path, key: str):
    swatch, rough, metal, metres = FINISHES[key]
    size = int(512 * metres)
    rng = np.random.default_rng(zlib.crc32(key.encode("ascii")))

    def noise(cols, rows=None):
        """Cubic interpolation across a wrapping lattice, optionally anisotropic."""
        values = rng.standard_normal((rows or cols, cols), dtype=np.float32)
        for axis in (1, 0):
            step = np.arange(size, dtype=np.float32) * (values.shape[axis] / size)
            index = step.astype(np.int32)
            t = (step - index).astype(np.float32)
            t = (t * t * (3 - 2 * t)).reshape((-1, 1) if axis == 0 else (1, -1))
            a = values.take(index, axis)
            values = a + t * (values.take(index + 1, axis, mode="wrap") - a)
        return values

    def mask(values):
        return values.clip(0, 1)

    grain = rng.standard_normal((size, size), dtype=np.float32)
    cloud = noise(6) + .55 * noise(18) + .35 * noise(43) + .2 * noise(128)
    rain = mask(noise(72, 4) + .6 * noise(190, 7) + .16 * grain - .95)
    color = np.array(list(bytes.fromhex(swatch)), dtype=np.float32)
    roughness = rough + .033 * grain + .04 * cloud
    metallic = np.full_like(grain, metal)

    if key in ("Lime", "Dado", "Stone"):
        sand = noise(size // 3)
        pores = mask(2 * (sand + .5 * grain - 1.71))
        wear = mask(2 * (noise(42) + .6 * noise(124) + .33 * grain - 1.82))
        relief = .32 * sand + .21 * grain + .43 * cloud - 1.25 * pores - .65 * wear
        shade = 9 * cloud + 5 * grain + 6 * sand - 35 * pores - 13 * rain
        base = color + shade[..., None]
        if key == "Dado":
            # A second, thinner layer exposes the lime undercoat on flaked islands.
            base += wear[..., None] * (np.array([184, 171, 146], np.float32) - base)
        elif key == "Stone":
            aggregate = mask(2 * (-sand + .3 * grain - 1.45))
            base += (34 * aggregate - 22 * wear)[..., None]
        else:
            base -= wear[..., None] * 24
        occlusion = 1 - .34 * pores - .13 * wear
        roughness += .06 * pores + .07 * wear
    elif key == "Zinc":
        # Spangles and dull oxide bloom on the galvanised finish.
        flecks = np.sign(noise(108) + .35 * noise(224))
        oxide = mask(cloud + .38 * grain - 1)
        base = color + (8 * flecks - 15 * oxide + 5 * grain + 4 * cloud)[..., None]
        relief = .05 * grain + .05 * flecks + .08 * cloud
        roughness += .17 * oxide + .07 * flecks
        metallic -= .48 * oxide
        occlusion = 1 - .035 * oxide
    else:
        scuff = mask(noise(6, 250) + .28 * grain - 1.35)
        damage = noise(38) + .52 * noise(108) + .43 * grain + .8 * scuff
        chip = mask(3 * (damage - 1.85))
        oxide = mask(3 * (damage - 1.5)) - chip
        base = color + (5 * cloud + 3 * grain + 11 * scuff - 9 * rain)[..., None]
        base += oxide[..., None] * (np.array([122, 74, 42], np.float32) - base)
        base += chip[..., None] * (np.array([117, 121, 119], np.float32) - base)
        relief = .04 * grain + .09 * cloud - .43 * chip - .08 * scuff
        roughness += .25 * oxide - .12 * chip
        metallic += chip
        occlusion = 1 - .09 * chip - .08 * oxide

    packed = np.stack((occlusion, roughness, metallic), axis=-1)
    _png(folder / f"T_EK_{key}_BC.png", base)
    _png(folder / f"T_EK_{key}_N.png", _normal(relief))
    _png(folder / f"T_EK_{key}_ORM.png", 255 * packed)

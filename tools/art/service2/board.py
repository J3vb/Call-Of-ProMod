"""Preview pictures of one older weapon: both sides, two quarters, the aim view and the carried view.

    python tools/art/service2/board.py tools/art/service2/guns/magpie.py OUT_DIR [size] [views]

Views: R L right/left, Q rear quarter, F front quarter, A aim, H carried (first person), I receiver from the
right, J receiver from the left, K top. A weapon module may define CLOSE = (x, z, width) for I, J and K.
"""

from pathlib import Path
import sys

import bpy

import draft  # noqa: F401  adds the finishes
import build
import look
import pack
import surface
from solid import Gun

EYES = {"R": (0, -400, 14), "L": (0, 400, 14), "Q": (-230, 330, 150), "F": (260, -300, 130)}
LOOSE = ("clip", "rounds", "round")
NEAR = {"I": (-60, -400, 110), "J": (-60, 400, 110), "K": (-120, 40, 400)}


def main(path, folder, size=2048, views="RLQFAHIJ"):
    # "lark.py+larkscope" shows a loose part on its weapon.
    path, *extra = path.split("+")
    path, folder = Path(path).resolve(), Path(folder).resolve()
    module = pack.module(path)
    parts = [pack.module(path.with_name(name + ".py")) for name in extra]
    build.clear()
    bpy.context.scene.world = None
    gun = Gun(getattr(module, "NAME", path.stem.capitalize()))
    module.build(gun)
    for part in parts:
        part.build(gun)
        gun.name = part.NAME
        module.SIGHT = part.SIGHT
    # Clips and rounds only show during a reload.
    for part in [p for p in gun.parts if p[2] in LOOSE]:
        gun.parts.remove(part)
        bpy.data.objects.remove(part[0])
    obj = gun.assemble()
    print(f"{gun.name}: {len(obj.data.polygons)} triangles", flush=True)
    if size:
        surface.unwrap(obj)
        surface.dress(obj, surface.bake(obj, folder / "maps", size, 4))
    else:
        surface.flat(obj)
    points = [tuple(v.co) for v in obj.data.vertices]
    low, high = [min(a) for a in zip(*points)], [max(a) for a in zip(*points)]
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    width = max(high[0] - low[0], (high[2] - low[2]) * 1.9) * 1.1
    for view in views:
        out = folder / f"{gun.name}_{view}.png"
        if view == "A":
            y = getattr(module, "BONES", {}).get("sight", (0, 0, 0))[1]
            look.shoot(out, (90, y, module.SIGHT), (module.EYE, y, module.SIGHT), 90, (1000, 640), 24, lens=50)
        elif view == "H":
            x, y, z = getattr(module, "CARRY", None) or (module.EYE - 4, 11, module.SIGHT + 12)
            look.shoot(out, (x + 60, -6, z - 28), (x, y, z), 60, (1300, 900), 24, lens=50)
        elif view in NEAR:
            x, z, wide = getattr(module, "CLOSE", (6, 6, 34))
            look.shoot(out, (x, 0, z), [a + b for a, b in zip((x, 0, z), NEAR[view])], wide, (1500, 900), 24)
        else:
            look.shoot(out, middle, [a + b for a, b in zip(middle, EYES[view])], width, (2000, 1240), 24)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2048, *sys.argv[4:5])

"""Preview pictures of one older weapon: both sides, two quarters and the aim view.

    python tools/art/service2/board.py tools/art/service2/guns/magpie.py OUT_DIR [size]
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


def main(path, folder, size=2048):
    path, folder = Path(path).resolve(), Path(folder).resolve()
    module = pack.module(path)
    build.clear()
    bpy.context.scene.world = None
    gun = Gun(path.stem.capitalize())
    module.build(gun)
    obj = gun.assemble()
    print(f"{gun.name}: {len(obj.data.polygons)} triangles", flush=True)
    surface.unwrap(obj)
    surface.dress(obj, surface.bake(obj, folder / "maps", size, 4))
    points = [tuple(v.co) for v in obj.data.vertices]
    low, high = [min(a) for a in zip(*points)], [max(a) for a in zip(*points)]
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    width = max(high[0] - low[0], (high[2] - low[2]) * 1.9) * 1.1
    for view, eye in EYES.items():
        look.shoot(folder / f"{gun.name}_{view}.png", middle, [a + b for a, b in zip(middle, eye)], width, (2000, 1240), 24)
    look.shoot(folder / f"{gun.name}_A.png", (90, 0, module.SIGHT), (module.EYE, 0, module.SIGHT), 90, (1000, 640), 24, lens=50)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2048)

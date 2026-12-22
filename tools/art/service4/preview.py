"""Preview one weapon of this set: python tools/art/service4/preview.py falcon OUT_DIR [size] [views] [samples]

Every view is framed to the weapon. Views: L R Q F T as in service/look.py, B rear right from below, A aim, P held in first person.
Size 0 skips the bake.
"""

from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit
import bpy
from mathutils import Vector
import build
import look
import pack
import surface
from solid import Gun

EYES = {**look.EYES, "Q": (-260, 330, 150), "F": (300, -300, 120), "B": (-240, -300, -120)}


def view(obj, module, path, key, resolution, samples=24):
    if key == "P":
        z = getattr(module, "SIGHT", 12)
        return look.shoot(path, (60, 3, z - 9), (getattr(module, "EYE", -14) - 6, 8, z + 8), 90, resolution, samples, lens=60)
    if key == "A":
        z = getattr(module, "SIGHT", 12)
        return look.shoot(path, (90, 0, z), (getattr(module, "EYE", -14), 0, z), 90, resolution, samples, lens=50)
    turn = (-Vector(EYES[key])).to_track_quat('-Z', 'Y')
    seen = [turn.inverted() @ v.co for v in obj.data.vertices]
    low, high = [Vector(tuple(f(p[i] for p in seen) for i in range(3))) for f in (min, max)]
    centre = turn @ ((low + high) / 2)
    width = max(high.x - low.x, (high.y - low.y) * resolution[0] / resolution[1]) * 1.1
    look.shoot(path, centre, centre + Vector(EYES[key]), width, resolution, samples)


def main(name, folder, size=1024, views="LQ", samples=2):
    start = time.time()
    module = pack.module(Path(__file__).resolve().parent / "guns" / f"{name}.py")
    folder = Path(folder).resolve()
    build.clear()
    bpy.context.scene.world = None
    gun = Gun(name.capitalize())
    module.build(gun)
    obj = gun.assemble()
    print(f"{gun.name}: {len(obj.data.polygons)} triangles", flush=True)
    if size:
        surface.unwrap(obj)
        surface.dress(obj, surface.bake(obj, folder / "maps", size, samples))
    else:
        surface.flat(obj)
    for key in views:
        view(obj, module, folder / f"{gun.name}_{key}.png", key, (1200, 600))
    print(f"{gun.name}: done in {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    main(args[0], args[1], int(args[2]) if len(args) > 2 else 1024, args[3] if len(args) > 3 else "LQ",
         int(args[4]) if len(args) > 4 else 2)

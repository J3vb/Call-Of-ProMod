"""Check the set: overlapping surfaces, collision, and that a player can walk through every open building.

python verify.py   (needs the bpy package, or run inside Blender with -P)"""
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy  # noqa: F401, brings mathutils
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Crash"), str(HERE.parent/"Wawa")]
import importlib.util
import village

spec = importlib.util.spec_from_file_location("walk", HERE.parent/"Crash/verify.py")
walk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(walk)

# Name, start outside, points that must be reached as (label, x, y, lowest, highest floor).
ROUTES = {
    "StepGable": ((-2.35, -6.5), (("shop", 0, 0, .05, .1), ("back door", 1.7, 6, 0, .1), ("upstairs", 0, 0, 3.1, 3.2))),
    "Cafe": ((0, -6), (("bar room", 0, 1, .05, .1), ("back door", -2.4, 5.4, 0, .1), ("side door", 6.4, 1.6, 0, .1), ("upstairs", 0, 0, 3.1, 3.2))),
    "Ruin": ((-3.1, -5.5), (("ground floor", 0, 0, .05, .1), ("back door", -2.6, 5.2, 0, .1), ("upstairs", -1.5, 1, 3.1, 3.2))),
    "CottageRuin": ((-.1, -4.4), (("floor", -1, 0, 0, .1),)),
    "LockHouse": ((-.4, -4.6), (("room", 0, 0, .05, .1), ("back door", -1.8, 4.5, 0, .1), ("side door", 6, .6, 0, .1))),
    "Farmhouse": ((-.6, -5), (("kitchen", -2, 0, .05, .1), ("byre", 5, 0, .05, .1), ("back door", 3.2, 5, 0, .1), ("byre door", 8.6, -1.2, 0, .1))),
    "Barn": ((-2.2, -6.4), (("floor", 0, 0, 0, .1), ("back doors", -2.2, 6.4, 0, .1))),
    "CartShed": ((0, -4), (("inside", 0, 1, 0, .1),)),
    "Church": ((0, -17), (("tower", 0, -12, .05, .1), ("nave", 2.5, 0, .05, .1), ("choir", 3.6, 7.6, .2, .3), ("side door", -6.8, -6.2, 0, .1), ("other side door", 6.8, -6.2, 0, .1))),
    "PigPen": ((-4.4, 0), (("pen", -1.5, .4, 0, .1), ("second pen", 1.5, .4, 0, .1))),
    "ArchBridge": ((0, -7.6), (("crown", 0, 0, 1, 1.2), ("far bank", 0, 7.6, 0, .1))),
    "DrawBridge": ((0, -5.2), (("middle", 0, 0, .1, .15), ("far bank", 0, 5.2, 0, .1))),
}


def overlaps(part):
    """Area in square metres where two faces lie in one plane and look the same way."""
    groups = {}
    verts = np.array(part["verts"])
    seen = set()
    for face in part["faces"]:
        sign = tuple(sorted(face))
        if sign in seen:
            continue
        seen.add(sign)
        for i in range(1, len(face)-1):
            t = verts[[face[0], face[i], face[i+1]]]
            n = np.cross(t[1]-t[0], t[2]-t[0])
            size = np.linalg.norm(n)
            if size < .004:
                continue
            n /= size
            if n[2] < -.95 and t[:, 2].max() < .3:
                continue  # Undersides on the ground are never seen.
            groups.setdefault((*np.round(n, 2), round(float(n@t[0]), 3)), []).append((t, n))
    total, where, worst = 0, None, 0
    for items in groups.values():
        if len(items) < 2 or len(items) > 900:
            continue
        n = items[0][1]
        u = np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (0, 1, 0))
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        flat = np.array([[(p@u, p@w) for p in t] for t, _ in items])
        # Sample each triangle at four inner points and test it against the others.
        mix = np.array([(1/3, 1/3, 1/3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6)])
        pts = np.einsum("sk,tkd->tsd", mix, flat)
        a, b, c = flat[:, 0], flat[:, 1], flat[:, 2]

        def side(p, q, r):
            return (q[:, 0]-p[:, 0])*(r[..., 1]-p[:, 1])-(q[:, 1]-p[:, 1])*(r[..., 0]-p[:, 0])
        area = np.abs(side(a, b, c))/2
        for i in range(len(items)):
            r = pts[i][:, None, :]
            s = np.stack([side(a, b, r), side(b, c, r), side(c, a, r)])
            hit = (s > 1e-6).all(0) | (s < -1e-6).all(0)
            hit[:, i] = False
            share = hit.any(1).mean()*area[i]
            if share > .002:
                total += share
                if share > worst:
                    worst, where = share, (np.round(items[i][0].mean(0), 2).tolist(), np.round(n, 1).tolist())
    return total/2, where


def main():
    g = village.build()
    only = sys.argv[1:] if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] in ROUTES else None
    errors = []
    for key, part in g.parts.items():
        if only and not any(key.startswith(village.PREFIX+n) for n in only):
            continue
        area, where = overlaps(part)
        if area > .12:
            errors.append(f"{key}: {area:.2f} m2 of overlapping surface near {where}")
        if len(part["boxes"]) > 130:
            errors.append(f"{key}: {len(part['boxes'])} collision boxes")
        for center, size, _ in part["boxes"]:
            if min(size) < .02:
                errors.append(f"{key}: thin collision box {center} {size}")
                break
    ground = dict(boxes=[((0, 0, -.5), (60, 60, 1), 0)])
    for name, (start, goals) in ROUTES.items():
        if only and name not in only:
            continue
        layout = [("ground", (0, 0, 0), 0)]
        for key in g.parts:
            short = key[len(village.PREFIX):]
            if short in village.LOOSE or not (short == name or short.startswith(name+"_")):
                continue
            layout.append((key, village.ASSEMBLY.get(short, (0, 0, 0)), 0))
        cells = walk.columns(SimpleNamespace(layout=layout, parts={**g.parts, "ground": ground}))
        s = walk.SCALE
        seen = walk.reachable(cells, (round(start[0]*s), round(start[1]*s)))
        for label, x, y, low, high in goals:
            i, j = round(x*s), round(y*s)
            if not any((i+a, j+b, round(z, 2)) in seen for a in (-1, 0, 1) for b in (-1, 0, 1)
                       for _, z, _ in cells[i+a, j+b] if low-.011 <= z <= high+.011):
                errors.append(f"{name}: cannot walk to {label}, boxes there {[(round(lo, 2), round(hi, 2)) for lo, hi, _ in cells[i, j]]}")
    if errors:
        print("\n".join(errors))
        raise SystemExit(1)
    print(f"{len(g.parts)} models, no overlapping surfaces, {len(ROUTES)} buildings and bridges walkable")


if __name__ == "__main__":
    main()

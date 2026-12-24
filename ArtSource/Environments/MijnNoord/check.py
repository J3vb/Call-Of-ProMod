"""Checks without Blender: names, sizes, shared planes, and whether a player can walk through the open buildings.

Run: python -B check.py. The walking test samples the collision boxes the same way as Crash/verify.py.
"""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"Crash"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
from kit import PREFIX
from geometry import cross, sub, unit
import verify as walk

errors = []


def inside(p, boxes):
    for (x, y, z), (w, d, h), yaw in boxes:
        u, v = walk.transform(0, 0, -yaw, p[0]-x, p[1]-y)
        if abs(u) <= w/2 and abs(v) <= d/2 and abs(p[2]-z) <= h/2:
            return True


def shared_planes(name, part):
    """Two materials on one plane flicker in the game."""
    planes = defaultdict(list)
    ground = min(v[2] for v in part["verts"])
    for face, slot in zip(part["faces"], part["ids"]):
        p = [part["verts"][i] for i in face]
        n = cross(sub(p[1], p[0]), sub(p[2], p[0]))
        if max(map(abs, n)) < 1e-9:
            continue
        n = unit(n)
        axis = max(range(3), key=lambda k: abs(n[k]))
        if abs(n[axis]) < .99999 or len(face) != 4:
            continue
        flat = [[q[k] for q in p] for k in range(3) if k != axis]
        if axis == 2 and n[2] < 0 and p[0][2] < ground+.2:
            continue
        # Skewed faces have a box around them that says little.
        if any(min(abs(v-min(f)), abs(v-max(f))) > .001 for f in flat for v in f):
            continue
        planes[axis, n[axis] > 0, round(p[0][axis], 3)].append((slot, *(f(v) for v in flat for f in (min, max))))
    total, worst = 0, defaultdict(float)
    for key, rects in planes.items():
        for i, a in enumerate(rects):
            for b in rects[:i]:
                if a[0] != b[0]:
                    w, h = min(a[2], b[2])-max(a[1], b[1]), min(a[4], b[4])-max(a[3], b[3])
                    if w > .004 and h > .004:
                        spot = [(max(a[1], b[1])+min(a[2], b[2]))/2, (max(a[3], b[3])+min(a[4], b[4]))/2]
                        spot.insert(key[0], key[2]+(.015 if key[1] else -.015))
                        if inside(spot, part["boxes"]):
                            continue
                        total += w*h
                        worst[part["slots"][a[0]], part["slots"][b[0]], key] += w*h
    return total, sorted(worst.items(), key=lambda i: -i[1])[:5]


def reach(items, start, goals):
    g = build.kit()
    g.layout.clear()
    g.parts["Ground"] = dict(boxes=[((0, 0, -.1), (60, 60, .2), 0)])
    g.instance("Ground", (0, 0, 0))
    for item in items:
        g.put(*item)
    seen = walk.reachable(walk.columns(g), tuple(round(v*walk.SCALE) for v in start))
    for label, (x, y), low, high in goals:
        i, j = round(x*walk.SCALE), round(y*walk.SCALE)
        found = [z for a, b, z in seen if (a, b) == (i, j) and low <= z <= high]
        print(("ok   " if found else "FAIL ")+label)
        if not found:
            errors.append(label)


g = build.kit()
for name, part in g.parts.items():
    if not name.startswith(PREFIX):
        errors.append(name+" has no set name")
    if any(min(size) <= 0 for _, size, _ in part["boxes"]):
        errors.append(name+" has an empty collision box")
    if any(abs(c) > 60 for v in part["verts"] for c in v):
        errors.append(name+" is out of bounds")
    area, worst = shared_planes(name, part)
    if area > .06:
        print(f"planes {name}: {area:.3f} m2")
        for (a, b, (axis, up, at)), size in worst:
            print(f"    {a} / {b} on {'-+'[up]}{'xyz'[axis]} {at}: {size:.3f}")
        errors.append(f"{name} shares planes")
reach([("RowHouse_Open", 0, 0)], (-1.8, -6), [("house front room", (0, -2), 0, .3), ("house back room", (0, 2), 0, .3),
      ("house back yard", (-1.8, 6), 0, .3), ("house stair top", (2, 2.6), 2.8, 3.1), ("house front bedroom", (-1.6, -2), 2.8, 3.1),
      ("house back bedroom", (-1.6, 2), 2.8, 3.1)])
reach([("EngineHouse", 0, 0)], (-1.6, -8), [("engine house", (-2.6, -2.6), 0, .3), ("behind the winder", (0, 3.6), 0, .3), ("engine house side door", (8, 0), 0, .3)])
reach([("LampHouse", 0, 0)], (-3, -6), [("lamp house", (-3.6, -2), 0, .3), ("lamp house back", (-3, 5), 0, .3)])
reach([("SortingHall", 0, 0), ("CoalBunker", 14, 0)], (0, -8), [("under the sorting hall", (0, 0), 0, .2), ("under the bunker", (14, 0), 0, .2)])
reach([("SteelStair_3m", 0, 0), ("Gantry_4m", 6, 0), ("Gantry_4m_NoLegs", 10, 0)], (-2, 0), [("gantry", (10, 0), 2.9, 3.1)])
reach([("RowHouse_Ruin", 0, 0)], (-1.8, -6), [("ruin", (-1.8, -2.4), 0, .4)])
reach([("ShaftHouse", 0, 0)], (0, -6), [("shaft house", (0, -1.5), 0, .3)])
print(len(g.parts), "models in", len(g.sets), "assets,", len(errors), "problems")
sys.exit(bool(errors))

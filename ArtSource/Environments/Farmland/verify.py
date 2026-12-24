"""Walk a player through the collision of the set. Needs only Python: python -B verify.py

Every box and hull becomes a solid span per 10 cm column. A player of 0.34 m radius and 1.92 m
steps up at most 0.45 m. It cannot judge jumping or real Unreal physics.
"""
from itertools import combinations
from math import ceil, cos, floor, radians, sin

import catalogue
import kit

CELL, RADIUS, TALL, STEP = .1, .34, 1.92, .45


def planes(points):
    """Outward half spaces of a small convex hull."""
    found = {}
    centre = tuple(sum(p[i] for p in points)/len(points) for i in range(3))
    for a, b, c in combinations(points, 3):
        n = kit.cross(kit.sub(b, a), kit.sub(c, a))
        size = sum(i*i for i in n)**.5
        if size < 1e-7:
            continue
        n = tuple(i/size for i in n)
        d = sum(i*j for i, j in zip(n, a))
        if sum(i*j for i, j in zip(n, centre)) > d:
            n, d = tuple(-i for i in n), -d
        if all(sum(i*j for i, j in zip(n, p)) <= d+1e-5 for p in points):
            found[tuple(round(v, 4) for v in (*n, d))] = (*n, d)
    return list(found.values())


def columns(parts):
    grid = {}
    for part in parts:
        shapes = []
        for (x, y, z), (a, b, c), yaw in part["boxes"]:
            t = radians(yaw)
            shapes.append([(x+i*a/2*cos(t)-j*b/2*sin(t), y+i*a/2*sin(t)+j*b/2*cos(t), z+k*c/2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
        for points in shapes+part["hulls"]:
            sides = planes(points)
            x0, x1 = min(p[0] for p in points), max(p[0] for p in points)
            y0, y1 = min(p[1] for p in points), max(p[1] for p in points)
            for i in range(floor(x0/CELL), ceil(x1/CELL)+1):
                for j in range(floor(y0/CELL), ceil(y1/CELL)+1):
                    x, y = min(max(i*CELL, x0+1e-4), x1-1e-4), min(max(j*CELL, y0+1e-4), y1-1e-4)
                    if abs(x-i*CELL) > CELL/2 or abs(y-j*CELL) > CELL/2:
                        continue
                    lo, hi = -99, 99
                    for a, b, c, d in sides:
                        rest = d-a*x-b*y
                        if abs(c) < 1e-6:
                            if rest < -1e-6:
                                lo, hi = 1, 0
                                break
                        elif c > 0:
                            hi = min(hi, rest/c)
                        else:
                            lo = max(lo, rest/c)
                    if hi > lo:
                        grid.setdefault((i, j), []).append((lo, hi))
    return grid


def reach(grid, start, ground=0.0, limit=11):
    """Every (x, y, floor) a player can walk to from start."""
    foot = [(i, j) for i in range(-4, 5) for j in range(-4, 5) if (i*i+j*j)**.5*CELL <= RADIUS]
    def floors(i, j):
        out = [hi for lo, hi in grid.get((i, j), ())]
        return out+([ground] if ground is not None else [])
    def clear(i, j, z):
        return not any(lo < z+TALL and hi > z+STEP+.02 for a, b in foot for lo, hi in grid.get((i+a, j+b), ()))
    first = (round(start[0]/CELL), round(start[1]/CELL), start[2])
    seen, todo = {(first[0], first[1], round(first[2], 1))}, [first]
    while todo:
        i, j, z = todo.pop()
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p, q = i+a, j+b
            if max(abs(p), abs(q))*CELL > limit:
                continue
            for f in floors(p, q):
                key = (p, q, round(f, 1))
                if key not in seen and z-1.2 < f <= z+STEP and clear(p, q, f):
                    seen.add(key)
                    todo.append((p, q, f))
    return seen


CHECKS = (
    ("FarmhousePlaster", (0, -7, 0), dict(living=(-3, 0, .3), kitchen=(3, 1, .3), landing=(1.8, -.3, 3.2), bedroom=(3, 2, 3.2), back_garden=(3, 7, 0))),
    ("FarmhouseWood", (0, -8, 0), dict(porch=(.8, -4.2, .4), front_room=(-2, -1.5, .4), back_room=(-2, 1.8, .4), side_room=(3, 1.5, .4))),
    ("BarnTimber", (-9, 0, 0), dict(floor=(0, 0, 0), far_side=(9, 0, 0), loft=(3, 1.5, 3.5))),
    ("CottageRuin", (-.5, -5, 0), dict(inside=(-1, -1, 0),)),
    ("Workshop", (0, -6, 0), dict(inside=(0, 0, 0), rear=(0, 5, 0))),
    ("GreenhouseGlass", (-8, 0, 0), dict(inside=(0, 0, 0), far_side=(8, 0, 0))),
    ("GreenhouseTunnel", (-7, 0, 0), dict(inside=(0, 0, 0), far_side=(7, 0, 0))),
    ("HayShelter", (0, -5, 0), dict(inside=(0, 0, 0),)),
    ("RootCellar", (0, -4.5, 0), dict(inside=(0, -1.2, 0),)),
    ("StreamRamp", (2.6, 0, 0), dict(bed=(-2.6, 0, -1.2),)),
    ("FootBridge", (0, -4, 0), dict(middle=(0, 0, .3), far_side=(0, 4, 0))),
    ("RoadBridge", (0, -5, 0), dict(middle=(0, 0, .1), far_side=(0, 5, 0))),
    ("CulvertPipe", None, {}),
)


def main():
    g = kit.Farm()
    catalogue.build(g)
    bad = []
    for name in g.order:
        part = g.parts[name]
        if not name.startswith(kit.PREFIX):
            bad.append(f"{name}: prefix")
        if not part["faces"] or max(max(map(abs, v)) for v in part["verts"]) > 40:
            bad.append(f"{name}: size")
    for name, start, goals in CHECKS:
        if not start:
            continue
        parts = [g.parts[f"{kit.PREFIX}{name}_{p}" if p else kit.PREFIX+name] for p in catalogue.PARTS.get(name, ("",))]
        ground = None if name == "StreamRamp" else 0.0
        seen = reach(columns(parts), start, ground)
        for label, (x, y, z) in goals.items():
            ok = any(abs(i*CELL-x) < .25 and abs(j*CELL-y) < .25 and abs(f-z) < .3 for i, j, f in seen)
            print(f"{'ok  ' if ok else 'FAIL'} {name} {label}")
            if not ok:
                bad.append(f"{name}: {label}")
    print(f"{len(g.order)} models, {sum(len(p['faces']) for p in g.parts.values())} faces, {len(bad)} problems")
    if bad:
        raise SystemExit("\n".join(bad))


if __name__ == "__main__":
    main()

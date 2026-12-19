"""Sample walkable routes over the authored Crash collision boxes, in metres."""
from collections import defaultdict, deque
from math import ceil, cos, floor, radians, sin
from pathlib import Path
import sys

sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "Wawa"))
import district
import town

RADIUS, HEIGHT, STEP = .42, 1.92, .21
SCALE = 5  # Cells per metre, finer than each stair tread.


def transform(x, y, angle, u, v):
    a = radians(angle)
    return x + u*cos(a) - v*sin(a), y + u*sin(a) + v*cos(a)


def boxes(kit):
    for index, (key, (x, y, z), yaw) in enumerate(kit.layout):
        for (u, v, h), (w, d, height), angle in kit.parts[key]["boxes"]:
            cx, cy = transform(x, y, yaw, u, v)
            yield index, cx, cy, z+h, w/2, d/2, height/2, yaw+angle


def columns(kit):
    """Conservative flat caps. Include every box within the standing footprint."""
    cells = defaultdict(list)
    for index, cx, cy, z, w, d, h, angle in boxes(kit):
        a, b = cos(radians(angle)), sin(radians(angle))
        rx = abs(a)*w + abs(b)*d + RADIUS
        ry = abs(b)*w + abs(a)*d + RADIUS
        interval = (z-h, z+h, kit.layout[index][0])
        for i in range(ceil((cx-rx)*SCALE), floor((cx+rx)*SCALE)+1):
            for j in range(ceil((cy-ry)*SCALE), floor((cy+ry)*SCALE)+1):
                dx, dy = i/SCALE-cx, j/SCALE-cy
                du = max(0, abs(a*dx+b*dy)-w)
                dv = max(0, abs(a*dy-b*dx)-d)
                if du*du + dv*dv < RADIUS**2:
                    cells[i, j].append(interval)
    return cells


def reachable(cells, start):
    seen = set()
    queue = deque([(*start, 0.)])
    while queue:
        x, y, z = queue.popleft()
        column = cells.get((x, y), ())
        ground = max((hi for _, hi, _ in column if abs(hi-z) <= STEP), default=None)
        if ground is None or (x, y, ground) in seen:
            continue
        if any(lo < ground+HEIGHT and hi > ground for lo, hi, _ in column):
            continue
        seen.add((x, y, ground))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            queue.append((x+dx, y+dy, ground))
    return {(x, y, round(z, 2)) for x, y, z in seen}


def verify(kit):
    cells = columns(kit)

    def grid(x, y):
        return round(x*SCALE), round(y*SCALE)

    starts = [grid(x, y) for x, y, _ in district.STARTS]
    if len(starts) != 10 or len(set(starts)) != 10:
        raise ValueError("Expected ten distinct starts")
    seen = reachable(cells, starts[0])
    errors = []

    def check(label, pos, low=0, high=.09):
        i, j = grid(*pos)
        spans = [(round(lo, 2), round(hi, 2), key) for lo, hi, key in cells[i, j]]
        if not any((i, j, top) in seen and low <= top <= high for _, top, _ in spans):
            errors.append(f"{label} unreachable at {(i/SCALE, j/SCALE)} m, "
                          f"expected floor {low}..{high} m, boxes {spans}")

    for n, (x, y, _) in enumerate(district.STARTS, 1):
        check(f"Start {n}", (x, y), 0, 0)
        # Check the precise spawn as well as the nearest sampled path point.
        for index, cx, cy, z, w, d, h, angle in boxes(kit):
            if z+h <= 0 or z-h >= HEIGHT:
                continue
            u, v = transform(0, 0, -angle, x-cx, y-cy)
            if max(0, abs(u)-w)**2 + max(0, abs(v)-d)**2 < RADIUS**2:
                errors.append(f"Start {n} overlaps {kit.layout[index][0]}")

    for pixel in ((276, 307), (300, 308), (315, 306)):
        check(f"Plaza {pixel}", town.xy(*pixel))

    def local(key, u, v):
        ((_, (x, y, _), yaw),) = [p for p in kit.layout if p[0] == key]
        return transform(x, y, yaw, u, v)

    # Inspect the middle of each flight as well as its landing. The leading
    # edge of the capsule can rest on a higher tread than its centre.
    for name, u, v, levels in (("Cafe", 4.8, 3.8, 3), ("Pharmacy", 4.85, 3.5, 1),
                               ("Arches", -7, 3, 1)):
        for level in range(levels):
            z = round(3.50+3.42*level, 2)
            check(f"{name} stairs {level+1}", local(name, u, 0), z-1.6, z-1.0)
            check(f"{name} landing {level+1}", local(name, u, v), z, z)
    check("Cafe roof", local("Cafe", 0, 0), 10.34, 10.34)
    check("Pharmacy balcony", local("Pharmacy", 1.8, -5.7), 3.5, 3.5)
    check("Arches balcony", local("Arches", 2, -5), 3.5, 3.5)
    check("Tail hold", local("Tail", 4.66, 0), .20, .21)
    check("Outside stair", local("OutsideStair", 0, 3.8), 3.5, 3.5)
    for i in range(13):
        check("Upper east doorway", local("OutsideStair", -.2*i, 3.31), 3.5, 3.5)
    for key, (x, y, _), yaw in kit.layout:
        if key in ("BlueHouse", "Flats", "Balconies", "Residence"):
            # town.quarters scales the apartment and its balcony together.
            width, depth, _ = kit.parts[key]["boxes"][0][1]
            check(f"{key} balcony", transform(x, y, yaw, width*.15, -depth*.6), 3.5, 3.5)
        if key in ("Laundry", "Workshop", "Depot", "BackShop"):
            check(f"{key} interior", (x, y), .08, .08)
        if key == "Gate":
            for v in (-1, 0, 1):
                check("Gate opening", transform(x, y, yaw, 0, v))

    # The road collider extends well beyond the walls. Any breach reaches
    # the outer road unless another collider seals the opening.
    xs, ys = zip(*(town.xy(*point) for point in town.EDGE))
    west, east, south, north = min(xs), max(xs), min(ys), max(ys)
    for i, j, _ in seen:
        if not (west <= i/SCALE <= east and south <= j/SCALE <= north):
            errors.append(f"Escaped perimeter at {(i/SCALE, j/SCALE)} m")
            break
    if errors:
        raise ValueError("\n".join(errors))
    print(f"{len(seen)} reachable samples, 10 starts, plaza, tail, gates, shops, "
          "stairs, roof and balconies connected, perimeter contained")


if __name__ == "__main__":
    verify(district.build())

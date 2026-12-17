"""Lockyard ground route and sight probes. Run with a generated scene.json.

The ground grid models a single explorable floor per XY column. It includes
stairs, excludes jumps and uses a square envelope around a standing capsule.
Timing is horizontal travel with one acceleration from rest, ignoring turns,
animation, equipment, player traffic and networking. Verify in PIE.
"""

from functools import cached_property
import heapq
import itertools
import json
import math
from pathlib import Path
import sys


# ClassicMotion.h, CallOfProModCharacter.{h,cpp} on movement revision aad5672.
WALK, SPRINT, ACCELERATION = 490, 695, 4800
RADIUS, HEIGHT = 34, 192
EYES, LEAN = (164, 104, 48), 32
GRID, STEP = 25, 35
MAX_FLOOR = 180


def timing(cm):
    def seconds(speed):
        if cm < speed ** 2 / (2 * ACCELERATION):
            return round(math.sqrt(2 * cm / ACCELERATION), 2)
        return round(cm / speed + speed / (2 * ACCELERATION), 2)

    return {"cm": round(cm, 1), "walk_s": seconds(WALK), "sprint_s": seconds(SPRINT)}


def bounds(part):
    center, size = part["center"], part["size"]
    if any(part["rotation"]) or part["shape"].lower() != "box":
        raise ValueError(f"Expected axis-aligned box collision at {part['name']}")
    return tuple(c + sign * s / 2 for sign in (-1, 1) for c, s in zip(center, size))


def grid_line(lo, hi):
    return range(math.ceil(lo / GRID) * GRID, math.floor(hi / GRID) * GRID + 1, GRID)


def ground(boxes):
    """Raise feet for overlapping stair noses. Higher solids remove a cell."""
    padding = RADIUS + 2
    floor = {}
    supported = set()
    for x0, y0, z0, x1, y1, z1 in sorted(boxes, key=lambda b: b[2]):
        if z1 < 0 or z0 >= MAX_FLOOR + HEIGHT + 4:
            continue
        xs = grid_line(max(-5600, x0 - padding), min(5600, x1 + padding))
        ys = grid_line(max(-4000, y0 - padding), min(4000, y1 + padding))
        for x in xs:
            for y in ys:
                point = x, y
                if x0 <= x <= x1 and y0 <= y <= y1 and z1 <= MAX_FLOOR:
                    supported.add(point)
                z = floor.get(point, 0)
                if z0 < z + HEIGHT + 4:
                    floor[point] = max(z, z1)
    return {p: z for p, z in floor.items() if z <= MAX_FLOOR and p in supported}


def graph(floor):
    """Eight-way steps, with both orthogonal cells clear for every diagonal."""
    straight = ((GRID, 0), (0, GRID))
    diagonal = ((GRID, GRID), (GRID, -GRID))
    links = {p: [] for p in floor}
    for (x, y), z in floor.items():
        p = x, y
        for dx, dy in straight + diagonal:
            q = x + dx, y + dy
            if q not in floor or abs(floor[q] - z) > STEP:
                continue
            if dx and dy:
                sides = ((x + dx, y), (x, y + dy))
                if any(r not in floor or abs(floor[r] - z) > STEP or
                       abs(floor[r] - floor[q]) > STEP for r in sides):
                    continue
            length = math.hypot(dx, dy)
            links[p].append((q, length))
            links[q].append((p, length))
    return links


def distances(links, sources):
    """Multi-source Dijkstra. Store a pointer back towards the nearest source."""
    distance = {p: 0 for p in sources}
    parent = {}
    queue = [(0, p) for p in distance]
    heapq.heapify(queue)
    while queue:
        cost, here = heapq.heappop(queue)
        if cost > distance[here]:
            continue
        for there, length in links[here]:
            total = cost + length
            if total < distance.get(there, math.inf):
                distance[there] = total
                parent[there] = here
                heapq.heappush(queue, (total, there))
    return distance, parent


def path(floor, parent, p):
    points = []
    previous = None
    while True:
        point = (*p, floor[p])
        if points:
            direction = tuple(a - b for a, b in zip(point, points[-1]))
            if direction == previous and direction[2] == 0:
                points.pop()
            previous = direction
        points.append(point)
        if p not in parent:
            return points
        p = parent[p]


def intersects(box, a, b):
    """Segment versus solid box. Touching a solid counts as occluded."""
    x0, y0, z0, x1, y1, z1 = box
    x, y, z = a
    if ((z0 > z and z0 > b[2]) or (z1 < z and z1 < b[2]) or
            (y0 > y and y0 > b[1]) or (y1 < y and y1 < b[1]) or
            (x0 > x and x0 > b[0]) or (x1 < x and x1 < b[0])):
        return False
    lo, hi = 0, 1
    for start, end, lower, upper in zip(a, b, box[:3], box[3:]):
        if start != end:
            t0, t1 = (lower - start) / (end - start), (upper - start) / (end - start)
            if t0 > t1:
                t0, t1 = t1, t0
            lo, hi = max(lo, t0), min(hi, t1)
            if lo > hi:
                return False
    return True


def check_starts(boxes, teams):
    starts = teams[0] + teams[1]
    for a, b in itertools.combinations(starts, 2):
        if math.dist(a, b) <= 2 * RADIUS:
            raise ValueError(f"Overlapping starts {a} and {b}")
    for x, y in starts:
        for x0, y0, z0, x1, y1, z1 in boxes:
            # Reserve enough room for both full leans and the camera sphere.
            if (z1 > 0 and z0 < HEIGHT + 8 and x0 - RADIUS <= x <= x1 + RADIUS
                    and y0 - LEAN - 14 <= y <= y1 + LEAN + 14):
                raise ValueError(f"Obstructed start at {(x, y)}")
    rays = 0
    views = [[(x, y + lean, h) for x, y in side for lean in (-LEAN, 0, LEAN) for h in EYES]
             for side in teams]
    for a, b in itertools.product(*views):
        if not any(intersects(box, a, b) for box in boxes):
            raise ValueError(f"Exposed opening sightline {a} to {b}")
        rays += 1
    return rays


class Sector:
    """A group of reachable eye positions, subdivided only as needed."""

    def __init__(self, samples):
        self.samples = samples
        self.first = min(samples)
        axes = [(min(axis), max(axis)) for axis in zip(*(p for _, p in samples))]
        self.corners = list(itertools.product(*(axis[:1] if axis[0] == axis[1] else axis
                                                for axis in axes)))
        self.width, self.axis = max((hi - lo, i) for i, (lo, hi) in enumerate(axes))

    @cached_property
    def children(self):
        ordered = sorted(self.samples, key=lambda s: s[1][self.axis])
        split = len(ordered) // 2
        return Sector(ordered[:split]), Sector(ordered[split:])


def sight_sectors(floor, links, teams, sight_grid):
    # At time t, a player can be at *any* sample reached by t, including
    # a held angle behind the leading runner. Search earliest arrivals first.
    if sight_grid < GRID or sight_grid % GRID:
        raise ValueError(f"Sight spacing must be a positive multiple of {GRID} cm")
    sectors = []
    for starts in teams:
        costs, _ = distances(links, starts)
        samples = [(cm, (x, y, floor[x, y] + EYES[0])) for (x, y), cm in costs.items()
                   if (x % sight_grid == 0 and y % sight_grid == 0) or cm == 0]
        sectors.append(Sector(samples))
    return sectors


def first_sight(boxes, sectors, margin=0):
    """Expand occluders horizontally to distinguish grazing rays from wider angles."""
    blockers = [b for b in boxes if b[5] >= EYES[0] and b[2] <= MAX_FLOOR + EYES[0]]
    blockers = [(x0 - margin, y0 - margin, z0, x1 + margin, y1 + margin, z1)
                for x0, y0, z0, x1, y1, z1 in blockers]
    blockers.sort(key=lambda b: b[4] - b[1], reverse=True)
    queue = []
    serial = itertools.count()

    def schedule(left, right):
        earliest = max(left.first[0], right.first[0])
        heapq.heappush(queue, (earliest, next(serial), left, right))

    schedule(*sectors)
    while queue:
        cm, _, left, right = heapq.heappop(queue)
        a, b = left.first[1], right.first[1]
        candidates = [box for box in blockers if intersects(box, a, b)]
        if not candidates:
            return {**timing(cm), "attack": a, "defense": b, "range_cm": round(math.dist(a, b), 1)}
        # For a fixed eye, the shadow of a convex solid is convex. If the
        # same box blocks every corner pair it blocks both entire sectors.
        if any(all(intersects(box, p, q) for p in left.corners for q in right.corners)
               for box in candidates):
            continue
        if left.width > right.width:
            for child in left.children:
                schedule(child, right)
        else:
            for child in right.children:
                schedule(left, child)
    raise ValueError("No sampled contact found")


def analyze(scene, sight_grid=GRID):
    boxes = [bounds(part) for part in scene["parts"] if part["collision"]]
    floor = ground(boxes)
    links = graph(floor)
    starts = {}
    for start in scene["starts"]:
        name = start["name"]
        x, y, z = start["position"]
        if name in starts or z != 100 or start["yaw"] != (0 if name.startswith("Attack") else 180):
            raise ValueError(f"Unexpected or duplicate PlayerStart {name}")
        starts[name] = x, y
    if set(starts) != {f"{side}{i}" for i in range(1, 6) for side in ("Attack", "Defense")}:
        raise ValueError("Expected five PlayerStarts per team")
    teams = [[starts[f"{side}{i}"] for i in range(1, 6)] for side in ("Attack", "Defense")]
    for p in starts.values():
        if floor.get(p) != 0:
            raise ValueError(f"Invalid spawn floor at {p}")
    report = {"spawn_rays": check_starts(boxes, teams), "paths": {}, "timings": {}}
    for target in ("A", "B", "Mid"):
        x, y, z = scene["points"][target]
        if floor.get((x, y)) != z:
            raise ValueError(f"{target} needs standing clearance and grid support at {(x, y, z)}")
        costs, parent = distances(links, [(x, y)])
        origins = starts.copy()
        if target == "B":
            origins["A"] = tuple(scene["points"]["A"][:2])
        for name, p in origins.items():
            key = f"{name}-{target}"
            if p not in costs:
                raise ValueError(f"No walkable route for {key}")
            report["timings"][key] = timing(costs[p])
            report["paths"][key] = path(floor, parent, p)
    report["reachable_cells"] = len(costs)
    report["sight_grid_cm"] = sight_grid
    sectors = sight_sectors(floor, links, teams, sight_grid)
    report["contact"] = first_sight(boxes, sectors)
    report["contact_with_10cm_margin"] = first_sight(boxes, sectors, margin=10)
    return report


if __name__ == "__main__":
    print(json.dumps(analyze(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))), indent=2))

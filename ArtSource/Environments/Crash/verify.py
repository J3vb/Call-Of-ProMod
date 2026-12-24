"""Sample walkable routes over the authored Crash collision boxes, in metres."""
from collections import defaultdict, deque
from copy import copy
from math import ceil, copysign, cos, floor, hypot, radians, sin
from pathlib import Path
import re
import sys

sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "Wawa"))
import blocks
import district
import dressing
import town

MODE = Path(__file__).resolve().parents[3] / "CallOfProMod/Source/CallOfProMod/Match/SearchDestroyGameMode.cpp"
RADIUS, HEIGHT, STEP = .42, 1.92, .21
# The highest edge a player can pull up to, from a floor and from the top of a wall. See Movement/ClassicMantle.cpp.
CLIMB, LEDGE_CLIMB = 1.55, 1.45
# A window takes the body of a crouch over a wall of at most this thickness.
DUCK, WALL = 1.19, .5
SCALE = 5  # Cells per metre, finer than each stair tread.
# Openings of blocks.lantern_house in its 12 x 10 template: floor, x and y of the middle.
WINDOWS = [(blocks.GROUND, *p) for p in ((2.3, -5), (-3.4, 5), (6, -2.39), (-4, -5), (1.6, 5), (6, 1.7))] + [
    (blocks.UPPER, *p) for p in ((-3.48, -5), (1.8, -5), (3.68, 5), (-3.5, 5), (-6, 2.56), (6, -2.04), (6, 2))]


def transform(x, y, angle, u, v):
    a = radians(angle)
    return x + u*cos(a) - v*sin(a), y + u*sin(a) + v*cos(a)


def boxes(kit):
    for index, (key, (x, y, z), yaw) in enumerate(kit.layout):
        for (u, v, h), (w, d, height), angle in kit.parts[key]["boxes"]:
            cx, cy = transform(x, y, yaw, u, v)
            yield index, cx, cy, z+h, w/2, d/2, height/2, yaw+angle


def columns(kit, radius=RADIUS):
    """Conservative flat caps. Include every box within the standing footprint."""
    cells = defaultdict(list)
    for index, cx, cy, z, w, d, h, angle in boxes(kit):
        a, b = cos(radians(angle)), sin(radians(angle))
        rx = abs(a)*w + abs(b)*d + radius
        ry = abs(b)*w + abs(a)*d + radius
        interval = (z-h, z+h, kit.layout[index][0])
        for i in range(ceil((cx-rx)*SCALE), floor((cx+rx)*SCALE)+1):
            for j in range(ceil((cy-ry)*SCALE), floor((cy+ry)*SCALE)+1):
                dx, dy = i/SCALE-cx, j/SCALE-cy
                du = max(0, abs(a*dx+b*dy)-w)
                dv = max(0, abs(a*dy-b*dx)-d)
                if du*du + dv*dv <= radius**2:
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


def climbable(kit, cells, seen):
    """Everything within reach once players climb and drop as well as walk. A generous estimate."""
    floors = columns(kit, 0)

    def footing(x, y, z, dx, dy):
        """Floor behind the player at two points too far apart for one wall."""
        return all(any(abs(hi-z) <= .45 or lo < z < hi for lo, hi, _ in floors.get((x-n*dx, y-n*dy), ()))
                   for n in (1, 3))

    def through(x, y, z, dx, dy):
        """The first standing room behind a window in this direction."""
        sill = z
        for n in range(1, ceil((WALL+2*RADIUS)*SCALE)+2):
            cell = x+n*dx, y+n*dy
            column = cells.get(cell, ())
            sill = max((hi for _, hi, _ in column if sill < hi <= z+CLIMB), default=sill)
            if any(lo < sill+DUCK and hi > sill+.01 for lo, hi, _ in column):
                return None
            if sill > z+STEP and not any(lo < sill+HEIGHT and hi > sill-.01 for lo, hi, _ in column):
                return cell, sill
        return None

    near = [(i, j, n) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j for n in (1, 3)]
    queue = deque(seen)
    found = set(seen)
    while queue:
        x, y, z = queue.popleft()
        for dx, dy, n in near:
            cell = x+n*dx, y+n*dy
            column = cells.get(cell, ())
            for top in {hi for _, hi, _ in column if hi-z <= CLIMB}:
                if top-z > LEDGE_CLIMB and not footing(x, y, z, dx, dy):
                    continue
                spot = (*cell, round(top, 2))
                if spot in found or any(lo < top+HEIGHT and hi > top+.01 for lo, hi, _ in column):
                    continue
                found.add(spot)
                queue.append(spot)
        for dx, dy, n in near:
            if n > 1 or not (beyond := through(x, y, z, dx, dy)):
                continue
            cell, sill = beyond
            top = max((hi for _, hi, _ in cells.get(cell, ()) if hi < sill), default=None)
            if top is not None and (spot := (*cell, round(top, 2))) not in found:
                found.add(spot)
                queue.append(spot)
    return found


def sites(source):
    """Crash objectives in Unreal centimetres, with the yaw of the operator view."""
    found = re.findall(r"State\(\)->Site([AB]) = FVector\(([-\d.]+), *([-\d.]+), *([-\d.]+)\);", source)
    if [name for name, *_ in found] != ["A", "B"]:
        raise ValueError(f"Expected one Crash site A and B in {MODE.name}, found {found}")
    return [(name, (float(x), float(y), float(z)), 90 if name == "B" else 0) for name, x, y, z in found]


def case_blockers(kit, floor, yaw):
    """Parts in the space of the open case and the operator view, collision or not.

    The space covers the case and the camera of SearchDestroyPresentation.cpp.
    It starts 2 cm above the floor to leave out the ground itself.
    """
    low, high = (-60, -30, 2), (25, 30, 55)
    reach, blockers = max(map(abs, low + high)), set()
    for key, (x, y, z), angle in kit.layout:
        if key in ("Sky", "Hills"):
            continue
        part = kit.parts[key]
        points = []
        for u, v, h in part["verts"]:
            px, py = transform(x, y, angle, u, v)
            points.append((-100*px-floor[0], 100*py-floor[1], 100*(z+h)-floor[2]))
        if any(min(p[i] for p in points) > reach or max(p[i] for p in points) < -reach for i in range(3)):
            continue
        points = [(*transform(0, 0, -yaw, px, py), pz) for px, py, pz in points]
        for face in part["faces"]:
            spans = [(min(axis), max(axis)) for axis in zip(*(points[i] for i in face))]
            if all(lo < top and hi > bottom for (lo, hi), bottom, top in zip(spans, low, high)):
                blockers.add(key)
                break
    return sorted(blockers)


def dressed(kit, key):
    return kit.parts[key]["group"] in dressing.GROUPS


def overlap(a, b, slack=.015):
    """True when two upright boxes share space, by separating axes."""
    (ax, ay, az, aw, ad, ah, at), (bx, by, bz, bw, bd, bh, bt) = a, b
    if abs(az-bz) > ah+bh-slack:
        return False
    axes = [(cos(radians(t+k)), sin(radians(t+k))) for t in (at, bt) for k in (0, 90)]
    for u, v in axes:
        reach = sum(w*abs(c*u+s*v)+d*abs(c*v-s*u) for w, d, c, s in
                    ((aw, ad, *axes[0]), (bw, bd, *axes[2])))
        if abs((ax-bx)*u+(ay-by)*v) > reach-slack:
            return False
    return True


def furniture_errors(kit, cells, seen, climbed, starts):
    """Furniture stands on a floor, clear of walls, and takes nothing from the map but its own footprint."""
    errors = []
    solid, extra = [], []
    for index, *box in boxes(kit):
        key = kit.layout[index][0]
        (extra if dressed(kit, key) else solid).append((index, key, tuple(box)))
    near = defaultdict(list)
    for item in solid + extra:
        x, y, _, w, d, _, _ = item[2]
        r = hypot(w, d)
        for i in range(floor(x-r), floor(x+r)+1):
            for j in range(floor(y-r), floor(y+r)+1):
                near[i, j].append(item)
    for index, key, box in extra:
        x, y, z, w, d, h, _ = box
        r = hypot(w, d)
        others = {(n, k, b) for i in range(floor(x-r), floor(x+r)+1) for j in range(floor(y-r), floor(y+r)+1)
                  for n, k, b in near[i, j] if n != index}
        for _, other, hit in others:
            if overlap(box, hit):
                errors.append(f"{key} at {(round(x, 2), round(y, 2), round(z-h, 2))} stands in {other}")
    for key, (x, y, z), yaw in kit.layout:
        if not dressed(kit, key) or not kit.parts[key]["boxes"]:
            continue
        verts = kit.parts[key]["verts"]
        if min(h for _, _, h in verts) > .025:
            errors.append(f"{key} floats")
            continue
        points = [transform(x, y, yaw, u, v) for u, v, h in verts if h < .03]
        for px, py in (min(points), max(points), min(points, key=lambda p: p[1]), max(points, key=lambda p: p[1])):
            under = [b for _, _, b in near[floor(px), floor(py)] if abs(b[2]+b[5]-z) < .02]
            if not any(abs(u) <= b[3]+.02 and abs(v) <= b[4]+.02 for b in under
                       for u, v in [transform(0, 0, -b[6], px-b[0], py-b[1])]):
                errors.append(f"{key} at {(round(x, 2), round(y, 2), z)} has no floor below one side")
                break

    for key, (x, y, z), _ in kit.layout:
        if kit.parts[key]["group"] != "Loose":
            continue
        under = [b for _, _, b in near[floor(x), floor(y)] if abs(b[2]+b[5]-z) < .005]
        if not any(abs(u) <= b[3]-.03 and abs(v) <= b[4]-.03 for b in under
                   for u, v in [transform(0, 0, -b[6], x-b[0], y-b[1])]):
            errors.append(f"{key} at {(round(x, 2), round(y, 2), round(z, 2))} stands on nothing")

    # Walk the empty map as well. Anything lost must lie under the furniture itself.
    names = {key for key, part in kit.parts.items() if part["group"] in dressing.GROUPS}
    empty = {cell: rest for cell, column in cells.items() if (rest := [c for c in column if c[2] not in names])}
    before = reachable(empty, starts[0])
    lost = [spot for spot in before-seen
            if not any(c[2] in names and c[0] < spot[2]+HEIGHT and c[1] > spot[2] for c in cells[spot[:2]])]
    if lost:
        i, j, z = min(lost)
        errors.append(f"Furniture cuts off {len(lost)} spots, one at {(i/SCALE, j/SCALE, z)} m")
    # Climbing on furniture must not open a roof or a ledge that was out of reach.
    bare = copy(kit)
    bare.layout = [item for item in kit.layout if item[0] not in names]
    for i, j, z in climbed-climbable(bare, empty, before):
        if not any(c[2] in names and abs(c[1]-z) < .02 for c in cells[i, j]):
            errors.append(f"Furniture gives a way up to {(i/SCALE, j/SCALE, z)} m")
            break

    def free(label, x, y, floor_z):
        """An exact standing spot, only tested against the furniture."""
        for _, key, (cx, cy, z, w, d, h, angle) in extra:
            if z+h <= floor_z+.01 or z-h >= floor_z+HEIGHT:
                continue
            u, v = transform(0, 0, -angle, x-cx, y-cy)
            if max(0, abs(u)-w)**2 + max(0, abs(v)-d)**2 < RADIUS**2:
                errors.append(f"{key} takes the place of {label} at {(round(x, 2), round(y, 2), floor_z)} m")

    source = MODE.read_text(encoding="utf-8")
    block = re.search(r"Sheltered\[\] = \{(.*?)\};", source, re.S)
    spots = re.findall(r"\{(-?\d+),(-?\d+),(\d+),-?\d+\}", block[1]) if block else []
    if len(spots) != 14:
        errors.append(f"Expected 14 sheltered starts in {MODE.name}, found {len(spots)}")
    for n, (x, y, z) in enumerate(spots, 1):
        free(f"sheltered start {n}", -float(x)/100, float(y)/100, (float(z)-105)/100)
    ((_, (x, y, z), _), _) = sites(source)
    # Planting, defusing and picking up the case, as the network tests stand around it.
    for u, v in ((0, 0), (-120, 0), (-215, 0), (-310, 0), (-120, -210), (-120, -300), (-120, 360), (0, -135), (100, 0)):
        free("a player at site A", -(x+u)/100, (y+v)/100, z/100)

    # Every window keeps a place to stand and look out.
    for key, (x, y, _), yaw in kit.layout:
        if key not in dressing.SCALE:
            continue
        a, b = dressing.SCALE[key]
        for level, u, v in WINDOWS:
            spot = transform(x, y, yaw, u*a-copysign(.95, u)*(abs(u) > 5), v*b-copysign(.95, v)*(abs(v) > 4.9))
            i, j = (round(c*SCALE) for c in spot)
            if (i, j, level) in before and (i, j, level) not in seen:
                errors.append(f"Furniture blocks a window of {key} at {(round(spot[0], 2), round(spot[1], 2), level)} m")
    return errors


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

    for name, floor, yaw in sites(MODE.read_text(encoding="utf-8")):
        if blockers := case_blockers(kit, floor, yaw):
            errors.append(f"Site {name} case stands inside {', '.join(blockers)}")

    for pixel in ((276, 307), (300, 308), (315, 306)):
        check(f"Plaza {pixel}", town.xy(*pixel))

    def local(key, u, v):
        ((_, (x, y, _), yaw),) = [p for p in kit.layout if p[0] == key]
        return transform(x, y, yaw, u, v)

    # Inspect the middle of each flight as well as its landing. The leading
    # edge of the capsule can rest on a higher tread than its centre.
    for name, u, v in (("Pharmacy", 4.85, 3.5), ("TerraceKitchen", -3.39, 3.1)):
        check(f"{name} stairs", local(name, u, 0), 1.90, 2.50)
        check(f"{name} landing", local(name, u, v), 3.5, 3.5)
    check("Pharmacy balcony", local("Pharmacy", 1.8, -5.7), 3.5, 3.5)
    # These are sealed buildings. Their stairs must not be reachable from the road.
    for name,u in (("Cafe",4.8),("Arches",-7)):
        for spot in ((u,0),(0,0)):
            i,j = grid(*local(name,*spot))
            if any((i,j,round(hi,2)) in seen for _,hi,_ in cells[i,j]):
                errors.append(f"{name} interior accessible at {spot}")
    check("Pharmacy north entry", local("Pharmacy",6.17,-3.21))
    check("Kitchen side street", local("TerraceKitchen",0,0))
    check("Kitchen", local("TerraceKitchen",0,1.58), 3.5, 3.5)
    check("Terrace door", local("TerraceKitchen",1.3,1.58), 3.5, 3.5)
    check("Ladder landing", (32.2,-8.78), 3.5, 3.5)
    check("Ladder foot", (32.2,-6.91))
    for i in range(-9,10):
        check("Garden gap", (23.2,17.33+.2*i))
        check("Broken wall", (43.11+.2*i,1.11))
    for y in (10.14,12.22,14.30):
        check("Former gate", (-16.667,y))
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

    climbed = climbable(kit, cells, seen)
    errors += furniture_errors(kit, cells, seen, climbed, starts)

    # The road collider extends well beyond the walls. Any breach reaches
    # the outer road unless another collider seals the opening.
    xs, ys = zip(*(town.xy(*point) for point in town.EDGE))
    west, east, south, north = min(xs), max(xs), min(ys), max(ys)
    for i, j, _ in climbed:
        if not (west <= i/SCALE <= east and south <= j/SCALE <= north):
            errors.append(f"Escaped perimeter at {(i/SCALE, j/SCALE)} m")
            break
    # Nobody belongs on top of these. They overlook the bomb sites.
    for name, height in (("Laundry", 3.5), ("BackShop", 3.5), ("Tail", 2.4)):
        for i, j, z in climbed - seen:
            if z >= height and any(key == name and abs(hi-z) < .02 for _, hi, key in cells[i, j]):
                errors.append(f"Players can climb onto {name} at {(i/SCALE, j/SCALE, z)} m")
                break
    if errors:
        raise ValueError("\n".join(errors))
    print(f"{len(seen)} reachable samples, 10 starts, 2 clear sites, plaza, tail, gates, shops, "
          "stairs, kitchen terrace and balconies connected, two interiors sealed, perimeter contained, "
          "shop roofs out of reach, "
          f"{sum(dressed(kit, key) for key, *_ in kit.layout)} pieces of dressing clear of every route")


if __name__ == "__main__":
    verify(district.build())

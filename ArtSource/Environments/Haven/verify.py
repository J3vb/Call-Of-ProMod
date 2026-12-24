"""Check names, sizes and collision of the harbour set without Blender. Run from the repo root."""
from collections import deque
from math import cos, radians, sin
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa"), str(HERE.parent/"Crash")]
import kit

RADIUS, STAND, CROUCH, STEP = .35, 1.9, 1.3, .34
CELL = 10  # Per metre.
FREE = {"Pipes_", "Track_", "CraneRail_"}  # Meant to be stepped over or joined.
# Hollow models: walk from one point to another. The last value is the body height.
ROUTES = (
    ("Container20_Open", ["Container20_Open"], (4.5, 0), (-2.4, 0), .16, STAND),
    ("Container20_Tunnel", ["Container20_Tunnel"], (4.5, 0), (-4.5, 0), 0, STAND),
    ("Container40_Tunnel", ["Container40_Tunnel"], (7.5, 0), (-7.5, 0), 0, STAND),
    ("Warehouse, right roller door", ["Warehouse_Walls", "Warehouse_Floor", "Warehouse_Roof"], (4.6, -8), (0, 0), .08, STAND),
    ("Warehouse, half closed door", ["Warehouse_Walls", "Warehouse_Floor", "Warehouse_Roof"], (-5.4, -8), (-5.4, -4), .08, CROUCH),
    ("Warehouse, front door", ["Warehouse_Walls", "Warehouse_Floor", "Warehouse_Roof"], (-.5, -8), (-3.8, 0), .08, STAND),
    ("Shed", ["Shed_Walls", "Shed_Floor", "Shed_Roof"], (0, -6), (-3.05, 6), 0, STAND),
    ("Office, upstairs", ["Office_Walls", "Office_Floor", "Office_Upper", "Office_Stairs", "Office_Roof"], (-3.2, -6), (-3, 0), 3.3, STAND),
    ("Office, back door", ["Office_Walls", "Office_Floor", "Office_Upper", "Office_Stairs", "Office_Roof"], (-3.2, -6), (-3.8, 6), 0, STAND),
    ("Site cabin", ["SiteCabin"], (-1.9, -3), (0, -.3), .26, STAND),
    ("Gatehouse", ["GateHouse"], (.55, 3), (.5, .4), .08, STAND),
    ("Loading dock", ["LoadingDock"], (-5, .5), (2, 0), 1.1, STAND),
    ("Large tank stairs", ["Tank_Large"], (2.6, -6.3), (0, 0), 7.72, STAND),
    ("Walkway stairs", ["Walkway_Stairs"], (-3, 0), (1.9, 0), 3, STAND),
    ("Fence hole", ["Fence_3m_Hole"], (.1, -1.5), (.1, 1.5), 0, CROUCH),
    ("Under the crane", ["Crane_Portal"], (0, -8), (0, 8), 0, STAND),
    ("Canopy", ["Canopy"], (-6, 0), (6, 0), 0, STAND),
)


def walk(kit_, names, start, goal, level, height):
    """Flood a grid over the collision boxes from start, at ground level, to goal."""
    boxes = [(0., 0., -1., 0., 60., 60., 1., 0.)]
    for name in names:
        for (x, y, z), (w, d, h), yaw in kit_.parts[kit.PREFIX+name]["boxes"]:
            boxes.append((x, y, z-h/2, z+h/2, w/2, d/2, cos(radians(yaw)), sin(radians(yaw))))
    cache = {}

    def spans(i, j):
        if (i, j) not in cache:
            found = []
            for x, y, lo, hi, w, d, c, s in boxes:
                dx, dy = i/CELL-x, j/CELL-y
                u, v = max(0, abs(c*dx+s*dy)-w), max(0, abs(c*dy-s*dx)-d)
                if u*u+v*v < RADIUS*RADIUS:
                    found.append((lo, hi))
            cache[i, j] = found
        return cache[i, j]

    first = round(start[0]*CELL), round(start[1]*CELL), 0.
    end = round(goal[0]*CELL), round(goal[1]*CELL)
    seen, queue = set(), deque([first])
    while queue:
        i, j, z = queue.popleft()
        column = spans(i, j)
        ground = max((hi for _, hi in column if hi <= z+STEP), default=None)
        if ground is None or (i, j, round(ground, 2)) in seen or abs(i) > 130 or abs(j) > 130:
            continue
        if any(lo < ground+height and hi > ground+.01 for lo, hi in column):
            continue
        seen.add((i, j, round(ground, 2)))
        if (i, j) == end and abs(ground-level) < .06:
            return True
        queue.extend(((i+1, j, ground), (i-1, j, ground), (i, j+1, ground), (i, j-1, ground)))
    return False


def flicker(part):
    """Area of flat faces that lie exactly on a face of another material and point the same way."""
    planes = {}
    for face, slot in zip(part["faces"], part["ids"]):
        points = [part["verts"][i] for i in face]
        for k in range(3):
            if len(face) == 4 and max(p[k] for p in points)-min(p[k] for p in points) < 1e-5:
                i, j = (k+1) % 3, (k+2) % 3
                turn = sum(points[n-1][i]*points[n][j]-points[n][i]*points[n-1][j] for n in range(4))
                size = [(min(p[m] for p in points), max(p[m] for p in points)) for m in (i, j)]
                area = (size[0][1]-size[0][0])*(size[1][1]-size[1][0])
                if abs(abs(turn)/2-area) < 1e-4:
                    planes.setdefault((k, round(points[0][k], 4), turn > 0), []).append((slot, size))
    worst = {}
    for (k, level, _), faces in planes.items():
        for n, (slot, (a, b)) in enumerate(faces):
            for other, (c, d) in faces[:n]:
                if slot != other:
                    shared = max(0, min(a[1], c[1])-max(a[0], c[0]))*max(0, min(b[1], d[1])-max(b[0], d[0]))
                    if shared > 4e-4:
                        key = "XYZ"[k], level, *sorted((part["slots"][slot], part["slots"][other]))
                        worst[key] = worst.get(key, 0)+shared
    return worst


def verify():
    g = kit.Harbour()
    for name in ("freight", "yard", "quay", "plant", "buildings", "fences"):
        __import__(name).build(g)
    errors = []
    for key, part in g.parts.items():
        short = key.removeprefix(kit.PREFIX)
        if not key.startswith(kit.PREFIX) or g.layout:
            errors.append(f"{key}: wrong name or placed at the origin")
        lo = [min(v[k] for v in part["verts"]) for k in range(3)]
        hi = [max(v[k] for v in part["verts"]) for k in range(3)]
        for (x, y, z), (w, d, h), yaw in part["boxes"]:
            c, s = abs(cos(radians(yaw))), abs(sin(radians(yaw)))
            reach = (w*c+d*s)/2, (w*s+d*c)/2, h/2
            for k, (mid, r) in enumerate(zip((x, y, z), reach)):
                if mid-r < lo[k]-.12 or mid+r > hi[k]+.12:
                    errors.append(f"{short}: collision sticks out {max(lo[k]-mid+r, mid+r-hi[k]):.2f} m along {'XYZ'[k]}")
                    break
        for (axis, level, one, two), area in flicker(part).items():
            errors.append(f"{short}: {one} and {two} share {area:.3f} m2 at {axis} {level}")
        bulky = hi[2]-lo[2] > .45 and max(hi[0]-lo[0], hi[1]-lo[1]) > .5
        if bulky and not part["boxes"] and not any(short.startswith(p) for p in FREE) and short not in ("Chair", "Cone"):
            errors.append(f"{short}: no collision")
    for label, names, start, goal, level, height in ROUTES:
        if not walk(g, names, start, goal, level, height):
            errors.append(f"route blocked: {label}")
    print(f"{len(g.parts)} models, {len(ROUTES)} routes")
    if errors:
        raise SystemExit("\n".join(errors))
    print("Names, collision and routes are in order")


if __name__ == "__main__":
    verify()

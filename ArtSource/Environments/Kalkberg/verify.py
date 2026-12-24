"""Check in plain numbers that players fit through doors, stairs and cover. Run: python verify.py"""
import kit

RADIUS, HEIGHT, STEP = .34, 1.8, .45
# Points a player walks to, on the ground of each part of the route.
ROUTES = {
    "HouseDome": [[(-1.2, -4.2), (-1.2, -1.5), (0, 0), (1.8, 1.5), (-1.8, 1.8)], [(4.85, -3.4), (4.85, 0), (4.85, 1.6)]],
    "HouseStone": [[(-1.5, -5), (-1.5, -2), (1.5, 2)], [(3.78, -4.6), (3.78, 2.3), (1.5, 2.3), (-1.5, -2)]],
    "HouseCourt": [[(-2.6, -6), (-2.6, -2.5), (-1.6, 0), (-1.6, 3), (-4, 3.2)], [(-2.6, -2.5), (3.2, -1.8), (3.2, 3)]],
    "VaultStore": [[(x, -3.6), (x, 1.2)] for x in (-3.1, 0, 3.1)],
    "HouseRuin": [[(-1.4, -4), (-1.4, 0), (-1.4, 1.6)]],
    "Passage": [[(0, -4), (0, 4)]],
    "TerraceStairs": [[(0, -3), (0, 1.6)]],
    "TentLarge": [[(.5, -4.6), (.5, -2.6), (0, -1.8), (0, 2)]],
    "CamoNet": [[(0, -4), (0, 4)]],
}


def walk(boxes, path):
    """Follow the path in 5 cm steps. Return the highest floor or raise at the first obstacle."""
    from math import cos, dist, radians, sin
    def near(b, x, y):
        (cx, cy, cz), (w, d, h), a = b; u, v = x-cx, y-cy; c, s = cos(radians(a)), sin(radians(a)); u, v = u*c+v*s, v*c-u*s
        return abs(u) < w/2+RADIUS and abs(v) < d/2+RADIUS, cz-h/2, cz+h/2
    floor = top = 0
    for a, b in zip(path, path[1:]):
        n = max(1, round(dist(a, b)/.05))
        for i in range(n+1):
            x, y = a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n
            hits = [(lo, hi) for ok, lo, hi in (near(q, x, y) for q in boxes) if ok]
            ground = max([0]+[hi for lo, hi in hits if hi <= floor+STEP]); blocked = [(round(lo, 2), round(hi, 2)) for lo, hi in hits if hi > ground+.02 and lo < ground+HEIGHT]
            if blocked: raise AssertionError(f"blocked at {x:.2f},{y:.2f} floor {ground:.2f}: {blocked}")
            floor = ground; top = max(top, floor)
    return top


if __name__ == "__main__":
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    g = kit.build(); bad = 0
    for name, parts in g.sets.items():
        boxes = [b for k in parts for b in g.parts[k]["boxes"]]; v = [p for k in parts for p in g.parts[k]["verts"]]
        lo, hi = [min(p[i] for p in v) for i in range(3)], [max(p[i] for p in v) for i in range(3)]
        out = [b for b in boxes if any(b[0][i]+(b[1][i] if not b[2] else 0)/2 > hi[i]+.12 or b[0][i]-(b[1][i] if not b[2] else 0)/2 < lo[i]-.12 for i in range(3))]
        note = [] if boxes and not out else [f"collision outside the model {out[:2]}" if out else "no collision"]
        for path in ROUTES.get(name, []):
            try: note.append(f"route ok, highest floor {walk(boxes, path):.2f}")
            except AssertionError as e: note.append("FAIL "+str(e)); bad += 1
        bad += bool(out or not boxes); print(f"{name:18} parts {len(parts)} boxes {len(boxes):3} {'; '.join(note)}", flush=True)
    print("KALKBERG VERIFY", "FAILED" if bad else "OK", len(g.sets), "models", len(g.parts), "meshes")
    __import__("sys").exit(bad > 0)

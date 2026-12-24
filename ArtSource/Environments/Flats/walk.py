"""Walk a player-sized cylinder over the collision boxes of the two test arrangements. Run: python walk.py"""
from types import SimpleNamespace

import bpy   # noqa: F401  Must load before the kit, which uses bmesh
import core
import palette
import verify as crash
import example
import facade, interior, home, roof, playground, pool, works, garages, rubble, wrecks, estate

GROUND = "Ground"


def kit():
    g = core.Kit()
    palette.build(g)
    for m in (facade, interior, home, roof, playground, pool, works, garages, rubble, wrecks, estate):
        m.build(g)
    return g


def world(g, spots, hole=None, reach=60):
    lots = [(-reach, reach, -reach, reach)]
    if hole:
        x0, x1, y0, y1 = hole
        lots = [(-reach, x0-.2, -reach, reach), (x1+.2, reach, -reach, reach), (x0-.2, x1+.2, -reach, y0-.2), (x0-.2, x1+.2, y1+.2, reach)]
    parts = dict(g.parts)
    layout = [(core.PREFIX+n, p, yaw) for n, p, yaw in spots]
    for i, (x0, x1, y0, y1) in enumerate(lots):
        parts[GROUND+str(i)] = dict(boxes=[((0, 0, -.12), (x1-x0, y1-y0, .2), 0)])
        layout.append((GROUND+str(i), ((x0+x1)/2, (y0+y1)/2, 0), 0))
    return crash.columns(SimpleNamespace(parts=parts, layout=layout))


def cell(x, y):
    return round(x*crash.SCALE), round(y*crash.SCALE)


def check(cells, seen, points):
    bad = 0
    for label, x, y, low, high in points:
        # Furniture may stand on the exact point, so anywhere within 40 cm counts.
        i, j = cell(x, y)
        hit = [z for a in range(-2, 3) for b in range(-2, 3) for _, z, _ in cells.get((i+a, j+b), ())
               if low <= z <= high and (i+a, j+b, round(z, 2)) in seen]
        if not hit:
            bad += 1
            print("NOT REACHED", label, (x, y), [(round(a, 2), round(b, 2), k) for a, b, k in cells.get((i, j), ())])
    return bad


def main():
    g = kit()
    bad = 0
    cells = world(g, example.block())
    seen = crash.reachable(cells, cell(6, -20))
    points = [("entrance", 7.5, -.6, 0, .3)]
    for f in range(example.FLOORS):
        z = example.Z0+3*f
        lo, hi = z-.02, z+.06
        points += [(f"hall {f}", 7.5, 3, lo, hi), (f"room SW {f}", 3, 3, lo, hi), (f"room NW {f}", 3.6, 8.6, lo, hi), (f"stairs {f}", 8.2, 9, z+.3, z+1.6)]
        if f != 1:   # The east flat on the first floor is behind a closed door
            points += [(f"room SE {f}", 10.6, 3.6, lo, hi)]
    top = example.Z0+12
    points += [("roof", 3, 4, top-.05, top+.35), ("garage", -18, 5, -.03, .1), ("scaffold", 1.9, 13, 1.8, 2.4), ("site cabin", 36, 6, .1, .7)]
    bad += check(cells, seen, points)
    if any(abs(x-53) < 5 and abs(y-18) < 5 and abs(z-3.15) < .1 for x, y, z in seen):
        bad += 1
        print("Closed door lets the player through")
    print("block:", len(seen), "samples,", len(points), "places")
    spec = example.VIEWS["pool"]
    cells = world(g, spec["place"](), spec["hole"])
    seen = crash.reachable(cells, cell(-6, -3))
    points = [("shallow end", 6, 6, -1.42, -1.36), ("slope", 6, 15, -2.3, -1.9), ("deep end", 7, 22, -2.82, -2.76), ("tower", 6, 29, 2, 6)]
    bad += check(cells, seen, points)
    print("pool:", len(seen), "samples,", len(points), "places")
    # A step of 45 cm is what the game allows; the walk above keeps to normal stair treads
    crash.STEP = .45
    for name, x, y, low, high in (("Bus", 0, 0, .6, .9), ("ScaffoldStairs", 0, 0, 2, 2.2), ("SiteCabin", 1, 0, .2, .4), ("BusStop", 0, 0, -.1, .4), ("BinShelter", 0, 0, -.1, .4)):
        cells = world(g, [(name, (0, 0, 0), 0)], reach=12)
        bad += check(cells, crash.reachable(cells, cell(-10, -10)), [(name, x, y, low, high)])
    if bad:
        raise SystemExit(f"{bad} places not reached")
    print("All places reached")


if __name__ == "__main__":
    main()

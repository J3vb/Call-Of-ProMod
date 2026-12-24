"""Check every model without Blender: names, size, collision and enterable doorways."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa"), str(HERE.parent/"Crash")]
import catalogue
import geometry
import palette


class Kit(geometry.Kit):
    def model(self, name):
        self.name, self.memory = "WinterCity_"+name, {}
        self.piece("")

    def piece(self, label):
        key = self.name+("_"+label if label else "")
        if key not in self.memory:
            self.asset(key)
            self.memory[key] = self.index
        self.current, self.index = self.parts[key], self.memory[key]


# A standing player is 0.7 m wide and 1.8 m high. Straight lines that must stay free.
WALKS = dict(FlatCorner=[((-1.28, -7.2), (-1.28, -3.5))], GateHouse=[((0, -5.5), (0, 5.5))],
             ShopCorner=[((.12, -5.2), (.12, -3.1))], TramWreck=[((-3, 0, .86), (2.2, 0, .86))])
from math import cos, radians, sin

faults = []
for name, spec in catalogue.MODELS.items():
    g = Kit()
    palette.apply(g)
    g.model(name)
    spec[0](g)
    parts = [p for p in g.parts.values() if p["faces"]]
    boxes = [b for p in parts for b in p["boxes"]]
    verts = [v for p in parts for v in p["verts"]]
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    if not boxes:
        faults.append(name+" has no collision")
    if lo[2] < -.45:
        faults.append(f"{name} reaches {lo[2]:.2f} m under the ground")
    for center, size, _ in boxes:
        if min(size) <= 0 or any(c+s/2 < a-.4 or c-s/2 > b+.4 for c, s, a, b in zip(center, size, lo, hi)):
            faults.append(f"{name} has a stray box at {center}")
    for a, b in WALKS.get(name, ()):
        base = a[2] if len(a) > 2 else .16
        for i in range(41):
            x, y = (a[k]+(b[k]-a[k])*i/40 for k in range(2))
            for (cx, cy, cz), (sx, sy, sz), yaw in boxes:
                c, s = cos(radians(yaw)), sin(radians(yaw))
                u, v = (x-cx)*c+(y-cy)*s, -(x-cx)*s+(y-cy)*c
                if abs(u) < sx/2+.35 and abs(v) < sy/2+.35 and cz+sz/2 > base+.35 and cz-sz/2 < base+1.8:
                    faults.append(f"{name} blocks the way at {x:.2f}, {y:.2f} with a box at {cx:.2f}, {cy:.2f}, {cz:.2f}")
                    break
    print(f"{name:16} {hi[0]-lo[0]:5.1f} x {hi[1]-lo[1]:5.1f} x {hi[2]-lo[2]:5.1f} m  pieces {len(parts):2}  boxes {len(boxes):3}")
print("\n".join(sorted(set(faults))) or "ALL GOOD")
sys.exit(bool(faults))

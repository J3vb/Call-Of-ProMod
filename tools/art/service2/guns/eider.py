"""Eider. Smoke grenade: pale grey canister with rolled rims, fuse and lever. A static mesh.

Body centre at the origin, +Z up, real size: 64 mm thick. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

STATIC = True
SIGHT, EYE = 2, -30
CARRY = (-15, 10, 13)


def build(g):
    d = Draft(g, 0, 0)
    g.add(d.stand([(-57, 30.4), (-56, 31.6), (56, 31.6), (57, 30.4)], n=56), "smokegrey", bevel=.03)
    for h in (-58.6, 55.4):
        rim = d.stand([(h, 31.6), (h + .6, 32.7), (h + 2.6, 32.7), (h + 3.2, 31.6)], n=56)
        g.cut(rim, d.stand([(h - 1, 29.8), (h + (.9 if h < 0 else -9), 29.8)], n=48) if h < 0 else d.stand([(h + 2.2, 29.8), (h + 9, 29.8)], n=48))
        g.add(rim, "smokegrey", bevel=0)
    # Pressed rings in the lid.
    g.add(d.stand([(56, 26.6), (58.3, 25.8)], n=48), "smokegrey", bevel=.03)
    for i in range(4):
        g.add(g.move(g.rod((2.15, 0, 5.75), (2.15, 0, 5.95), .33, 18), (0, 0, 0), (0, 0, 45 + i * 90)), "drab", bevel=.03)
    g.add(d.stand([(56, 14), (61, 14), (62, 13)], n=36), "drab", bevel=.04)
    d.fuse(60, (35.6, 36.8, 36.2))

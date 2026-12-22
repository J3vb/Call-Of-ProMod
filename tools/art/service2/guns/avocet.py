"""Avocet. Stick grenade: green steel head on a turned wooden handle with a screw cap. A static mesh.

Head and handle meet at the origin, +Z towards the head, real size: 365 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

STATIC = True
SIGHT, EYE = 2, -52
CARRY = (-24, 14, 18)


def build(g):
    d = Draft(g, 0, 0)
    g.add(d.stand([(18, 33), (19, 35), (22, 35.4), (108, 35.4), (111, 34.4), (112, 31)], n=52), "fieldgreen", bevel=.05, segments=3)
    g.add(d.stand([(17, 35.4), (17.6, 36.6), (20.4, 36.6), (21, 35.4)], n=52), "fieldgreen", bevel=0)
    g.add(d.stand([(110, 30), (113.4, 30), (114, 29)], n=44), "fieldgreen", bevel=.05)
    # Neck collar with rivets, then the handle.
    g.add(d.stand([(-6, 13.4), (-5, 14), (8, 14.6), (12, 17), (14, 23), (18, 26)], n=44), "fieldgreen", bevel=.04)
    for i in range(4):
        g.add(g.move(g.lathe([(1.4, .2), (1.5, .17), (1.54, .08)], n=14), (0, 0, .1), (0, 0, 45 + i * 90)), "worn", bevel=0)
    g.add(d.stand([(-242, 13.2), (-238, 14), (-200, 15.2), (-150, 13.4), (-100, 12.2), (-50, 12), (-4, 12.6)], n=40), "beech", bevel=.03)
    cap = d.stand([(-253, 11.4), (-252, 14), (-246, 15), (-238, 15), (-236, 14.2), (-234, 13.6)], n=44)
    for i in range(22):
        g.cut(cap, g.move(g.box((1.54, 0, -24.3), (.16, .14, 1.0)), (0, 0, 0), (0, 0, i * 360 / 22)))
    g.add(cap, "drab", bevel=.03)
    g.add(d.stand([(-234, 14.6), (-233.4, 15.2), (-229, 15.2), (-228.4, 14.6)], n=44), "drab", bevel=0)

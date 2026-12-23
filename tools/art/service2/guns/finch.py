"""Finch. Toggle-locked service pistol: slim barrel, raked checkered grip.

Proportions follow a public side view of the real P 08 pistol, 222 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 8.75
EYE = -38
CARRY = (-26, 9, 21)
BONES = {"sight": (0, 0, SIGHT), "bolt": (-1, 0, 7.5), "magazine": (0, 0, -4), "trigger": (5, 0, 4), "support_l": (3, 0, -2), "muzzle": (17.7, 0, 7),
         "link_front": (3.7, 0, 7.9), "link_rear": (-3.7, 0, 7.9)}


def build(g):
    d = Draft(g, 45, 20.5)
    # Barrel, flange and front sight.
    g.add(d.drill(d.turn([(134, 9.8), (139.5, 9.8), (141, 7.9), (175, 7.4), (205, 6.8), (205.5, 7.4), (222, 7.3)], n=40), 222, 4.5), "armory", bevel=.02)
    g.add(d.plate([(205, 14.5), (206, 12.5, 2), (211, 9, 1), (217, 9, 1), (219, 14.5)], 4.4), "armory", bevel=.05)
    g.add(d.plate([(207, 12), (211, 3.8, 1), (213, 3, .6), (215, 3, .6), (218, 12)], 2.2), "armory", bevel=.03)
    # Barrel extension: front ring and the two arms that carry the toggle.
    ext = d.plate([(28, 14, 2), (90, 12.5, 2), (97, 9.8, 2), (136.5, 9.6, 1), (136.5, 31), (28, 31)], 22)
    g.meet(ext, d.body([(20, 8, 40, 10.6, 3.6), (140, 8, 40, 10.6, 3.6)], step=200, n=40))
    g.cut(ext, d.box(20, 88, 0, 27, -6.8, 6.8))
    g.add(ext, "armory", bevel=.05)
    # Toggle train. The breech block slides, the links fold up at the knee under the checkered knobs.
    # Pins at u 82 (block), 40 (knee) and 8 (receiver), all at v 11.5.
    block = d.plate([(40, 12, 1), (94, 6.5, 2), (99, 11, 1), (99, 26), (40, 26)], 13)
    g.cut(block, d.box(30, 88, 0, 19, -4.7, 4.7))
    g.add(block, "worn", "bolt", bevel=.05)
    link = d.plate([(36, 7, 4), (84, 7, 4), (87.4, 11.5, 4), (83, 17, 4), (44, 17.6, 3), (35.6, 15.6, 4)], 9)
    g.add(link, "armory", "link_front", bevel=.07)
    rear = d.plate([(3, 6.5, 2), (34, 5.2, 3), (46, 7, 3), (46, 18, 4), (30, 20, 3), (3, 19, 2)], 13)
    g.cut(rear, d.box(34.6, 60, 0, 30, -4.7, 4.7))
    g.add(rear, "armory", "link_rear", bevel=.06)
    notch = d.plate([(5, 8), (6, 3.6, .8), (10, 2.8, .8), (11.5, 8)], 9)
    g.cut(notch, d.box(0, 20, 0, 5.6, -1.3, 1.3))
    g.add(notch, "armory", "link_rear", bevel=.03)
    g.add(d.cross(40, 11.5, -6.2, 6.2, 2.6, 20), "worn", "link_rear", bevel=0)
    for s in (-1, 1):
        knob = d.gear(40, 11.5, s * 11, s * 19.5, 9.4, 40, .5)
        g.cut(knob, g.move(g.lathe([(1.77, .38), (1.79, .42), (1.96, .82), (2.2, 1.3)], n=40), (d.X(40), 0, d.Z(11.5)), (0, 0, 90 * s)))
        g.add(d.cross(40, 11.5, s * 6, s * 11.2, 6, 32), "armory", "link_rear", bevel=.04)
        g.add(d.cross(40, 11.5, s * 17, s * 17.9, 3.3, 24), "void", "link_rear", bevel=0)
        g.add(knob, "knurled", "link_rear", bevel=0)
        g.pin(d.X(82), d.Z(11.5), s, .66, .22, "worn", "bolt")
        g.pin(d.X(40), d.Z(21.5), s, 1.06, .2, "worn")
    g.add(d.plate([(-3, 7, 1), (2, 5.4, 1), (2, 19), (-1.5, 18, 2)], 9.6), "armory", bevel=.05)
    # Frame: rails, rear hump, guard and the raked grip core.
    back = d.curve((30, 22), (25, 11), (17, 6), (8, 5.5), (2.5, 10), (1, 20), (2, 30), (7, 37), (15, 41.5), (22, 48), (25, 57), (22, 68), (15, 80),
                   (6, 94), (-3, 104), (-7.5, 112), (-9, 120), (-9, 127))
    front = d.curve((36, 134), (40, 123), (46, 110), (56, 94), (66, 79), (74, 70), (83, 66.3), (92, 67))
    frame = d.plate([(136.5, 30.5), (31, 30.5, 1), *back, (3, 131, 3), (20, 140.5, 2), (28, 140.5, 4), *front,
                     (95, 64, 2), (92, 52, 6), (93, 42), (124, 45.5, 3), (133, 43.5, 4), (136.5, 38, 3)], 22)
    g.meet(frame, d.g.extrude([(1.08, d.Z(0)), (1.08, d.Z(46)), (1.12, d.Z(70)), (1.12, d.Z(150)), (-1.12, d.Z(150)), (-1.12, d.Z(70)), (-1.08, d.Z(46)), (-1.08, d.Z(0))], -9, 15, "x"))
    g.cut(frame, d.plate([(4, -5), (24, -5), (28.5, 14), (31, 24), (4, 24)], 13.6))
    # The hump keeps a raised rim around a sunken field.
    for s in (-1, 1):
        g.cut(frame, d.plate([(33, 15, 3), (26, 9.5, 4), (17, 8, 5), (13, 14, 4), (13, 25, 5), (19, 31, 6), (27, 33, 4), (34, 39, 1), (40, 39, 1), (40, 31), (36, 24, 3)], 4, s * 12.3))
    g.add(frame, "armory", bevel=.1, segments=3)
    guard = d.cross(107, 54.5, -4.2, 4.2, 16.4, 48)
    g.cut(guard, d.cross(107, 54.5, -9, 9, 13.4, 48))
    g.add(guard, "armory", bevel=.05)
    g.add(g.bar(d.L((101, 38), (95, 50, 14), (96, 60, 9), (103, 67)), .75, .42), "worn", "trigger", bevel=.08, segments=3)
    # Side plate, takedown lever and safety on the left.
    side = d.plate([(85, 14.5, 1), (112, 14.5, 1), (112, 22), (108, 24), (108, 35), (112, 37, 1), (92, 39, 2), (85, 37, 1)], 2.6, 11.4)
    g.add(side, "armory", bevel=.05)
    g.add(d.plate([(114, 32.5, 1), (132, 33, 2), (133, 39, 2), (114, 39.5, 1)], 2.4, 11.4), "armory", bevel=.05)
    g.add(d.cross(117, 35.5, 10, 14.2, 4.4, 28), "knurled", bevel=.05)
    g.add(d.plate([(15, 21, 2), (22, 16.5, 2), (24, 25, 2), (33, 38, 3), (31, 42, 2), (26, 39, 3), (20, 28, 2)], 2.2, 11.6), "worn", bevel=.06)
    g.add(d.plate([(14, 21, 2), (20, 16, 2), (24, 23, 2), (18, 27, 2)], 2, 13.2), "knurled", bevel=.05)
    g.pin(d.X(8), d.Z(27), 1, 1.07, .16, "worn")
    # The right side keeps a plain rail groove and the extractor slot.
    g.add(d.plate([(36, 33), (84, 33), (84, 36), (36, 36)], .8, -11), "armory", bevel=.03)
    # Magazine catch runs through the frame.
    g.add(d.cross(81.5, 58, -11.5, 14, 4.6, 32), "knurled", bevel=.05)
    # Walnut panels: crowned sections cut to the panel outline.
    for s in (-1, 1):
        rear = d.curve((30, 40), (27.5, 48), (28, 58), (25, 69), (18, 81), (9, 95), (0, 105.5), (-4.5, 113), (-6, 120), (-5, 125))
        fore = d.curve((30, 138), (35, 130), (40, 116), (47, 103), (57, 87), (67, 72), (73, 61), (78, 51), (91, 39.5))
        panel = d.plate([*rear, (3, 126.5, 2), (10, 118, 5), (17, 119, 5), (20, 128, 4), *fore], 12, 13 * s)
        g.meet(panel, g.loft([g.pill(d.Z(v), d.X(u), 0, 4.2, half / 10, 2.6, 48) for v, u, half in
                              ((142, 14, 14.5), (128, 14, 16), (110, 22, 16.6), (90, 34, 16.2), (70, 48, 15.4), (50, 58, 14.6), (36, 62, 13.8))], "z"))
        g.add(panel, "checkered", bevel=.06)
        g.pin(d.X(14), d.Z(123), s, 1.12, .42, "worn", slot=True)
    # Magazine body inside the grip and its turned base.
    axis = d.plate([(66, 40), (40, 40), (3, 130), (27, 138)], 13)
    g.add(axis, "worn", "magazine", bevel=.08)
    g.add(d.plate([(1, 130, 2), (26, 139, 2), (22, 145, 4), (8, 146, 4), (-1, 137, 4)], 15), "umber", "magazine", bevel=.1, segments=3)
    for s in (-1, 1):
        base = g.rod((d.X(10.5), s * .6, d.Z(137.5)), (d.X(10.5), s * 1.3, d.Z(137.5)), .74, 32)
        g.add(base, "umber", "magazine", bevel=.05)
        for r in (.52, .3):
            g.add(g.rod((d.X(10.5), s * 1.2, d.Z(137.5)), (d.X(10.5), s * (1.42 + (.52 - r) * .3), d.Z(137.5)), r, 28), "umber", "magazine", bevel=.03)

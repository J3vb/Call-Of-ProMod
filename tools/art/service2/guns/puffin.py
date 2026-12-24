"""Puffin. Break-top service revolver: six-sided barrel, fluted cylinder, black chequered grip.

Proportions follow a public side view of the real Mk VI revolver, 286 mm long. No marks or logos.
"""

from math import cos, radians, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 8.85
EYE = -38
CARRY = (-26, 9, 21)
BONES = {"sight": (0, 0, SIGHT), "bolt": (2.4, 0, 4.6), "magazine": (6.45, 0, 5.65), "trigger": (5.6, 0, 1.6), "support_l": (3, 0, -2), "muzzle": (23.2, 0, 7),
         "barrel": (9.6, 0, 3.95), "latch": (3.56, 0, 6.95), "rounds": (4.42, 0, 5.65), "loader": (4.42, 0, 5.65)}
# At rest the six rounds sit in the chambers and the speed loader hides in the front of the cylinder.
LOOSE = {"rounds": (0, 0, 0), "loader": (3.2, 0, 0)}


def build(g):
    d = Draft(g, 54, 21.5)
    # Barrel, rib and strap in one milled piece.
    barrel = g.extrude([(-.78, d.Z(18.4), .1), (-.42, d.Z(14.6), .1), (-.36, d.Z(9.6), .05), (.36, d.Z(9.6), .05), (.42, d.Z(14.6), .1), (.78, d.Z(18.4), .1),
                        (.78, d.Z(24.6), .1), (.42, d.Z(28.9), .1), (-.42, d.Z(28.9), .1), (-.78, d.Z(24.6), .1)], d.X(141), d.X(286), "x")
    lug = d.plate([(139, 15.5, 5), (146, 14.4), (170, 14.4), (206, 25), (195, 26.4, 5), (187, 31, 4), (182, 39, 2), (173, 39.6, 3), (166, 47, 4), (164, 54, 1), (159.6, 52, 1), (159.6, 26, 3), (145, 25, 4)], 15.6)
    strap = d.plate([(91, 6, 1), (108, 6.2), (146, 6.8, 2), (153, 9.4, 3), (170, 9.6), (170, 16), (140, 16, 3), (134, 13.2, 1), (91, 13, 1)], 11)
    g.join(barrel, lug, strap)
    g.cut(barrel, d.turn([(264, 5.7), (284.6, 5.7), (287, 6.6)], n=28))
    g.cut(barrel, d.turn([(130, 6.4), (143, 6.2), (158, 5.7)], n=28))
    g.add(barrel, "gunblue", "barrel", bevel=.05)
    g.add(d.turn([(264, 5.8), (265, 5.8)], n=20), "void", "barrel", bevel=0)
    g.add(d.turn([(156, 5.8), (157, 5.8)], n=20), "void", "barrel", bevel=0)
    # Front sight blade in its slotted base.
    g.add(d.plate([(252, 11), (257, 8.4, 4), (263, 6.6, 2), (279, 6.6, 1), (284, 11)], 7), "gunblue", "barrel", bevel=.06)
    g.add(d.plate([(261, 8), (263, 3.8, 2), (266, 3, 1), (278, 3, .6), (280, 8)], 2.4), "worn", "barrel", bevel=.04)
    for s in (-1, 1):
        g.pin(d.X(271), d.Z(5.6), s, .34, .17, "worn", "barrel", slot=True)
    # Frame: standing shield, open cylinder window, lower strap with the hinge.
    frame = d.plate([(48, 58), (58, 50.5, 2), (66, 47, 4), (75, 42, 6), (81, 31, 6), (85, 25.6, 3), (94, 24.6, 1), (97.4, 26), (98.4, 56.8, 1), (138, 56.8, 2), (143, 50, 3), (151, 43.4, 6), (159.4, 49, 7),
                     (159.4, 57, 6), (153, 64, 4), (147, 67.4, 1), (141, 67.6, 1), (124, 68.4), (104, 69, 3), (90, 72, 6), (76, 79.6, 5), (70, 82, 3), (54, 70, 3)], 15.4)
    g.add(frame, "gunblue", bevel=.1, segments=3)
    shield = d.turn([(92, 19), (94, 20.4), (97.8, 20.4)], 35, 44)
    g.cut(shield, d.box(80, 110, 0, 24, -30, 30))
    g.add(shield, "gunblue", bevel=.05)
    # Cylinder with six round-ended flutes.
    cyl = d.turn([(99.4, 20.4), (100.4, 21.6), (135, 21.6), (137, 20)], 35, 56)
    axis = (0, 0, d.Z(35))
    for i in range(6):
        t = radians(i * 60)
        flute = g.lathe([(d.X(109), .0), (d.X(110), .28), (d.X(113), .48), (d.X(117), .56), (d.X(141), .60)], (0, 2.44 * cos(t), d.Z(35) + 2.44 * sin(t)), 20)
        g.cut(cyl, flute)
        g.cut(cyl, g.move(g.box((d.X(115), 2.16, 0), (.5, .24, .22)), axis, (i * 60 + 36, 0, 0)))
        hole = g.rod((d.X(134.6), 1.34 * cos(radians(i * 60 + 90)), d.Z(35) + 1.34 * sin(radians(i * 60 + 90))), (d.X(139), 1.34 * cos(radians(i * 60 + 90)), d.Z(35) + 1.34 * sin(radians(i * 60 + 90))), .58, 20)
        g.cut(cyl, hole)
    chambers = [(1.34 * cos(radians(i * 60 + 90)), d.Z(35) + 1.34 * sin(radians(i * 60 + 90))) for i in range(6)]
    for y, z in chambers:
        g.cut(cyl, g.rod((d.X(95), y, z), (d.X(118), y, z), .62, 24))
    g.add(cyl, "gunblue", "magazine", bevel=.035)
    star = d.turn([(98, 11), (99.8, 11)], 35, 32)
    for y, z in chambers:
        g.cut(star, g.rod((d.X(95), y, z), (d.X(103), y, z), .69, 24))
    g.add(star, "worn", "magazine", bevel=0)
    # Six rounds and the speed loader that holds them by the rims.
    d.rounds("455", [(98.2, 35 - (z - d.Z(35)) * 10, y * 10) for y, z in chambers], "rounds", 24)
    loader = d.turn([(87, 0), (87, 6.6), (88, 7.4), (91, 7.4), (92, 6), (93, 6), (93.6, 14.5), (94.4, 15.6), (100.4, 15.6), (101, 15)], 35, 48)
    for y, z in chambers:
        g.cut(loader, g.rod((d.X(98.1), y, z), (d.X(104), y, z), .69, 24))
    g.add(loader, "gunblue", "loader", bevel=.03)
    g.add(d.turn([(130, 5), (145, 5)], 35, 24), "worn", "magazine", bevel=.03)
    # Cylinder retainer cam and hinge screw.
    for s in (-1, 1):
        g.add(d.plate([(140, 47, 1), (145, 39, 4), (152, 36, 2), (158, 36, 2), (158, 40.5, 2), (150, 43, 4), (145, 49, 2)], 2.6, 8 * s), "worn", "barrel", bevel=.06)
        g.pin(d.X(156), d.Z(38.4), s, .93, .24, "worn", "barrel", slot=True)
        g.pin(d.X(150), d.Z(52), s, .78, .42, "worn", slot=True)
        g.pin(d.X(108.5), d.Z(62.4), s, .78, .17, "worn")
        g.pin(d.X(76), d.Z(54), s, .78, .19, "worn")
    # Hammer.
    ham = d.plate([(54.6, 21.4, .8), (60, 23.2, 4), (68, 25.6, 5), (74.5, 23.6, 4), (77, 18, 4), (77.4, 10.8, 1), (80, 9.4, 1), (83, 14, 2), (86, 24), (86, 40), (76, 46), (72.6, 40, 3), (72, 31, 2), (63, 28, 6), (56, 24, 2)], 7)
    g.add(ham, "gunblue", "bolt", bevel=.08, segments=3)
    g.add(d.plate([(55, 21.2), (60, 22.6, 4), (66, 24.6, 1), (66, 26), (60, 24.8, 4), (55.4, 23)], 9), "knurled", "bolt", bevel=.06)
    # Stirrup latch, which also carries the rear notch.
    latch = d.plate([(86, 5, 1), (88, 2.8, 1.4), (92, 2.8, 1), (93.4, 5, 1), (94, 20, 2), (91, 25, 2), (87.4, 26, 2), (85, 22, 2)], 21)
    g.cut(latch, d.box(80, 100, 6.4, 30, -5.9, 5.9))
    g.cut(latch, g.extrude([(-.24, d.Z(0)), (-.13, d.Z(5.2)), (.13, d.Z(5.2)), (.24, d.Z(0))], d.X(80), d.X(100), "x"))
    g.add(latch, "gunblue", "latch", bevel=.09, segments=3)
    thumb = d.plate([(86, 24, 2), (92, 23, 2), (93, 33, 2), (91, 44, 1), (89.6, 44, 1), (87, 32, 2)], 2.6, 9.2)
    g.add(thumb, "worn", "latch", bevel=.07)
    for s in (-1, 1):
        g.pin(d.X(89.6), d.Z(22), s, 1.05, .2, "worn", "latch", slot=True)
    # Guard and trigger.
    g.add(g.bar(d.L((67, 85), *d.curve((78, 84.6), (83, 90), (87, 98), (96, 105), (108, 107.4), (121, 104.6), (130, 96), (133, 85), (131.6, 75), (127, 68), count=3)), .78, .36), "gunblue", bevel=.12, segments=3)
    g.add(d.plate([(66, 80), (80, 76), (90, 71), (98, 70), (86, 78, 6), (82, 86, 3), (70, 87, 2)], 8.4), "gunblue", bevel=.1)
    g.add(d.plate([(126, 67), (149, 66), (149, 69.8, 1), (141, 71, 2), (133.4, 74, 4), (130, 80)], 8.4), "gunblue", bevel=.09)
    g.add(d.plate([(100, 66), (117, 66), (112, 72, 5), (106.4, 79, 8), (105.6, 88, 9), (109, 96, 9), (115, 101.6, 1), (109, 100, 5), (103, 93, 8), (101, 84, 8), (103, 76, 3)], 6), "gunblue", "trigger", bevel=.13, segments=3)
    # Grip: smooth black shell with chequered fields and a lanyard ring.
    rear = d.curve((40, 51), (33.5, 58), (26, 72), (17, 91), (9.6, 113), (3.6, 130), (1, 140))
    fore = d.curve((50.6, 143), (51, 130), (51.4, 118), (54, 106), (60, 95), (68, 87), (72, 79))
    grip = d.plate([*rear, (3, 147, 4), (48, 147, 5), *fore, (71, 70, 3), (66, 59, 6), (60, 49.4, 4), (46, 49, 6)], 60)
    g.meet(grip, g.loft([g.pill(d.Z(v), d.X(u), 0, 4.4, w / 10, 2.5, 44) for v, u, w in ((156, 26, 15.6), (142, 26, 16.6), (125, 28, 16.2), (100, 36, 14.8), (80, 46, 13.8), (60, 50, 12.6), (44, 52, 11.6))], "z"))
    g.add(grip, "ebonite", bevel=.16, segments=4)
    for s in (-1, 1):
        r = d.curve((38, 60), (27, 79), (16, 106), (4.6, 136))
        f = d.curve((45.4, 137), (47, 122), (50, 103), (59, 84), (62.6, 79))
        field = d.plate([*r, *f, (56, 60, 2)], 60, 32 * s)
        g.meet(field, g.loft([g.pill(d.Z(v), d.X(u), 0, 4.4, w / 10 + .05, 2.5, 44) for v, u, w in ((156, 26, 15.6), (142, 26, 16.6), (125, 28, 16.2), (100, 36, 14.8), (80, 46, 13.8), (60, 50, 12.6), (44, 52, 11.6))], "z"))
        g.add(field, "chequer", bevel=.03)
        g.add(d.plate([(33, 87.5), (38.4, 98), (33, 108), (28, 98)], 3, 14.4 * s), "ebonite", bevel=.05)
        g.add(d.cross(33, 98, s * 14, s * 16.4, 3.8, 28), "satin", bevel=.05)
        g.add(d.cross(33, 98, s * 16, s * 16.7, 1.7, 18), "gunblue", bevel=.02)
    g.add(g.lathe([(0, .3), (.4, .3), (.5, .42), (.9, .42), (1.0, .3)], (d.X(24), 0, d.Z(156)), 20, (0, -90, 0)), "worn", bevel=.03)
    ring = d.cross(23, 156, -1.7, 1.7, 9.6, 36)
    g.cut(ring, d.cross(23, 156, -5, 5, 6.6, 32))
    g.move(ring, (-d.X(23), 0, -d.Z(156)))
    g.move(ring, (d.X(23), 0, d.Z(155.4)), (35, 0, 62))
    g.add(ring, "worn", bevel=.12, segments=4)

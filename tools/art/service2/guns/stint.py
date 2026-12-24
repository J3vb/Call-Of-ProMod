"""Stint. Slim service pistol with a rounded slide, exposed hammer unit and ribbed panels.

Proportions follow a public side view of the real TT pistol, 195 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 8.5
EYE = -38
CARRY = (-26, 9, 21)
BONES = {"sight": (0, 0, SIGHT), "bolt": (0, 0, 7), "magazine": (0, 0, -4), "trigger": (4.8, 0, 1.4), "support_l": (3, 0, -2), "muzzle": (15.9, 0, 7)}


def build(g):
    d = Draft(g, 36, 21)
    # Slide: rounded top, flat flanks, recoil spring tunnel in front.
    slide = d.plate([(1, 30.6), (2, 24, 4), (6, 16, 10), (13, 11, 8), (22, 9.8), (194, 9.4, 1), (195, 11), (195, 30.8), (1, 30.8)], 60)
    g.meet(slide, d.body([(-5, 9.4, 52, 11.6, 2.9), (200, 9.4, 52, 11.6, 2.9)], step=300, n=52))
    nose = d.plate([(150, 28), (195, 28), (195, 40.4, 1), (152, 40.4, 1)], 60)
    g.meet(nose, d.body([(140, 9, 40.4, 9.6, 2.3), (200, 9, 40.4, 9.6, 2.3)], step=300, n=44))
    g.join(slide, nose)
    for s in (-1, 1):
        g.cut(slide, d.plate([(151, 30.9), (154, 25, 2), (158, 23.6, 1), (200, 23.6), (200, 30.9)], 3, 12.4 * s))
        for i in range(7):
            g.cut(slide, d.plate([(8.6 + i * 6.6, 15.4, 1), (10.8 + i * 6.6, 15.4, 1), (10.8 + i * 6.6, 28 if i % 2 else 26, 1), (8.6 + i * 6.6, 28 if i % 2 else 26, 1)], 3, 12.5 * s))
            g.cut(slide, d.box(13 + i * 6.6, 13.8 + i * 6.6, 15, 30, s * 11, s * 14))
    g.cut(slide, d.plate([(85, 4), (118, 4), (118, 19, 2.4), (85, 19, 2.4)], 30, -13))
    g.cut(slide, d.plate([(-10, 0), (27, 0), (27, 10.6), (23, 14, 2), (18, 40), (-10, 40)], 9.6))
    g.cut(slide, d.turn([(188, 7.4), (200, 7.4)], n=32), d.turn([(170, 5), (200, 5)], 34.4, 24))
    g.add(slide, "olivesteel", "bolt", bevel=.055, segments=3)
    g.add(d.box(56, 84, 15.4, 17, -11.8, -11), "void", "bolt", bevel=0)
    g.add(d.plate([(57, 15.6), (84, 15.6), (84, 18.2, 1), (57, 18.2, 1)], 1, -11.4), "olivesteel", "bolt", bevel=.03)
    for s in (-1, 1):
        g.pin(d.X(36.4), d.Z(16.2), s, 1.12, .19, "worn", "bolt")
    g.add(d.plate([(73, 11), (73, 9.2, .5), (75.4, 9.2, .5), (75.4, 11)], 3, -3), "worn", "bolt", bevel=.03)
    # Barrel, bushing and spring plug.
    g.add(d.turn([(80, 7.8), (122, 7.8)], n=32), "satin", bevel=.03)
    g.add(d.drill(d.turn([(122, 6.4), (195.4, 6.4), (196, 6)], n=32), 196, 3.9), "worn", bevel=.02)
    bush = d.turn([(186, 7.3), (195.6, 7.3)], n=36)
    g.cut(bush, d.turn([(180, 6.5), (200, 6.5)], n=28))
    g.add(bush, "olivesteel", bevel=.03)
    g.add(d.turn([(180, 4.8), (194.6, 4.8), (195.4, 4)], 34.4, 28), "worn", bevel=.03)
    g.add(d.turn([(194, 2), (196, 1.8)], 34.4, 20), "void", bevel=0)
    # Frame.
    rear = d.curve((1.5, 41), (9, 48), (15.4, 57), (19.4, 69), (18.4, 82), (15.6, 100), (12.6, 116), (10.4, 122))
    fore = d.curve((54, 129.6), (57.6, 108), (61, 88), (64, 79), (69.4, 74))
    frame = d.plate([(0.2, 32, 1), (18, 31.2), (151, 31.2), (151.6, 40, 1), (125, 42.4, 6), (117.6, 45.4, 3), (112.8, 61, 9), (103, 71.4, 8), (93, 73, 3), (76, 73.6, 3), *reversed(fore), (12.6, 129.6, 1), *reversed(rear)], 60)
    section = [(d.Z(31), 11.4), (d.Z(46), 11.4), (d.Z(54), 10), (d.Z(131), 10)]
    g.meet(frame, g.extrude([(w / 10, z) for z, w in section] + [(-w / 10, z) for z, w in reversed(section)], -8, 14, "x"))
    g.cut(frame, d.plate([(89.4, 44, 2), (101, 44, 8), (108, 48, 6), (110.6, 57, 9), (106, 67.6, 9), (98, 70.8, 5), (80, 70.8, 1), (74, 68, 4), (71, 57, 9), (75, 47, 5)], 60))
    for s in (-1, 1):
        g.cut(frame, d.plate([(86, 42), (130, 42), (130, 80), (86, 80)], 10, 9.2 * s))
    g.cut(frame, d.plate([(4, 20), (25, 20), (25, 34), (8, 40, 4)], 9))
    g.add(frame, "olivesteel", bevel=.1, segments=3)
    # Hammer unit: walls inside the slide, cocked ring hammer with cut edge, below the line of sight.
    g.add(d.plate([(7, 44, 2), (4, 34, 3), (6, 26, 4), (14, 16.6, 4), (25, 14, 1), (25, 44)], 8.8), "olivesteel", bevel=.07)
    g.add(d.plate([(8, 30), (7, 20, 3), (10, 13, 4), (17, 13, 3), (22, 18, 2), (20, 30)], 5.2), "worn", "bolt", bevel=.08)
    ring = d.gear(11.8, 15.4, -2.9, 2.9, 6, 22, .7)
    g.cut(ring, d.cross(11.4, 14.8, -9, 9, 1.9, 20))
    g.add(ring, "worn", "bolt", bevel=.02, segments=1)
    # Sights.
    rs = d.plate([(23.6, 12), (24, 8.6, 1), (25.6, 5.0, .6), (28, 4.8, .6), (29.2, 9, 1), (30, 12)], 13)
    g.cut(rs, d.box(20, 34, 2, 8.4, -1.4, 1.4))
    g.add(rs, "olivesteel", "bolt", bevel=.04)
    g.add(d.plate([(182.6, 11), (183.6, 7.0, 1), (187, 6.0, .6), (190, 6.6, .6), (190.4, 11)], 2.4), "olivesteel", "bolt", bevel=.04)
    # Slide stop pins with the spring clip on the right, lever on the left.
    clip = d.plate([(70, 34, 2), (98.4, 33.6, 1), (98.4, 35.4, 1), (96, 36, 1), (98.4, 37.6, 1), (98.4, 39.6, 1), (70, 40.4, 2)], 1.6, -11.6)
    g.add(clip, "worn", bevel=.05)
    for u, v, r in ((74, 37, 2.4), (93.4, 36.4, 2)):
        g.add(d.cross(u, v, -11, -13, r, 22), "olivesteel", bevel=.04)
    g.add(d.plate([(56, 32, 1), (72, 32, 1), (76, 34.6, 2), (97, 35, 2), (97, 38.6, 2), (74, 40, 2), (66, 36.6, 2), (56, 36.4, 1)], 2.2, 12), "worn", bevel=.05)
    g.add(d.cross(65.4, 66.4, -11, 12.2, 2.7, 24), "worn", bevel=.05)
    # Trigger: a sliding block with a hollow face.
    g.add(d.plate([(88.6, 45), (85.6, 49.6, 4), (84.6, 57, 9), (86, 64.6, 6), (89.6, 70), (80.4, 70.4, 1), (75, 67.6, 4), (72.4, 57, 9), (76, 48, 4)], 7.6), "olivesteel", "trigger", bevel=.1, segments=3)
    # Black panels with slanted ribs and a plain boss.
    for s in (-1, 1):
        back = d.curve((25.6, 48), (24, 58), (19.8, 80), (16, 102), (12.2, 125))
        front = d.curve((47.6, 127.6), (52, 104), (56.6, 78), (61, 56), (61.6, 49))
        panel = d.plate([(30, 42.4, 4), *back, (14.6, 129, 2), (46, 129, 2), *front, (57.6, 42.4, 4)], 4.2, 11.6 * s)
        g.add(panel, "ebonite", bevel=.17, segments=4)
        for i in range(12):
            t = (i + .8) / 12.6
            top, low = 28 + 31 * t, 15.4 + 31.4 * t
            g.add(d.plate([(top - .75, 46), (top + .75, 46), (low + .75, 126.4), (low - .75, 126.4)], 1.5, 13.7 * s), "ebonite", bevel=.05, segments=1)
        g.add(d.cross(38, 87, s * 12, s * 15, 11.4, 40), "ebonite", bevel=.07)
        g.add(d.cross(38, 87, s * 14, s * 15.4, 8.6, 36), "ebonite", bevel=.05)
        g.add(d.cross(38, 87, s * 14.4, s * 16, 2.2, 20), "worn", bevel=.07, segments=3)
    # Magazine and its foot plate; round witness holes show when it is out.
    mag = d.plate([(28, 50), (54, 50), (51.6, 130), (15.6, 130)], 17)
    for s in (-1, 1):
        for i in range(4):
            g.cut(mag, d.cross(44.6 - i * 2, 62 + i * 15, s * 8, s * 10, 2.3, 14), d.cross(32 - i * 2, 69 + i * 15, s * 8, s * 10, 2.3, 14))
    g.add(mag, "olivesteel", "magazine", bevel=.09)
    g.add(d.plate([(13, 129.8), (55, 129.8, 1), (56, 132, 1), (54, 134, 1), (13.4, 134, 1)], 25), "olivesteel", "magazine", bevel=.07, segments=3)
    ring = d.cross(9.4, 124, 4, 7, 4, 24)
    g.cut(ring, d.cross(9.4, 124, 0, 10, 2.6, 20))
    g.add(ring, "olivesteel", bevel=.05)

"""Bittern. Fast submachine gun: slotted barrel jacket, drum magazine, red-brown stock.

Proportions follow a public side view of the real PPSh-41, 843 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 10.1
EYE = -16
BONES = {"sight": (0, 0, SIGHT), "bolt": (10, -1, 7), "magazine": (23, 0, 2), "trigger": (4.8, 0, 2), "support_l": (23, 0, 0), "muzzle": (57.1, 0, 7)}


def build(g):
    d = Draft(g, 272, 43)
    stock = d.body([
        (2, 106, 190, 15, 2.6), (6, 96, 199, 18.5, 2.7), (14, 92, 204, 20.5, 2.7), (30, 89.5, 203, 21.5, 2.6), (60, 86, 196.5, 21.8, 2.5),
        (100, 81, 184, 21.4, 2.4), (140, 77, 168.5, 20, 2.3), (166, 75.5, 156, 19, 2.2), (178, 74, 151, 18.6, 2.2), (190, 77, 149, 18.2, 2.2),
        (202, 80.5, 153, 18, 2.2), (212, 81, 156, 18, 2.2), (221, 80, 152, 18.2, 2.2), (232, 77, 140, 18.8, 2.3), (244, 72, 124, 19.6, 2.5), (258, 62, 110.5, 20.6, 2.8),
        (272, 48, 102, 21.4, 3.2), (284, 42, 97.5, 21.8, 3.6), (300, 40.5, 94, 22, 3.8), (360, 40.2, 93.5, 22, 3.8), (433, 40, 95.5, 22, 3.8)], step=11, soften=2)
    g.cut(stock, d.box(290, 440, 20, 60, -15, 15), d.box(300, 390, 84, 110, -7, 7))
    g.add(stock, "redwood", bevel=.05)
    g.add(d.body([(-.5, 110, 186, 13, 2.5), (2.6, 103, 193, 16.4, 2.6)], step=3), "gunblue", bevel=.03)
    # Tang screw plate behind the cover, seen when aiming.
    tang = d.plate([(262, 54, 1), (289, 38.5, 2), (289, 43), (264, 57.5)], 17)
    g.add(tang, "worn", bevel=.05)
    # Receiver cover: pressed tube with a raised rear cap.
    cover = d.body([(286, 33, 44, 10, 2.2), (289, 28.5, 46, 14.5, 2.4), (296, 25.8, 48, 16.8, 2.6), (306, 25, 50, 17.6, 2.7), (437, 25.5, 50, 17.6, 2.7)], step=60, n=32)
    g.cut(cover, d.slot(352, 434, 34.5, 42, -30, -12))
    g.add(cover, "gunblue", bevel=.04)
    g.add(d.body([(308, 22.6, 46, 18.4, 2.8), (311, 21.6, 46, 18.8, 2.8), (344, 20.8, 46, 18.8, 2.8), (349, 21.8, 46, 18.4, 2.8)], step=18, n=32), "gunblue", bevel=.05)
    g.add(d.box(353, 433, 35, 41.5, -14.5, -11), "worn", "bolt", bevel=0)
    for s in (-1, 1):
        g.pin(d.X(310), d.Z(33), s, 1.8, .3, "worn")
    g.add(d.cross(360, 38.5, -14, -34, 3.4), "worn", "bolt", bevel=.04)
    g.add(d.cross(360, 38.5, -32, -38, 5), "worn", "bolt", bevel=.16)
    # Rear sight: spring base, ears and flip leaf.
    g.add(d.plate([(359, 27), (360, 19, 3), (374, 17.5, 2), (398, 17.5, 2), (408, 19.5, 3), (409, 27)], 17), "phosphate", bevel=.08)
    for s in (-1, 1):
        g.add(d.plate([(372, 19), (379, 10, 3), (384, 7, 3), (389, 10, 3), (396, 19)], 2.2, 7.4 * s), "phosphate", bevel=.05)
        g.pin(d.X(384), d.Z(15.5), s, .84, .2, "worn")
    leaf = d.plate([(381, 19), (381, 9.5, 1), (383.5, 9.5, 1), (383.5, 19)], 12)
    g.cut(leaf, d.box(378, 386, 5, 12, -1.1, 1.1))
    g.add(leaf, "black", bevel=.03)
    # Barrel jacket: folded sheet with long slots, slanted compensator, visible barrel.
    jacket = d.plate([(433, 27), (838, 25), (843.5, 25.5), (841, 38, 8), (836, 52, 10), (824, 62), (620, 62), (596, 64, 20), (574, 74, 10), (536, 75), (433, 75)], 60)
    g.meet(jacket, d.body([(420, 26, 92, 16.6, 3), (560, 26, 86, 16.6, 3), (600, 25.6, 66, 15.8, 3), (860, 24.6, 62.8, 15.5, 3)], step=150, n=28))
    g.cut(jacket, d.body([(440, 29, 70, 14, 3), (560, 29, 70, 14, 3), (600, 28.6, 59.6, 13.4, 3), (832, 28.4, 59.6, 13.2, 3)], step=150, n=24))
    for a, b in ((570, 618), (630, 678), (690, 737), (748, 797)):
        g.cut(jacket, d.slot(a, b, 30.5, 49.5, -30, 30))
        g.cut(jacket, d.slot(a + 6, b - 6, 57, 80, -5.5, 5.5))
    for u in (594, 654, 714):
        g.cut(jacket, g.rod((d.X(u), 0, d.Z(35)), (d.X(u), 0, d.Z(15)), .45, 20))
    g.cut(jacket, d.plate([(807, 33, 5), (832, 31, 3), (833, 42, 5), (822, 49, 4), (812, 47, 5)], 60))
    g.cut(jacket, d.plate([(805, 18), (827, 18), (827, 33, 4), (805, 33, 4)], 13))
    g.cut(jacket, d.turn([(826, 5.4), (860, 5.4)], 43, 24))
    g.add(jacket, "gunblue", bevel=.03, segments=1)
    g.add(d.drill(d.turn([(440, 11), (570, 11), (580, 8.4), (804, 7.6)], 43, 28), 804, 3.9, 43), "worn", bevel=.02)
    # Hinge block, magazine well and its folding catch.
    well = d.plate([(433, 40, 1), (455, 39, 4), (512, 33.5, 6), (530, 36, 6), (536, 62), (536, 75), (534, 93, 2), (524, 93), (524, 60, 4), (474, 60, 4), (472, 88), (433, 88)], 37)
    g.cut(well, d.box(476, 522, 40, 100, -14, 14))
    g.add(well, "gunblue", bevel=.06)
    for s in (-1, 1):
        g.add(d.cross(541, 55, s * 15, s * 18.6, 12.5), "gunblue", bevel=.08)
        g.pin(d.X(541), d.Z(55), s, 1.84, .62, "worn", slot=True)
        g.pin(d.X(562), d.Z(57.5), s, 1.62, .42, "worn")
        g.pin(d.X(446), d.Z(82), s, 1.85, .22, "worn")
    g.add(g.bar(d.L((425, 113), (440, 112, 8), (454, 101, 8), (470, 95), (476, 92)), 1.5, .26), "phosphate", bevel=.05)
    # Front sight: hooded post on a saddle.
    g.add(d.plate([(735, 27), (745, 23, 6), (772, 23, 6), (785, 27)], 15), "gunblue", bevel=.08)
    hood = d.turn([(743, 9.6), (744, 10.4), (770, 10.4), (771, 9.6)], 14, 32)
    g.cut(hood, d.turn([(730, 8), (790, 8)], 14, 32), d.box(752, 763, 0, 7, -4, 4))
    g.add(hood, "gunblue", bevel=.03)
    g.add(g.lathe([(0, .16), (.95, .1)], (d.X(757), 0, d.Z(21.5)), 12, (0, -90, 0)), "black", bevel=0)
    # Trigger group.
    g.add(d.plate([(299, 91), (392, 91), (392, 96, 1), (299, 95.5, 1)], 18), "phosphate", bevel=.06)
    g.add(g.bar(d.L((302.5, 94), (302.5, 116, 9), (316, 128, 12), (374, 128.5, 11), (385.5, 116, 9), (385.5, 94)), 1.5, .22), "phosphate", bevel=.05)
    g.add(g.bar(d.L((319, 92), (322, 104, 12), (324, 115, 9), (332, 123)), .85, .36), "worn", "trigger", bevel=.07)
    g.add(d.plate([(345, 95), (372, 95), (369, 100, 2), (350, 100, 2)], 9), "phosphate", bevel=.06)
    g.add(d.plate([(354, 98), (361, 98), (360, 111, 1), (363, 114, 1), (355, 114, 1)], 4), "phosphate", bevel=.05)
    # Drum: pressed halves with stiffening rings, winding cover in front, feed neck on top.
    v = 131.5
    drum = d.turn([(476, 66), (477, 72), (479, 74.5), (498, 74.5), (499.5, 72.5), (502.5, 72.5), (504, 74.5), (521, 74.5), (524, 73), (525.5, 69)], v, 48)
    for u0, u1, a, b in ((474, 477.4, 58, 50), (524.2, 530, 58, 50)):
        ring = d.turn([(u0, a), (u1, a)], v, 32)
        g.cut(drum, g.cut(ring, d.turn([(u0 - 5, b), (u1 + 5, b)], v, 32)))
    g.add(drum, "gunblue", "magazine", bevel=.05, segments=1)
    g.add(d.turn([(524, 24), (529, 24), (531, 20), (531.5, 8), (534, 7), (534, 3)], v, 32), "phosphate", "magazine", bevel=.05)
    g.add(d.turn([(471.5, 9), (473, 14), (477, 14)], v, 28), "phosphate", "magazine", bevel=.04)
    g.add(d.box(525, 528.6, v - 47, v - 24, -4, 4), "phosphate", "magazine", bevel=.05)
    neck = d.plate([(478, 50, 2), (520, 50, 2), (520, 72), (478, 72)], 26)
    g.cut(neck, d.box(482, 516, 45, 60, -9, 9))
    g.add(neck, "gunblue", "magazine", bevel=.06)
    # Sling loop under the butt and behind the jacket slots.
    g.add(g.bar(d.L((66, 194), (70, 203, 3), (96, 194, 3), (92, 186)), 2.2, .2), "worn", bevel=.04)

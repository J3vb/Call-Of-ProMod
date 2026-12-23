"""Starling. Bare tube submachine gun: side magazine, welded loop stock, drilled barrel nut.

Proportions follow a public side view of the real Sten Mk II, 762 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 9.95
EYE = -18
CARRY = (-20, 11, 22)
BONES = {"sight": (0, 0, SIGHT), "bolt": (15, -1, 7), "magazine": (26.4, 5, 7), "trigger": (5, 0, 1.5), "support_l": (36, 0, 5), "muzzle": (49.7, 0, 7)}


def build(g):
    d = Draft(g, 265, 39.5)
    # Main tube with the cocking slot on the right.
    tube = d.turn([(284, 18.6), (498, 18.6)], n=44)
    g.cut(tube, d.turn([(287, 16.8), (520, 16.8)], n=40))
    # The slot and the handle sit high on the right.
    def roll(obj):
        g.move(obj, (0, 0, -7))
        return g.move(obj, (0, 0, 7), (-40, 0, 0))
    g.cut(tube, roll(d.slot(322, 471, 35.5, 44, -30, -4)), roll(d.plate([(350, 30, 2), (378, 30, 2), (380, 40), (350, 40)], 20, -16)))
    g.add(tube, "drab", bevel=.03)
    g.add(d.turn([(290, 11), (450, 11)], n=24), "void", bevel=0)
    for i in range(13):
        u = 326 + i * 8.6
        g.add(roll(g.rod((d.X(u), -1.3, d.Z(33.5)), (d.X(u + 5), -1.3, d.Z(46)), .11, 8)), "worn", bevel=0)
    g.add(d.turn([(440, 16.2), (500, 16.2)], n=32), "worn", "bolt", bevel=.04)
    handle = g.lathe([(1.3, .44), (2.5, .44), (3.0, .36), (3.5, .42), (3.95, .62), (4.1, .62), (4.18, .5)], n=28)
    g.move(handle, (d.X(460), 0, 7), (0, 0, -90))
    g.add(roll(handle), "worn", "bolt", bevel=.02)
    # End cap, sight ear and the bracket that takes the stock.
    collar = d.turn([(277, 20), (278, 20.8), (291, 20.8), (292, 19)], n=44)
    g.cut(collar, d.turn([(270, 17.2), (284, 17.2)], n=40))
    bracket = d.plate([(277, 50), (289, 50), (289, 95, 2), (283, 99, 3), (272, 97, 2), (272, 60, 3)], 20)
    g.cut(bracket, d.turn([(260, 17.2), (300, 17.2)], n=40))
    g.join(collar, bracket)
    g.add(collar, "drab", bevel=.08, segments=3)
    g.add(d.turn([(275.2, 0), (275.6, 3), (276.6, 4.6), (278.6, 5), (279, 7.5), (280.6, 13), (283, 16.6), (286, 16.6)], n=40), "drab", bevel=0)
    ear = g.extrude([(-.75, d.Z(23)), (-.48, d.Z(14), .3), (-.48, d.Z(4.6), .46), (.48, d.Z(4.6), .46), (.48, d.Z(14), .3), (.75, d.Z(23))], d.X(286), d.X(291), "x")
    g.cut(ear, d.turn([(270, 2.7), (310, 2.7)], 10, 24), d.turn([(284, 3.6), (287, 2.7)], 10, 24))
    g.add(ear, "drab", bevel=.07, segments=3)
    # Loop stock from one bent tube.
    stock = g.bar(d.L((280, 63), (262, 60, 14), (222, 83, 22), (202, 91, 14), (162, 74, 18), (32, 80, 5), (10, 84, 14), (7, 104, 6), (17, 168, 8), (25, 187, 12), (45, 182, 6), (280, 98)), 1.2, 1.02, step=.6)
    g.add(stock, "drab", bevel=.32, segments=3, angle=40)
    g.add(d.plate([(250, 62, 2), (274, 58), (274, 66), (258, 72, 2)], 9), "drab", bevel=.1)
    # Pressed trigger housing, selector, guard.
    house = d.plate([(289, 52), (478, 52), (477, 58), (404, 98, 12), (384, 103, 12), (364, 100, 14), (346, 93, 3), (289, 93, 2)], 27)
    g.cut(house, d.turn([(280, 18.7), (500, 18.7)], n=44))
    for s in (-1, 1):
        g.cut(house, d.slot(314, 356, 82, 85, s * 12.8, s * 20))
        g.cut(house, d.box(385, 386.4, 62, 81, s * 12.8, s * 20))
        g.pin(d.X(420), d.Z(65), s, 1.32, .32, "drab")
        g.pin(d.X(396), d.Z(64), s, 1.32, .5, "drab")
    g.add(house, "drab", bevel=.12, segments=3)
    g.add(d.cross(363, 69, -17.5, 17.5, 6.2, 28), "worn", bevel=.05)
    g.add(g.bar(d.L((300, 92), (299, 116, 6), (304, 122, 4), (341, 122, 4), (347, 114, 5), (345, 92)), 1.7, .26), "drab", bevel=.07)
    g.add(d.plate([(309, 91), (318, 91), (314.5, 113, 3), (316.5, 119, 1), (312.5, 119.5, 2), (310.5, 110, 4)], 6), "worn", "trigger", bevel=.09)
    # Rotating magazine housing: sleeve, port on the right, well on the left.
    sleeve = d.turn([(497, 19.6), (498, 20.8), (574, 20.8), (575, 19.6)], n=44)
    g.join(sleeve, d.box(503, 557, 26, 53, 10, 62))
    g.cut(sleeve, d.turn([(480, 17.6), (590, 17.6)], n=40), d.box(509, 551, 30.5, 48.5, 0, 90))
    g.cut(sleeve, d.plate([(503, 29, 4), (559, 29, 4), (559, 54, 4), (503, 54, 4)], 30, -20))
    g.add(sleeve, "drab", bevel=.07)
    g.add(d.turn([(545, 16.4), (598, 16.4)], n=32), "worn", bevel=.03)
    g.add(d.box(502, 514, 23, 26.5, 36, 58), "drab", bevel=.06)
    catch = d.plate([(515, 20), (517, 11.5, 3), (529, 11.5, 1), (529, 14.5, 1), (521, 15, 2), (521, 20)], 11)
    g.add(catch, "drab", bevel=.06)
    # Magazine lies flat to the left.
    mag = d.box(512, 547.5, 28.5, 50.5, 22, 252)
    for v in (28.6, 50.4):
        g.cut(mag, d.box(522, 537, v - 1, v + 1, 78, 240))
    g.add(mag, "gunblue", "magazine", bevel=.18, segments=3)
    g.add(d.box(510.5, 549, 27.5, 51.5, 250, 254.5), "gunblue", "magazine", bevel=.07)
    # Barrel nut with three rows of holes, barrel and front sight.
    g.add(d.turn([(574, 18), (598, 18)], n=40), "drab", bevel=.04)
    nut = d.turn([(598.5, 17.6), (600, 18.8), (671, 18.8), (672.5, 17.6)], n=44)
    g.cut(nut, d.turn([(603, 15.6), (669, 15.6)], n=36))
    for u in (612, 636.5, 661):
        for i in range(6):
            a = g.rod((0, 0, .8), (0, 0, 3), .4, 16)
            g.cut(nut, g.move(a, (d.X(u), 0, 7), (i * 60 + 20, 0, 0)))
    g.add(nut, "drab", bevel=.04, segments=1)
    g.add(d.drill(d.turn([(598, 8.6), (700, 8.4), (760, 8.4), (762, 7.4)], n=32), 762, 4.6), "gunblue", bevel=.03)
    g.add(d.plate([(575, 24), (577, 18), (578, 10, 1), (581, 10, 1), (583, 18), (587, 24)], 3.4), "drab", bevel=.05)

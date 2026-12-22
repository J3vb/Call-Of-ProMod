"""Rifle scope for Lark: heavy tube with a flared steel eyepiece on a side bracket. A separate static mesh."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

NAME = "LarkScope"
STATIC = True
AXIS = -9
SIGHT = 11.7


def build(g):
    d, v = Draft(g, 282, 38), AXIS
    eye = d.turn([(309, 16.6), (310, 17.4), (352, 17.4), (358, 16.8), (374, 13.6), (382, 13)], v, 48)
    g.cut(eye, d.turn([(300, 15.6), (316, 14.8), (326, 13.6)], v, 40))
    g.add(eye, "worn", bevel=.05)
    g.add(d.turn([(322, 0), (322.6, 8), (324.6, 13.7), (328, 13.7)], v, 36), "glass", bevel=0)
    tube = d.turn([(378, 12.6), (544, 12.6), (545, 12), (598, 12), (599, 11.4)], v, 44)
    g.cut(tube, d.turn([(582, 10.4), (610, 10.4)], v, 36))
    g.add(tube, "gunblue", bevel=.03)
    g.add(d.turn([(580, 10.5), (584, 10.5), (586, 5), (586.4, 0)], v, 32), "glass", bevel=0)
    g.add(d.turn([(404, 13.3), (462, 13.3)], v, 44), "rubber", bevel=.05)
    # Range drum on top, windage drum on the left.
    block = d.turn([(482, 14.6), (484, 15.8), (516, 15.8), (518, 14.6)], v, 44)
    g.join(block, d.box(486, 515, v - 22, v, -11, 11), d.box(486, 515, v - 11, v + 11, 0, 21))
    g.add(block, "gunblue", bevel=.1, segments=3)
    knob = lambda: d.gear(0, 0, 0, 7, 13.6, 36, .7)
    home = (-d.X(0), 0, -d.Z(0))
    for place, turn in (((d.X(500.5), 0, d.Z(v - 22)), (90, 0, 0)), ((d.X(500.5), 2.1, d.Z(v)), (0, 0, 0))):
        g.add(g.move(g.move(knob(), home), place, turn), "worn", bevel=0)
        g.add(g.move(g.rod((0, .5, 0), (0, 1.05, 0), 1.05, 32), place, turn), "worn", bevel=.07)
        g.add(g.move(g.rod((0, 1.0, 0), (0, 1.16, 0), .36, 20), place, turn), "gunblue", bevel=.03)
    # Two hinged rings on the bracket that clamps to the left of the receiver.
    for u0, u1 in ((383, 402), (464, 481)):
        d.split_ring(u0, u1, v, 12.4, 15.8, "gunblue", [d.box(u0, u1, v + 4, 9, 2, 20)])
    plate = d.plate([(376, 4, 3), (490, 4, 3), (492, 24, 6), (478, 50, 8), (392, 50, 8), (374, 24, 6)], 7, 19)
    g.cut(plate, d.plate([(408, 12, 5), (458, 12, 5), (458, 26, 5), (408, 26, 5)], 20, 19))
    g.add(plate, "gunblue", bevel=.12, segments=3)
    g.add(d.box(380, 488, 14, 46, 14, 17), "gunblue", bevel=.06)
    for u in (393, 473):
        g.add(d.gear(u, 36, 21, 30, 9.4, 28, .8), "worn", bevel=0)
        g.add(d.cross(u, 36, 26, 31, 6.4, 28), "worn", bevel=.05)

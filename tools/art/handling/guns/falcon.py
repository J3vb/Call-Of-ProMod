"""Falcon, a rifle with a curved magazine that rocks in and a handle on the right of the bolt."""

from family import TILT, Magazine, rifle, right_handle

NAME = "Falcon"
MODELS = ["Service4/Masters/Falcon.blend"]
SIGHT = 12
HOLD = {"left": (6, 0, 0)}

MAG = Magazine((18.6, 3.1, -7), fingers=(.93, 0, .38), pull=(3, 0, -8), rock=22, pivot=(17.5, 0, 4))


def clips():
    empty = right_handle(3.25, 1.5, MAG, (19, -4, 8.2), -9, tilt=((3, 2.5, 2.5), TILT[1]))
    return rifle(2.5, 1.5, MAG, empty, kick=1.35, travel=-9)

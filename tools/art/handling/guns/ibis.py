"""Ibis, a compact rifle with a handle on top, under the rail."""

from family import Magazine, left_handle, rifle

NAME = "Ibis"
MODELS = ["Service4/Masters/Ibis.blend"]
SIGHT = 16.4
HOLD = {"left": (6, 0, 3)}

MAG = Magazine((17.4, 2.9, -6.4), fingers=(.95, 0, .3), pull=(2, 0, -8), rock=16, pivot=(20, 0, 4))


def clips():
    empty = left_handle(2.9667, 1.36, MAG, (24, .7, 12.5), -9, fingers=(.55, -.8, -.1), facing=(-.35, -.4, -.8), reach=(0, 4, 2), pose=((-4, 2, 4), (12, -10, 3)))
    return rifle(2.1, 1.36, MAG, empty, travel=-9)

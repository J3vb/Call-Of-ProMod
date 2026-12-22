"""Buzzard, a long scoped rifle that loads itself. The handle is on the right."""

from family import Magazine, rifle, right_handle

NAME = "Buzzard"
MODELS = ["Service4/Masters/Buzzard.blend"]
SIGHT = 16.4
HOLD = {"left": (11, 0, 3)}

NEAR = (-4, 2.5, 2.5), (-24, -2, 3)
MAG = Magazine((19.3, 3, -1.4), pull=(2, 0, -8.5), rock=18, pivot=(23.5, 0, 5.5))


def clips():
    empty = right_handle(3.3, 1.5, MAG, (13, -3, 9.4), -7, opens=True, tilt=NEAR)
    return rifle(2.7, 1.5, MAG, empty, kick=2.2, travel=-7, opens=True)

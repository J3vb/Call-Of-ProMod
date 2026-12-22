"""Siskin, the Jay with a scope and a short magazine."""

from family import Magazine, rifle, right_handle

NAME = "Siskin"
MODELS = ["Service4/Masters/Siskin.blend"]
SIGHT = 12.7
HOLD = {"left": (12, 0, 1)}

NEAR = (-1, 2.5, 2.5), (-24, -2, 3)
MAG = Magazine((16.8, 2.9, -2.2), pull=(1.6, 0, -6.5), rock=18, pivot=(20.5, 0, 1.5))


def clips():
    empty = right_handle(3.2, 1.5, MAG, (17.3, -3.1, 7.2), -8, opens=True, tilt=NEAR)
    return rifle(2.6, 1.5, MAG, empty, kick=2, travel=-8, opens=True)

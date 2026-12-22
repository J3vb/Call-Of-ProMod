"""Shrike, a short rifle that works like the Falcon."""

from family import Magazine, rifle, right_handle

NAME = "Shrike"
MODELS = ["Service/Masters/Shrike.blend"]
SIGHT = 12

MAG = Magazine((15.6, 3, -7), fingers=(.93, 0, .38), pull=(3, 0, -8), rock=22, pivot=(15, 0, 4))


def clips():
    empty = right_handle(3.25, 1.5, MAG, (12.1, -3.3, 9), -6.5)
    return rifle(2.5, 1.5, MAG, empty, kick=.9, travel=-6.5)

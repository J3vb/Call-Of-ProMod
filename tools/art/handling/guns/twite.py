"""Twite, a machine pistol with a knob on both sides."""

from family import Magazine, left_handle, rifle

NAME = "Twite"
MODELS = ["Service4/Masters/Twite.blend"]
SIGHT = 11.4
HOLD = {"left": (-11, 0, -1)}

MAG = Magazine((12.3, 2.6, -2.4), pull=(1.4, 0, -8))


def clips():
    empty = left_handle(2.2, 1.05, MAG, (16, 1.9, 9.3), -5)
    return rifle(1.8, 1.05, MAG, empty, kick=.7, travel=-5, rate=.07, pull=.4)

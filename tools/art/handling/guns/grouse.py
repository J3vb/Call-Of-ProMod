"""Grouse, a belt-fed gun with a hard box under the receiver."""

from family import Magazine, belted

NAME = "Grouse"
MODELS = ["Service4/Masters/Grouse.blend"]
SIGHT = 16.5
HOLD = {"left": (5, 0, 2)}

MAG = Magazine((13, 9, -4), pull=(0, 1.5, -9))


def clips():
    return belted(6, 6.6, MAG, (18.7, 0, 14.6), 15, (15.6, -4.5, 8.9), -7, rate=.07, bring=7, handle="handle", away=(7, 0, -2))

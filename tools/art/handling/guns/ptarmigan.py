"""Ptarmigan, a belt-fed gun with a drum under the receiver."""

from family import Magazine, belted

NAME = "Ptarmigan"
MODELS = ["Service4/Masters/Ptarmigan.blend"]
SIGHT = 15.1
HOLD = {"left": (9, 0, 3)}

MAG = Magazine((19.7, 10.2, -4), pull=(0, 1.5, -9))


def clips():
    return belted(5.6, 6.2, MAG, (24.6, 0, 11.9), 18, (14.6, -4.2, 11.7), -7, rate=.085, bring=13)

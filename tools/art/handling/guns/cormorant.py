"""Cormorant, a heavy belt-fed gun with a soft box on its left."""

from family import Magazine, belted

NAME = "Cormorant"
MODELS = ["Service4/Masters/Cormorant.blend"]
SIGHT = 19.8
HOLD = {"left": (3, 0, 3)}

MAG = Magazine((4, 17.6, 5), pull=(0, 7, -4))


def clips():
    return belted(6.4, 7, MAG, (9.13, 0, 15.41), 16, (8.4, -5.3, 8.6), -6, kick=1.8, rate=.108)

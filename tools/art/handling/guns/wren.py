"""Wren, a light pistol."""

from family import pistol

NAME = "Wren"
MODELS = ["Service4/Masters/Wren.blend"]
SIGHT = 9
PISTOL = True
HOLD = {"left": (-21, -1, -8)}


def clips():
    return pistol(1.6333, 1.9167, 1.1, -3.9, .75, foot=(-4, 1.9, -6.3))

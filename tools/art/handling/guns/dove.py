"""Dove, an old heavy pistol."""

from family import pistol

NAME = "Dove"
MODELS = ["Service4/Masters/Dove.blend"]
SIGHT = 9
PISTOL = True
HOLD = {"left": (-21, -1, -8)}


def clips():
    return pistol(1.6333, 1.9167, 1.1, -4, .95, foot=(-4.2, 1.6, -6.6))

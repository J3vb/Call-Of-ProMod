"""Osprey, a pump shotgun that loads shells from below."""

from family import shells

NAME = "Osprey"
MODELS = ["Service/Masters/Osprey.blend"]
SIGHT = 12


def clips():
    return shells((18.6, 0, 4.15), pump=7)

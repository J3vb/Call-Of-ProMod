"""Heron, a long rifle that works like the Kestrel."""

from family import Magazine, catch, rifle

NAME = "Heron"
MODELS = ["Service4/Masters/Heron.blend"]
SIGHT = 15.2
HOLD = {"left": (4, 0, 2.5)}

MAG = Magazine((12.6, 2.8, -5.6))


def clips():
    empty = catch(2.3667, 1.36, MAG, (5.6, 2.9, 6.4), -6.2)
    return rifle(2, 1.36, MAG, empty, kick=.95, travel=-6.2, rate=.065, opens=True)

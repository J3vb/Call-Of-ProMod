"""Kestrel, a carbine with a box magazine and a bolt catch on the left of the receiver."""

from family import Magazine, catch, rifle

NAME = "Kestrel"
MODELS = ["Service/Masters/Kestrel.blend"]
SIGHT = 12

MAG = Magazine((12.4, 2.9, -7.2))


def clips():
    empty = catch(2.3667, 1.36, MAG, (5.6, 2.9, 4.6), -6.2)
    return rifle(2.0333, 1.36, MAG, empty, travel=-6.2, opens=True)

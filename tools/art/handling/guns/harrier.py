"""Harrier, a heavy pistol. The slide stays open on the last round."""

from family import pistol

NAME = "Harrier"
MODELS = ["Service/Masters/Harrier.blend"]
SIGHT = 9
PISTOL = True
HOLD = {"left": (-21, -1, -8)}


def clips():
    return pistol(1.9667, 2.1, 1.3, -4.4, 1)

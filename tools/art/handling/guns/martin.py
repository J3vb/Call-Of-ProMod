"""Martin, a pistol with a lamp under the barrel."""

from family import pistol

NAME = "Martin"
MODELS = ["Service4/Masters/Martin.blend"]
SIGHT = 9
PISTOL = True
HOLD = {"left": (-21, -1, -8)}


def clips():
    return pistol(1.6333, 1.9167, 1.1, -3.8, .85, foot=(-3.8, 1.9, -7.4))

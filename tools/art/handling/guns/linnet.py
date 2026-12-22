"""Linnet, a bolt-action rifle that works like the Merlin."""

from family import bolt_rifle

NAME = "Linnet"
MODELS = ["Service4/Masters/Linnet.blend"]
SIGHT = 11.4
HOLD = {"left": (6, 0, 1)}


def clips():
    return bolt_rifle((7.7, -4.3, 2.4), (16.3, 0, 5.35))

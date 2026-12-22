"""Merlin, a bolt-action rifle that loads one round at a time through the port on the right."""

from family import bolt_rifle

NAME = "Merlin"
MODELS = ["Service/Masters/Merlin.blend", "Service/Masters/MerlinScope.blend"]
SIGHT = 12.7


def clips():
    return bolt_rifle((.6, -5.2, 3.8), (8.8, 0, 4.6))

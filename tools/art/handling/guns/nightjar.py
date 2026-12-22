"""Nightjar, a shotgun that loads itself. Shells go in from below."""

from family import shells

NAME = "Nightjar"
MODELS = ["Service4/Masters/Nightjar.blend"]
SIGHT = 12.9
HOLD = {"left": (11, 0, 3)}


def clips():
    return shells((19.5, 0, 6.87), slide=2, closing=.3667, away=7)

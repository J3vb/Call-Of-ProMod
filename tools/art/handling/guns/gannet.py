"""Gannet, a pump shotgun that loads shells from below."""

from families import shifted, tune
from family import shells

NAME = "Gannet"
MODELS = ["Heritage/Masters/Gannet.blend"]
SIGHT = 9.1
TEMPO = {}


def clips():
    made = shells((15.5, 0, 4.2), pump=9)
    return tune(shifted(made, "round", (38.25, 0, 7.3)), TEMPO)

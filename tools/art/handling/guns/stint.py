"""Stint, a flat pistol. The slide stays open on the last round."""

from family import pistol
from families import tune

NAME = "Stint"
MODELS = ["Heritage/Masters/Stint.blend"]
SIGHT = 8.5
PISTOL = True
TEMPO = {}


def clips():
    return tune(pistol(1.8, 2.05, 1.15, -4, .95, foot=(-2.6, 1.6, -5.4), slope=.12), TEMPO)

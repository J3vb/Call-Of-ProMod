"""Starling, a submachine gun with its magazine on the left, fired from an open bolt."""

from families import Fed, tune

NAME = "Starling"
MODELS = ["Heritage/Masters/Starling.blend"]
SIGHT = 9.9
TEMPO = {}
GUN = Fed(grip=(26.6, 16, 5.2), knob=(19.5, -3.2, 9.6), stroke=13, open_bolt=True, out=(0, 1, 0), clear=5, feed="left", interval=.11, kick=.85, tug=-7, pouch=((-8, 10, -40), (0, 10, 60)), facing=(.05, .1, 1), fingers=(.9, -.4, 0))


def clips():
    return tune(GUN.clips(), TEMPO)

"""Bustard, an automatic rifle that fires from an open bolt, handle on the left."""

from families import Fed, tune

NAME = "Bustard"
MODELS = ["Heritage/Masters/Bustard.blend"]
SIGHT = 9.8
TEMPO = {}
GUN = Fed(grip=(17.2, 2.6, -5), knob=(13.8, 2.3, 7.1), side="l", handle="handle", stroke=9.8, open_bolt=True, clear=9, interval=.11, kick=1.5, reload=2.6, empty=3.3)


def clips():
    return tune(GUN.clips(), TEMPO)

"""Goshawk, a self-loading rifle with a handle on the left. The bolt stays open on the last round."""

from families import Fed, tune

NAME = "Goshawk"
MODELS = ["Heritage/Masters/Goshawk.blend"]
SIGHT = 10.9
TEMPO = {}
GUN = Fed(grip=(20.8, 2.6, -1.2), knob=(14.5, 4.2, 10.1), side="l", stroke=6, locks=True, clear=5, interval=.18, kick=1.9)


def clips():
    return tune(GUN.clips(), TEMPO)

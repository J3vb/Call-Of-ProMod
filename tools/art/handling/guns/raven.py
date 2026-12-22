"""Raven, an automatic rifle with a long curved magazine and its handle on the left."""

from families import Fed, tune

NAME = "Raven"
MODELS = ["Heritage/Masters/Raven.blend"]
SIGHT = 13.3
TEMPO = {}
GUN = Fed(grip=(19.5, 2.7, -11), knob=(14.4, 3.1, 9.6), side="l", stroke=10, out=(.12, 0, -1), clear=9, interval=.115, kick=1.2, reload=2.75, empty=3.5)


def clips():
    return tune(GUN.clips(), TEMPO)

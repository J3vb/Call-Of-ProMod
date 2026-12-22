"""Tern, a light carbine with a small magazine and its handle on the right."""

from families import Fed, tune

NAME = "Tern"
MODELS = ["Heritage/Masters/Tern.blend"]
SIGHT = 9.1
TEMPO = {}
GUN = Fed(grip=(13.2, 2.4, -1.8), knob=(12.9, -4.1, 7.4), stroke=4, clear=6, interval=.14, kick=1.3, reload=2.2, empty=2.9)


def clips():
    return tune(GUN.clips(), TEMPO)

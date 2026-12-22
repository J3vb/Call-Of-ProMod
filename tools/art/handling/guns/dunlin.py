"""Dunlin, a submachine gun with a curved magazine far forward, fired from an open bolt."""

from families import Fed, tune

NAME = "Dunlin"
MODELS = ["Heritage/Masters/Dunlin.blend"]
SIGHT = 9.8
TEMPO = {}
GUN = Fed(grip=(29, 2.8, -8.5), knob=(20.4, -4, 6.2), stroke=15, open_bolt=True, out=(.12, 0, -1), clear=8, interval=.092, kick=.8, tug=-7, bring=-5)


def clips():
    return tune(GUN.clips(), TEMPO)

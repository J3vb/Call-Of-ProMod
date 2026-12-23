"""Sparrow, a submachine gun with a long magazine under the barrel and its handle on the left, open bolt."""

from families import Fed, tune

NAME = "Sparrow"
MODELS = ["Service/Masters/Sparrow.blend"]
SIGHT = 12.8
TEMPO = {}
GUN = Fed(grip=(29.8, 2.6, -8.5), knob=(17.7, 3, 8.6), side="l", stroke=5, open_bolt=True, clear=8, interval=.12, kick=.8, bring=-6)


def clips():
    return tune(GUN.clips(), TEMPO)

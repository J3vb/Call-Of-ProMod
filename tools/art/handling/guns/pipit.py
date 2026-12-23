"""Pipit, a submachine gun with a crank on the right, fired from an open bolt."""

from families import Fed, tune

NAME = "Pipit"
MODELS = ["Heritage/Masters/Pipit.blend"]
SIGHT = 10.6
TEMPO = {}
GUN = Fed(grip=(23.8, 2.7, -11), knob=(21, -3, 5.2), handle="crank", crank=25, stroke=8.8, open_bolt=True, clear=8, interval=.13, kick=.85, tug=-7)


def clips():
    return tune(GUN.clips(), TEMPO)

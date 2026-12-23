"""Bittern, a submachine gun with a drum. Its handle lies back at rest, ready to fire."""

from families import Fed, tune

NAME = "Bittern"
MODELS = ["Heritage/Masters/Bittern.blend"]
SIGHT = 10.1
TEMPO = {}
GUN = Fed(grip=(23.2, 8.6, -2.5), knob=(8.8, -3.6, 7.4), stroke=7, forward=7, open_bolt=True, clear=8, interval=.067, kick=.7, tug=-4, reload=3.2, empty=3.8, fingers=(.9, -.2, .3))


def clips():
    return tune(GUN.clips(), TEMPO)

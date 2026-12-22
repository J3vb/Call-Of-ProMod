"""Crane, a machine gun with its magazine on top. The handle on the right stands still while firing."""

from families import Fed, tune

NAME = "Crane"
MODELS = ["Heritage/Masters/Crane.blend"]
SIGHT = 12
TEMPO = {}
GUN = Fed(grip=(15.5, 2.7, 20), knob=(9.8, -3.9, 3.8), stroke=12.5, open_bolt=True, moves=False, out=(-.1, 0, 1), clear=5, feed="above", interval=.12, kick=1.2, tug=-3, bring=-2, fingers=(.6, 0, .8), reload=2.8, empty=3.5)


def clips():
    return tune(GUN.clips(), TEMPO)

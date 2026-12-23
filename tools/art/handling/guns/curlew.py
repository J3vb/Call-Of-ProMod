"""Curlew, a self-loading rifle with a ring handle on the right. The bolt stays open on the last round."""

from families import Fed, tune

NAME = "Curlew"
MODELS = ["Heritage/Masters/Curlew.blend"]
SIGHT = 10.5
TEMPO = {}
GUN = Fed(grip=(19, 2.7, -2.2), knob=(23.6, -4.4, 8.2), stroke=8, locks=True, clear=6, interval=.17, kick=1.9, tug=-7)


def clips():
    return tune(GUN.clips(), TEMPO)

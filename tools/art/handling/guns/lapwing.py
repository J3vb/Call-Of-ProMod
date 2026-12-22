"""Lapwing, a scoped bolt-action rifle that loads one round at a time."""

from families import Bolt, scoped

NAME = "Lapwing"
MODELS = ["Heritage/Masters/Lapwing.blend", "Heritage/Masters/LapwingScope.blend"]
SIGHT = 11.1
TEMPO = {}
RIFLE = Bolt(knob=(5.9, -3.9, 3.2), turn=80, stroke=8.5, cycle=1.04, round=(36.7, 0, 9.1), parked=dict(round=(-25.5, 0, -2.5)))


def clips():
    return scoped(RIFLE, TEMPO)

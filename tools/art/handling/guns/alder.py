"""Alder, a bolt-action rifle. The bolt opens for every shot and a strip of five loads from above."""

from families import Bolt, Clip, draw, tune

NAME = "Alder"
MODELS = ["Service/Masters/Alder.blend"]
SIGHT = 12
TEMPO = {}
RIFLE = Bolt(knob=(6.1, -3.8, 3.7), turn=82, stroke=9, clip=(37.5, 0, 13.1), round=(37.5, 0, 4.9),
             parked=dict(clip=(-27.5, 0, -4.2), round=(-28.4, 0, .1)))


def clips():
    return tune([Clip("Hold", 1 / 30), RIFLE.fire(), RIFLE.cycle(), RIFLE.strips(), draw()], TEMPO)

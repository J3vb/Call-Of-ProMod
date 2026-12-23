"""Lark, a short-stroke bolt-action rifle with ten rounds: two strips of five."""

from families import Bolt, Clip, draw, tune

NAME = "Lark"
MODELS = ["Heritage/Masters/Lark.blend"]
SIGHT = 9.6
TEMPO = {}
RIFLE = Bolt(knob=(3.4, -3.3, 3.6), turn=62, stroke=8, cycle=.9, clip=(37, 0, 15), round=(33.6, 0, 10.15),
             parked=dict(clip=(-24.6, 0, -5.4), round=(-21.2, 0, -2.8)), tilt=9)


def clips():
    return tune([Clip("Hold", 1 / 30), RIFLE.fire(), RIFLE.cycle(), RIFLE.strips(2), draw()], TEMPO)

"""Plover, a short carbine with a stiff bolt and a straight handle. One strip of five."""

from families import Bolt, Clip, draw, tune

NAME = "Plover"
MODELS = ["Heritage/Masters/Plover.blend"]
SIGHT = 9.4
TEMPO = {}
RIFLE = Bolt(knob=(11.9, -5, 7.1), turn=80, stroke=8.5, cycle=1.08, kick=1.15, clip=(36, 0, 14.5), round=(35, 0, 9.5),
             parked=dict(clip=(-25.8, 0, -5.3), round=(-24.8, 0, -2.6)), facing=(-.15, .5, .85))


def clips():
    return tune([Clip("Hold", 1 / 30), RIFLE.fire(), RIFLE.cycle(), RIFLE.strips(1), draw()], TEMPO)

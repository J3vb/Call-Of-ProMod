"""Condor, a very heavy scoped rifle. Everything takes longer."""

from family import Magazine, rifle, right_handle

NAME = "Condor"
MODELS = ["Service4/Masters/Condor.blend"]
SIGHT = 19.2
HOLD = {"left": (11, 0, 3)}

NEAR = (-4, 2.5, 2), (-20, -2, 3)
MAG = Magazine((16.5, 3.7, -3), pull=(2, 0, -11), rock=10, pivot=(24, 0, 5))
UP = (3.6, 4.6, 8.4), (36, -18, 10)


def clips():
    empty = right_handle(4, 1.75, MAG, (23.9, -3.3, 9.3), -9, opens=True, up=UP, tilt=NEAR)
    return rifle(3.4, 1.75, MAG, empty, kick=3, travel=-9, opens=True, up=UP, pull=.6)

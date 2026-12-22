"""Dipper, a small submachine gun with its magazine in the grip and a knob on top."""

from family import Magazine, left_handle, rifle

NAME = "Dipper"
MODELS = ["Service4/Masters/Dipper.blend"]
SIGHT = 13
HOLD = {"left": (-9, 0, 3)}

# The foot of the magazine rests in the palm.
MAG = Magazine((.3, 1.9, -10.6), fingers=(.86, -.45, .1), facing=(.1, -.62, .78), pull=(0, 0, -14))
UP = (9, 5, 14), (48, -27, 16)


def clips():
    empty = left_handle(3.5, 1.7, MAG, (6.5, .5, 13), -5, fingers=(.55, -.8, -.1), facing=(-.35, -.4, -.8), reach=(0, 4, 2), up=UP)
    return rifle(2.4, 1.7, MAG, empty, kick=.8, travel=-5, rate=.063, up=UP)

"""Swift, a submachine gun with a curved magazine and a handle in a tube on the left."""

from family import Magazine, left_handle, rifle

NAME = "Swift"
MODELS = ["Service4/Masters/Swift.blend"]
SIGHT = 15.2
HOLD = {"left": (1, 0, 3.5)}

MAG = Magazine((17.4, 2.6, -6), fingers=(.94, 0, .34), pull=(2.6, 0, -8.6))


def clips():
    empty = left_handle(3.3, 1.6, MAG, (24.4, 2.4, 13.7), -8, slap=True, handle="handle", pivot=(0, 0, 13), pose=((0, 2, 4.5), (14, -12, 4)))
    return rifle(2.3333, 1.6, MAG, empty, kick=.7, travel=-6, rate=.075)

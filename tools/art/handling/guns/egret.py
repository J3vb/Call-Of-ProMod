"""Egret, a heavy rifle. Its handle runs in a tube on the left and locks at the back."""

from family import Magazine, left_handle, rifle

NAME = "Egret"
MODELS = ["Service4/Masters/Egret.blend"]
SIGHT = 15.6
HOLD = {"left": (10, 0, 4)}

MAG = Magazine((15.8, 3, -3.6), pull=(2, 0, -7.5), rock=16, pivot=(19.5, 0, 6))


def clips():
    empty = left_handle(3.75, 1.45, MAG, (38.6, 2.6, 13.9), -9, slap=True, handle="handle", pivot=(0, 0, 13.3), pose=((-15, 1, 4), (14, -10, 3)))
    return rifle(2.75, 1.45, MAG, empty, kick=1.6, travel=-9)

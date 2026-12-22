"""Jay, a wooden pattern rifle with a handle on the right that stays open after the last round."""

from family import Magazine, rifle, right_handle

NAME = "Jay"
MODELS = ["Service4/Masters/Jay.blend"]
SIGHT = 10.1
HOLD = {"left": (12, 0, 1)}

NEAR = (-1, 2.5, 2.5), (-24, -2, 3)
MAG = Magazine((16.8, 3.1, -4.8), pull=(2, 0, -7.5), rock=20, pivot=(20.5, 0, 1.5))


def clips():
    empty = right_handle(3.0667, 1.45, MAG, (17.3, -3.1, 7.2), -8, opens=True, tilt=NEAR)
    return rifle(2.5, 1.45, MAG, empty, kick=1.6, travel=-8, opens=True)

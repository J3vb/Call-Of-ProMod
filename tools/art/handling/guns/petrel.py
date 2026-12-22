"""Petrel, a short submachine gun with a flat magazine on top."""

from family import ZERO, Magazine, left_handle, rifle

NAME = "Petrel"
MODELS = ["Service4/Masters/Petrel.blend"]
SIGHT = 15.7
HOLD = {"left": (-9, 0, -1)}


class Top(Magazine):
    """The back comes up first, then the magazine slides out backwards."""

    def move(self, clip, s):
        k = min(1.12, s / 1.36)
        free, slid, pouch = ((0, 0, .6), (0, 14, 0)), ((-7, 3, 6), (0, 16, 8)), ((-16, 22, -34), (30, 20, 30))
        return clip.part(
            "magazine", (0, *ZERO), (.36 * k, *ZERO, "go"), (.48 * k, *free), (.62 * k, *slid), (.84 * k, *pouch), (s - .5 * k, *pouch),
            (s - .27 * k, *slid), (s - .12 * k, *free), (s, *ZERO, "hit"), pivot=(12.5, 0, 9.7),
        ).jolt(s, (0, 0, -.7), (1.5, 1.6, .4)).event("magazine out", .37 * k).event("magazine in", s)

MAG = Top((-5, 3, 11.6), fingers=(.85, -.35, .3), facing=(.1, -.75, -.65))
MAG.near = "magazine", (-5, 8, 14), (.85, -.35, .3), (.1, -.8, -.6)
OUT = (-.6, 1.2, -.3)
UP = (11, 3, 0), (18, 6, 9)


def clips():
    empty = left_handle(3, 1.45, MAG, (12, 3, 6.7), -5, up=UP, handle="handle")
    made = rifle(2.4, 1.45, MAG, empty, kick=.6, travel=-5, rate=.067, up=UP)
    for clip in made:
        if clip.name.startswith("Reload"):
            clip.pole("l", (0, None), (.15, OUT), (clip.seconds - .3, OUT), (clip.seconds, None))
    return made

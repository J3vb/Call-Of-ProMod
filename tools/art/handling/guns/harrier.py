"""Harrier, a heavy pistol. The slide stays open on the last round."""

from clip import Clip

NAME = "Harrier"
MODELS = ["Service/Masters/Harrier.blend"]
SIGHT = 9
PISTOL = True
HOLD = {"left": (-21, -1, -8)}

ZERO = (0, 0, 0), (0, 0, 0)
OPEN = (-4.4, 0, 0), (0, 0, 0)
SEAT = 1.30


def along(d, side=0):
    """Out of the grip, along its slope."""
    return -.165 * d, side, -.986 * d


# The foot of the magazine rests in the palm, the fingers go round the front.
MAG = ("magazine", (-3.4, 1.9, -8.6), (.86, -.45, .1), (.1, -.62, .78))
POUCH = (-12, 13, -34), (20, 25, 10)


def change(clip):
    s = SEAT
    return clip.part(
        "magazine", (0, *ZERO), (.30, *ZERO), (.42, along(4), (0, 0, 0)), (.60, (-7, -1, -40), (10, 30, 0), "hit"), (.62, *POUCH),
        (s - .52, *POUCH), (s - .24, along(16, 3), (4, 8, 4)), (s - .12, along(8.2, .2), (0, 1, 0)), (s - .06, along(6.5), (0, 0, 0)),
        (s, *ZERO, "hit"),
    ).show("magazine", (0, .60), (s - .5, 9)).hand(
        "l", (0, "hold"), (.16, "gun", (-3, 9, -13), (.75, -.5, .3), (.1, -.7, .7)), (.36, "gun", (-13, 14, -30), (.75, -.4, .3), (.1, -.8, .6)),
        (s - .52, *MAG), (s + .08, *MAG), (s + .18, "gun", (-1, 5.5, -9), (.8, -.55, .2), (.1, -.7, .7)), (s + .42, "hold"),
    ).fingers("l", (0, "hold"), (.1, "open"), (.4, "open"), (s - .5, "magazine"), (s + .05, "magazine"), (s + .15, "open"),
              (s + .28, "open"), (s + .42, "hold"),
    ).jolt(.31, (0, 0, .25), (0, -1.4, 0)).jolt(s, (0, 0, 1), (-1.5, -3, .5)).event("magazine out", .31).event("magazine in", s)


def lift(clip, *after):
    s = SEAT
    return clip.gun(
        (0, *ZERO), (.12, (-.5, .6, 1), (6, -3, 2)), (.28, (1, 6, 10), (42, -33, 20)), (.34, (1, 6, 10.5), (44, -36, 20)),
        (.7, (.6, 6.4, 9.8), (49, -32, 21)), (s - .1, (.8, 6.4, 9), (50, -31, 21)), (s + .05, (1.2, 6, 11), (47, -36, 20)), *after)


def clips():
    hold = Clip("Hold", 1 / 30)
    kick = ((0, *ZERO), (.033, (-2.6, .1, 1), (1.2, -7, -1)), (.083, (-2, .1, 1.5), (-.8, -8.5, -.6)), (.2, (-.1, 0, -.1), (.2, .9, .2)),
            (.3, *ZERO))
    fire = Clip("Fire", .3, fps=60).gun(*kick).part("bolt", (0, *ZERO, "go"), (.033, *OPEN), (.083, *ZERO, "hit"))
    last = Clip("FireLast", .3, fps=60).gun(*kick).part("bolt", (0, *ZERO, "go"), (.033, *OPEN))

    s = SEAT
    reload = lift(change(Clip("Reload", 1.9667)),
                  (s + .2, (.8, 5, 8.6), (36, -27, 16)), (s + .44, (.1, .3, .2), (1, -1, .6)), (s + .54, (0, 0, -.4), (-.6, 1.2, -.2)),
                  (1.9667, *ZERO))
    empty = lift(change(Clip("ReloadEmpty", 2.1)),
                 (s + .22, (.8, 5, 8.8), (36, -27, 16)), (s + .34, (.6, 3.6, 6.4), (23, -18, 11)), (s + .58, (.1, .3, .2), (1, -1, .6)),
                 (s + .68, (0, 0, -.4), (-.6, 1.2, -.2)), (2.1, *ZERO)).part(
        "bolt", (0, *OPEN), (s + .30, *OPEN, "go"), (s + .35, *ZERO, "hit")).jolt(s + .35, (.9, 0, -.2), (0, 2.6, 0)).event("slide closes", s + .35)

    draw = Clip("Draw", .4).gun(
        (0, (-10, -4, -20), (-15, 48, 10)), (.2, (-1, -.3, -1.6), (-3, 3, 2)), (.29, (.4, 0, .5), (.6, -2.2, -.3)), (.4, *ZERO)).hand(
        "l", (0, "gun", (1, 7, -9), (.1, -.9, -.1), (.1, -.2, .95)), (.13, "gun", (.5, 5, -6.5), (.1, -.9, .1), (0, -.1, 1)), (.27, "hold"),
    ).fingers("l", (0, "open"), (.14, "open"), (.27, "hold"))
    return [hold, fire, last, reload, empty, draw]

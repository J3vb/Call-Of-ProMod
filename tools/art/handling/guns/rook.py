"""Rook, a submachine gun that fires from an open bolt: ready means bolt back, handle on the right."""

from clip import Clip
from families import tune
from hands import Tip

NAME = "Rook"
MODELS = ["Heritage/Masters/Rook.blend"]
SIGHT = 9.5
TEMPO = {}

ZERO = (0, 0, 0), (0, 0, 0)
COCKED = (-9.3, 0, 0), (0, 0, 0)
# The palm lies on the left of the magazine, the fingers go round the front.
MAG = ("magazine", (10.6, 2.7, -8.5), (.97, 0, .22), (.12, -1, .08))
NEAR = ("magazine", (11.5, 8, -10.5), (.93, -.1, .3), (.1, -1, .15))
POUCH = (-12, 13, -42), (16, 28, 10)
KNOB = ("bolt", Tip(6.6, -4, 7.2, "bolt"), (.72, .55, -.42), (-.35, .62, -.7))
REACH = ("bolt", Tip(4.5, -8.5, 8.5, "bolt"), (.75, .5, -.4), (-.3, .65, -.68))
ELBOW = (-.35, -1, -.25)
SEAT = 1.5


def change(clip, *after):
    """Old magazine down and away, new one up into the slot."""
    s = SEAT
    return clip.gun(
        (0, *ZERO), (.16, (1, 1.2, 1.4), (12, -3, 4)), (.38, (3.6, 4.6, 7.6), (36, -22, 13)), (.47, (3.6, 4.8, 6.9), (39, -20.5, 13)),
        (.64, (3.9, 4.5, 8.4), (36, -24, 12)), (1.0, (3.6, 4.7, 8), (40, -23, 11)), (s - .1, (3.7, 4.8, 7.2), (42, -21, 11.5)),
        (s + .06, (4, 4.6, 9), (39, -24.5, 12)), *after,
    ).part("magazine", (0, *ZERO), (.42, *ZERO, "go"), (.56, (-.5, .1, -7.5), (0, -3, 0)), (.72, (-2, 5, -20), (4, 6, 6)),
           (.94, *POUCH), (s - .52, *POUCH), (s - .28, (-1, 4.5, -19), (5, 7, 6)), (s - .13, (-.4, .25, -9), (1, -3, 0)),
           (s - .08, (-.3, .05, -7.4), (0, -2, 0)), (s, *ZERO, "hit"),
    ).jolt(.43, (0, 0, -.35), (1.2, .5, 0)).jolt(s, (0, 0, .7), (-2.2, -1.6, .4),
    ).event("magazine out", .43).event("magazine in", s)


def clips():
    s = SEAT
    hold = Clip("Hold", 1 / 30).part("bolt", (0, *COCKED))
    kick = (0, *ZERO), (.03, (-1.4, .05, .14), (.6, -.8, -.3)), (.086, (-.5, 0, .05), (-.3, -.3, .1))
    fire = Clip("Fire", .2, fps=60).gun(*kick, (.2, *ZERO)).part(
        "bolt", (0, *COCKED, "go"), (.022, *ZERO, "hit"), (.07, *COCKED, "hit"))
    last = Clip("FireLast", .25, fps=60).gun(*kick, (.15, (.3, 0, 0), (0, .3, 0)), (.25, *ZERO)).part(
        "bolt", (0, *COCKED, "go"), (.022, *ZERO, "hit"))

    reload = change(Clip("Reload", 2.3), (s + .2, (3.4, 4.2, 7.2), (34, -19, 10)), (s + .47, (1, 1.2, 1.7), (10, -5, 4)),
                    (s + .64, (-.2, 0, -.5), (-1, 1.2, -.3)), (2.3, *ZERO)).part("bolt", (0, *COCKED)).hand(
        "l", (0, "hold"), (.2, *NEAR), (.35, *MAG), (s + .08, *MAG), (s + .22, *NEAR), (s + .52, "hold"),
    ).fingers("l", (0, "hold"), (.13, "open"), (.27, "open"), (.38, "magazine"), (s + .07, "magazine"), (s + .18, "open"),
              (s + .38, "open"), (s + .54, "hold"))

    tilt = (3.6, 2.4, 2.4), (-16, -4, 6)
    empty = change(Clip("ReloadEmpty", 3), (s + .22, (3.2, 4, 6.6), (30, -17, 9)), (s + .5, *tilt),
                   (s + .62, (4.4, 2.4, 2.4), (-18, -3, 6.4)), (s + .8, (1.6, 2.4, 2.8), (-15, -6.5, 4.6)),
                   (s + 1.02, (2.4, 1.6, 1.4), (-9, -2.6, 3.6)), (s + 1.32, (-.1, .1, -.4), (-1, .9, .2)), (3, *ZERO),
    ).part("bolt", (0, *ZERO), (s + .62, *ZERO), (s + .80, *COCKED, "hit")).jolt(s + .8, (-.7, 0, 0), (0, -.9, .5)).hand(
        "l", (0, "hold"), (.2, *NEAR), (.35, *MAG), (s + .08, *MAG), (s + .2, *NEAR), (s + .46, "hold"),
    ).fingers("l", (0, "hold"), (.13, "open"), (.27, "open"), (.38, "magazine"), (s + .07, "magazine"), (s + .17, "open"),
              (s + .33, "open"), (s + .47, "hold"),
    ).hand("r", (0, "hold"), (s + .32, "hold"), (s + .47, *REACH), (s + .59, *KNOB), (s + .82, *KNOB), (s + .92, *REACH), (s + 1.15, "hold"),
    ).fingers("r", (0, "hold"), (s + .32, "hold"), (s + .43, "open"), (s + .49, "open"), (s + .60, "bolt"), (s + .82, "bolt"),
              (s + .92, "open"), (s + 1.0, "open"), (s + 1.15, "hold")).event("bolt back", s + .8)

    draw = Clip("Draw", .4667).gun(
        (0, (-7, -4, -26), (-24, 34, 16)), (.24, (-.5, -.4, -2.5), (-4, 1, 2.5)), (.33, (.3, .1, .6), (1, -1.4, -.4)),
        (.4667, *ZERO)).part("bolt", (0, *COCKED))
    return tune([hold, fire, last, reload, empty, draw], TEMPO)

"""Kestrel, a carbine with a box magazine and a bolt catch on the left of the receiver."""

from clip import Clip

NAME = "Kestrel"
MODELS = ["Service/Masters/Kestrel.blend"]
SIGHT = 12

# The palm lies on the left of the magazine, the fingers go round the front and the thumb round the back.
MAG = ("magazine", (12.4, 2.9, -7.2), (.97, 0, .22), (.12, -1, .08))
NEAR = ("magazine", (13.5, 8, -9.5), (.93, -.1, .3), (.1, -1, .15))
POUCH = (-14, 14, -44), (18, 32, 10)
# The heel of the hand pushes the bolt catch on the receiver.
CATCH = ("gun", (5.6, 2.9, 4.6), (.9, 0, .5), (.1, -1, -.15))
BEFORE = ("gun", (6.2, 7.5, 1.5), (.92, -.1, .45), (.1, -1, 0))
SEAT = 1.36


def change(clip):
    """Old magazine out, new one in. Both reloads share it."""
    s = SEAT
    return clip.part(
        "magazine",
        (0, (0, 0, 0), (0, 0, 0)), (.36, (0, 0, 0), (0, 0, 0), "go"),
        (.48, (.9, .1, -7), (0, -4, 0)), (.62, (-1, 5, -19), (4, 6, 6)), (.82, *POUCH),
        (s - .50, *POUCH), (s - .27, (.5, 4.5, -17), (5, 7, 6)), (s - .13, (1.1, .25, -8.4), (1, -3, 0)),
        (s - .07, (.9, .05, -7), (0, -2, 0)), (s, (0, 0, 0), (0, 0, 0), "hit"),
    ).jolt(.37, (0, 0, -.35), (1.2, .5, 0)).jolt(s, (0, 0, .7), (-2.2, -1.6, .4)).event("magazine out", .37).event("magazine in", s)


def lift(clip, *after):
    """The gun comes up and rolls its magazine to the free hand."""
    s = SEAT
    return clip.gun(
        (0, (0, 0, 0), (0, 0, 0)), (.14, (1, 1.2, 1.2), (12, -3, 4)), (.34, (4.4, 5, 7.6), (39, -24, 14)),
        (.42, (4.4, 5.2, 7), (42, -23, 14)), (.58, (4.7, 4.9, 8.3), (39, -26, 13)), (.92, (4.4, 5.1, 8), (43, -25, 12)),
        (s - .1, (4.5, 5.2, 7.2), (45, -23, 12.5)), (s + .05, (4.8, 5, 8.9), (43, -26, 13)), *after)


def clips():
    hold = Clip("Hold", 1 / 30)

    fire = Clip("Fire", .2, fps=60).gun(
        (0, (0, 0, 0), (0, 0, 0)), (.033, (-1.5, .05, .12), (.5, -.9, -.25)),
        (.09, (-.5, 0, .05), (-.25, -.35, .1)), (.2, (0, 0, 0), (0, 0, 0)),
    ).part("bolt", (0, (0, 0, 0), (0, 0, 0), "go"), (.033, (-6.2, 0, 0), (0, 0, 0)), (.067, (0, 0, 0), (0, 0, 0), "hit"))

    last = Clip("FireLast", .25, fps=60).gun(
        (0, (0, 0, 0), (0, 0, 0)), (.033, (-1.7, .05, .12), (.6, -1, -.3)),
        (.1, (-.4, 0, 0), (-.4, .3, .15)), (.25, (0, 0, 0), (0, 0, 0)),
    ).part("bolt", (0, (0, 0, 0), (0, 0, 0), "go"), (.033, (-6.2, 0, 0), (0, 0, 0)))

    s = SEAT
    reload = lift(change(Clip("Reload", 2.0333)),
                  (s + .17, (4.2, 4.5, 7.4), (38, -21, 12)), (s + .42, (1.2, 1.2, 1.8), (11, -5, 4)),
                  (s + .56, (-.2, 0, -.5), (-1, 1.2, -.3)), (2.0333, (0, 0, 0), (0, 0, 0))).hand(
        "l", (0, "hold"), (.17, *NEAR), (.30, *MAG), (s + .07, *MAG), (s + .2, *NEAR), (1.85, "hold"),
    ).fingers(
        "l", (0, "hold"), (.12, "open"), (.24, "open"), (.34, "magazine"), (s + .06, "magazine"),
        (s + .16, "open"), (s + .36, "open"), (s + .5, "hold"))

    empty = lift(change(Clip("ReloadEmpty", 2.3667)),
                 (s + .2, (4.5, 5, 8), (41, -23, 12)), (s + .36, (4.4, 4.8, 7.8), (37, -22, 11)),
                 (s + .44, (4.2, 4.5, 7.4), (34, -21, 9.5)), (s + .72, (1.2, 1.2, 1.8), (11, -5, 4)),
                 (s + .87, (-.2, 0, -.5), (-1, 1.2, -.3)), (2.3667, (0, 0, 0), (0, 0, 0))).hand(
        "l", (0, "hold"), (.17, *NEAR), (.30, *MAG), (s + .07, *MAG), (s + .2, *BEFORE), (s + .31, *CATCH, "hit"),
        (s + .37, *CATCH), (s + .5, *BEFORE), (2.2, "hold"),
    ).fingers(
        "l", (0, "hold"), (.12, "open"), (.24, "open"), (.34, "magazine"), (s + .06, "magazine"),
        (s + .18, "flat"), (s + .4, "flat"), (s + .55, "open"), (s + .7, "open"), (s + .84, "hold"),
    ).part("bolt", (0, (-6.2, 0, 0), (0, 0, 0)), (s + .32, (-6.2, 0, 0), (0, 0, 0), "go"), (s + .37, (0, 0, 0), (0, 0, 0), "hit"),
           ).jolt(s + .31, (0, -.5, 0), (2, 0, -1.4)).event("bolt closes", s + .37)

    draw = Clip("Draw", .4667).gun(
        (0, (-7, -4, -26), (-24, 34, 16)), (.24, (-.5, -.4, -2.5), (-4, 1, 2.5)), (.33, (.3, .1, .6), (1, -1.4, -.4)),
        (.4667, (0, 0, 0), (0, 0, 0))).hand(
        "l", (0, "gun", (17, 9, -9), (.45, -.8, .35), (-.2, -.5, .85)), (.13, "gun", (18.5, 6, -4), (.3, -.85, .3), (-.1, -.3, .95)),
        (.27, "hold")).fingers("l", (0, "open"), (.17, "open"), (.28, "hold"))
    return [hold, fire, last, reload, empty, draw]

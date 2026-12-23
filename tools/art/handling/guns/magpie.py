"""Magpie, a self-loading rifle. A full clip of eight goes in from above and jumps out after the last shot."""

from clip import Clip
from families import tune
from hands import Tip

NAME = "Magpie"
MODELS = ["Heritage/Masters/Magpie.blend"]
SIGHT = 10
TEMPO = {}

ZERO = (0, 0, 0), (0, 0, 0)
BACK = (-9, 0, 0), (0, 0, 0)
# The first finger hooks over the handle of the operating rod.
ROD = ("bolt", Tip(19.4, -3.7, 7.6, "bolt"), (.72, .55, -.42), (-.35, .62, -.7))
REACH = ("bolt", Tip(18, -8, 9, "bolt"), (.75, .5, -.4), (-.3, .65, -.68))
ELBOW = (-.35, -1, -.25)

AWAY = (-8, -17, -14), (-10, 14, 22)
ABOVE = (.4, -.8, 9), (-6, 5, 3)
LIPS = (0, 0, 4.4), (0, 0, 0)
# Thumb on the top cartridge, fingers along the right of the receiver.
CLIP = ("magazine", Tip(13, 0, 7.2), (.78, .34, -.53), (.2, .62, -.76))
# Below the right edge, where the next clip comes from.
FETCH = ("gun", Tip(6, -17, -7), (.8, .4, -.45), (.2, .75, -.62))
CLEAR = ("gun", Tip(11, -7, 14), (.86, .3, -.4), (.05, .8, -.6))


# The spent case, parked in the butt at rest.
CASE = ((0, (32.5, 0, 9.15), (0, 0, 0)), (.03, (29, -.5, 9.6), (0, 0, 0), "go"), (.10, (30, -9, 14), (20, -90, 40)),
        (.24, (32, -30, 9), (50, -300, 110)))


def thrown(s, x=0, z=0):
    """A clip leaves up and to the right, turning over. The empty one starts from its place in the butt."""
    return [(s, (x, 0, z), (0, 0, 0), "go"), (s + .07, (x - 1, -1.5, z + 11), (30, -40, 10)),
            (s + .20, (x - 3, -8, z + 21), (120, -160, 40)), (s + .36, (x - 5, -17, z + 13), (230, -300, 70))]


def load(clip, s, *after):
    """From the open bolt: a full clip in, thumb out of the way, bolt home. Both reloads share it."""
    return clip.gun(*clip.before, (s + .20, (3.6, 5, 3.6), (-12, -12, 9)), (s + .52, (3.6, 5.2, 4), (-11, -13, 9)),
        (s + .62, (3.6, 5, 3), (-12, -10.5, 9)), (s + .86, (3.6, 5, 2.2), (-13, -8, 9)), (s + .99, (4.6, 4.6, 3.6), (-12, -9.5, 8)),
        (s + 1.12, (3.4, 3.8, 3), (-11, -7, 7)), *after,
    ).hand("r", *clip.reach, (s + .14, *CLIP), (s + .87, *CLIP), (s + .95, *CLEAR), (s + 1.05, *CLEAR), (s + 1.52, "hold"),
    ).fingers("r", *clip.shape, (s + .12, "clip"), (s + .87, "clip"), (s + .95, "open"), (s + 1.3, "open"), (s + 1.52, "hold"),
    ).pole("r", (0, None), (max(.2, s - .1), None), (s + .16, ELBOW), (s + 1.1, ELBOW), (s + 1.5, None),
    ).jolt(s + .52, (0, 0, -.3), (.5, .5, 0)).jolt(s + .85, (0, 0, -.6), (.5, 1, 0)).jolt(s + .98, (.9, 0, 0), (0, 1.2, -.5),
    ).event("clip in", s + .52).event("rounds in", s + .85).event("bolt closed", s + .98)


def clips():
    hold = Clip("Hold", 1 / 30)
    kick = (0, *ZERO), (.035, (-3, .1, .5), (1.2, -2.3, -.5)), (.09, (-1.2, .05, .4), (-.5, -1.4, .3))
    fire = Clip("Fire", .3, fps=60).gun(*kick, (.2, (.15, 0, -.1), (.1, .3, 0)), (.3, *ZERO),
    ).part("bolt", (0, *ZERO, "go"), (.035, *BACK), (.05, *BACK), (.1, *ZERO, "hit")).part("round", *CASE).show("round", (.02, .24))
    last = Clip("FireLast", .5, fps=60).gun(*kick, (.2, (.15, 0, .1), (.3, .2, .1)), (.5, *ZERO),
    ).part("bolt", (0, *ZERO, "go"), (.035, *BACK, "hit")).part("clip", *thrown(.04, 32.5, 5.45),
    ).show("clip", (.04, .39)).show("magazine", (0, .04)).part("round", *CASE).show("round", (.02, .24)).event("clip out", .05)

    empty = Clip("ReloadEmpty", 2.4)
    empty.before = [(0, *ZERO), (.2, (2.6, 2.6, 2.4), (-12, -5, 5))]
    empty.reach = [(0, "hold"), (.1, "hold")]
    empty.shape = [(0, "hold"), (.08, "hold"), (.2, "open")]
    s = .3
    load(empty, s, (s + 1.65, (.4, .5, -.3), (-2, .8, .8)), (2.4, *ZERO))
    empty.part("bolt", (0, *BACK), (s + .92, *BACK, "go"), (s + .98, *ZERO, "hit")).part(
        "magazine", (0, *AWAY), (s + .16, *AWAY), (s + .42, *ABOVE), (s + .52, *LIPS, "hit"), (s + .62, *LIPS), (s + .85, *ZERO, "hit"),
    ).show("magazine", (s + .12, 2.4))

    # The rod comes back by hand and the bolt lets the old clip out.
    reload = Clip("Reload", 3.1)
    reload.before = [(0, *ZERO), (.26, (.6, 3, 2.6), (-20, -4, 6)), (.46, (-1, 3.2, 3), (-18, -7, 5)), (.7, (1.6, 3.8, 3), (-16, -9, 7))]
    reload.reach = [(0, "hold"), (.15, *REACH), (.27, *ROD), (.48, *ROD), (.58, *REACH), (.92, *FETCH)]
    reload.shape = [(0, "hold"), (.13, "open"), (.17, "open"), (.28, "bolt"), (.48, "bolt"), (.57, "open"), (.8, "open")]
    s = .95
    load(reload, s, (s + 1.65, (.4, .5, -.3), (-2, .8, .8)), (3.1, *ZERO))
    reload.part("bolt", (0, *ZERO), (.30, *ZERO), (.46, *BACK, "hit"), (s + .92, *BACK, "go"), (s + .98, *ZERO, "hit")).part(
        "magazine", (0, *ZERO), *thrown(.48), (.9, *AWAY), (s + .16, *AWAY), (s + .42, *ABOVE), (s + .52, *LIPS, "hit"),
        (s + .62, *LIPS), (s + .85, *ZERO, "hit"),
    ).show("magazine", (0, .83), (s + .12, 3.1)).jolt(.46, (-.7, 0, 0), (0, -.9, .4)).event("bolt open", .46).event("clip out", .5)

    draw = Clip("Draw", .5).gun(
        (0, (-7, -4, -30), (-20, 30, 16)), (.28, (-.5, -.4, -2.5), (-4, 1, 2.5)), (.39, (.3, .1, .6), (1, -1.2, -.4)), (.5, *ZERO))
    return tune([hold, fire, last, reload, empty, draw], TEMPO)

"""Puffin, a revolver that tips open. All six cartridges go in at once with a speed loader."""

from clip import Clip
from families import plus, tune
from family import draw
from hands import Tip

NAME = "Puffin"
MODELS = ["Heritage/Masters/Puffin.blend"]
SIGHT = 8.9
PISTOL = True
TEMPO = {}

ZERO = (0, 0, 0), (0, 0, 0)
HINGE = (9.6, 0, 3.95)
OPEN = (0, 0, 0), (0, 75, 0)
CYLINDER = ("magazine", "rounds", "loader")


def out(cm, side=0):
    """A place behind the open cylinder, along the chambers."""
    return -.259 * cm, side, .966 * cm


def clips():
    kick = [(0, *ZERO), (.033, (-3, .1, 1.2), (1.4, -8.5, -1.2)), (.09, (-2.2, .1, 1.8), (-.9, -10, -.7)), (.23, (-.1, 0, -.1), (.2, 1, .2)), (.35, *ZERO)]
    # A sixth of a turn brings the next chamber, which looks the same as the resting place.
    fire = Clip("Fire", .35, fps=60).gun(*kick).part("bolt", (0, (0, 0, 0), (0, 0, 0), "go"), (.12, *ZERO), (.2, (0, 0, 0), (0, -28, 0)), (.27, *ZERO, "hit"))
    for bone in ("magazine", "rounds"):
        fire.part(bone, (0, *ZERO), (.11, *ZERO), (.21, (0, 0, 0), (60, 0, 0), "hit"), pivot=(6.4, 0, 5.7))

    tip = OPEN[1]
    spent = [(0, *ZERO), (.42, *ZERO), (.58, *OPEN, "hit"), (.62, *OPEN, "go"), (.72, out(9, -2), (0, 75, 10)), (.86, out(17, -10), (60, 140, 40)),
             (1.02, (-9, -20, -6), (150, 260, 80)), (1.04, (-12, 14, -30), tip)]
    fresh = [(1.26, (-12, 14, -30), tip), (1.56, plus(out(9), (-1, 1.6, 0)), (0, 70, 4)), (1.68, out(5.4), tip), (1.82, *OPEN, "hit")]
    reload = Clip("Reload", 2.8).gun(
        (0, *ZERO), (.12, (-.5, .6, 1), (6, -3, 2)), (.30, (1, 4, 6.5), (14, -10, 9)), (.44, (1.2, 4, 6.8), (12, -12, 9)), (.58, (.6, 4, 5.4), (12, -4, 9)),
        (.72, (.8, 4.2, 7.4), (14, -14, 9)), (1.2, (.8, 4.4, 6.6), (18, -9, 10)), (1.7, (.8, 4.2, 6.9), (16, -10, 9)), (1.86, (.8, 4.2, 5.8), (15, -7, 9)),
        (2.12, (.6, 3.6, 5.6), (10, -7, 8)), (2.24, (.8, 3.2, 6.2), (8, -11, 7)), (2.52, (0, .2, -.4), (-.6, 1.2, -.2)), (2.8, *ZERO))
    swing = [(0, *ZERO), (.42, *ZERO, "go"), (.58, *OPEN, "hit"), (2.10, *OPEN), (2.24, *ZERO, "hit")]
    reload.part("barrel", *swing).part("magazine", *swing, pivot=HINGE)
    reload.part("latch", (0, *ZERO), (.34, *ZERO), (.41, (0, 0, 0), (0, -18, 0)), (2.14, (0, 0, 0), (0, -18, 0)), (2.26, *ZERO, "hit"))
    reload.part("rounds", *spent, *fresh, (2.10, *OPEN), (2.24, *ZERO, "hit"), pivot=HINGE)
    # The loader sits behind the cartridges until they are home and then drops away.
    behind = out(3.2)
    drop = [(t, plus(place, behind), turn, *word) for t, place, turn, *word in fresh]
    reload.part("loader", (0, *ZERO), (1.2, *ZERO), *drop, (1.92, behind, tip, "go"), (2.04, plus(out(9), (0, 5, 0)), (30, 100, 20)),
                (2.24, (-6, 18, -12), (120, 220, 60)), pivot=HINGE).show("loader", (1.22, 2.24)).show("rounds", (0, 1.02), (1.22, 2.8))
    push = "barrel", (15, 3.4, 7.4), (.35, -.9, .15), (.05, -.5, -.86)
    near = "gun", (12, 9, 8), (.5, -.8, .1), (.1, -.6, -.8)
    held = "loader", Tip(6.7, .6, 5.7), (.336, -.8, .48), (.937, -.25, -.25)
    under = "barrel", (15, 2.6, 4.6), (.32, -.95, .02), (-.82, -.25, -.5)
    shut = "barrel", (15, 2.8, 4.6), (.4, -.85, .2), (0, -.5, .86)
    reload.hand("l", (0, "hold"), (.20, *near), (.36, *push), (.60, *push), (.76, "gun", (3, 12, -4), (.8, -.55, 0), (0, -.7, .3)),
                (1.24, *held), (1.90, *held), (1.99, "gun", (14, 9, 2), (.3, -.9, 0), (-.5, -.4, .3)), (2.10, *under), (2.25, *shut), (2.30, *shut), (2.58, "hold"),
    ).fingers("l", (0, "hold"), (.14, "open"), (.24, "open"), (.36, "flat"), (.62, "flat"), (.8, "open"), (1.1, "open"), (1.22, "pinch"), (1.86, "pinch"),
              (1.94, "open"), (2.02, "open"), (2.12, "magazine"), (2.27, "magazine"), (2.4, "open"), (2.58, "hold"))
    reload.jolt(.58, (0, 0, -.6), (.6, 1.6, 0)).jolt(1.82, (0, 0, -.5), (.6, 1, 0)).jolt(2.24, (0, 0, .5), (-.6, -2, 0))
    reload.event("barrel open", .58).event("cases out", .66).event("rounds in", 1.82).event("barrel closed", 2.24)
    return tune([Clip("Hold", 1 / 30), fire, reload, draw(.4, True)], TEMPO)

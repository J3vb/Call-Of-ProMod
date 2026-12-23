"""Finch, a pistol with a toggle on top. The toggle folds up at every shot and stays up on the last one."""

from math import asin, cos, degrees, radians, sin

from curves import Track
from families import tune
from family import pistol
from hands import Tip

NAME = "Finch"
MODELS = ["Heritage/Masters/Finch.blend"]
SIGHT = 8.4
PISTOL = True
TEMPO = {}
UP = 60  # Degrees of the rear link when it stands open.


def toggle(clip, *keys):
    """Fold the toggle along (seconds, share of the way up). The bolt follows the two links."""
    way, count = Track([(t, (share, 0, 0), *word) for t, share, *word in keys]), max(2, round(clip.seconds * 120))
    bolt, front, rear = [], [], []
    for i in range(count + 1):
        t = clip.seconds * i / count
        a = radians(UP * max(0, way.at(t)[0]))
        b = asin(.762 * sin(a))
        move = 3.2 * cos(a) + 4.2 * cos(b) - 7.4, 0, 0
        bolt.append((t, move, (0, 0, 0)))
        front.append((t, move, (0, degrees(b), 0)))
        rear.append((t, (0, 0, 0), (0, -degrees(a), 0)))
    return clip.part("bolt", *bolt).part("link_front", *front).part("link_rear", *rear)


def clips():
    hold, fire, last, reload, empty, up = pistol(1.8, 2.45, 1.15, -2.6, .9, foot=(-3.6, 1.7, -6.6), slope=.42)
    for clip, stays in ((fire, False), (last, True)):
        toggle(clip, (0, 0, "go"), (.035, 1), *([] if stays else [(.05, 1), (.1, 0, "hit")]))
    s, shut = 1.15, 1.76
    toggle(empty, (0, 1), (s + .47, 1), (s + .55, 1.1), (shut - .04, 1.1, "go"), (shut, 0, "hit"))
    # The free hand tugs the toggle to let it go.
    knob = "gun", Tip(-2.1, 2.1, 10.7, "bolt"), (.72, -.55, -.42), (-.35, -.62, -.7)
    tug = "gun", Tip(-2.9, 2.1, 10.9, "bolt"), *knob[2:]
    near = "gun", Tip(-4.5, 7, 12.5, "bolt"), *knob[2:]
    empty.palms["l"] = [k for k in empty.palms["l"] if k[0] < s + .1] + [
        (s + .13, "gun", (-1, 6.5, -7), (.8, -.55, .2), (.1, -.7, .7)), (s + .33, *near), (s + .45, *knob), (s + .48, *knob),
        (shut - .05, *tug), (shut + .06, *near), (s + 1.02, "hold")]
    empty.shapes["l"] = [k for k in empty.shapes["l"] if k[0] < s + .1] + [
        (s + .15, "open"), (s + .35, "open"), (s + .45, "bolt"), (shut - .05, "bolt"), (shut + .05, "open"), (s + .85, "open"), (s + 1.02, "hold")]
    empty.jolts = [j for j in empty.jolts if j[0] < s + .1]
    empty.jolt(shut, (.7, 0, -.2), (0, 2, 0)).events.pop("slide closes")
    empty.event("toggle closes", shut)
    empty.gun((0, (0, 0, 0), (0, 0, 0)), (.12, (-.5, .6, 1), (6, -3, 2)), (.27, (1, 6, 10), (42, -33, 20)), (.33, (1, 6, 10.5), (44, -36, 20)),
              (.65, (.6, 6.4, 9.8), (49, -32, 21)), (s - .09, (.8, 6.4, 9), (50, -31, 21)), (s + .05, (1.2, 6, 11), (47, -36, 20)),
              (s + .28, (.8, 4, 5.5), (14, -14, 10)), (s + .47, (1, 3.6, 4.6), (4, -8, 7)), (shut, (0, 3.5, 4.8), (4, -10, 7)),
              (shut + .1, (1, 3.2, 4.2), (4, -6, 6)), (s + 1.1, (0, .2, -.4), (-.6, 1.2, -.2)), (2.45, (0, 0, 0), (0, 0, 0)))
    return tune([hold, fire, last, reload, empty, up], TEMPO)

"""M1911, .45: a round boom with a loose all-steel slide."""

from .recipe import Part, Shot

NAME = "Dove"
CADENCE = .1
TAIL = "Pistol"
SHOT = Shot(
    near=("A_41", "A_42"), body=("A_33", "A_35", "A_36"), far=("A_39", "A_40"), dry=("A_19",),
    parts=(Part(.024, "A_12", .9, .0), Part(.07, "A_15", 1.2, .0)),
    pitch=-1., seconds=.29, density=.58, tone=((130.0, 1.0), (300.0, 5.0), (800.0, 1.0), (2000.0, -4.0), (6000.0, -1.0)),
    thump=(160.0, 72.0, .2, .036), action=.3, stock=210.0, level=.52,
    loud=-27.8,
)

"""Dragunov, 7.62x54R: a long lashing crack over a thin stock."""

from .recipe import Part, Shot

NAME = "Buzzard"
CADENCE = .26
TAIL = "Rifle"
SHOT = Shot(
    near=("M_19", "M_21"), body=("M_24", "M_20", "M_22"), far=("M_23", "M_25"), dry=("M_10",),
    parts=(Part(.026, "C_12", .8, -2.0), Part(.078, "C_13", .9, -2.0)),
    pitch=.5, seconds=.48, density=.6, crack=5.0,
    tone=((110.0, .0), (500.0, 1.0), (1400.0, 3.0), (3500.0, 4.0), (8000.0, 2.0)),
    thump=(140.0, 52.0, .24, .06), rasp=(60.0, .25), action=.18,
    loud=-24.5,
)

"""Mosin M38 carbine, 7.62x54R from a short barrel: the harshest and most ragged rifle."""

from .recipe import Shot

NAME = "Plover"
CADENCE = 1.08
TAIL = "Rifle"
SHOT = Shot(
    near=("M_19", "M_21"), body=("M_24", "M_26", "M_20"), far=("M_23", "M_25"), dry=("M_10",),
    pitch=.8, seconds=.58, density=.66, body_gain=1.1, crack=6.0,
    tone=((90.0, 1.0), (300.0, 1.0), (1100.0, 3.0), (2600.0, 5.0), (6000.0, 3.0)),
    thump=(165.0, 52.0, .30, .06), rasp=(95.0, .25), stock=165.0, level=.57,
    loud=-22.5,
)

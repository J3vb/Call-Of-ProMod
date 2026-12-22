"""MP40, 9x19 from an open bolt: a hollow, unhurried tok with a telescoping spring tube."""

from .recipe import Part, Shot

NAME = "Sparrow"
CADENCE = .12
TAIL = "Smg"
SHOT = Shot(
    near=("G_25", "G_31"), body=("G_26", "G_32"), far=("G_13", "G_19"), dry=("G_3",),
    parts=(Part(.003, "G_2", .8, -1.0), Part(.060, "G_10", 1.0, -1.0)),
    pitch=-2.0, seconds=.27, density=.56, body_gain=.9,
    tone=((120.0, 1.0), (280.0, 2.0), (620.0, 7.0), (1400.0, 1.0), (4000.0, -4.0)),
    thump=(175.0, 70.0, .24, .035), action=.24, stock=180.0,
    loud=-28.0,
)

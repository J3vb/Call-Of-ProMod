"""M16A4, 5.56 from a long barrel: tighter and deeper than the Kestrel, three quick cracks."""

from .recipe import Part, Shot

NAME = "Heron"
CADENCE = .065
TAIL = "Carbine"
SHOT = Shot(
    near=("D_32", "D_31"), body=("D_24", "D_29"), far=("D_26", "D_25"), dry=("D_16",),
    parts=(Part(.02, "D_6", .5, .0), Part(.048, "D_12", .8, -1.0)),
    pitch=-2.0, seconds=.24, density=.5, crack=4.5,
    tone=((150.0, 1.0), (700.0, 2.0), (1500.0, -1.0), (4000.0, 2.0)), thump=(185.0, 74.0, .2, .03),
    loud=-27.0,
)

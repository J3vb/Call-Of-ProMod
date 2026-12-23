"""M60, 7.62 NATO from a belt: slow, deep hammering."""

from .recipe import Part, Shot

NAME = "Cormorant"
CADENCE = .108
TAIL = "Heavy"
SHOT = Shot(
    near=("B_23", "B_24"), body=("B_18", "B_16"), far=("B_22", "B_21"), dry=("U_9",),
    parts=(Part(.004, "U_4", .9, -5.0), Part(.06, "U_2", 1.2, -5.0), Part(.085, "A_25", .5, 3.0)),
    dry_pitch=-5.0, pitch=-2.5, seconds=.38, density=.66, body_gain=1.1,
    tone=((90.0, 5.0), (220.0, 6.0), (700.0, 4.0), (2000.0, -2.0), (6000.0, -6.0)),
    thump=(125.0, 46.0, .4, .056), action=.28, stock=140.0, level=.56,
    rasp=(50.0, .25),
    loud=-24.5,
)

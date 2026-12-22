"""M40A3, 7.62 NATO bolt rifle: one deep closed report, nothing moves."""

from .recipe import Shot

NAME = "Merlin"
CADENCE = 1.05
TAIL = "Rifle"
SHOT = Shot(
    near=("W_27", "W_29"), body=("W_22", "W_26", "W_28"), far=("W_23", "W_25"), dry=("W_13",),
    seconds=.6, density=.6, crack=3.0,
    tone=((90.0, 3.0), (250.0, 3.0), (700.0, .0), (2000.0, .0), (6000.0, 2.0)),
    thump=(125.0, 42.0, .36, .085), stock=140.0,
    loud=-24.0,
)

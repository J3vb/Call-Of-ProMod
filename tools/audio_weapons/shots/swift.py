"""MP5, 9 mm from a closed roller bolt: short, dry and tidy."""

from .recipe import Part, Shot

NAME = "Swift"
CADENCE = .075
TAIL = "Smg"
SHOT = Shot(
    near=("X_39", "X_41"), body=("X_30", "G_20"), far=("G_13", "X_31"), dry=("G_3",),
    parts=(Part(.016, "X_15", .55, -1.0), Part(.046, "X_9", .8, -2.0)),
    pitch=-3.0, seconds=.21, density=.48,
    tone=((160.0, 1.0), (450.0, 3.0), (1000.0, 2.0), (2500.0, -3.0), (7000.0, -3.0)),
    thump=(190.0, 86.0, .2, .026), level=.5,
    loud=-28.8,
)

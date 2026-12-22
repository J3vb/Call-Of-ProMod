"""Sten, 9x19 from a short barrel: tinny and rattling, brighter than the Sparrow."""

from .recipe import Part, Shot

NAME = "Starling"
CADENCE = .11
TAIL = "Smg"
SHOT = Shot(
    near=("G_31", "G_25"), body=("G_14", "G_20"), far=("G_19", "G_13"), dry=("G_3",),
    parts=(Part(.003, "G_10", .9, 4.0), Part(.028, "G_9", .5, 5.0), Part(.056, "G_2", 1.1, 4.0)),
    dry_pitch=4.0, pitch=2.5, seconds=.24, density=.56,
    tone=((120.0, -4.0), (350.0, -1.0), (1100.0, 4.0), (2400.0, 5.0), (6000.0, 1.0)),
    thump=(210.0, 85.0, .14, .028), action=.32, stock=200.0, level=.54,
    loud=-28.2,
)

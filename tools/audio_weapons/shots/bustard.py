"""BAR, .30-06 from an open bolt: the heaviest pounding, blunt, with a big bolt."""

from .recipe import Part, Shot

NAME = "Bustard"
CADENCE = .11
TAIL = "Heavy"
SHOT = Shot(
    near=("B_24", "B_23"), body=("B_17", "B_15", "E_23"), far=("B_21", "B_22"), dry=("G_3",),
    parts=(Part(.003, "W_11", 1.0, -6.0), Part(.050, "W_8", 1.0, -6.0)),
    dry_pitch=-6.0, pitch=-1.5, seconds=.32, density=.62, body_gain=1.15, crack=2.0,
    tone=((80.0, 5.0), (180.0, 5.0), (500.0, 3.0), (1500.0, 3.0), (5000.0, 1.0)),
    thump=(130.0, 44.0, .38, .05), action=.26, stock=130.0, level=.55,
    loud=-23.8,
)

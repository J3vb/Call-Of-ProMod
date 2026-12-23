"""P90, 5.7 mm: a thin whip crack inside a plastic shell."""

from .recipe import Part, Shot

NAME = "Petrel"
CADENCE = .067
TAIL = "Smg"
SHOT = Shot(
    near=("T_25", "T_27"), body=("T_16", "T_24", "T_26"), far=("T_17", "T_19"), dry=("T_7",),
    parts=(Part(.014, "Q_10", .7, 1.0), Part(.042, "Q_7", .7, .0)),
    dry_pitch=4.0, pitch=5.0, far_pitch=3.0, seconds=.2, density=.5, crack=6.0,
    tone=((150.0, -3.0), (350.0, 2.0), (800.0, -4.0), (2600.0, 3.0), (7000.0, 6.0)),
    thump=(240.0, 105.0, .12, .022), level=.5,
    loud=-30.0,
)

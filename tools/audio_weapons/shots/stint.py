"""TT-30, 7.62x25 from a pistol: the hardest and brightest crack of the sidearms."""

from .recipe import Part, Shot

NAME = "Stint"
CADENCE = .135
TAIL = "Pistol"
SHOT = Shot(
    near=("P_24", "P_30"), body=("X_38", "X_40"), far=("P_12", "X_33"), dry=("F_23",),
    parts=(Part(.020, "A_12", .7, 3.0), Part(.058, "A_15", 1.0, 3.0)),
    dry_pitch=-1.0, pitch=2.5, seconds=.28, density=.54, body_gain=.8, crack=7.0,
    tone=((120.0, .0), (400.0, .0), (1200.0, 2.0), (3500.0, 6.0), (8000.0, 4.0)),
    thump=(205.0, 78.0, .20, .034), stock=195.0, level=.56,
    loud=-26.8,
)

"""AKS-74U, 5.45 from a stub of a barrel with a booster: a ragged slap and rattling steel."""

from .recipe import Part, Shot

NAME = "Shrike"
CADENCE = .068
TAIL = "Carbine"
SHOT = Shot(
    near=("C_28", "C_25"), body=("C_39", "C_42"), far=("C_23", "C_17"), dry=("C_7",),
    parts=(Part(.018, "C_12", .8, 3.0), Part(.05, "C_13", 1.0, 2.0)),
    dry_pitch=2.0, pitch=4.0, far_pitch=2.0, seconds=.27, density=.66, body_gain=1.05, crack=2.0,
    tone=((160.0, -2.0), (700.0, 1.0), (1600.0, 5.0), (3200.0, 3.0), (8000.0, .0)),
    thump=(230.0, 88.0, .13, .03), rasp=(140.0, .5), action=.24,
    loud=-26.5,
)

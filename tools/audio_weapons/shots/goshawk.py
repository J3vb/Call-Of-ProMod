"""Gewehr 43, 7.92x57: the low end of the Alder, with locking flaps and a bolt that snap after it."""

from .recipe import Part, Shot

NAME = "Goshawk"
CADENCE = .18
TAIL = "Rifle"
SHOT = Shot(
    near=("W_29", "W_27"), body=("E_20", "W_28", "E_16"), far=("W_25", "E_17"), dry=("U_6",),
    parts=(Part(.022, "W_8", .9, 2.0), Part(.080, "U_4", 1.2, 1.0)),
    dry_pitch=1.0, pitch=-.8, seconds=.46, density=.62, body_gain=.95, crack=3.0,
    tone=((90.0, 3.0), (260.0, 2.0), (600.0, 4.0), (1500.0, 1.0), (5000.0, -1.0)),
    thump=(145.0, 47.0, .34, .055), action=.24, stock=150.0,
    loud=-23.8,
)

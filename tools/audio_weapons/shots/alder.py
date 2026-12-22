"""Karabiner 98k, 7.92x57 from a long barrel: a deep, hard boom and nothing that moves."""

from .recipe import Shot

NAME = "Alder"
CADENCE = 1.033
TAIL = "Rifle"
SHOT = Shot(
    near=("W_27", "W_29"), body=("W_22", "W_24", "W_26"), far=("W_23", "W_25"), dry=("E_9",),
    dry_pitch=-2.0, pitch=-2.5, seconds=.62, density=.60, body_gain=1.0, crack=3.0,
    tone=((80.0, 3.0), (220.0, 3.0), (700.0, 1.0), (1800.0, -1.0), (5000.0, 1.0)),
    thump=(135.0, 44.0, .38, .075), stock=140.0, level=.56,
    loud=-22.8,
)

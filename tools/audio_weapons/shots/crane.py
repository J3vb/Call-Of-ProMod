"""Bren, .303 through a cone at the muzzle: rounder and hollower than the Bustard, an easy rhythm."""

from .recipe import Part, Shot

NAME = "Crane"
CADENCE = .12
TAIL = "Heavy"
SHOT = Shot(
    near=("L_21", "L_23"), body=("L_20", "L_16", "L_22"), far=("L_17", "L_19"), dry=("G_3",),
    parts=(Part(.004, "K_1", .9, -3.0), Part(.058, "K_0", 1.0, -3.0)),
    dry_pitch=-4.0, pitch=-2.0, seconds=.40, density=.62, body_gain=1.05,
    tone=((100.0, 3.0), (260.0, 2.0), (520.0, 7.0), (1200.0, .0), (4000.0, -3.0)),
    thump=(140.0, 50.0, .34, .055), fronts=((.0070, .35),), action=.24, stock=145.0,
    loud=-24.6,
)

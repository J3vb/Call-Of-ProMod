"""Skorpion, .32: a small sharp snap and a light bolt that chatters."""

from .recipe import Part, Shot

NAME = "Twite"
CADENCE = .07
TAIL = "Smg"
SHOT = Shot(
    near=("F_46", "F_47"), body=("F_40", "F_44", "F_45"), far=("F_42", "F_43"), dry=("F_23",),
    parts=(Part(.012, "R_10", .9, 2.0), Part(.038, "R_16", 1.0, 2.0)),
    dry_pitch=3.0, pitch=4.0, seconds=.17, density=.46, crack=4.0,
    tone=((150.0, -4.0), (500.0, -1.0), (2000.0, 3.0), (5000.0, 5.0)), thump=(260.0, 120.0, .1, .018),
    action=.26, level=.47,
    loud=-31.0,
)

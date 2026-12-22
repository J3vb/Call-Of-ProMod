"""Winchester trench gun, 12 gauge: a wide, ragged boom without a sharp crack."""

from .recipe import Shot

NAME = "Gannet"
CADENCE = .86
TAIL = "Shotgun"
SHOT = Shot(
    near=("K_20", "K_22"), body=("K_19", "K_21", "K_15"), far=("K_16", "K_18"), dry=("K_7",),
    pitch=-2.0, seconds=.62, density=.68, body_gain=1.2,
    tone=((70.0, 5.0), (180.0, 4.0), (500.0, 3.0), (1500.0, .0), (5000.0, -3.0)),
    thump=(120.0, 40.0, .46, .085), rasp=(55.0, .3), stock=125.0, level=.57,
    loud=-22.5,
)

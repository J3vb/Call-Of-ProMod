"""Springfield M1903, .30-06: tight and crisp, the highest crack of the bolt rifles."""

from .recipe import Shot

NAME = "Lapwing"
CADENCE = 1.04
TAIL = "Rifle"
SHOT = Shot(
    near=("B_23", "B_24", "B_16"), body=("B_15", "B_16", "B_18"), far=("B_21", "B_22"), dry=("B_9",),
    dry_pitch=1.5, pitch=1.2, seconds=.56, density=.50, body_gain=.75, crack=7.0,
    tone=((90.0, 1.0), (250.0, -1.0), (800.0, 1.0), (3000.0, 4.0), (8000.0, 3.0)),
    thump=(150.0, 50.0, .22, .055), stock=155.0,
    loud=-24.0,
)

"""M9, 9 mm pistol: a clean snap and an open slide."""

from .recipe import Part, Shot

NAME = "Wren"
CADENCE = .1
TAIL = "Pistol"
SHOT = Shot(
    near=("X_39", "X_41"), body=("X_30", "X_38", "X_40"), far=("X_31", "X_33"), dry=("X_19", "X_18"),
    parts=(Part(.02, "X_12", .7, .0), Part(.062, "X_15", 1.0, .0)),
    seconds=.24, density=.5, crack=3.0, tone=((150.0, -1.0), (500.0, .0), (1500.0, 2.0), (5000.0, 3.0)),
    thump=(200.0, 90.0, .15, .026), action=.22, stock=240.0, level=.5,
    loud=-29.0,
)

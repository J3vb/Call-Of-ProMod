"""USP .45: a dull heavy push, damped by the plastic frame."""

from .recipe import Part, Shot

NAME = "Martin"
CADENCE = .1
TAIL = "Pistol"
SHOT = Shot(
    near=("A_42", "A_41"), body=("A_35", "A_33"), far=("A_40", "A_39"), dry=("X_18",),
    parts=(Part(.022, "X_13", .7, -3.0), Part(.066, "X_16", .9, -3.0)),
    dry_pitch=-2.0, pitch=-2.5, seconds=.27, density=.56,
    tone=((130.0, 3.0), (350.0, 4.0), (900.0, -1.0), (3000.0, -3.0), (8000.0, -4.0)),
    thump=(150.0, 66.0, .27, .036), stock=200.0, level=.51,
    loud=-28.5,
)

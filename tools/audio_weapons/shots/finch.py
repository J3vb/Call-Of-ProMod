"""Luger P08, 9x19: a sharp, dry snap and the quick click of the toggle."""

from .recipe import Part, Shot

NAME = "Finch"
CADENCE = .14
TAIL = "Pistol"
SHOT = Shot(
    near=("F_46", "F_47", "F_40"), body=("F_44", "F_45", "F_41"), far=("F_42", "F_43"), dry=("F_23",),
    parts=(Part(.018, "F_12", .7, 5.0), Part(.050, "F_15", .9, 5.0)),
    dry_pitch=2.0, pitch=-.5, seconds=.25, density=.48, body_gain=.7, crack=4.0,
    tone=((130.0, -1.0), (400.0, 1.0), (1300.0, 4.0), (3000.0, 3.0), (7000.0, 1.0)),
    thump=(200.0, 80.0, .12, .026), action=.20, stock=205.0,
    loud=-28.2,
)

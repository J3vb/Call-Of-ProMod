"""Mini-Uzi, 9 mm: a very fast heavy bolt slamming in a steel box."""

from .recipe import Part, Shot

NAME = "Dipper"
CADENCE = .063
TAIL = "Smg"
SHOT = Shot(
    near=("G_25", "G_31"), body=("G_14", "G_20", "G_26"), far=("G_13", "G_19"), dry=("G_3",),
    parts=(Part(.004, "G_3", 1.0, -2.0), Part(.04, "U_2", 1.1, 1.0)),
    pitch=1.0, seconds=.2, density=.62,
    tone=((160.0, .0), (500.0, .0), (1300.0, 4.0), (3000.0, 4.0), (7000.0, 2.0)),
    thump=(200.0, 92.0, .17, .024), action=.34, rasp=(180.0, .25), level=.51,
    loud=-28.5,
)

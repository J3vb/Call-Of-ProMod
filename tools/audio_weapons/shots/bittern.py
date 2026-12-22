"""PPSh-41, 7.62x25 at nine hundred a minute: a bright, angry buzz of very short shots."""

from .recipe import Part, Shot

NAME = "Bittern"
CADENCE = .067
TAIL = "Smg"
SHOT = Shot(
    near=("P_24", "P_30"), body=("P_25", "P_31"), far=("P_12", "P_14"), dry=("P_1",),
    parts=(Part(.002, "P_8", .7, 2.0), Part(.034, "P_0", .9, 2.0)),
    pitch=.5, seconds=.20, density=.50, body_gain=.75, crack=4.0,
    tone=((130.0, -2.0), (350.0, .0), (1000.0, 2.0), (2800.0, 5.0), (7000.0, 3.0)),
    thump=(215.0, 88.0, .15, .024), action=.20, stock=200.0,
    loud=-28.2,
)

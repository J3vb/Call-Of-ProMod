"""MP44, 7.92x33: a thick thud between a submachine gun and a rifle, in a loose sheet metal shell."""

from .recipe import Part, Shot

NAME = "Raven"
CADENCE = .1
TAIL = "Carbine"
SHOT = Shot(
    near=("U_14", "U_12"), body=("U_15", "U_13", "L_20"), far=("U_18", "U_16"), dry=("G_3",),
    parts=(Part(.020, "G_2", .8, -2.0), Part(.066, "G_10", 1.1, -3.0)),
    dry_pitch=-3.0, pitch=-2.5, seconds=.35, density=.64, body_gain=1.05,
    tone=((110.0, 4.0), (260.0, 5.0), (650.0, 2.0), (1800.0, -4.0), (6000.0, -7.0)),
    thump=(145.0, 52.0, .34, .05), action=.25, stock=155.0,
    loud=-25.5,
)

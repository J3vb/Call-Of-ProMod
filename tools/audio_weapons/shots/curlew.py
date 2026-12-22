"""SVT-40, 7.62x54R through a muzzle brake: two fronts close together and a raspy blast."""

from .recipe import Part, Shot

NAME = "Curlew"
CADENCE = .17
TAIL = "Rifle"
SHOT = Shot(
    near=("M_21", "M_19"), body=("M_22", "M_24", "M_20"), far=("M_25", "M_23"), dry=("M_10",),
    parts=(Part(.028, "U_3", .7, 1.0), Part(.084, "U_4", 1.0, .0)),
    dry_pitch=2.0, pitch=2.0, seconds=.44, density=.62, body_gain=.9, crack=4.0,
    tone=((90.0, -1.0), (300.0, .0), (900.0, 3.0), (2000.0, 4.0), (6000.0, 2.0)),
    thump=(160.0, 56.0, .24, .05), fronts=((.0042, .65),), rasp=(120.0, .35), action=.20, stock=165.0,
    loud=-23.8,
)

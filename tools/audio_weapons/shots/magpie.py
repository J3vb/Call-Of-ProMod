"""M1 Garand, .30-06: a full boom, then the long operating rod slams home. The clip rings on its own."""

from .recipe import Part, Shot

NAME = "Magpie"
CADENCE = .17
TAIL = "Rifle"
SHOT = Shot(
    near=("E_22", "E_25"), body=("E_16", "E_18", "E_20"), far=("E_17", "E_19"), dry=("U_6",),
    parts=(Part(.030, "U_1", .8, -2.0), Part(.092, "U_2", 1.2, -2.0)),
    dry_pitch=-1.0, pitch=-1.8, seconds=.50, density=.62, body_gain=1.1, crack=4.0,
    tone=((90.0, 3.0), (240.0, 3.0), (800.0, 1.0), (2400.0, 1.0), (7000.0, 1.0)),
    thump=(140.0, 48.0, .34, .06), action=.26, stock=150.0, level=.56,
    loud=-23.5,
)

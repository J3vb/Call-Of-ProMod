"""M14, 7.62 NATO in a wooden stock: a full open boom."""

from .recipe import Part, Shot

NAME = "Jay"
CADENCE = .1
TAIL = "Rifle"
SHOT = Shot(
    near=("E_22", "E_25"), body=("E_20", "E_16"), far=("E_17", "E_19"), dry=("U_6",),
    parts=(Part(.026, "U_5", .9, .0), Part(.076, "U_2", 1.0, .0)),
    dry_pitch=-1.0, pitch=.5, seconds=.46, density=.6,
    tone=((120.0, 3.0), (350.0, 4.0), (800.0, -3.0), (2000.0, -2.0), (6000.0, 4.0)),
    thump=(135.0, 50.0, .3, .06), action=.18,
    loud=-25.0,
)

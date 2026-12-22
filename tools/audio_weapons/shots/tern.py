"""M1 carbine, .30 Carbine: a light, snappy pop with little below it."""

from .recipe import Part, Shot

NAME = "Tern"
CADENCE = .14
TAIL = "Carbine"
SHOT = Shot(
    near=("U_12", "U_14"), body=("U_13", "U_15"), far=("U_16", "U_18"), dry=("U_6",),
    parts=(Part(.020, "U_3", .6, 4.0), Part(.062, "U_4", .9, 4.0)),
    dry_pitch=3.0, pitch=3.5, far_pitch=2.5, seconds=.26, density=.46, body_gain=.65, crack=3.0,
    tone=((120.0, -4.0), (300.0, -2.0), (900.0, 3.0), (2200.0, 3.0), (7000.0, 1.0)),
    thump=(210.0, 82.0, .14, .03), stock=200.0, level=.53,
    loud=-28.0,
)

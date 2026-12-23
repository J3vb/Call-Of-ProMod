"""G3, 7.62 NATO: a flat hard slam with a clank of rollers."""

from .recipe import Part, Shot

NAME = "Egret"
CADENCE = .1
TAIL = "Rifle"
SHOT = Shot(
    near=("B_24", "B_23"), body=("B_17", "B_15"), far=("B_21", "B_22"), dry=("U_6",),
    parts=(Part(.022, "U_3", 1.0, -2.0), Part(.068, "U_4", 1.2, -2.0)),
    pitch=1.5, seconds=.36, density=.6, crack=2.0,
    tone=((120.0, 1.0), (400.0, -1.0), (1100.0, 4.0), (2500.0, 3.0), (7000.0, .0)),
    thump=(145.0, 56.0, .26, .05), action=.26,
    loud=-25.0,
)

"""AK-47, 7.62x39: a round wooden bark with loose, heavy steel."""

from .recipe import Part, Shot

NAME = "Falcon"
CADENCE = .085
TAIL = "Carbine"
SHOT = Shot(
    near=("C_25", "C_28"), body=("C_31", "C_39", "C_42"), far=("C_17", "C_24", "C_23"), dry=("C_7",),
    parts=(Part(.024, "C_0", .7, .0), Part(.07, "C_1", 1.0, -1.0)),
    pitch=-1.0, seconds=.33, density=.6,
    tone=((130.0, 2.0), (420.0, 4.0), (900.0, 1.0), (3000.0, -2.0), (8000.0, -2.0)),
    thump=(150.0, 56.0, .28, .05), action=.22,
    loud=-25.8,
)

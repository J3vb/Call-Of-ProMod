"""Thompson, .45 ACP below the speed of sound: deep and round, no crack, a solid steel bolt."""

from .recipe import Part, Shot

NAME = "Rook"
CADENCE = .086
TAIL = "Smg"
SHOT = Shot(
    near=("A_42", "A_41", "A_34"), body=("A_35", "A_36", "A_33"), far=("A_40", "A_39"), dry=("A_19",),
    parts=(Part(.003, "A_15", .8, -5.0), Part(.046, "A_12", 1.0, -4.0)),
    dry_pitch=-4.0, pitch=-2.0, seconds=.30, density=.64, body_gain=1.1,
    tone=((110.0, 5.0), (260.0, 6.0), (600.0, 2.0), (1800.0, -5.0), (6000.0, -7.0)),
    thump=(150.0, 58.0, .30, .04), action=.22, stock=160.0,
    loud=-26.8,
)

"""M3 grease gun, .45 ACP: a dull thump and a slow, heavy clunk in a pressed steel tube."""

from .recipe import Part, Shot

NAME = "Pipit"
CADENCE = .13
TAIL = "Smg"
SHOT = Shot(
    near=("A_41", "A_42", "A_33"), body=("A_34", "A_36"), far=("A_39", "A_40"), dry=("G_3",),
    parts=(Part(.004, "G_2", 1.2, -6.0), Part(.078, "K_1", 1.4, -5.0)),
    dry_pitch=-7.0, pitch=-4.0, seconds=.30, density=.52, body_gain=.9,
    tone=((110.0, 4.0), (240.0, 3.0), (450.0, 5.0), (1200.0, -4.0), (4000.0, -9.0)),
    thump=(130.0, 52.0, .28, .04), action=.34, stock=145.0, level=.54,
    loud=-28.0,
)

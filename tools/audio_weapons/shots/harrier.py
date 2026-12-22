"""Desert Eagle, .50: a rifle blast in the hand and a slide like a door."""

from .recipe import Part, Shot

NAME = "Harrier"
CADENCE = .1
TAIL = "Rifle"
SHOT = Shot(
    near=("I_20", "I_22"), body=("A_36", "I_21", "I_19"), far=("I_16", "I_18"), dry=("A_19",),
    parts=(Part(.03, "A_13", 1.1, -5.0), Part(.092, "A_16", 1.4, -5.0)),
    dry_pitch=-4.0, pitch=1.0, seconds=.35, density=.66, body_gain=1.1, crack=3.0,
    tone=((120.0, 2.0), (300.0, -1.0), (700.0, -2.0), (2000.0, 5.0), (6000.0, 5.0)),
    thump=(135.0, 48.0, .36, .062), action=.26, stock=150.0, level=.56,
    loud=-24.0,
)

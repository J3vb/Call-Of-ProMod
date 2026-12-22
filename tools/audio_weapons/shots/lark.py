"""Lee-Enfield No. 4, .303: drier and lighter than the Alder, with a clear crack."""

from .recipe import Shot

NAME = "Lark"
CADENCE = .9
TAIL = "Rifle"
SHOT = Shot(
    near=("I_20", "I_22"), body=("I_15", "I_17", "I_19"), far=("I_16", "I_18"), dry=("B_9",),
    pitch=.8, seconds=.44, density=.50, body_gain=.7, crack=6.0,
    tone=((100.0, -3.0), (350.0, 1.0), (900.0, 5.0), (2500.0, 4.0), (7000.0, 2.0)),
    thump=(165.0, 60.0, .18, .045), stock=160.0,
    loud=-24.8,
)

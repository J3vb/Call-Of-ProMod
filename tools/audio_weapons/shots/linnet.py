"""R700, a lighter barrel than the Merlin: sharper and higher, with a snap at the end."""

from .recipe import Shot

NAME = "Linnet"
CADENCE = 1.05
TAIL = "Rifle"
SHOT = Shot(
    near=("T_27", "T_25"), body=("W_28", "W_22"), far=("W_25", "W_23"), dry=("T_7",),
    pitch=1.0, seconds=.54, density=.52, crack=6.0,
    tone=((100.0, .0), (400.0, -2.0), (1200.0, 2.0), (3000.0, 4.0), (9000.0, 4.0)),
    thump=(150.0, 50.0, .26, .065), fronts=((.011, .35),), stock=160.0,
    loud=-25.0,
)

"""M4 carbine, 5.56 from a short barrel: a hard bright crack, then the ring of the buffer spring."""

from .recipe import Part, Shot

NAME = "Kestrel"
CADENCE = .07
TAIL = "Carbine"
SHOT = Shot(
    near=("D_31", "D_32"), body=("D_23", "D_27", "D_29"), far=("D_25", "D_26"), dry=("D_16",),
    parts=(Part(.018, "D_9", .55, 2.0), Part(.058, "D_11", .9, 1.0)),
    seconds=.28, crack=3.0, tone=((200.0, .0), (600.0, -1.0), (1800.0, 2.0), (5000.0, 3.0)),
    thump=(170.0, 68.0, .17, .035),
    loud=-27.0,
)

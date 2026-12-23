"""M249, 5.56 from a belt: quick and gritty, links and brass all through it."""

from .recipe import Part, Shot

NAME = "Grouse"
CADENCE = .07
TAIL = "Carbine"
SHOT = Shot(
    near=("D_32", "D_31"), body=("D_29", "D_23"), far=("D_26", "D_25"), dry=("G_3",),
    parts=(Part(.003, "D_13", .8, -4.0), Part(.034, "D_15", .9, -3.0), Part(.055, "A_24", .5, 5.0)),
    dry_pitch=-3.0, pitch=-3.5, seconds=.27, density=.66, body_gain=1.2,
    tone=((120.0, 2.0), (350.0, 3.0), (900.0, -2.0), (2400.0, 3.0), (6000.0, 1.0)),
    thump=(150.0, 60.0, .27, .036), action=.3, rasp=(75.0, .3),
    loud=-26.5,
)

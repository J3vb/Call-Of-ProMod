"""M21, the Jay with a heavy match barrel: longer, calmer, cleaner."""

from .recipe import Part, Shot

NAME = "Siskin"
CADENCE = .28
TAIL = "Rifle"
SHOT = Shot(
    near=("E_25", "E_22"), body=("E_23", "E_18"), far=("E_19", "E_17"), dry=("U_6",),
    parts=(Part(.028, "U_5", .7, -1.0), Part(.082, "U_2", .8, -1.0)),
    dry_pitch=1.0, pitch=-1.5, seconds=.52, density=.56, crack=4.0,
    tone=((100.0, 3.0), (300.0, 1.0), (900.0, -2.0), (3000.0, 2.0), (8000.0, 3.0)),
    thump=(120.0, 45.0, .32, .075), action=.13,
    loud=-24.5,
)

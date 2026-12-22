"""RPD, 7.62x39 from a long barrel: a steady hollow knock with a sliding belt."""

from .recipe import Part, Shot

NAME = "Ptarmigan"
CADENCE = .085
TAIL = "Carbine"
SHOT = Shot(
    near=("U_12", "U_14"), body=("U_13", "U_15"), far=("U_16", "U_18"), dry=("U_6",),
    parts=(Part(.004, "C_14", .9, -4.0), Part(.048, "P_5", 1.0, -3.0)),
    dry_pitch=-3.0, pitch=-2.0, seconds=.31, density=.58,
    tone=((110.0, 2.0), (260.0, 5.0), (600.0, 1.0), (1500.0, -3.0), (5000.0, .0)),
    thump=(140.0, 54.0, .3, .044), action=.26,
    loud=-26.0,
)

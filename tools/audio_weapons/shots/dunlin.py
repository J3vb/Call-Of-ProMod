"""PPS-42, 7.62x25: the crack of the Bittern in a thin, stamped shell and at an easier pace."""

from .recipe import Part, Shot

NAME = "Dunlin"
CADENCE = .092
TAIL = "Smg"
SHOT = Shot(
    near=("P_30", "P_24"), body=("P_13", "P_31"), far=("P_14", "P_12"), dry=("P_1",),
    parts=(Part(.003, "P_0", .9, 5.0), Part(.048, "P_8", 1.1, 4.0)),
    dry_pitch=3.0, pitch=-1.5, seconds=.25, density=.58, body_gain=.8, crack=2.0,
    tone=((130.0, -2.0), (300.0, 1.0), (800.0, 5.0), (1700.0, 4.0), (5000.0, -1.0)),
    thump=(190.0, 76.0, .18, .030), action=.28, stock=190.0, level=.54,
    loud=-28.0,
)

"""M1014 self-loading shotgun: shorter and harder than the Osprey, with a slamming bolt."""

from .recipe import Part, Shot

NAME = "Nightjar"
CADENCE = .2
TAIL = "Shotgun"
SHOT = Shot(
    near=("N_28", "N_30"), body=("N_23", "N_27", "N_29"), far=("N_24", "N_26"), dry=("N_18",),
    parts=(Part(.03, "N_6", 1.0, .0), Part(.088, "N_7", 1.2, .0)),
    pitch=-.5, seconds=.42, density=.6, crack=3.0,
    tone=((100.0, 2.0), (300.0, 6.0), (800.0, 5.0), (2000.0, 1.0), (5000.0, -4.0), (10000.0, -6.0)),
    thump=(145.0, 54.0, .28, .055), action=.28, stock=150.0,
    rasp=(70.0, .3),
    loud=-24.0,
)

"""W1200 pump gun, 12 gauge: a wide soft boom with a ragged edge."""

from .recipe import Shot

NAME = "Osprey"
CADENCE = .75
TAIL = "Shotgun"
SHOT = Shot(
    near=("O_19", "O_21"), body=("O_14", "O_18", "O_20"), far=("O_15", "O_17"), dry=("O_8",),
    dry_pitch=-1.0, pitch=-2.0, seconds=.6, density=.62,
    tone=((80.0, 5.0), (250.0, 5.0), (600.0, 4.0), (1500.0, -1.0), (4000.0, -6.0), (9000.0, -8.0)),
    thump=(115.0, 42.0, .38, .08), stock=130.0,
    rasp=(45.0, .35),
    loud=-23.5,
)

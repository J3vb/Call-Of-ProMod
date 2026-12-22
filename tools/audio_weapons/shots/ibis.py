"""G36C, 5.56 from a nine inch barrel: much blast, hollow plastic around it."""

from .recipe import Part, Shot

NAME = "Ibis"
CADENCE = .08
TAIL = "Carbine"
SHOT = Shot(
    near=("D_31", "D_32"), body=("D_27", "D_24"), far=("D_25", "D_26"), dry=("D_16",),
    parts=(Part(.022, "Q_5", .7, -3.0), Part(.06, "Q_8", .9, -3.0)),
    dry_pitch=2.0, pitch=1.5, seconds=.29, density=.64, body_gain=1.1,
    tone=((180.0, -1.0), (520.0, 3.0), (1100.0, 4.0), (2200.0, -3.0), (6000.0, 1.0)),
    thump=(210.0, 82.0, .16, .035), rasp=(95.0, .35),
    loud=-26.5,
)

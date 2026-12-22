"""Barrett, .50 BMG: two walls of gas from the brake, a shaking low end and a huge bolt."""

from .recipe import Part, Shot

NAME = "Condor"
CADENCE = .7
TAIL = "Heavy"
SHOT = Shot(
    near=("W_29", "W_27"), body=("O_18", "H_20", "B_18"), far=("B_22", "W_23"), dry=("N_18",),
    parts=(Part(.04, "N_5", 1.2, -6.0), Part(.15, "N_8", 1.4, -6.0)),
    dry_pitch=-5.0, pitch=-5.0, far_pitch=-5.0, seconds=.75, density=.7, body_gain=1.3, crack=5.0,
    tone=((60.0, 5.0), (200.0, 4.0), (600.0, .0), (1800.0, 2.0), (5000.0, 3.0)), thump=(105.0, 33.0, .55, .12),
    fronts=((.0065, .7),), action=.24, stock=105.0, level=.57,
    loud=-20.5,
)

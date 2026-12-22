"""Webley, .455 and slow: a blunt push, a wisp of gas at the cylinder and no slide."""

from .recipe import Shot

NAME = "Puffin"
CADENCE = .22
TAIL = "Pistol"
SHOT = Shot(
    near=("V_25", "V_27", "V_22"), body=("V_24", "V_26", "V_20"), far=("V_21", "V_23"), dry=("V_5", "V_8"),
    dry_pitch=-3.0, pitch=-4.0, seconds=.34, density=.60, body_gain=1.05,
    tone=((100.0, 4.0), (250.0, 6.0), (550.0, 3.0), (1600.0, -4.0), (6000.0, -5.0)),
    thump=(135.0, 54.0, .28, .048), rasp=(70.0, .15), stock=160.0,
    loud=-26.5,
)

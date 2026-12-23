"""Tails shared by guns of about the same power. A gun file names its kind in TAIL."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tail:
    outdoor: tuple[str, ...]
    near: tuple[str, ...]
    seconds: float
    room: float
    size: float  # Metres between the walls of the room.
    level: float
    pitch: float = 0.


TAILS = {
    "Pistol": Tail(("X_38", "X_40"), ("X_39", "X_41"), 1.1, .50, 3.2, .30),
    "Smg": Tail(("G_26", "G_32"), ("G_25", "G_31"), 1.1, .48, 3.2, .30, 1.),
    "Carbine": Tail(("D_27", "D_29"), ("D_31", "D_32"), 1.5, .60, 3.6, .38),
    "Rifle": Tail(("W_26", "W_28"), ("W_27", "W_29"), 1.8, .68, 3.9, .42),
    "Heavy": Tail(("B_17", "B_18"), ("B_23", "B_24"), 2.1, .78, 4.3, .45, -2.),
    "Shotgun": Tail(("O_18", "O_20"), ("O_19", "O_21"), 1.7, .68, 3.9, .42),
}

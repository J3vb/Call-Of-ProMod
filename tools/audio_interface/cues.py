"""The cues of this bank. Standard library only, so CI can check them."""

BAR = 115200  # 2.4 s, four beats at 100 per minute.
BARS = 16

# Family, takes, peak (dBFS) and method.
CUES = [
    ("Navigate", 4, -14, "navigate"),
    ("Select", 3, -12, "select"),
    ("Confirm", 2, -11, "confirm"),
    ("Cancel", 2, -13, "cancel"),
    ("Error", 2, -11, "error"),
    ("Connect", 2, -12, "connect"),
    ("Team", 2, -9, "team"),
    ("Class", 3, -11, "outfit"),
]


def names():
    for action, count, *_ in CUES:
        for take in range(1, count + 1):
            yield f"{action}{take:02d}"

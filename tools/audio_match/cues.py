"""The cues of this bank. Standard library only, so CI can check them."""

# Family and action, takes, peak (dBFS), method and arguments.
# Tones repeat exactly, because a player learns them. Contacts vary per take.
CUES = [
    ("Round.Ready", 1, -13, "ready"),
    ("Round.Countdown", 1, -12, "countdown"),
    ("Round.Start", 1, -7, "start"),
    ("Round.Warning", 1, -14, "warning"),
    ("Round.LastAlive", 1, -9, "last_alive"),
    ("Round.Won", 1, -8, "won"),
    ("Round.Lost", 1, -8, "lost"),
    ("Round.End", 1, -8, "ended"),
    ("Case.Pickup", 3, -11, "pickup"),
    ("Case.Drop", 3, -9, "drop"),
    ("Case.Key", 7, -13, "key"),
    ("Case.Cancel", 1, -13, "cancel"),
    ("Case.Armed", 1, -8, "armed"),
    ("Case.Tick", 1, -11, "tick", 0),
    ("Case.Urgent", 1, -11, "tick", 1),
    ("Case.Critical", 1, -11, "tick", 3),
    ("Case.Defused", 1, -8, "defused"),
    ("Case.Expired", 2, -5, "expired"),
    ("Combat.Hit", 4, -10, "hit"),
    ("Combat.Elimination", 3, -8, "elimination"),
    ("Combat.Damage", 4, -9, "damage"),
    ("Respawn.Ready", 2, -13, "spawn"),
    ("Deathmatch.Start", 1, -8, "solo_start"),
    ("TeamDeathmatch.Start", 1, -8, "team_start"),
    ("Result.Win", 1, -7, "victory"),
    ("Result.Loss", 1, -7, "defeat"),
]


def names():
    for action, count, *_ in CUES:
        for take in range(1, count + 1):
            yield f"{action}{take:02d}"


def spatial(name):
    return name.startswith(("Case.Tick", "Case.Urgent", "Case.Critical"))

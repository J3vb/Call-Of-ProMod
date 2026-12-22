"""The feel of every weapon in one place. 1 is the first version shown to Jeroen on 2026-12-22.

The length of a reload is not here: the weapon table of the game sets it and the game stretches the clip.
"""

RECOIL = 1  # How far a shot throws the weapon.
LIFT = 1  # How far the weapon comes up and turns while the hands reload it or work the bolt.
KNOCK = 1  # The shake when a magazine seats or a bolt slams.
PLACE = (0, 0, 0)  # Moves the resting weapon on the screen: forward, left, up in centimetres. Previews only.


def share(name, t):
    """Weight of the gun movement in a clip at time t."""
    if name.startswith("Fire"):
        return RECOIL
    if name.startswith("Reload"):
        return LIFT
    if name == "Cycle":
        u = min(1, max(0, (t - .12) / .16))
        return RECOIL + (LIFT - RECOIL) * u
    return 1

"""Shots: every gun its own sounds, from free recordings of real guns. See docs/audio/Weapons/Shots.md."""

from functools import lru_cache
from importlib import import_module
from pathlib import Path

# Everything that is not a gun file.
SHARED = {"__init__", "__main__", "engine", "library", "listen", "recipe", "tails"}
TAKES = {"ShotWorld": 5, "ShotLocal": 3, "ShotFar": 3, "Dry": 2}
KINDS = "Pistol", "Smg", "Carbine", "Rifle", "Heavy", "Shotgun"
PLACES = "Outdoor", "Indoor"
TAIL_TAKES = 2


@lru_cache(maxsize=None)
def guns():
    """The gun files by model name. A new file is found by itself."""
    files = sorted(p.stem for p in Path(__file__).parent.glob("*.py") if p.stem not in SHARED)
    found = [import_module(f"{__name__}.{stem}") for stem in files]
    for stem, gun in zip(files, found):
        if gun.NAME.lower() != stem or gun.TAIL not in KINDS:
            raise ValueError(f"{stem}.py: name or tail does not fit")
    return {gun.NAME: gun for gun in found}


def catalog():
    """Name, action and take of every clip, and whether it has a place in the world and two channels."""
    for name in guns():
        for action, count in TAKES.items():
            for take in range(1, count + 1):
                yield name, action, take, action in ("ShotWorld", "ShotFar"), 1
    for kind in KINDS:
        for place in PLACES:
            for take in range(1, TAIL_TAKES + 1):
                # Around the shooter in stereo, and as a point in the world for everybody else.
                yield f"Tail{kind}", place, take, True, 1
                yield f"Tail{kind}", f"{place}Own", take, False, 2

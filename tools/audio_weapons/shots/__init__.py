"""Shots: every gun its own sounds, from free recordings of real guns. See docs/audio/Weapons/Shots.md."""

from functools import lru_cache
from importlib import import_module
import json
from pathlib import Path

# Everything that is not a gun file.
SHARED = {"__init__", "__main__", "engine", "library", "listen", "recipe", "tails", "test_shots", "verify"}
ROOT = Path(__file__).resolve().parents[3]
BANK = ROOT / "ArtSource/Audio/Shots"
TABLE = ROOT / "CallOfProMod/Source/CallOfProMod/Audio/ShotTails.inl"
TAKES = {"World": 5, "Local": 3, "Far": 3, "Dry": 2}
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
                yield name, action, take, action in ("World", "Far"), 1
    for kind in KINDS:
        for place in PLACES:
            for take in range(1, TAIL_TAKES + 1):
                # Around the shooter in stereo, and as a point in the world for everybody else.
                yield f"Tail{kind}", place, take, True, 1
                yield f"Tail{kind}", f"{place}Own", take, False, 2


def entries():
    for name, action, take, spatial, channels in catalog():
        stem = f"{action}{take:02d}"
        yield (name, action, take, channels), {
            "id": f"Shots.{name}.{stem}", "file": f"{name}/{stem}.wav", "spatial": spatial, "loop": False}


def manifest():
    return json.dumps({"cues": [entry for _, entry in entries()]}, indent=2) + "\n"


def tails_table():
    """The kind of tail behind every gun, for the game."""
    rows = [f'{{ TEXT("{name}"), TEXT("{gun.TAIL}") }},' for name, gun in guns().items()]
    return "\n".join(["// Written by python -m tools.audio_weapons.shots build. Change the gun files.", *rows]) + "\n"


def sources():
    """Every recording in the game: where it comes from, its licence and who uses it."""
    from .library import COMMIT, LICENCE, URL, names
    rows = ["Recording,Used by,Licence,Link"]
    for recording, users in sorted(names().items()):
        rows.append(f"{recording},{' '.join(sorted(users))},{LICENCE},{URL}/tree/{COMMIT}")
    return "\n".join(rows) + "\n"

"""Reloads, bolts and drawing: every gun its own sounds, from free recordings. See docs/audio/Weapons/README.md."""

import json
from pathlib import Path

from .modern import GUNS as MODERN
from .older import GUNS as OLDER
from .recipe import Contact, Hit

ROOT = Path(__file__).resolve().parents[3]
BANK = ROOT / "ArtSource/Audio/Weapons"
# Sleeves and gloves, from a library without guns.
CLOTH = BANK / "Recordings"

GUNS = {**MODERN, **OLDER}
# Putting a gun away is only cloth and a sling.
EVERY = {"Common": {"Holster": Contact((Hit("cloth2:0 cloth4:0 cloth1:0", 1., -5., -.03, .15, .3),), -38., .26,
                                       body=0., takes=3)}, **GUNS}


def entries():
    """Name, action and take of every clip with its place in the bank."""
    for name, contacts in EVERY.items():
        for action, contact in contacts.items():
            for take in range(1, contact.takes + 1):
                stem = f"{action}{take:02d}"
                yield (name, action, take), {
                    "id": f"Weapons.{name}.{stem}", "file": f"{name}/{stem}.wav", "spatial": True, "loop": False}


def manifest():
    return json.dumps({"cues": [entry for _, entry in entries()]}, indent=2) + "\n"


def recordings():
    """Every recording that a gun names, with its users."""
    found = {}
    for name, contacts in EVERY.items():
        for contact in contacts.values():
            for hit in contact.hits:
                for recording, _ in hit.list():
                    found.setdefault(recording, set()).add(name)
    return found


def sources():
    from ..shots.library import COMMIT, LICENCE, URL
    rows = ["Recording,Used by,Licence,Link"]
    for recording, users in sorted(recordings().items()):
        link = "https://opengameart.org/content/50-rpg-sound-effects" if recording.startswith("cloth") else f"{URL}/tree/{COMMIT}"
        rows.append(f"{recording},{' '.join(sorted(users))},{LICENCE},{link}")
    return "\n".join(rows) + "\n"

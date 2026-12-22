"""Sanderling. Fulmar with a short barrel, for the carbine. Same housing and clamps, 28 cm long."""

from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import fulmar

HOSTS = dict(kestrel=(21.4, 0, 7))
SIGHT, EYE = fulmar.SIGHT, fulmar.EYE
BONES = {**fulmar.BONES, "muzzle": (23, 0, fulmar.AXIS)}


def build(g):
    fulmar.build(g, ribs=7, end=23)

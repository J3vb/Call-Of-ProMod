"""Alder with its scope. A strip does not fit under it, so the rounds go in one at a time."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from alder import RIFLE
from families import like, scoped

NAME = "AlderScoped"
MODELS = ["Service/Masters/Alder.blend", "AlderScope/AlderScope.blend"]
SIGHT = 12.1
TEMPO = {}
like(NAME, "Alder")


def clips():
    return scoped(RIFLE, TEMPO)

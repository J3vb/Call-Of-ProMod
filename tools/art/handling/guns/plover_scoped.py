"""Plover with its scope. A strip does not fit under it, so the rounds go in one at a time."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from plover import RIFLE
from families import like, scoped

NAME = "PloverScoped"
MODELS = ["Heritage/Masters/Plover.blend", "Heritage/Masters/PloverScope.blend"]
SIGHT = 12.1
TEMPO = {}
like(NAME, "Plover")


def clips():
    return scoped(RIFLE, TEMPO)

"""Lark with its scope. A strip does not fit under it, so the rounds go in one at a time."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from lark import RIFLE
from families import like, scoped

NAME = "LarkScoped"
MODELS = ["Heritage/Masters/Lark.blend", "Heritage/Masters/LarkScope.blend"]
SIGHT = 12.1
TEMPO = {}
like(NAME, "Lark")


def clips():
    return scoped(RIFLE, TEMPO)

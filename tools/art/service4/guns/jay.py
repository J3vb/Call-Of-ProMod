"""Jay. Long semi-automatic rifle: dark moulded stock, bare steel action, side mount with a short rail."""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
import marksman

SIGHT = marksman.SIGHT
EYE = -12
BONES = marksman.BONES


def build(g):
    marksman.build(g, 800)

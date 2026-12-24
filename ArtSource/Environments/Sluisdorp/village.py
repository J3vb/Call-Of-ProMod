"""Sluisdorp, a loose set of own models for a WW2 village on a canal in Western Europe."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent/"Crash", HERE.parent/"Wawa") if str(p) not in sys.path]

import geometry
import district
import houses
import landmarks
import farm
import canal
import defences
import props
import nature

PREFIX = "Sluisdorp_"
MATERIALS = (
    ("redbrick", "7a584b", "bond", 2.6), ("darkbrick", "5e4139", "bond", 2.6), ("yellowbrick", "a08a62", "bond", 2.6),
    ("whitebrick", "bdb8a8", "limewash", 2.6), ("pantile", "7d5544", "pantile", 2.05), ("slate", "5c5c58", "slate", 2.4),
    ("setts", "777672", "setts", 3.2), ("fieldstone", "8d877a", "rubblestone", 2.6), ("turf", "6b6b44", "turf", 4),
    ("straw", "94825a", "straw", 1.6), ("canalwater", "3f4a42", "water", 6), ("rubblemix", "7d6a5a", "rubblestone", 1.1), ("mud", "6a5a46", "plaster", 4),
    ("bluestone", "7a7a74", "plaster", 2.4), ("limeplaster", "bdb29a", "plaster", 3.4), ("terracotta", "9a6248", "plaster", 2),
    ("terracotta_floor", "8b6451", "setts", 5), ("bottle", "3f5549", "metal", 2), ("oxblood", "6e3a33", "metal", 2),
    ("dovegrey", "7f8988", "metal", 2), ("cream_paint", "cdc4a8", "metal", 2), ("zinc", "74777a", "metal", 2),
    ("brass", "6e6142", "metal", 1.5), ("jute", "8f7f60", "cloth", .9), ("jute_dark", "7d6f50", "cloth", .9),
    ("army", "55523f", "metal", 2), ("burnt", "57443a", "metal", 1.5), ("tar", "33322f", "plaster", 3), ("willow", "7c8350", "cloth", 1),
    ("hedge", "4e5a35", "cloth", 1), ("iron", "38393a", "metal", 1.5), ("marble", "c3beb1", "plaster", 3),
)


def build(only=None):
    g = geometry.Kit()
    district.palette(g)
    for name, color, kind, scale in MATERIALS:
        g.mat(name, "#"+color, kind, scale)
    for module in MODULES:
        module.build(g)
    g.layout.clear()
    g.parts = {PREFIX+k: v for k, v in g.parts.items()}
    return g


# Parts with a pivot of their own, and where they sit on the pivot of the building.
ASSEMBLY = {"Lock_GateLeft": (-3, -.9, 0), "Lock_GateRight": (3, -.9, 0),
            "Church_Tower": (0, -12, 0), "Church_TowerFloor": (0, -12, 0), "Church_Spire": (0, -12, 0), "Church_Bell": (0, -12, 12.6),
            "Church_Altar": (0, 7.2, .41), "Church_Rubble": (-2.6, 2.6, .08), "Mill_Cap": (0, 0, 11.2), "Mill_Sails": (0, -3.55, 12.57)}
# Loose furniture, not part of the assembled building.
LOOSE = {"Church_Pew"}

MODULES = [houses, landmarks, farm, canal, defences, props, nature]

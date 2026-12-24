"""Kalkberg: loose models for a limewashed hill town in wartime North Africa. Own designs."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Crash"), str(HERE.parent/"Wawa")]
import army
import district
import geometry
import hillside
import houses
import truck

PREFIX = "Kalkberg_"
WASHED = {"limewash"}
MATERIALS = (
    ("limewash", "cbc5b2", "plaster", 8), ("limewash_worn", "b3a68c", "plaster", 3), ("dusty_roof", "b9ab90", "plaster", 3.4),
    ("mortar", "a08f74", "plaster", 2.2), ("fieldstone", "a28f72", "plaster", 1.6), ("fieldstone_pale", "b5a68a", "plaster", 1.6),
    ("fieldstone_warm", "9d8061", "plaster", 1.6), ("fieldstone_dark", "85775f", "plaster", 1.6), ("runoff", "b0a68f", "plaster", 2),
    ("terracotta", "8b644e", "plaster", 1.4), ("terracotta_pale", "a98c70", "plaster", 1.4), ("glaze", "59695d", "paint", 1),
    ("shutter_blue", "5b7684", "wood", 1.6), ("shutter_grey", "8b8d80", "wood", 1.6),
    ("army_sand", "a08d63", "paint", 1.3), ("army_green", "5a5a40", "paint", 1.3), ("canvas", "8c8161", "cloth", 1.6), ("canvas_dark", "6b6449", "cloth", 1.6),
    ("reed", "a08a58", "wood", .7), ("soot", "3f3a33", "plaster", 2), ("water", "3d4b49", "glass", 1), ("olive_bark", "6f6656", "wood", .9), ("olive_leaf", "6d7359", "cloth", 1), ("olive_leaf_pale", "949680", "cloth", 1),
    ("sandbag", "9b8a68", "tarp", 1.1), ("sandbag_pale", "aa9b7b", "tarp", 1.1), ("brass", "97793f", "metal", 1),
    ("burnt", "5b4436", "metal", 1.5), ("burnt_dark", "37302b", "metal", 1.5), ("charred", "2f2a26", "wood", 1.6), ("leather", "5a4030", "plaster", 1),
    ("cactus", "6b7459", "plaster", 1.2), ("cactus_old", "7d7657", "plaster", 1.2), ("cactus_fruit", "855247", "plain", 1), ("sacking", "9a8968", "tarp", 1.3),
)
MODELS = {"HouseDome": houses.dome_house, "HouseStone": houses.stone_house, "HouseCourt": houses.court_house, "VaultStore": houses.vault_store,
          "WatchTower": houses.watch_tower, "HouseRuin": houses.ruin, "Passage": houses.passage, **hillside.MODELS, **army.MODELS, **truck.MODELS}


def build(names=None):
    g = geometry.Kit(); district.palette(g)
    for name, color, kind, scale in MATERIALS: g.mat(name, "#"+color, kind, scale)
    g.sets = {}
    for name, make in MODELS.items():
        if names and name not in names: continue
        before = set(g.parts); g.group = make.__module__.capitalize(); make(g)
        g.sets[name] = [k for k in g.parts if k not in before]
    return g

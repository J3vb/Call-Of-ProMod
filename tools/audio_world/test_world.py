"""Checks that need no recordings, no numpy and no hydrated WAVs."""

import csv
import json
import unittest

from . import BANKS, LICENCE
from .library import RECORDINGS

SURFACES = ("Concrete", "Wood", "Metal", "Gravel", "Sand", "Dirt", "Snow")
ACTIONS = ("Walk", "Sprint", "Soft", "Stop", "Jump", "Land")
MATERIALS = ("Metal", "Stone", "Sand", "Wood", "Glass", "Fabric", "Snow")
AGAIN = "Run python -m tools.audio_world build"


def sources(bank):
    with (BANKS / bank / "Sources.csv").open(encoding="utf-8", newline="") as table:
        return list(csv.DictReader(table))


class WorldTests(unittest.TestCase):
    def test_manifest_lists_every_file(self):
        for bank in ("Movement", "Environment"):
            cues = json.loads((BANKS / bank / "manifest.json").read_text(encoding="utf-8"))["cues"]
            self.assertCountEqual([BANKS / bank / cue["file"] for cue in cues], (BANKS / bank).rglob("*.wav"), AGAIN)
            for cue in cues:
                self.assertEqual(cue["id"], f"{bank}.{cue['file'][:-4].replace('/', '.')}")
                # Only the fire is a loop with a place in the map.
                self.assertEqual(cue["spatial"], not cue["loop"] or cue["id"] == "Environment.Wreck.Fire")

    def test_surfaces_and_materials_are_complete(self):
        found = {cue["id"].rstrip("0123456789") for bank in ("Movement", "Environment")
                 for cue in json.loads((BANKS / bank / "manifest.json").read_text(encoding="utf-8"))["cues"]}
        self.assertLessEqual({f"Movement.{s}.{a}" for s in SURFACES for a in ACTIONS}, found)
        self.assertLessEqual({f"Environment.{m}.{a}" for m in MATERIALS for a in ("Contact", "Impact")}, found)

    def test_every_recording_has_a_source(self):
        used = set()
        for bank in ("Movement", "Environment"):
            for row in sources(bank):
                known = RECORDINGS[row["Recording"]]
                self.assertEqual((row["Maker"], row["Link"]), (known["Maker"], known["Page"]), AGAIN)
                self.assertEqual(row["Licence"], LICENCE)
                self.assertTrue(row["Link"].startswith("https://") and row["Maker"] and row["Used by"])
                used.add(row["Recording"])
        self.assertEqual(used, set(RECORDINGS), "Leave out recordings that no sound uses")


if __name__ == "__main__":
    unittest.main()

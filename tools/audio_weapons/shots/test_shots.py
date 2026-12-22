"""Checks that need no recordings, no numpy and no hydrated WAVs."""

import csv
import re
import unittest

from . import BANK, KINDS, ROOT, TABLE, entries, guns, manifest, sources, tails_table
from .tails import TAILS

AGAIN = "Run python -m tools.audio_weapons.shots build"


class ShotTests(unittest.TestCase):
    def test_bank_follows_the_gun_files(self):
        self.assertEqual((BANK / "manifest.json").read_text(encoding="utf-8"), manifest(), AGAIN)
        self.assertEqual(TABLE.read_text(encoding="utf-8"), tails_table(), AGAIN)
        files = {entry["file"] for _, entry in entries()}
        self.assertEqual(files, {p.relative_to(BANK).as_posix() for p in BANK.rglob("*.wav")}, AGAIN)

    def test_every_recording_has_a_source(self):
        text = (BANK / "Sources.csv").read_text(encoding="utf-8")
        self.assertEqual(text, sources(), AGAIN)
        for row in csv.DictReader(text.splitlines()):
            self.assertEqual(row["Licence"], "CC0 1.0")
            self.assertTrue(row["Link"].startswith("https://"))

    def test_recipes(self):
        self.assertEqual(set(TAILS), set(KINDS))
        for name, gun in guns().items():
            shot = gun.SHOT
            with self.subTest(name):
                self.assertTrue(shot.near and shot.body and shot.far and shot.dry)
                self.assertTrue(.15 <= shot.seconds <= .7 and 0 < shot.level <= .57 and gun.CADENCE > 0)
                self.assertTrue(all(part.seconds < .3 for part in shot.parts))

    def test_no_two_guns_share_a_recipe(self):
        self.assertEqual(len({repr(gun.SHOT) for gun in guns().values()}), len(guns()))

    def test_every_weapon_in_the_game_has_its_own_shot(self):
        table = (ROOT / "CallOfProMod/Source/CallOfProMod/Equipment/FieldWeapons.h").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r'\.Model = TEXT\("(\w+)"\)', table)) - set(guns()), set())


if __name__ == "__main__":
    unittest.main()

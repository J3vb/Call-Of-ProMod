"""Checks that need no recordings, no numpy and no hydrated WAVs."""

import csv
import re
import unittest

from . import BANK, CLOTH, EVERY, GUNS, ROOT, entries, manifest, sources
from .recipe import CONTACTS, LEAD

AGAIN = "Run python -m tools.audio_weapons.reloads build"
GAME = ROOT / "CallOfProMod/Source/CallOfProMod"


class ReloadTests(unittest.TestCase):
    def test_bank_follows_the_gun_tables(self):
        self.assertEqual((BANK / "manifest.json").read_text(encoding="utf-8"), manifest(), AGAIN)
        files = {entry["file"] for _, entry in entries()}
        self.assertEqual(files, {p.relative_to(BANK).as_posix() for p in BANK.rglob("*.wav")}, AGAIN)

    def test_every_recording_has_a_source(self):
        text = (BANK / "Sources.csv").read_text(encoding="utf-8")
        self.assertEqual(text, sources(), AGAIN)
        rows = list(csv.DictReader(text.splitlines()))
        for row in rows:
            self.assertEqual(row["Licence"], "CC0 1.0")
            self.assertTrue(row["Link"].startswith("https://"))
        cloth = {row["Recording"] for row in rows if row["Recording"].startswith("cloth")}
        self.assertEqual(cloth, {p.stem for p in CLOTH.glob("*.ogg")})

    def test_recipes(self):
        for name, contacts in EVERY.items():
            for action, contact in contacts.items():
                with self.subTest(name=name, action=action):
                    self.assertIn(action, CONTACTS)
                    self.assertTrue(contact.hits and 2 <= contact.takes <= 4)
                    self.assertTrue(-40. <= contact.loud <= -28. and .2 <= contact.tail <= .7)
                    for hit in contact.hits:
                        self.assertTrue(hit.list() and abs(hit.pitch) <= 9. and 0. < hit.gain <= 1.)

    def test_no_two_guns_share_a_contact(self):
        recipes = [repr(contact) for contacts in GUNS.values() for contact in contacts.values()]
        self.assertEqual(len(recipes), len(set(recipes)))

    def test_every_weapon_in_the_game_has_its_own_sounds(self):
        table = (GAME / "Equipment/FieldWeapons.h").read_text(encoding="utf-8")
        models = set(re.findall(r'\.Model = TEXT\("(\w+)"\)', table))
        self.assertEqual(models - set(GUNS), set())
        self.assertEqual({name for name in models if "Draw" not in GUNS[name]}, set())
        moments = (GAME / "Audio/HandlingMoments.inl").read_text(encoding="utf-8")
        for row in moments.splitlines():
            if model := re.match(r'\{ TEXT\("(\w+)"\)', row):
                needed = set(re.findall(r"EContact::(\w+)", row))
                self.assertEqual(needed - set(GUNS[model[1]]), set(), f"{model[1]} needs more contacts")

    def test_the_game_knows_the_same_contacts(self):
        header = (GAME / "Audio/HandlingPlan.h").read_text(encoding="utf-8")
        self.assertIn(f"ContactLead = {str(LEAD).lstrip('0')}f;", header)
        names = re.search(r"enum class EContact : uint8\s*\{(.*?)\}", header, re.S)[1]
        self.assertEqual([name.strip() for name in names.split(",")], [*CONTACTS, "Count"])


if __name__ == "__main__":
    unittest.main()

"""Regression tests that run on a pointer-only checkout."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from .__main__ import BANK, entries
from .bank import CONTACTS, LEAD, VOICED, make
from .moments import HANDLING, TABLE, table
from .synthesis import frames
from .verify import overlap


class WeaponBankTests(unittest.TestCase):
    def test_inventory_and_listener_routing(self):
        cues = json.loads((BANK / "manifest.json").read_text(encoding="utf-8"))["cues"]
        self.assertEqual(cues, [entry for _, entry in entries()])
        self.assertEqual(len(cues), len({cue["id"].lower() for cue in cues}))
        self.assertEqual(len(cues), len({cue["file"].lower() for cue in cues}))
        for cue in cues:
            namespace, name, take = cue["id"].split(".")
            self.assertEqual(namespace, "Weapons")
            self.assertEqual(cue["file"], f"{name}/{take}.wav")
            self.assertTrue((BANK / cue["file"]).is_file())
            self.assertEqual(cue["spatial"], not take.startswith(("ShotLocal", "Dry")))
            self.assertIs(cue["loop"], False)

    def test_lengths_and_edges(self):
        for name, action, length in (("Kestrel", "Equip", 14400), ("Alder", "Switch", 22400), ("Kestrel", "Dry", 6720)):
            samples = make(name, action, 1)
            self.assertEqual(len(samples), length)
            self.assertEqual((samples[0], samples[-1]), (0, 0))
            self.assertTrue(.1 < max(map(abs, samples)) < .3)

    def test_every_contact_strikes_at_the_lead_of_the_game(self):
        header = (TABLE.parent / "HandlingPlan.h").read_text(encoding="utf-8")
        self.assertIn(f"ContactLead = {str(LEAD).lstrip('0')}f;", header)
        at = frames(LEAD)
        for name, actions in VOICED.items():
            for action in actions:
                samples = make(name, action, 1)
                peak = max(map(abs, samples))
                with self.subTest(name=name, action=action):
                    self.assertGreaterEqual(max(map(abs, samples[at:at + frames(.025)])), .95 * peak)
                    self.assertAlmostEqual(peak, CONTACTS[action][1], 3)
                    self.assertEqual((samples[0], samples[-1]), (0, 0))

    def test_moments_follow_the_weapon_clips(self):
        self.assertEqual(TABLE.read_text(encoding="utf-8"), table(HANDLING),
                         "Run python -m tools.audio_weapons moments")

    def test_moments_of_a_clip(self):
        gun = """from mathutils import Vector
from types import SimpleNamespace as Clip
NAME = "Kestrel"
def clips():
    Vector([1, 2, 3])
    return [Clip(name="Reload", seconds=2., events={"slide closes": 1.5, "round in 1": .5, "round in 2": 1.}),
            Clip(name="Fire", seconds=.2, events={"clip out": .1})]
"""
        with tempfile.TemporaryDirectory() as folder:
            guns = Path(folder) / "guns"
            guns.mkdir()
            (guns / "kestrel.py").write_text(gun, encoding="utf-8")
            row = table(Path(folder)).splitlines()[-1]
            self.assertEqual(row, '{ TEXT("Kestrel"), EHandlingClip::Reload, { { EContact::RoundIn, 0.2500f }, '
                                  '{ EContact::RoundIn, 0.5000f }, { EContact::BoltClosed, 0.7500f } } },')
            scoped = """import grips
from mathutils import Vector
from kestrel_parts import seconds
from types import SimpleNamespace as Clip
NAME = "KestrelScoped"
grips.table().setdefault(NAME, grips.table()["Kestrel"])
def clips():
    half = (Vector([0, 1]) + (Vector([1, 1]) - Vector.Fill(2, 0)) * 2)[1] / 6
    return [Clip(name="Reload", seconds=3., events={"round in": 1.}),
            Clip(name="ReloadRound", seconds=seconds, events={"round in": half})]
"""
            (guns / "kestrel_scoped.py").write_text(scoped, encoding="utf-8")
            (Path(folder) / "kestrel_parts.py").write_text("seconds = 1.", encoding="utf-8")
            rows = table(Path(folder)).splitlines()[-2:]
            self.assertEqual(rows, [row, '{ TEXT("Kestrel"), EHandlingClip::ReloadRound, { { EContact::RoundIn, 0.5000f } } },'])
            self.assertNotIn("grips", sys.modules)
            (guns / "kestrel.py").write_text(gun.replace("round in 1", "lid open"), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "lid open"):
                table(Path(folder))

    def test_burst_peak_includes_previous_tails_and_local_feedback(self):
        interval = .1
        data = [0.] * (2 * frames(interval) + 1)
        data[::frames(interval)] = [-.52, -.24, -.09]
        bank = {("Kestrel", "ShotWorld", 1): data,
                ("Kestrel", "ShotWorld", 2): [-x for x in data],
                ("Kestrel", "ShotLocal", 1): [-.24]}
        self.assertAlmostEqual(overlap(bank, "Kestrel", interval), 1.09)

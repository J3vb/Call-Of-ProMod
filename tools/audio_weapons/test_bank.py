"""Regression tests that run on a pointer-only checkout."""

import json
import unittest

from .__main__ import BANK, entries
from .bank import make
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

    def test_motion_lengths_and_edges(self):
        for name, action, length in (("Alder", "Bolt", 49600), ("Alder", "Reload", 49600),
                                     ("Kestrel", "Reload", 57600), ("Kestrel", "Equip", 14400),
                                     ("Alder", "Switch", 22400)):
            samples = make(name, action, 1)
            self.assertEqual(len(samples), length)
            self.assertEqual((samples[0], samples[-1]), (0, 0))
            self.assertTrue(.1 < max(map(abs, samples)) < .3)

    def test_burst_peak_includes_previous_tails_and_local_feedback(self):
        interval = .1
        data = [0.] * (2 * frames(interval) + 1)
        data[::frames(interval)] = [-.52, -.24, -.09]
        bank = {("Kestrel", "ShotWorld", 1): data,
                ("Kestrel", "ShotWorld", 2): [-x for x in data],
                ("Kestrel", "ShotLocal", 1): [-.24]}
        self.assertAlmostEqual(overlap(bank, "Kestrel", interval), 1.09)

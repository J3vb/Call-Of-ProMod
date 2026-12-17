"""Check the editor hand-off without importing Unreal or writing game assets."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import __main__ as author
from .layout import scene


class LockyardExport(unittest.TestCase):
    def test_presets_preserve_play_space(self):
        source = scene()
        expected = [p for p in source["parts"] if p["collision"]]
        for preset in author.PRESETS:
            data = author.definition(preset)
            self.assertEqual(data, json.loads(json.dumps(data, allow_nan=False)))
            self.assertEqual(data["starts"], source["starts"])
            self.assertEqual(data["points"], source["points"])
            self.assertEqual(expected, [p for p in data["parts"] if p["collision"]])
            self.assertEqual(set(data["materials"]), {p["material"] for p in data["parts"]})
            self.assertTrue(any(p["name"] == "Site" for p in data["parts"]))
            if preset == "blockout":
                self.assertTrue(all(p["shape"] == "box" for p in data["parts"]))
            else:
                self.assertEqual(data["parts"], source["parts"])

    def test_editor_requires_new_receipt_and_unused_destination(self):
        with TemporaryDirectory() as directory, patch.object(author.subprocess, "run") as run:
            root = Path(directory)
            # Simulate the editor returning zero without executing the script.
            with patch.object(author, "PROJECT", root):
                with self.assertRaisesRegex(RuntimeError, "No verified"):
                    author.generate(Path(__file__), root, "blockout", {})
                receipt = Path(run.call_args.kwargs["env"]["LOCKYARD_RECEIPT"])
                self.assertFalse(receipt.exists())
                materials = root / "Content/ProMod/Materials/Environment/Lockyard/L_Lockyard_Blockout"
                materials.mkdir(parents=True)
                with self.assertRaises(FileExistsError):
                    author.generate(Path(__file__), root, "blockout", {})
                run.assert_called_once()

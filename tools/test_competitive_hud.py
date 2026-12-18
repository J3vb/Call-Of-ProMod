"""Portable HUD checks discovered by tools/check.py on the hosted Linux runner."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "CallOfProMod/Source/CallOfProMod"
PREVIEW = ROOT / "tools/ui_preview"
RULES = MODULE / "Match/MatchRules.cpp"


@unittest.skipUnless(sys.platform == "linux" or shutil.which("c++"), "Requires a C++17 compiler named c++")
class CompetitiveHudTests(unittest.TestCase):
    def build(self, *sources):
        output = tempfile.TemporaryDirectory()
        self.addCleanup(output.cleanup)
        binary = Path(output.name) / ("hud.exe" if sys.platform == "win32" else "hud")
        subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-I", MODULE, *sources, "-o", binary], check=True, timeout=90)
        return binary

    def test_presentation_and_controls(self):
        subprocess.run([self.build(PREVIEW / "HudTests.cpp")], check=True, timeout=15)

    def test_preview_modes(self):
        binary = self.build(PREVIEW / "Preview.cpp")
        for mode, marker in (("board", "SEARCH & DESTROY"), ("menu", "Resume"), ("play", "SITE B ACTIVE")):
            with self.subTest(mode=mode):
                data = subprocess.check_output([binary, mode], timeout=15)
                svg = ElementTree.fromstring(data)
                self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
                labels = [node.text for node in svg.iter("{http://www.w3.org/2000/svg}text")]
                self.assertIn(marker, labels)
                if mode == "play":
                    self.assertNotIn("Resume", labels)
                    self.assertNotIn("SEARCH & DESTROY", labels)

    @unittest.skipUnless(RULES.is_file(), "Optional match module is absent in this checkout")
    def test_match_adapter(self):
        binary = self.build(RULES, PREVIEW / "MatchIntegration.cpp")
        subprocess.run([binary], check=True, timeout=15)

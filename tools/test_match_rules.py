"""Run the portable match suite as part of the hosted Linux repository check."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "CallOfProMod/Source/CallOfProMod"


@unittest.skipUnless(sys.platform == "linux", "The portable CI build uses Linux c++")
class MatchRuleTests(unittest.TestCase):
    def test_match_rules(self):
        with tempfile.TemporaryDirectory() as output:
            binary = Path(output) / "match-tests"
            subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            "-I", MODULE, MODULE / "Match/MatchRules.cpp", ROOT / "docs/match/MatchRulesTests.cpp",
                            "-o", binary], check=True, timeout=90)
            subprocess.run([binary], check=True, timeout=15)

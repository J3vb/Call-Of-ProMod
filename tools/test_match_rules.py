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
    def run_suite(self, suite, *sources):
        with tempfile.TemporaryDirectory() as output:
            binary = Path(output) / "match-tests"
            subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic",
                            "-I", MODULE, *(MODULE / "Match" / source for source in sources),
                            ROOT / "docs/match" / suite, "-o", binary], check=True, timeout=90)
            subprocess.run([binary], check=True, timeout=15)

    def test_match_rules(self):
        self.run_suite("MatchRulesTests.cpp", "MatchRules.cpp")

    def test_lobby_rules(self):
        self.run_suite("LobbyRulesTests.cpp", "LobbyRules.cpp", "MatchRules.cpp", "RespawnRules.cpp")

    def test_ready_up_rules(self):
        self.run_suite("ReadyUpRulesTests.cpp", "ReadyUpRules.cpp", "MatchRules.cpp")

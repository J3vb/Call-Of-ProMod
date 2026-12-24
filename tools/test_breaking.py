"""The game has its own list of the windows of Crash. It has to match the houses."""
import subprocess
import sys
import unittest
from pathlib import Path

CRASH = Path(__file__).resolve().parents[1] / "ArtSource/Environments/Crash"


class BreakingTests(unittest.TestCase):
    def test_panes_stand_in_the_openings(self):
        # A process of its own, because the scripts of several maps share module names.
        code = "import panes; raise SystemExit(panes.TARGET.read_text(encoding='utf-8') != panes.text())"
        done = subprocess.run([sys.executable, "-B", "-c", code], cwd=CRASH, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, "Run ArtSource/Environments/Crash/panes.py again. " + done.stderr)


if __name__ == "__main__":
    unittest.main()

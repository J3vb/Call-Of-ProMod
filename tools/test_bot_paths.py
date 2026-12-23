"""Walk the bot paths over small rooms and over the authored collision boxes of Crash."""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "CallOfProMod/Source/CallOfProMod"
CRASH = ROOT / "ArtSource/Environments/Crash"

# A separate process keeps the map modules away from other tests with the same names.
EXPORT = """
import sys
sys.path.insert(0, sys.argv[1])
import verify
for _, x, y, z, w, d, h, yaw in verify.boxes(verify.district.build()):
    print("box", -100*x, 100*y, 100*z, 100*w, 100*d, 100*h, -yaw)
for _, (x, y, z), _ in verify.sites(verify.MODE.read_text(encoding="utf-8")):
    print("site", x, y, z)
"""


def starts():
    """The ten Search and Destroy positions of Crash, at floor height."""
    source = (SOURCE / "Match/SearchDestroyGameMode.cpp").read_text(encoding="utf-8")
    block = source.split("static const FVector Positions[] = {", 1)[1].split("};", 1)[0]
    return [(float(x), float(y), float(z) - 105)
            for x, y, z in re.findall(r"\{(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)\}", block)]


@unittest.skipUnless(sys.platform == "linux", "The portable CI build uses Linux c++")
class BotPathTests(unittest.TestCase):
    def test_paths(self):
        exported = subprocess.run([sys.executable, "-B", "-c", EXPORT, CRASH], check=True, timeout=90,
                                  capture_output=True, text=True).stdout
        with tempfile.TemporaryDirectory() as output:
            crash = Path(output) / "crash.txt"
            crash.write_text(exported + "".join(f"start {x} {y} {z}\n" for x, y, z in starts()), encoding="ascii")
            binary = Path(output) / "bot-tests"
            subprocess.run(["c++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic", "-I", SOURCE,
                            SOURCE / "Bots/BotPaths.cpp", ROOT / "docs/match/BotPathsTests.cpp", "-o", binary],
                           check=True, timeout=90)
            subprocess.run([binary, crash], check=True, timeout=60)


if __name__ == "__main__":
    unittest.main()

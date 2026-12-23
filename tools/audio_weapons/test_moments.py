"""The moments of the weapon clips, without Blender."""

import sys
import tempfile
import unittest
from pathlib import Path

from .moments import HANDLING, TABLE, table


class MomentTests(unittest.TestCase):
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

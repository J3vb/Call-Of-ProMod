from array import array
from dataclasses import replace
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import wave

from .__main__ import import_plan
from .bank import BANKS, Cue
from .preview import RATE, ROOT, Scene, comparison, policy


class ImportTests(unittest.TestCase):
    def test_isolated_waves(self):
        clip = Cue("Movement.Concrete.Walk01", Path("private/Walk01.wav"), True, False, 1, 9600)
        settings, index = import_plan([clip, replace(clip, id="Movement.Wood.Walk01")])
        self.assertEqual(len(settings["ImportGroups"]), 2)
        self.assertFalse(any(g["bReplaceExisting"] for g in settings["ImportGroups"]))
        self.assertEqual(index[0]["asset"], "/Game/Developers/AudioReview/Movement/Concrete/Walk01")
        self.assertNotIn("private", json.dumps(index))
        with self.assertRaisesRegex(ValueError, "Conflicting package"):
            import_plan([clip, replace(clip, id="Movement.Concrete.Walk02")])
        with self.assertRaisesRegex(ValueError, "Unreal-safe"):
            import_plan([replace(clip, path=Path("Walk 1.wav"))])
        with self.assertRaisesRegex(ValueError, "Unreal-safe"):
            import_plan([replace(clip, id="Movement.CON.Walk")])


@unittest.skipUnless(sys.platform == "linux" or shutil.which("c++"), "Requires a C++17 compiler named c++")
class MixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Compiles and runs the same listener policy used in the Unreal adapter.
        cls.settings = policy()

    def test_position_occlusion_and_export(self):
        scene = Scene(7, self.settings)
        comparison(scene, [10000, -10000] * 100, .5, "step", 200, 1500)
        left, right, near, far, blocked, repeat = [
            scene.samples[RATE * (2 * i + 1):RATE * (2 * i + 1) + 2] for i in range(6)]
        self.assertGreater(left[0], left[1])
        self.assertEqual(left, right[::-1])
        self.assertEqual(near[0], near[1])
        self.assertEqual(near, repeat)
        self.assertAlmostEqual(far[0] / near[0], .35)
        self.assertGreater(blocked[0], 0.)
        self.assertLess(blocked[0], .38 * near[0])
        with tempfile.TemporaryDirectory() as output:
            path = Path(output) / "test.wav"
            scene.save(path)
            with wave.open(str(path), "rb") as source:
                self.assertEqual(source.getparams()[:4], (2, 2, RATE, RATE * 7))

    def test_near_field_cutoff_and_stereo(self):
        scene = Scene(1, self.settings)
        scene.add(0, [10000], 1, "step", 2200)
        self.assertEqual(scene.samples[0], 0.)
        scene.add(0, [10000], 1, "step", 10, 1.)
        self.assertGreater(scene.samples[0], 0.)
        self.assertEqual(scene.samples[0], scene.samples[1])
        scene.add(.5, [20000, -10000], 2, "ambience")
        self.assertEqual(scene.samples[RATE], -2 * scene.samples[RATE + 1])
        with self.assertRaises(ValueError):
            scene.add(0, [100, 100], 2, "step", 10)

    def test_overlapping_buses(self):
        scene = Scene(1, self.settings)
        for profile in ("fire", "step", "objective", "ambience", "menu", "impact", "tail"):
            *_, voices, peak = self.settings[1][profile]
            loudest = round(peak * 32767)
            for _ in range(int(voices)):
                scene.add(0, [loudest, loudest], 2, profile)
        self.assertLess(max(scene.samples), 32767)
        with tempfile.TemporaryDirectory() as output:
            path = Path(output) / "unsafe.wav"
            with self.assertRaisesRegex(ValueError, "preview limit"):
                scene.save(path)
            self.assertFalse(path.exists())

    def test_banks_stay_below_the_declared_peak(self):
        profiles = {"Weapons": "fire", "Shots": "fire", "Movement": "step", "Match": "objective",
                    "Environment": "ambience", "Interface": "menu"}
        for bank in BANKS:
            for path in sorted((ROOT / "ArtSource/Audio" / bank).rglob("*.wav")):
                profile = "tail" if path.parent.name.startswith("Tail") else profiles[bank]
                # Only the beds of the maps play as ambience, everything else in that bank is an impact.
                if bank == "Environment" and path.stem not in ("Air", "Traffic", "Room", "Fire"):
                    profile = "impact"
                declared = self.settings[1][profile][-1]
                with path.open("rb") as source:
                    if source.read(12) == b"version http":
                        continue
                with wave.open(str(path), "rb") as source:
                    samples = array("h", source.readframes(source.getnframes()))
                if sys.byteorder != "little":
                    samples.byteswap()
                self.assertLess(max(max(samples), -min(samples)), declared * 32768, path.name)

    def test_silence_after_quantization(self):
        scene = Scene(1, self.settings)
        scene.add(0, [1, -1], 1, "step", 200)
        with tempfile.TemporaryDirectory() as output:
            path = Path(output) / "silent.wav"
            with self.assertRaisesRegex(ValueError, "silent"):
                scene.save(path)
            self.assertFalse(path.exists())

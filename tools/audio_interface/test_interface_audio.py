"""Check the interface sounds on pointer-only CI and compare the PCM when hydrated."""

from array import array
import json
import math
import sys
import unittest
import wave

from . import render


class InterfaceAudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = dict(render.library())

    def read(self, name, channels, frames):
        """Return the samples, or nothing for a Git LFS pointer of the right size."""
        path = render.SOURCE / f"{name}.wav"
        header = path.read_bytes()[:256]
        if header.startswith(b"version https://git-lfs.github.com/spec/v1\n"):
            self.assertTrue(header.endswith(f"size {44 + 2 * channels * frames}\n".encode()), name)
            return None
        with wave.open(str(path), "rb") as stream:
            self.assertEqual(stream.getparams()[:5], (channels, 2, 48000, frames, "NONE"))
            samples = array("h", stream.readframes(frames))
        if sys.byteorder != "little":
            samples.byteswap()
        return samples

    def test_manifest_and_pcm(self):
        cues = json.loads((render.SOURCE / "manifest.json").read_text(encoding="utf-8"))["cues"]
        expected = {f"Interface.Menu.{name}": f"{name}.wav" for name in self.bank}
        expected["Interface.Music.Staging"] = "Staging.wav"
        self.assertEqual({cue["id"]: cue["file"] for cue in cues}, expected)
        self.assertEqual({path.name for path in render.SOURCE.glob("*.wav")}, set(expected.values()))
        for cue in cues:
            self.assertIs(cue["spatial"], False)
            self.assertIs(cue["loop"], ".Music." in cue["id"])
        for name, pcm in self.bank.items():
            with self.subTest(name=name):
                actual = self.read(name, 1, len(pcm))
                if actual is not None:
                    self.assertLessEqual(max(abs(a - b) for a, b in zip(actual, pcm)), 1)

    def test_one_shots(self):
        for name, pcm in self.bank.items():
            with self.subTest(name=name):
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))
                self.assertLess(max(abs(a - b) for a, b in zip(pcm, pcm[1:])), 9800)
                peak = 20 * math.log10(max(map(abs, pcm)) / 32768)
                self.assertTrue(-17.1 < peak < -9.9)
                # Moving through a list must be over before the next row.
                if name.startswith("Navigate"):
                    self.assertLess(len(pcm), 4800)

    def test_music_loops(self):
        frames = render.BAR * render.BARS
        samples = self.read("Staging", 2, frames)
        if samples is None:
            return
        for side in (samples[::2], samples[1::2]):
            self.assertLess(abs(side[0] - side[-1]), 1200)
            self.assertLess(abs(sum(side) / frames), 3)
            self.assertLess(max(map(abs, side)), 12000)


if __name__ == "__main__":
    unittest.main()

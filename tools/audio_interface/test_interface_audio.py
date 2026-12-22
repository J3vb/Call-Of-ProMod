"""Check the interface bank against its cue table, and the PCM when Git LFS has fetched it."""

import json
import math
import unittest

from audio_match.test_match_audio import read
from . import cues, render


class InterfaceAudio(unittest.TestCase):
    def test_manifest(self):
        listed = json.loads((render.SOURCE / "manifest.json").read_text(encoding="utf-8"))["cues"]
        self.assertEqual({c["file"] for c in listed}, {p.name for p in render.SOURCE.glob("*.wav")})
        expected = [dict(id=f"Interface.Menu.{n}", file=f"{n}.wav", spatial=False, loop=False) for n in cues.names()]
        expected.append(dict(id="Interface.Music.Staging", file="Staging.wav", spatial=False, loop=True))
        self.assertEqual(listed, expected)

    def test_one_shots(self):
        for action, count, target, _ in cues.CUES:
            for take in range(1, count + 1):
                name = f"{action}{take:02d}"
                pcm = read(render.SOURCE / f"{name}.wav")
                if pcm is None:
                    continue
                with self.subTest(name=name):
                    self.assertEqual((pcm[0], pcm[-1]), (0, 0))
                    peak = 20 * math.log10(max(map(abs, pcm)) / 32768)
                    self.assertAlmostEqual(peak, target, delta=.1)
                    # Moving through a list must be over before the next row.
                    if action == "Navigate":
                        self.assertLess(len(pcm), 4800)

    def test_music_loops(self):
        samples = read(render.SOURCE / "Staging.wav")
        if samples is None:
            return
        frames = cues.BAR * cues.BARS
        self.assertEqual(len(samples), 2 * frames)
        for side in (samples[::2], samples[1::2]):
            self.assertLess(abs(side[0] - side[-1]), 1200)
            self.assertLess(abs(sum(side) / frames), 3)
            self.assertLess(max(map(abs, side)), 12000)


if __name__ == "__main__":
    unittest.main()

"""Check the score on pointer-only CI and compare actual PCM when hydrated."""

from array import array
from itertools import combinations
import json
import math
import sys
import unittest
import wave

from . import render, synth


def correlation(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return abs(dot) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))


def quiet_frames(samples):
    # First sample above approximately -60 dBFS.
    return next(i for i, x in enumerate(samples) if abs(x) > 32)


class MatchAudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = {name: (pcm, spatial) for name, pcm, spatial in render.library()}

    def test_manifest_and_pcm(self):
        folder = render.SOURCE
        cues = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["cues"]
        self.assertEqual(len(cues), len(self.bank))
        self.assertEqual({c["file"] for c in cues}, {p.name for p in folder.glob("*.wav")})
        for cue, (name, (pcm, spatial)) in zip(cues, self.bank.items()):
            with self.subTest(name=name):
                filename = name.replace(".", "_") + ".wav"
                self.assertEqual(cue["id"], "Match." + name)
                self.assertEqual(cue["file"], filename)
                self.assertIs(cue["spatial"], spatial)
                self.assertIs(spatial, name.startswith(("Case.Tick", "Case.Urgent", "Case.Critical")))
                self.assertIs(cue["loop"], False)
                path = folder / filename
                with path.open("rb") as source:
                    header = source.read(256)
                if header.startswith(b"version https://git-lfs.github.com/spec/v1\n"):
                    # The assets job checks pointer syntax. Check duration here too.
                    self.assertTrue(header.endswith(f"size {44 + 2 * len(pcm)}\n".encode()))
                    continue
                with wave.open(str(path), "rb") as stream:
                    self.assertEqual(stream.getparams()[:5], (1, 2, 48000, len(pcm), "NONE"))
                    actual = array("h", stream.readframes(len(pcm)))
                    if sys.byteorder != "little":
                        actual.byteswap()
                    self.assertEqual(len(actual), len(pcm))
                    # Different platform math libraries may round a sample differently.
                    self.assertLessEqual(max(abs(x - y) for x, y in zip(actual, pcm)), 1)

    def test_edges_and_variation(self):
        groups = {}
        for name, (pcm, _) in self.bank.items():
            with self.subTest(name=name):
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))
                self.assertLess(abs(sum(pcm) / len(pcm)), 6)
                self.assertLess(max(abs(x - y) for x, y in zip(pcm, pcm[1:])),
                                19000 if name.startswith("Case.Expired") else 9800)
                self.assertLessEqual(quiet_frames(pcm), synth.frames(2))
                self.assertLessEqual(quiet_frames(reversed(pcm)), synth.frames(32))
                peak = 20 * math.log10(max(map(abs, pcm)) / 32768)
                self.assertTrue(-18.1 < peak < -4.9)
                if name.startswith("Combat.Hit"):
                    self.assertLess(len(pcm), synth.frames(85))
                groups.setdefault(name[:-2], []).append(pcm)
        for group, takes in groups.items():
            with self.subTest(group=group):
                for a, b in combinations(takes, 2):
                    self.assertLess(correlation(a, b), .9)

    def test_round_timeline(self):
        events = sorted(render.round_demo())
        presses = [int(name[-2:]) for _, name in events if name.startswith("Case.Key")]
        self.assertEqual(presses, [6, 1, 5, 6, 1, 5, 3, 7, 2, 4, 4, 2, 7, 3, 5, 1, 6])
        beats = [name for _, name in events if self.bank[name][1]]
        self.assertEqual([beats.count(f"Case.{kind}01") for kind in ("Tick", "Urgent", "Critical")], [3, 10, 10])
        for demo in (render.round_demo, render.combat_demo, render.expiry_demo):
            self.assertTrue(all(name in self.bank for _, name in demo()))

    def test_overlap(self):
        # A local defuse interrupted by damage near the planted case while a
        # prior shot is confirmed. Sum at unity without preview normalization.
        names = ("Case.Urgent01", "Case.Key03", "Combat.Damage02", "Combat.Elimination03")
        mix = [0] * synth.frames(700)
        for offset, name in zip((0, 91, 94, 103), names):
            for i, x in enumerate(self.bank[name][0], synth.frames(offset)):
                mix[i] += x
        # The bus halves its gain at four voices, so this stays below two full clips.
        self.assertLess(max(map(abs, mix)), 20000)

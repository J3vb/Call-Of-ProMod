"""Check the bank against its cue table, and the PCM when Git LFS has fetched it."""

from array import array
from itertools import combinations
import json
import math
from pathlib import Path
import re
import sys
import unittest
import wave

from . import cues, render

RECIPES = Path(__file__).parent, Path(__file__).parents[1] / "audio_interface"


def read(path):
    """Return the samples, or nothing for a Git LFS pointer."""
    with path.open("rb") as source:
        if source.read(48).startswith(b"version https://git-lfs.github.com/spec/v1"):
            return None
    with wave.open(str(path), "rb") as stream:
        if stream.getparams()[1:3] != (2, 48000):
            raise ValueError(f"{path}: expected 48 kHz PCM16")
        pcm = array("h", stream.readframes(stream.getnframes()))
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm


def length(path, channels=1):
    """Frames in a clip, also when only its Git LFS pointer is here."""
    head = path.read_bytes()[:256]
    size = int(head.split(b"\nsize ")[1]) if head.startswith(b"version ") else path.stat().st_size
    return (size - 44) / 2 / channels


def correlation(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return abs(dot) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))


class MatchAudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = list(cues.names())
        found = {name: read(render.SOURCE / (name.replace(".", "_") + ".wav")) for name in cls.names}
        cls.bank = {name: pcm for name, pcm in found.items() if pcm}

    def test_manifest(self):
        listed = json.loads((render.SOURCE / "manifest.json").read_text(encoding="utf-8"))["cues"]
        self.assertEqual({c["file"] for c in listed}, {p.name for p in render.SOURCE.glob("*.wav")})
        self.assertEqual(listed, [dict(id="Match." + name, file=name.replace(".", "_") + ".wav",
                                       spatial=cues.spatial(name), loop=False) for name in self.names])
        self.assertEqual([n for n in self.names if cues.spatial(n)],
                         ["Case.Tick01", "Case.Urgent01", "Case.Critical01"])

    def test_lengths(self):
        # Runs on pointers too. A hit is over before the next shot, a beat before the next beat.
        for prefix, most in (("Combat.Hit", 85), ("Case.Critical", 250), ("Case.Key", 200), ("Case.Expired", 4000)):
            for name in self.names:
                if name.startswith(prefix):
                    with self.subTest(name=name):
                        frames = length(render.SOURCE / (name.replace(".", "_") + ".wav"))
                        self.assertTrue(0 < frames < render.frames(most))

    def test_edges_and_variation(self):
        peaks = {f"{c[0]}{take:02d}": c[2] for c in cues.CUES for take in range(1, c[1] + 1)}
        groups = {}
        for name, pcm in self.bank.items():
            with self.subTest(name=name):
                self.assertEqual((pcm[0], pcm[-1]), (0, 0))
                self.assertLess(abs(sum(pcm) / len(pcm)), 12)
                # A cue answers an event at once and leaves no silence behind.
                self.assertLess(next(i for i, x in enumerate(pcm) if abs(x) > 32), render.frames(3))
                self.assertLess(next(i for i, x in enumerate(reversed(pcm)) if abs(x) > 8), render.frames(60))
                peak = 20 * math.log10(max(map(abs, pcm)) / 32768)
                self.assertAlmostEqual(peak, peaks[name], delta=.1)
                self.assertLess(peak, -4.9)
                groups.setdefault(name[:-2], []).append(pcm)
        for group, takes in groups.items():
            with self.subTest(group=group):
                for a, b in combinations(takes, 2):
                    self.assertLess(correlation(a, b), .97)

    def test_round_timeline(self):
        events = sorted(render.round_demo())
        presses = [int(name[-2:]) for _, name in events if name.startswith("Case.Key")]
        self.assertEqual(presses, [6, 1, 5, 6, 1, 5, 3, 7, 2, 4, 4, 2, 7, 3, 5, 1, 6])
        beats = [name for _, name in events if cues.spatial(name)]
        self.assertEqual([beats.count(f"Case.{kind}01") for kind in ("Tick", "Urgent", "Critical")], [3, 10, 10])
        for demo in (render.round_demo, render.combat_demo, render.expiry_demo):
            self.assertTrue(all(name in self.names for _, name in demo()))

    def test_overlap(self):
        # A local defuse interrupted by damage near the planted case while a
        # prior shot is confirmed. Sum at unity without preview normalization.
        names = ("Case.Urgent01", "Case.Key03", "Combat.Damage02", "Combat.Elimination03")
        if not all(name in self.bank for name in names):
            return  # Pointers only. The hosted checks do not fetch the sounds.
        mix = [0] * render.frames(700)
        for offset, name in zip((0, 91, 94, 103), names):
            for i, x in enumerate(self.bank[name], render.frames(offset)):
                mix[i] += x
        # The bus halves its gain at four voices, so this stays below two full clips.
        self.assertLess(max(map(abs, mix)), 26000)

    def test_recordings_have_a_licence_and_credit(self):
        sources = json.loads(Path(__file__).with_name("sources.json").read_text(encoding="utf-8"))
        used = set()
        for folder, bank in zip(RECIPES, ("Match", "Interface")):
            recipe = (folder / "score.py").read_text(encoding="utf-8")
            notice = (render.SOURCE.parent / bank / "README.md").read_text(encoding="utf-8")
            for name, source in sources.items():
                family = re.sub(r"\d+$", "", name)
                if f'"{name}"' in recipe or family != name and f'f"{family}{{' in recipe:
                    used.add(name)
                    with self.subTest(bank=bank, name=name):
                        self.assertEqual(source["license"], "CC0-1.0")
                        self.assertRegex(source["sha256"], "^[0-9a-f]{64}$")
                        self.assertIn(source["title"], notice)
                        self.assertIn(f"| {source['maker']} | <{source['page']}> |", notice)
        self.assertEqual(used, set(sources))

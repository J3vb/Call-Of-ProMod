"""Verify the bank on both hydrated and pointer-only checkouts."""

import hashlib
import itertools
import json
import math
import unittest
from collections import defaultdict

from .foley import MS, synthesize
from .render import BANK, DEMOS, audition, catalog, encode


def db(value):
    return 20 * math.log10(value / 32768)


def energy(samples):
    return sum(x * x for x in samples)


def similarity(a, b):
    return abs(sum(x * y for x, y in zip(a, b))) / math.sqrt(energy(a) * energy(b))


def sprint_overlap(sounds):
    # For each sample take the worst possible positive and negative sum of
    # simultaneous contacts, one sprint variant chosen from each surface.
    surfaces = defaultdict(list)
    for cue, samples in sounds.items():
        if ".Sprint" in cue:
            surfaces[cue.split(".")[1]].append(samples)
    extremes = []
    for variants in surfaces.values():
        extrema = [(min(group), max(group)) for group in itertools.zip_longest(*variants, fillvalue=0)]
        extremes.append(extrema)
    peak = 0
    for group in itertools.zip_longest(*extremes, fillvalue=(0, 0)):
        low, high = zip(*group)
        peak = max(peak, -sum(low), sum(high))
    return db(peak)


class MovementBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sounds = {cue: synthesize(cue) for cue in catalog()}

    def test_delivery(self):
        entries = json.loads((BANK / "manifest.json").read_text(encoding="utf-8"))["cues"]
        self.assertCountEqual([row["id"] for row in entries], list(self.sounds))
        self.assertCountEqual([BANK / row["file"] for row in entries], list(BANK.rglob("*.wav")))
        for row in entries:
            cue = row["id"]
            _, family, name = cue.split(".")
            self.assertEqual(row["file"], f"{family}/{name}.wav")
            self.assertIs(row["spatial"], True)
            self.assertIs(row["loop"], False)
            original = encode(self.sounds[cue])
            stored = (BANK / row["file"]).read_bytes()
            digest = hashlib.sha256(original).hexdigest()
            pointer = ("version https://git-lfs.github.com/spec/v1\n"
                       f"oid sha256:{digest}\nsize {len(original)}\n").encode()
            self.assertTrue(stored == original or stored == pointer, f"Rebuild {cue}")

    def test_levels_and_variation(self):
        groups = defaultdict(list)
        lengths, leads, tails, peaks, correlations, spreads = [], [], [], [], [], []
        for cue, samples in self.sounds.items():
            groups[cue[:-2]].append(samples)
            self.assertEqual((samples[0], samples[-1]), (0, 0), cue)
            self.assertLess(abs(sum(samples) / len(samples)), 32, cue)
            self.assertLess(max(abs(a - b) for a, b in zip(samples, samples[1:])), 8192, cue)
            active = [i for i, x in enumerate(samples) if abs(x) >= 33]
            self.assertTrue(active, cue)
            leads.append(active[0] / MS)
            tails.append((len(samples) - 1 - active[-1]) / MS)
            lengths.append(len(samples) / MS)
            peaks.append(db(max(map(abs, samples))))
        self.assertLessEqual(max(peaks), -6)
        self.assertLessEqual(max(leads), 15)
        self.assertLessEqual(max(tails), 35)
        self.assertTrue(120 <= min(lengths) <= max(lengths) <= 540)
        for name, group in groups.items():
            self.assertGreaterEqual(len(group), 3, name)
            levels = [db(math.sqrt(energy(x) / (150 * MS))) for x in group]
            spreads.append(max(levels) - min(levels))
            correlations.extend(similarity(a, b) for a, b in itertools.combinations(group, 2))
            if name.endswith("Soft"):
                walking = groups[name[:-4] + "Walk"]
                self.assertLess(max(map(energy, group)), min(map(energy, walking)) / 4, name)
        self.assertLess(max(correlations), 0.7)
        self.assertLess(max(spreads), 2)
        print(f"{len(peaks)} mono one-shots, {min(lengths):.1f}-{max(lengths):.1f} ms, "
              f"peak {max(peaks):.2f} dBFS, lead/tail at -60 dBFS <= {max(leads):.1f}/{max(tails):.1f} ms, "
              f"max correlation {max(correlations):.3f}, energy spread <= {max(spreads):.2f} dB, "
              f"four simultaneous sprint surfaces {sprint_overlap(self.sounds):+.2f} dBFS")

    def test_previews(self):
        for name, sequence in DEMOS.items():
            samples, times = audition(sequence(), self.sounds)
            self.assertLess(db(max(map(abs, samples))), -4, name)
            self.assertEqual(len(times.splitlines()), len(list(sequence())))

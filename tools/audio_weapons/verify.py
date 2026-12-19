"""Measure the hydrated WAVs and stress the owner mix at the demonstration rates."""

import csv
from itertools import combinations
from math import log10, sqrt

from .bank import CADENCE
from .synthesis import RATE, frames


def db(value):
    return 20 * log10(max(1.e-9, value))


def energy(samples):
    return sum(x * x for x in samples)


def overlap(bank, name, interval):
    """Bound the sample peak for *any* ordering of world and local takes.

    At each offset, take both extremes across the variants of each voice.
    Add those extremes for every overlapping tail at the same sample phase.
    """
    bounds = [[0.] * frames(interval) for _ in range(2)]
    for action in ("ShotWorld", "ShotLocal"):
        variants = [x for (gun, cue, _), x in bank.items() if (gun, cue) == (name, action)]
        for i, values in enumerate(zip(*variants, strict=True)):
            phase = i % len(bounds[0])
            bounds[0][phase] += min(0., *values)
            bounds[1][phase] += max(0., *values)
    return max(-min(bounds[0]), max(bounds[1]))


def verify(bank, directory, preview):
    paths = {directory / name / f"{action}{take:02d}.wav" for name, action, take in bank}
    if paths != set(directory.rglob("*.wav")):
        raise ValueError("Missing or orphaned payloads")
    groups = {}
    rows = []
    for (name, action, take), samples in bank.items():
        cue = f"Weapons.{name}.{action}{take:02d}"
        n = len(samples)
        active = [i for i, v in enumerate(samples) if abs(v) >= .001]
        if not active or samples[0] or samples[-1]:
            raise ValueError(f"{cue} silent or nonzero endpoint")
        lead = active[0]
        tail = n - active[-1] - 1
        gap = max(b - a - 1 for a, b in zip(active, active[1:]))
        peak = max(map(abs, samples))
        rms = sqrt(energy(samples) / n)
        if (peak > .60 or rms < .005 or abs(sum(samples) / n) > .0005 or
                lead > frames(.025) or tail > frames(.070) or gap > frames(.15)):
            raise ValueError(f"{cue} level or silence outside design limits")
        groups.setdefault((name, action), []).append(samples)
        rows.append((cue, n / RATE, db(peak), db(rms), lead / 48, gap / 48, tail / 48))

    correlations = []
    for key, takes in groups.items():
        for a, b in combinations(takes, 2):
            dot = sum(x * y for x, y in zip(a, b, strict=True))
            correlations.append(abs(dot / sqrt(energy(a) * energy(b))))
        if key in (("Alder", "Bolt"), ("Alder", "Reload"), ("Kestrel", "Reload")):
            length = frames((31 if key[0] == "Alder" else 36) / 30)
            for samples in takes:
                if len(samples) != length:
                    raise ValueError(f"{key} lost sync with clip length")
                for phase in ((.24, .38, .70, .79) if key[0] == "Alder" else (.25, .72)):
                    start = round(length * phase)
                    if max(map(abs, samples[start:start + frames(.013)])) < .105:
                        raise ValueError(f"{key} missing contact at {phase}")
    if max(correlations) >= .90:
        raise ValueError("Near-duplicate takes")
    preview.mkdir(parents=True, exist_ok=True)
    with (preview / "Weapons_Measurements.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "seconds", "peak_dBFS", "rms_dBFS", "lead_ms", "gap_ms", "tail_ms"])
        for cue, *values in rows:
            writer.writerow([cue, *(f"{v:.5f}" for v in values)])
    print(f"{len(rows)} one-shots, {len(groups)} groups, max absolute correlation {max(correlations):.3f}")
    for label, column in zip(("s", "peak dBFS", "RMS dBFS", "lead ms", "gap ms", "tail ms"),
                             list(zip(*rows))[1:]):
        print(f"{label}: {min(column):.3f} to {max(column):.3f}")
    for name, interval in CADENCE.items():
        ceiling = overlap(bank, name, interval)
        print(f"{name} owner peak bound at {interval:.4f} s: {db(ceiling):.2f} dBFS")
        if ceiling >= 1:
            raise ValueError(f"{name} potential overload")

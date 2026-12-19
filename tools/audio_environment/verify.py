"""Offline QC for hydrated environment audio. No sound device is accessed."""

from collections import Counter, defaultdict
from itertools import combinations, pairwise
import json

from sound import ASSETS, RATE, db, frames, read, rms

BEDS = {"Courtyard/Air": 23, "Rooftops/Traffic": 29, "Training/Room": 19}
DETAILS = ("Courtyard/Bird", "Rooftops/Canvas", "Training/Vent")


def check(ok, label):
    if not ok:
        raise ValueError(label)


def correlation(x, y):
    length = min(len(x), len(y))
    return sum(a * b for a, b in zip(x, y)) / (length * rms(x[:length]) * rms(y[:length]))


def seam(x, name):
    """Compare the edge to the distribution of interior PCM steps and local power."""
    diffs = Counter(round(abs(a - b) * 32767) for a, b in pairwise(x))
    count = 0
    for limit in sorted(diffs):
        count += diffs[limit]
        if count >= (len(x) - 1) * .999:
            break
    jump = round(abs(x[0] - x[-1]) * 32767)
    check(jump <= limit, f"{name} seam step {jump} above p99.9 {limit}")
    size = frames(.05)
    windows = (x[-size:], x[-size // 2:] + x[:size // 2], x[:size])
    levels = [db(rms(w)) for w in windows]
    span = max(levels) - min(levels)
    check(span < 4, f"{name} seam level swing {span:.2f} dB")
    return f"{jump}/{limit} steps, {span:.2f} dB"


def check_bed(channels, name):
    details = [seam(x, name) for x in channels]
    pair = correlation(*channels)
    check(.12 < pair < .94, f"{name} stereo correlation {pair:.2f}")
    for x in channels:
        step = frames(.05)
        floor = min(rms(x[i:i + step]) for i in range(0, len(x), step))
        check(db(floor) > -50, f"{name} silent block")
        check(-40 < db(rms(x)) < -34, f"{name} bed RMS")
    print(f"{name} L/R {pair:.2f} | " + " | ".join(details))


def expected():
    yield from BEDS
    for family in DETAILS:
        for i in range(1, 4):
            yield f"{family}{i:02}"
    for material in ("Metal", "Stone", "Sand", "Wood"):
        for action in ("Contact", "Impact"):
            for i in range(1, 5):
                yield f"{material}/{action}{i:02}"


def check_one(x, name):
    check(x[0] == x[-1] == 0, f"{name} open ends")
    start = next(i for i, v in enumerate(x) if abs(v) > .001)
    tail = next(i for i, v in enumerate(reversed(x)) if abs(v) > .001)
    check(start < frames(.025) and tail < frames(.08), f"{name} excess silence")
    print(f"  leading/trailing below -60 dBFS {1000 * start / RATE:.2f}/{1000 * tail / RATE:.2f} ms")
    return x[start:start + frames(.12)]


def main():
    cues = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))["cues"]
    names = set(expected())
    paths = {p.relative_to(ASSETS).as_posix() for p in ASSETS.rglob("*.wav")}
    check(paths == {name + ".wav" for name in names}, "Missing or unexpected WAV")
    groups = defaultdict(list)
    for cue in cues:
        name = cue["file"].removesuffix(".wav")
        check(name in names, f"Unknown or duplicate cue {name}")
        names.remove(name)
        loop = name in BEDS
        check(cue["id"] == "Environment." + name.replace("/", ".") and
              cue["file"] == name + ".wav" and cue["loop"] is loop and
              cue["spatial"] is (not loop), f"{name} manifest mismatch")
        path = ASSETS / cue["file"]
        channels = read(path)
        check(len(channels) == (2 if loop else 1), f"{name} channel count")
        n = len(channels[0])
        check(n == frames(BEDS[name]) if loop else frames(.08) < n < frames(1.5), f"{name} length")
        # Standard wave writer emits only RIFF, fmt and data. Reject attached metadata.
        check(path.stat().st_size == 44 + 2 * len(channels) * n, f"{name} unexpected chunks")
        peak = db(max(max(map(abs, x)) for x in channels))
        check(-36 < peak <= -8, f"{name} peak {peak:.2f}")
        check(all(abs(sum(x) / n) < .001 for x in channels), f"{name} DC offset")
        print(f"{name} {n / RATE:.3f}s | peak {peak:.2f}, RMS {db(rms(channels[0])):.2f} dBFS")
        if loop:
            check_bed(channels, name)
        else:
            groups[name[:-2]].append(check_one(channels[0], name))
    check(not names, f"Missing manifest entries {names}")
    for group, attacks in groups.items():
        similarity = max(abs(correlation(x, y)) for x, y in combinations(attacks, 2))
        check(similarity < .85, f"{group} repetitive variants")
        print(f"{group} max absolute attack correlation {similarity:.3f}")
    print(f"Checked {len(cues)} source WAVs")


if __name__ == "__main__":
    main()

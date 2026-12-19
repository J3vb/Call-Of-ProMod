"""Check hydrated interface audio without importing it into Unreal or playing it."""

import argparse
import json
import math
import struct
import wave
from itertools import combinations

from render import ACTIONS, DURATION, PREVIEW, RATE, REEL, SOURCE, frame


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def db(value):
    return 20 * math.log10(value / 32768) if value else -math.inf


def inspect(path, seconds, channels, target=None):
    with wave.open(str(path), "rb") as wav:
        shape = (wav.getframerate(), wav.getsampwidth(), wav.getnchannels(), wav.getnframes())
        require(shape == (48000, 2, channels, round(48000 * seconds)), f"{path.name}: wrong PCM shape {shape}")
        data = wav.readframes(wav.getnframes())
    size = channels * frame(seconds)
    require(len(data) == 2 * size and path.stat().st_size == 44 + len(data),
            f"{path.name}: truncated data or extra metadata")
    values = struct.unpack(f"<{size}h", data)
    peak = db(max(map(abs, values)))
    rms = db(math.sqrt(sum(x * x for x in values) / size))
    require(peak < -6 and rms > -45, f"{path.name}: level outside preview budget")
    if target is not None:
        require(abs(peak - target) < .02, f"{path.name}: expected {target} dBFS")
    lead = tail = 0
    for channel in range(channels):
        samples = values[channel::channels]
        require(samples[0] == samples[-1] == 0, f"{path.name}: nonzero boundary")
        require(abs(sum(samples) / len(samples)) < 33, f"{path.name}: DC above -60 dBFS")
        require(max(abs(a - b) for a, b in zip(samples, samples[1:])) < 8192,
                f"{path.name}: large step between samples")
        # -60 dBFS threshold. Report worst channel in milliseconds.
        first = next((i for i, x in enumerate(samples) if abs(x) > 32), len(samples))
        end = next((i for i, x in enumerate(reversed(samples)) if abs(x) > 32), len(samples))
        lead = max(lead, first * 1000 / RATE)
        tail = max(tail, end * 1000 / RATE)
    if target is not None:
        require(lead <= 10 and tail <= (400 if channels == 2 else 45),
                f"{path.name}: excessive silence {lead:.1f}/{tail:.1f} ms")
    print(f"{path.stem:20} {seconds:5.3f}s  peak {peak:5.1f}  RMS {rms:5.1f} dBFS  "
          f"lead/tail {lead:5.1f}/{tail:5.1f} ms")
    return values, rms


def similarity(a, b):
    return abs(sum(x * y for x, y in zip(a, b, strict=True))) / math.sqrt(
        sum(x * x for x in a) * sum(y * y for y in b))


def check(previews):
    expected = {}
    effects = {}
    for action, (count, seconds, peak) in ACTIONS.items():
        group = []
        levels = []
        for variant in range(1, count + 1):
            name = f"{action}{variant:02d}"
            expected[f"Interface.Menu.{name}"] = f"{name}.wav"
            samples, rms = inspect(SOURCE / f"{name}.wav", seconds, 1, peak)
            effects[name] = samples
            group.append(samples)
            levels.append(rms)
        corr = max(similarity(a, b) for a, b in combinations(group, 2))
        spread = max(levels) - min(levels)
        print(f"  {action}: max absolute zero-lag correlation {corr:.3f}, RMS spread {spread:.2f} dB")
        require(corr < .95 and spread < 3, f"{action}: check variation and balance")

    music, _ = inspect(SOURCE / "Lockyard.wav", DURATION, 2, -18)
    expected["Interface.Music.Lockyard"] = "Lockyard.wav"
    cues = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))["cues"]
    require(len(cues) == len(expected) and {c["id"]: c["file"] for c in cues} == expected,
            "Cue inventory or IDs changed")
    require(all(c["spatial"] is False and c["loop"] is False for c in cues),
            "All menu cues must be local non-spatial one-shots")
    require(set(expected.values()) == {p.name for p in SOURCE.glob("*.wav")}, "Unexpected WAV")

    # Worst-case sample bound at unity for two different gestures plus music.
    peaks = sorted((max(map(abs, s)) for s in effects.values()), reverse=True)
    bound = db(sum(peaks[:2]) + max(map(abs, music)))
    print(f"{len(cues)} non-spatial one-shots. Two effects + music bound: {bound:.1f} dBFS")
    require(bound < -3, "Review concurrent playback headroom")
    if previews:
        dry, _ = inspect(PREVIEW / "Interface.wav", DURATION, 1)
        mix, _ = inspect(PREVIEW / "Interface-Lockyard.wav", DURATION, 2)
        require({name for _, name in REEL} == effects.keys(), "Preview misses variants")
        reference = [0] * len(dry)
        for at, name in REEL:
            for i, sample in enumerate(effects[name], frame(at)):
                reference[i] += round(sample * 10 ** (4 / 20))
        # Reconstruct from quantized WAVs instead of render buffers.
        require(max(abs(a - b) for a, b in zip(reference, dry)) <= 2, "Wrong dry reel")
        require(max(abs(x - music[i] - dry[i // 2]) for i, x in enumerate(mix)) <= 1,
                "Preview mix is out of sync")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previews", action="store_true", help="Also verify the generated local reels")
    check(parser.parse_args().previews)

"""Measure the rendered shots. Needs numpy."""

from itertools import combinations
import wave

import numpy as np

from . import entries, guns
from .engine import RATE, frames, loudness

WORLD_PEAK, TAIL_PEAK = .57, .50


def read(bank):
    clips = {}
    for (name, action, take, channels), entry in entries():
        with wave.open(str(bank / entry["file"])) as f:
            if f.getparams()[:3] != (channels, 2, RATE):
                raise ValueError(entry["id"])
            clips[name, action, take] = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, channels) / 32768
    extra = {str(p.relative_to(bank).as_posix()) for p in bank.rglob("*.wav")} - {e["file"] for _, e in entries()}
    if extra:
        raise ValueError(f"Not in the manifest: {sorted(extra)}")
    return clips


def owner_peak(clips, name, interval):
    """The highest sample for any order of takes, with the shots before it still sounding."""
    bounds = np.zeros((2, frames(interval)))
    for action in ("World", "Local"):
        takes = np.stack([clip[:, 0] for (gun, cue, _), clip in clips.items() if (gun, cue) == (name, action)])
        for start in range(0, takes.shape[1], frames(interval)):
            part = takes[:, start:start + frames(interval)]
            bounds[0, :part.shape[1]] += np.minimum(0., part.min(0))
            bounds[1, :part.shape[1]] += np.maximum(0., part.max(0))
    return np.abs(bounds).max()


def likeness(a, b):
    """Highest correlation of two takes within 2 ms."""
    n = min(len(a), len(b))
    size = 1 << (2 * n).bit_length()
    both = np.fft.irfft(np.fft.rfft(a[:n], size) * np.conj(np.fft.rfft(b[:n], size)), size)
    near = np.abs(np.r_[both[:97], both[-96:]]).max()
    return near / np.sqrt((a[:n] ** 2).sum() * (b[:n] ** 2).sum())


def print_of(clip):
    """Loudness per third of an octave and over time, without the level."""
    power = np.abs(np.fft.rfft(clip, 1 << 16)) ** 2
    hz = np.fft.rfftfreq(1 << 16, 1 / RATE)
    edges = 50. * 2. ** (np.arange(26) / 3)
    bands = np.array([10 * np.log10(power[(hz >= a) & (hz < b)].mean() + 1e-12) for a, b in zip(edges, edges[1:])])
    curve = np.array([10 * np.log10((part ** 2).mean() + 1e-7) for part in np.array_split(clip[:frames(.3)], 24)])
    return np.r_[bands - bands.mean(), curve - curve.mean()]


def verify(clips):
    trouble = []
    for (name, action, take), clip in clips.items():
        tag = f"{name}.{action}{take:02d}"
        if clip[0].any() or clip[-1].any() or abs(clip.mean()) > 1e-3:
            trouble.append(f"{tag}: edge or offset")
        limit = TAIL_PEAK if name.startswith("Tail") else WORLD_PEAK
        if not .1 < np.abs(clip).max() < limit:
            trouble.append(f"{tag}: peak {np.abs(clip).max():.3f}")
    groups = {}
    for (name, action, _), clip in clips.items():
        groups.setdefault((name, action), []).append(clip[:, 0])
    for (name, action), takes in groups.items():
        close = max(likeness(a, b) for a, b in combinations(takes, 2))
        if close >= .90:
            trouble.append(f"{name}.{action}: two takes are nearly the same, {close:.2f}")
    prints = {}
    for name, gun in guns().items():
        # Two layers on the weapon bus at .115 of full scale. Leave plenty for everybody else.
        peak = owner_peak(clips, name, gun.CADENCE)
        if peak * .115 > .25:
            trouble.append(f"{name}: {peak:.2f} at its rate of fire")
        prints[name] = np.mean([print_of(clip) for clip in groups[name, "World"]], 0)
    pairs = sorted((np.sqrt(((prints[a] - prints[b]) ** 2).mean()), a, b) for a, b in combinations(prints, 2))
    print("Most alike:", ", ".join(f"{a} and {b} {d:.1f} dB" for d, a, b in pairs[:8]))
    for name in guns():
        print(f"{name}: {np.mean([loudness(clip) for clip in groups[name, 'World']]):.1f} dB")
    print(f"{len(clips)} clips, {sum(c.size for c in clips.values()) * 2 / 1e6:.1f} MB")
    if trouble:
        raise ValueError("\n".join(trouble))

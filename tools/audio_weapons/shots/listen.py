"""Listening scenes, mixed the way the game does it. Needs numpy; MP3 needs ffmpeg."""

import numpy as np

from .engine import RATE, frames, unit

# The same numbers as in MixPolicy.h: the gain of a shot and that of a tail.
SHOT_GAIN = .115
TAIL_GAIN = .055


def scene(shots, seconds, world, local, tail):
    """Stereo as the shooter hears it. Every new tail lets the last one fade within 80 ms."""
    out = np.zeros((frames(seconds), 2))

    def add(at, clip, gain, stop=None):
        start = frames(at)
        clip = np.asarray(clip, float)
        clip = np.stack([clip, clip], 1) if clip.ndim == 1 else clip.T.copy()
        if stop is not None:
            n = frames(stop - at)
            if n < len(clip):
                ramp = min(frames(.08), len(clip) - n)
                clip = clip[:n + ramp].copy()
                clip[n:] *= np.linspace(1., 0., ramp)[:, None]
        end = min(len(out), start + len(clip))
        out[start:end] += gain * clip[:end - start]

    for i, at in enumerate(shots):
        add(at, world[i % len(world)], SHOT_GAIN)
        if local:
            add(at, local[i % len(local)], SHOT_GAIN)
        if tail:
            add(at, tail[i % len(tail)], TAIL_GAIN, shots[i + 1] if i + 1 < len(shots) else None)
    return out


def rhythm(cadence, action, start=.05):
    """Moments for one shot, then a burst or two aimed shots."""
    if action == "auto":
        return [start] + [start + 1.6 + i * cadence for i in range(4)] + [start + 3.6 + i * cadence for i in range(12)]
    if action == "burst":
        return [start + turn * 1.6 + i * cadence for turn in range(3) for i in range(3)]
    if action == "semi":
        return [start, start + 1.6, start + 1.6 + 2.2 * max(cadence, .1), start + 1.6 + 4.6 * max(cadence, .1)]
    return [start, start + max(2.2, cadence + 1.2)]

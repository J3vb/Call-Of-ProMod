"""Measure the rendered reloads. Needs numpy."""

from itertools import combinations
import wave

import numpy as np

from ..shots.engine import RATE, frames, loudness
from ..shots.verify import likeness
from . import EVERY, entries
from .recipe import LEAD

PEAK = .50
SOFT = "Draw", "Holster"  # Cloth has no contact and sounds the same for every gun.


def read(bank):
    clips = {}
    for key, entry in entries():
        with wave.open(str(bank / entry["file"])) as f:
            if f.getparams()[:3] != (1, 2, RATE):
                raise ValueError(entry["id"])
            clips[key] = np.frombuffer(f.readframes(f.getnframes()), "<i2") / 32768
    extra = {p.relative_to(bank).as_posix() for p in bank.rglob("*.wav")} - {e["file"] for _, e in entries()}
    if extra:
        raise ValueError(f"Not in the manifest: {sorted(extra)}")
    return clips


def verify(clips):
    trouble, groups = [], {}
    for (name, action, take), clip in clips.items():
        tag, peak = f"{name}.{action}{take:02d}", np.abs(clip).max()
        groups.setdefault(action, {}).setdefault(name, []).append(clip)
        if clip[0] or clip[-1] or abs(clip.mean()) > 1e-3:
            trouble.append(f"{tag}: edge or offset")
        if not .05 < peak <= PEAK:
            trouble.append(f"{tag}: peak {peak:.3f}")
        elif abs(loudness(clip) - EVERY[name][action].loud) > .5 and peak < PEAK - .01:
            trouble.append(f"{tag}: loudness {loudness(clip):.1f} dB")
        # The slide before a contact and what falls after it may be heard, but the contact has to stand out.
        if action not in SOFT and np.abs(clip[frames(LEAD - .02):frames(LEAD + .04)]).max() < .6 * peak:
            trouble.append(f"{tag}: the contact is not at {LEAD} s")
    for action, guns in groups.items():
        for name, takes in guns.items():
            close = max((likeness(a, b) for a, b in combinations(takes, 2)), default=0.)
            if close >= .90:
                trouble.append(f"{name}.{action}: two takes are nearly the same, {close:.2f}")
        if action in SOFT or len(guns) < 2:
            continue
        close, a, b = max((max(likeness(x, y) for x in guns[a] for y in guns[b]), a, b) for a, b in combinations(guns, 2))
        print(f"{action}: {a} and {b} are most alike, {close:.2f}")
        if close >= .80:
            trouble.append(f"{action}: {a} and {b} sound the same")
    print(f"{len(clips)} clips, {sum(clip.size for clip in clips.values()) * 2 / 1e6:.1f} MB")
    if trouble:
        raise ValueError("\n".join(trouble))

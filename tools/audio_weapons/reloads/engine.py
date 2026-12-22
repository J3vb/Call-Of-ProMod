"""Build the contacts of a reload from free recordings of real guns. Needs numpy, ffmpeg and the sound library."""

from functools import lru_cache
import subprocess

import numpy as np

from ..shots import engine
from ..shots.engine import RATE, frames, highpass, loudness, lowpass, press, ratio, sweep, thicken, tone, unit
from . import CLOTH
from .recipe import LEAD


@lru_cache(maxsize=None)
def cloth(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(CLOTH / f"{name}.ogg"), "-ac", "1",
                          "-ar", str(RATE), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def cut(name, ms, before, after, semitones):
    """A contact with what comes before and after it. The contact itself lands on `before`."""
    x = cloth(name) if name.startswith("cloth") else engine.load(name)[:, 0]
    if ms:
        around = max(0, round(ms * RATE / 1000) - frames(.02))
        at = around + int(np.argmax(np.abs(x[around:around + frames(.04)])))
    else:
        at = int(np.argmax(np.abs(x)))
    speed = ratio(semitones)
    if speed > 1.:
        first = max(0, at - frames(before * speed) - RATE // 10)
        x = lowpass(x[first:at + frames(after * speed) + RATE // 10], 22000. / speed)
        at -= first
    points = at + (np.arange(frames(before) + frames(after)) - frames(before)) * speed
    base = np.floor(points).astype(int)
    f = points - base
    p = [np.where((base + k >= 0) & (base + k < len(x)), x[np.clip(base + k, 0, len(x) - 1)], 0.) for k in (-1, 0, 1, 2)]
    out = p[1] + .5 * f * (p[2] - p[0] + f * (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3] + f * (3 * (p[1] - p[2]) + p[3] - p[0])))
    out = unit(highpass(out, 75., 3))
    rise, fall = min(frames(.012), frames(before) // 2), min(frames(.12), frames(after) // 2)
    out[:rise] *= np.linspace(0., 1., rise)
    out[-fall:] *= .5 + .5 * np.cos(np.pi * np.linspace(0., 1., fall))
    return out


def layers(contact, take, rng, length):
    """The contacts of all layers as recorded, and the same an octave lower."""
    close, deep = np.zeros(length), np.zeros(length)
    for hit in contact.hits:
        places = hit.list()
        again, i = divmod(take - 1, len(places))
        name, ms = places[i]
        # The same place a second time is a little higher or lower.
        pitch = hit.pitch + rng.uniform(-.25, .25) + (0., .8, -.8, 1.4)[again]
        gain = hit.gain * rng.uniform(.92, 1.08)
        start = frames(LEAD + hit.at * rng.uniform(.93, 1.07)) - frames(hit.before)
        skip, first = max(0, -start), max(0, start)
        for mix, octave in (close, 0.), (deep, -12.):
            part = cut(name, ms, hit.before, hit.after, pitch + octave)[skip:skip + length - first]
            mix[first:first + len(part)] += gain * part
    return unit(close), unit(lowpass(deep, 1100., 3))


def make(name, action, contact, take):
    rng = engine.seed("Reload", name, action, take)
    length = frames(LEAD + contact.tail)
    close, deep = layers(contact, take, rng, length)
    mix = press(unit(close + contact.body * deep), contact.density)
    # The recordings go up to 20 kHz. That much air sounds like glass.
    mix = unit(tone(tone(mix, [(500., 0.), (2200., 2.), (7000., 0.), (14000., -6.)]), contact.tone))
    start, end, level, decay = contact.weight
    if level:
        low = level * sweep(length - frames(LEAD), start * rng.uniform(.97, 1.03), end, decay)
        # Some recordings are all needles. Without this the weight becomes louder than the contact.
        mix[frames(LEAD):] += low * min(1., np.sqrt(.4 * (mix ** 2).sum() / (low ** 2).sum()))
    t = np.arange(length - frames(LEAD)) / RATE
    for hz, high, decay in contact.ring:
        mix[frames(LEAD):] += high * rng.uniform(.9, 1.1) * np.sin(2 * np.pi * hz * rng.uniform(.994, 1.006) * t) * np.exp(-t / decay)
    ramp = frames(.08)
    mix[-ramp:] *= .5 + .5 * np.cos(np.pi * np.linspace(0., 1., ramp))
    # Thin clicks get lost behind a shot. Saturate a little, then set the loudness.
    mix = thicken(unit(mix), -16.)
    mix *= 10 ** ((contact.loud - loudness(mix)) / 20)
    mix *= min(1., .5 / np.abs(mix).max())
    mix[0] = mix[-1] = 0.
    return mix

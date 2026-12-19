"""Small offline synthesis helpers. Floating point until the final PCM write."""

from array import array
from math import cos, exp, log10, pi, sin, sqrt, tau
from pathlib import Path
import sys
import wave

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "ArtSource/Audio/Environment"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"
RATE = 48000


def frames(seconds):
    return round(seconds * RATE)


def silence(seconds):
    return array("f", [0.0]) * frames(seconds)


def rms(x):
    return sqrt(sum(v * v for v in x) / len(x))


def db(value):
    return 20 * log10(max(1e-8, value))


def gain(x, factor):
    return array("f", (v * factor for v in x))


def add(x, layer, at=0, level=1):
    start = frames(at)
    for i, v in enumerate(layer, start):
        if i >= len(x):
            break
        x[i] += level * v


def band(rng, n, hz, q=0.8):
    """Band-pass white noise through a two-pole resonator, unit RMS."""
    w = tau * hz / RATE
    a = sin(w) / (2 * q)
    k, b, c = a / (1 + a), 2 * cos(w) / (1 + a), (a - 1) / (1 + a)
    out = array("f")
    random = rng.random
    x1 = x2 = y1 = y2 = 0.0
    for _ in range(n):
        x = random() - 0.5
        y = k * (x - x2) + b * y1 + c * y2
        out.append(y)
        y2, y1, x2, x1 = y1, y, x1, x
    return gain(out, 1 / rms(out))


def burst(x, rng, at, hz, q, attack, decay, level):
    n = min(len(x) - frames(at), frames(7 * decay))
    if n <= 0:
        return
    noise = band(rng, n, hz, q)
    for i in range(n):
        t = i / RATE
        noise[i] *= (1 - exp(-t / attack)) * exp(-t / decay)
    add(x, noise, at, level)


def ring(x, at, hz, decay, level):
    start = frames(at)
    for i in range(min(len(x) - start, frames(8 * decay))):
        t = i / RATE
        x[start + i] += level * sin(tau * hz * t) * (1 - exp(-t / .00045)) * exp(-t / decay)


def edges(x, attack, release):
    for i in range(frames(attack)):
        x[i] *= sin(i * pi / (2 * frames(attack))) ** 2
    for i in range(frames(release)):
        x[-1 - i] *= sin(i * pi / (2 * frames(release))) ** 2


def finish(x, peak):
    edges(x, .00035, .038)
    x = gain(x, 10 ** (peak / 20) / max(map(abs, x)))
    # Keep a little room beyond the last quiet decay and close on digital zero.
    tail = next(i for i, v in enumerate(reversed(x)) if abs(v) > .001)
    if tail > frames(.07):
        x = x[:len(x) - tail + frames(.07)]
        edges(x, 0, .065)
    return x


def write(path, *channels):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = array("h", (round(v * 32767) for pair in zip(*channels, strict=True) for v in pair))
    if sys.byteorder != "little":
        data.byteswap()
    with wave.open(str(path), "wb") as w:
        w.setparams((len(channels), 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes(data.tobytes())


def read(path):
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2 or w.getframerate() != RATE or w.getcomptype() != "NONE":
            raise ValueError(f"{path.name} requires 48 kHz PCM16")
        count = w.getnchannels()
        samples = array("h")
        samples.frombytes(w.readframes(w.getnframes()))
        if len(samples) != w.getnframes() * count:
            raise ValueError(f"{path.name} truncated")
    if sys.byteorder != "little":
        samples.byteswap()
    return [gain(samples[c::count], 1 / 32767) for c in range(count)]

"""Cut, clean and layer recordings. Mono arrays at 48 kHz, levels in dB."""

from fractions import Fraction
from functools import lru_cache

import numpy as np
from scipy.signal import butter, fftconvolve, istft, lfilter, resample_poly, sosfilt, stft
import soundfile

from . import library

RATE = 48000
FOLDER = None
USED = set()


def frames(seconds):
    return int(seconds * RATE)


def ratio(db):
    return 10 ** (db / 20)


@lru_cache(None)
def whole(name):
    sound, rate = soundfile.read(library.path(FOLDER, name), always_2d=True)
    step = Fraction(RATE, rate)
    return resample_poly(sound.mean(1), step.numerator, step.denominator)


def load(name, start=0., end=None):
    USED.add(name)
    return whole(name)[frames(start):None if end is None else frames(end)].copy()


def loads(pattern, numbers):
    return [load(pattern.format(n)) for n in numbers]


def highpass(x, hz, order=2):
    return sosfilt(butter(order, hz, "high", fs=RATE, output="sos"), x)


def lowpass(x, hz, order=2):
    return sosfilt(butter(order, hz, "low", fs=RATE, output="sos"), x)


def bell(x, hz, db, q=1.):
    a = 10 ** (db / 40)
    w = 2 * np.pi * hz / RATE
    alpha, c = np.sin(w) / (2 * q), np.cos(w)
    b = np.array([1 + alpha * a, -2 * c, 1 - alpha * a])
    d = np.array([1 + alpha / a, -2 * c, 1 - alpha / a])
    return lfilter(b / d[0], d / d[0], x)


def pitch(x, factor):
    """Play faster or slower, so a small thing becomes a big one."""
    step = Fraction(1 / factor).limit_denominator(200)
    return resample_poly(x, step.numerator, step.denominator)


def glide(x, start, end, bend=.3):
    """Play with a changing speed, like something that flies past."""
    seconds = np.arange(int(len(x) / min(start, end))) / RATE
    speed = end + (start - end) * np.exp(-seconds / bend)
    at = np.cumsum(speed)
    at = at[at < len(x) - 1]
    return np.interp(at, np.arange(len(x)), x)


def fade(x, attack=.002, release=.03):
    x = x.copy()
    a, r = min(frames(attack), len(x)), min(frames(release), len(x))
    x[:a] *= np.linspace(0, 1, a)
    x[len(x) - r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return x


def decay(x, seconds, hold=0.):
    """Fall 60 dB in this time, after the hold."""
    return x * 10 ** (-3 * np.maximum(0, np.arange(len(x)) / RATE - hold) / seconds)


def loudness(x, window=.05):
    """The loudest 50 ms, with less weight for the bass."""
    power = np.convolve(highpass(x, 250, 1) ** 2, np.ones(frames(window)) / frames(window))
    return 10 * np.log10(power.max() + 1e-12)


def level(x, db):
    return x * ratio(db - loudness(x))


def drive(x, amount):
    return np.tanh(x * amount) / np.tanh(amount)


def clean(x, depth=14):
    """Take out the steady noise of a field recording."""
    _, _, spectrum = stft(x, RATE, nperseg=1024, noverlap=768)
    size = abs(spectrum)
    floor = np.percentile(size, 12, axis=1, keepdims=True) * 1.6
    gain = np.clip((size / (floor + 1e-9) - 1) / 2, ratio(-depth), 1)
    gain = (gain + np.roll(gain, 1, 1) + np.roll(gain, -1, 1) + np.roll(gain, 1, 0) + np.roll(gain, -1, 0)) / 5
    return istft(spectrum * np.minimum(1, gain), RATE, nperseg=1024, noverlap=768)[1][:len(x)]


def onsets(x, gap, rise):
    hop = 240
    y = highpass(x, 150)
    n = len(y) // hop
    curve = 20 * np.log10(np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-6)
    low, high = np.percentile(curve, 20), np.percentile(curve, 99)
    line = low + (high - low) * rise
    found, last = [], -1e9
    for i in range(1, n):
        if curve[i] > line >= curve[i - 1] and (i - last) * hop / RATE > gap:
            found.append(i * hop / RATE)
            last = i
    return found


@lru_cache(None)
def _cuts(name, count, length, gap, rise, cleaned):
    x = clean(whole(name)) if cleaned else whole(name)
    at = onsets(x, gap, rise)
    hits = []
    for k, start in enumerate(at):
        end = min(start + length, at[k + 1] - .03 if k + 1 < len(at) else 1e9, len(x) / RATE)
        if end - start >= length * .55:
            hits.append(fade(x[max(0, frames(start - .012)):frames(end)], .004, .08))
    middle = np.median([loudness(hit) for hit in hits])
    hits.sort(key=lambda hit: abs(loudness(hit) - middle))
    if len(hits) < count:
        raise ValueError(f"{name} has {len(hits)} separate hits, not {count}")
    return hits[:count]


def cuts(name, count, length, gap=.2, rise=.45, cleaned=True):
    """The most even separate hits of a long recording."""
    USED.add(name)
    return [hit.copy() for hit in _cuts(name, count, length, gap, rise, cleaned)]


def attack(x, before=.003):
    """Start just before the loudest sample."""
    return x[max(0, abs(x).argmax() - frames(before)):]


def mix(*layers):
    """Layers of samples and their start in seconds."""
    out = np.zeros(max(frames(at) + len(x) for x, at in layers))
    for x, at in layers:
        out[frames(at):frames(at) + len(x)] += fade(x, .0002, .02)
    return out


def finish(x, db, peak=-6.4, release=.04):
    """Set the loudness and round off the peaks above the knee."""
    x = level(fade(highpass(x, 35), .001, release), db)
    top = ratio(peak)
    knee = top * .7
    if abs(x).max() > knee:
        over = abs(x) > knee
        x[over] = np.sign(x[over]) * (knee + (top - knee) * np.tanh((abs(x[over]) - knee) / (top - knee)))
    # No silence in front: a cue has to answer at once.
    start = max(0, np.flatnonzero(abs(x) > .02 * abs(x).max())[0] - frames(.004))
    x = fade(x[start:np.flatnonzero(abs(x) > ratio(-62))[-1] + frames(.02)], .001, release)
    return fade(x - x.mean(), .001, release)


def loop(x, seconds, overlap):
    """Fold the end over the start with equal power."""
    n, m = frames(seconds), frames(overlap)
    if len(x) < n + m:
        raise ValueError(f"A loop of {seconds} s needs {seconds + overlap} s")
    angle = np.linspace(0, np.pi / 2, m)
    out = x[:n].copy()
    out[:m] = x[n:n + m] * np.cos(angle) + x[:m] * np.sin(angle)
    return out


def even(x, window=1.5, amount=.7):
    """Take most of the slow swell out of a field recording."""
    n = frames(window)
    power = fftconvolve(np.pad(x ** 2, n, mode="reflect"), np.hanning(n) / np.hanning(n).sum(), "same")[n:-n]
    curve = np.sqrt(np.maximum(power, 1e-12))
    return x * (np.median(curve) / curve) ** amount

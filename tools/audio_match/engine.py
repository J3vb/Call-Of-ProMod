"""Cut, tune, filter and layer recordings. Times are in seconds, levels in dB. Needs numpy."""

from array import array
import sys
import wave

import numpy as np

RATE = 48000


def db(x):
    return 10 ** (x / 20)


def spectrum(x, gain, tail=.05):
    """Filter with a gain per frequency and minimum phase, so nothing sounds before the front."""
    size = 1 << (len(x) + round(tail * RATE) - 1).bit_length()
    hz = np.fft.rfftfreq(size, 1 / RATE)
    cepstrum = np.fft.irfft(np.log(np.maximum(gain(np.maximum(hz, 1.)), 1e-4)), size)
    fold = np.zeros(size)
    fold[0] = fold[size // 2] = 1.
    fold[1:size // 2] = 2.
    return np.fft.irfft(np.fft.rfft(x, size) * np.exp(np.fft.rfft(cepstrum * fold)), size)[:len(x)]


def low(x, hz, order=2):
    return spectrum(x, lambda f: 1 / np.sqrt(1 + (f / hz) ** (2 * order)))


def high(x, hz, order=2):
    return spectrum(x, lambda f: 1 / np.sqrt(1 + (hz / f) ** (2 * order)))


def tone(x, *points):
    """Equalizer through (hz, dB) points."""
    hz, level = zip(*points)
    return spectrum(x, lambda f: db(np.interp(np.log(f), np.log(hz), level)))


def tune(x, semitones):
    """Play faster or slower, like tape."""
    speed = 2 ** (semitones / 12)
    if speed > 1:
        x = low(x, 21000 / speed, 6)
    at = np.arange(int((len(x) - 1) / speed)) * speed
    i = at.astype(int)
    f = at - i
    p = np.pad(x, (1, 3))
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


def level(x, seconds=.004):
    n = max(3, round(seconds * RATE))
    return np.sqrt(np.convolve(x * x, np.ones(n) / n, "same"))


def front(x, lead=.0006, threshold=.12, near=None):
    """Drop everything before the hit. near looks for the front of the loudest hit only."""
    e = level(x, .0008)
    first = 0
    if near:
        first = max(0, int(e.argmax()) - round(near * RATE))
    first += int(np.argmax(e[first:] > threshold * e.max()))
    return x[max(0, first - round(lead * RATE)):]


def decay(x, seconds, hold=0.):
    """Fall by 20 dB in the given time after the hold."""
    t = np.maximum(0, np.arange(len(x)) / RATE - hold)
    return x * 10 ** (-t / seconds)


def fade(x, seconds, into=0., stop=None):
    x = x[:None if stop is None else round(stop * RATE)].copy()
    n = min(len(x), round(seconds * RATE))
    x[len(x) - n:] *= .5 + .5 * np.cos(np.pi * np.arange(1, n + 1) / n)
    n = min(len(x), round(into * RATE))
    x[:n] *= .5 - .5 * np.cos(np.pi * np.arange(n) / max(1, n))
    return x


def loud(x):
    """Loudest 40 ms in dB."""
    n = min(len(x), round(.04 * RATE))
    return 10 * np.log10(np.convolve(x * x, np.ones(n) / n, "valid").max() + 1e-12)


def at(x, target):
    """Set the loudest 40 ms."""
    return x * db(target - loud(x))


def drive(x, amount):
    top = np.abs(x).max()
    return np.tanh(x * amount / top) / np.tanh(amount) * top


def press(x, amount, seconds=.012):
    """Even out the level. 0 does nothing, 1 is flat."""
    e = level(x, seconds)
    return x * (e / e.max() + .003) ** -amount


def layer(length, *parts):
    """Sum of (time, samples)."""
    out = np.zeros(round(length * RATE))
    for time, x in parts:
        i = round(time * RATE)
        n = min(len(x), len(out) - i)
        if n > 0:
            out[i:i + n] += x[:n]
    return out


def convolve(x, y):
    size = 1 << (len(x) + len(y) - 2).bit_length()
    return np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(y, size), size)


def room(x, wet, seconds, seed=1, damp=2600., rumble=180., predelay=.012):
    """A concrete space behind the hit."""
    n = round(seconds * 1.3 * RATE)
    noise = np.random.default_rng(seed).standard_normal(n)
    t = np.arange(n) / RATE
    dark = low(noise, damp * .35, 1) * 10 ** (-3 * t / seconds)
    air = high(low(noise, damp * 2.2, 1), damp * .35, 1) * 10 ** (-3 * t / (seconds * .55))
    space = high(dark * 1.6 + air, rumble, 1) * np.minimum(1, t / .004)
    space /= np.sqrt((space ** 2).sum())
    tail = convolve(x, space)[:len(x)]
    skip = round(predelay * RATE)
    return x + wet * np.concatenate((np.zeros(skip), tail[:len(x) - skip]))


def finish(x, peak, release=.02, floor=-50.):
    """Take out DC and sub, drop the silent end, close both edges and set the peak."""
    x = high(x, 28, 2)
    e = level(x, .01)
    end = len(x) - int(np.argmax(e[::-1] > e.max() * db(floor)))
    x = fade(x[:end], release, .0004)
    x = x - x.mean() * (np.abs(x) > 0)
    x[0] = x[-1] = 0
    return array("h", np.round(x * db(peak) / np.abs(x).max() * 32767).astype(int).tolist())


def write_wave(path, pcm, channels=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, 2, RATE, 0, "NONE", "not compressed"))
        if sys.byteorder != "little":
            pcm = pcm[:]
            pcm.byteswap()
        stream.writeframes(pcm.tobytes())

"""Original mono pressure, material and movement synthesis. Times in seconds."""

from math import cos, exp, pi, sin, sqrt, tanh, tau
from random import Random

RATE = 48000


def frames(seconds):
    return round(seconds * RATE)


def highpass(samples, hz):
    pole = exp(-tau * hz / RATE)
    low = 0.0
    for x in samples:
        low += (x - low) * (1 - pole)
        yield x - low


class Voice:
    def __init__(self, duration, seed, pitch):
        self.samples = [0.] * frames(duration)
        self.rng = Random(seed)
        self.pitch = pitch * self.rng.uniform(.96, 1.04)

    def jitter(self, value, spread=.11):
        return value * self.rng.uniform(1 - spread, 1 + spread)

    def noise(self, start, hz, q, gain, decay, attack=.00025, length=None):
        """A resonant band of turbulent air, or a full bow-shaped scrape."""
        begin = frames(start)
        n = min(len(self.samples) - begin, frames(length or decay * 6))
        freq = tau * self.jitter(hz, .06) / RATE
        alpha = sin(freq) / (2 * q)
        a = 2 * cos(freq) / (1 + alpha)
        b = (1 - alpha) / (1 + alpha)
        # Scale the difference equation to roughly unit RMS at all bandwidths.
        scale = sqrt(3 * alpha / (1 + alpha))
        step = exp(-1 / (RATE * decay))
        source = self.rng.random
        v1 = v2 = x1 = x2 = 0.
        rise = 1 / (attack * RATE)
        for i in range(n):
            x = source() * 2 - 1
            v = a * v1 - b * v2 + scale * (x - x2)
            v1, v2 = v, v1
            x1, x2 = x, x1
            if length:
                env = sin(pi * i / n) ** 1.45
            else:
                env = min(1., i * rise)
            self.samples[begin + i] += v * gain * env
            if not length:
                gain *= step

    def mode(self, start, hz, gain, decay):
        begin = frames(start)
        step = exp(-1 / (decay * RATE))
        phase = tau * self.jitter(hz, .022) / RATE
        for i in range(min(len(self.samples) - begin, frames(6 * decay))):
            self.samples[begin + i] += gain * sin(phase * i)
            gain *= step

    def knock(self, start, gain, hz, ring=.018):
        """A solid contact followed by inharmonic receiver and spring modes."""
        base = hz * self.pitch
        self.noise(start, 3750, .82, gain * .47, .0026)
        self.noise(start, base * 1.24, 1.3, gain * .49, .010)
        for ratio, level, sustain in ((1, .35, .43), (2.37, .23, .42),
                                      (4.72, .15, .81), (6.28, .13, .52)):
            self.mode(start, base * ratio, gain * self.jitter(level), self.jitter(ring * sustain))
        # A family of closely spaced modes and a bouncing latch keep steel distinct
        # from a pitched wood block. Faint spring vibrations outlive the contact.
        for freq in (2014, 2783, 2861, 4384, 5197):
            self.mode(start, freq * self.pitch, gain * self.jitter(.063, .45), self.jitter(ring * 1.6))
        for delay, level in ((.0042, .37), (.011, .21), (.018, .095)):
            at = start + self.jitter(delay, .3)
            self.noise(at, 4900, 1.52, gain * level, .0028)
            self.noise(at, 1170, 1.12, gain * level, .004)

    def slide(self, start, length, gain, hz, teeth=0):
        """Drag a sleeve or two sprung metal parts, with uneven bearing chatter."""
        metal = hz > 800
        self.noise(start, hz, .76, gain * .46, .01, length=length)
        self.noise(start, hz * 2.4, 1.1, gain * .17, .01, length=length)
        for i in range(teeth):
            t = (i + self.rng.uniform(.12, .88)) / teeth
            at = start + length * (.5 - .5 * cos(pi * t))
            self.noise(at, hz * self.jitter(1.7, .35), 2, self.jitter(gain, .6), .003)
            if metal:
                self.mode(at, 2930 * self.pitch, self.jitter(gain * .52, .65), .011)
                self.noise(at, self.jitter(4400, .32), 3.2, self.jitter(gain, .78), .002)

    def finish(self, peak, drive=1.):
        # Remove infrasonics, round off outliers and fade the very ends.
        pcm = [tanh(x * drive) for x in highpass(self.samples, 39)]
        pcm = list(highpass(pcm, 24))
        for i in range(frames(.009)):
            pcm[i] *= min(1., i / 9)
            pcm[-1 - i] *= .5 - .5 * cos(pi * i / frames(.009))
        scale = peak / max(map(abs, pcm))
        return [v * scale for v in pcm]

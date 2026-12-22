"""Small synthesizer shared by the Match and Interface banks. Standard library only."""

from array import array
import math
from random import Random
import sys
import wave

RATE = 48000


def frames(ms):
    return round(ms * RATE / 1000)


def limit(x):
    """Rational soft clip. Close to tanh and the same on every platform."""
    x = max(-3., min(3., x))
    return x * (27 + x * x) / (27 + 9 * x * x)


class Take:
    """One mono performance. Times and decays are in milliseconds."""

    def __init__(self, name, length):
        self.rng = Random(name)
        self.samples = [0.] * frames(length)

    def near(self, value, spread=.03):
        return value * self.rng.uniform(1 - spread, 1 + spread)

    def tone(self, at, hz, gain, decay, attack=1., hold=0., start=1., glide=12., shape=(1.,)):
        """A sum of harmonics. The pitch moves from start * hz to hz."""
        first = frames(at)
        rise = math.exp(-1 / max(1, frames(attack)))
        drop = math.exp(-1 / frames(decay))
        settle = math.exp(-1 / frames(glide))
        held, edge, level, bend, phase = frames(hold), 1., gain, start - 1, 0.
        step = math.tau * hz / RATE
        parts = [(n, a) for n, a in enumerate(shape, 1) if a and n * hz * max(1, start) < 20000]
        for i in range(first, min(len(self.samples), first + held + frames(9 * decay))):
            x = 0.
            for n, a in parts:
                x += a * math.sin(n * phase)
            self.samples[i] += level * (1 - edge) * x
            phase += step * (1 + bend)
            bend *= settle
            edge *= rise
            if i - first >= held:
                level *= drop

    def noise(self, at, hz, q, gain, decay, attack=.3, hold=0., to=None, glide=60.):
        """Band-pass noise from a state variable filter whose centre can move."""
        first = frames(at)
        rise = math.exp(-1 / max(1, frames(attack)))
        drop = math.exp(-1 / frames(decay))
        settle = math.exp(-1 / frames(glide))
        target, now = to or hz, hz
        held, edge, level, low, band = frames(hold), 1., gain * math.sqrt(q), 0., 0.
        k = 1 / q
        g = math.tan(math.pi * min(now, 20000) / RATE)
        random = self.rng.random
        for n, i in enumerate(range(first, min(len(self.samples), first + held + frames(9 * decay)))):
            if to and not n % 16:
                g = math.tan(math.pi * min(target + (now - target) * settle ** n, 20000) / RATE)
            x = 2 * random() - 1
            v = (band + g * (x - low)) / (1 + g * (g + k))
            u = low + g * v
            band, low = 2 * v - band, 2 * u - low
            self.samples[i] += level * (1 - edge) * k * v
            edge *= rise
            if n >= held:
                level *= drop

    def click(self, at, hz, gain, decay=4.):
        """A small hard contact: a snap, two inharmonic modes and its body."""
        hz = self.near(hz)
        self.noise(at, min(9000, hz * 3.4), .8, 1.5 * gain, 1.1, .05)
        self.tone(at, hz, .62 * gain, decay, .15, start=1.12, glide=2)
        self.tone(at + .3, hz * 2.63, .3 * gain, decay * .6, .1)
        self.tone(at, hz * .37, .35 * gain, decay * 1.4, .3)

    def latch(self, at, hz, gain, decay=22.):
        """Sprung metal closing on metal."""
        hz = self.near(hz)
        self.noise(at, hz * 2.6, .7, 1.7 * gain, 4, .06)
        for ratio, level, ring in ((1, .5, 1), (1.47, .33, .8), (2.09, .3, .9), (3.31, .2, .5), (4.7, .12, .3)):
            self.tone(at, self.near(hz * ratio, .01), level * gain, decay * ring, .12)
        self.tone(at, hz * .21, .6 * gain, 16, .5, start=1.7, glide=6)

    def thump(self, at, hz, gain, decay, start=2.6, glide=14.):
        """A weighted low hit whose pitch falls into place."""
        self.tone(at, hz, gain, decay, .9, start=start, glide=glide, shape=(1, .16, .06))
        self.noise(at, hz * 7, .6, .5 * gain, 9, .3)

    def drive(self, amount):
        """Glue the layers by saturating them together."""
        top = max(map(abs, self.samples)) or 1.
        self.samples = [limit(x * amount / top) for x in self.samples]

    def room(self, wet, decay=260., bright=.45, predelay=6.):
        """A short dense space. The tail stays inside the clip."""
        dry, out = self.samples, [0.] * len(self.samples)
        skip = frames(predelay)
        for delay in (1423, 1637, 1913, 2203, 2539):
            line, memory = [0.] * delay, 0.
            back = 10 ** (-3 * delay / RATE / (decay / 1000))
            slot = 0
            for i in range(skip, len(dry)):
                x = line[slot]
                memory += bright * (x - memory)
                line[slot] = dry[i - skip] + back * memory
                out[i] += x
                slot = slot + 1 if slot + 1 < delay else 0
        for delay in (337, 113):
            line, slot = [0.] * delay, 0
            for i, x in enumerate(out):
                y = line[slot]
                line[slot] = x + .6 * y
                out[i] = y - .6 * line[slot]
                slot = slot + 1 if slot + 1 < delay else 0
        self.samples = [a + wet * .3 * b for a, b in zip(dry, out)]

    def finish(self, peak_db, release=14.):
        """Remove DC, drop silence in 10 ms blocks, close the end and set the peak."""
        previous = filtered = 0.
        data = self.samples
        for i, x in enumerate(data):
            filtered = x - previous + .9975 * filtered
            previous = x
            data[i] = filtered
        top = max(map(abs, data))
        block = frames(10)
        end = len(data)
        while end > 2 * block and max(map(abs, data[end - block:end])) < top * .006:
            end -= block
        del data[end:]
        rise, fall = frames(.3), frames(release)
        for i in range(rise):
            data[i] *= i / rise
        for i in range(fall):
            data[-1 - i] *= .5 - .5 * math.cos(math.pi * i / fall)
        scale = 32767 * 10 ** (peak_db / 20) / max(map(abs, data))
        return array("h", (round(x * scale) for x in data))


def write_wave(path, pcm, channels=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as stream:
        stream.setparams((channels, 2, RATE, 0, "NONE", "not compressed"))
        if sys.byteorder != "little":
            pcm = pcm[:]
            pcm.byteswap()
        stream.writeframes(pcm.tobytes())

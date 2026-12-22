"""Turn free recordings of real guns into shots for the game. Needs numpy and the sound library."""

from functools import lru_cache
from os import getpid
from pathlib import Path
from zlib import crc32
import wave

import numpy as np

RATE = 48000
LIBRARY = None  # Folder with the "Master Tracks", set by the build command.
FRONT = .001  # A shot starts this far into its clip.


def frames(seconds):
    return round(seconds * RATE)


def ratio(semitones):
    return 2. ** (semitones / 12.)


@lru_cache(maxsize=12)
def load(name):
    paths = list(Path(LIBRARY).glob(f"Master Tracks/*/{name}.wav"))
    if len(paths) != 1:
        raise FileNotFoundError(f"{name}.wav in {LIBRARY}")
    cache = Path(LIBRARY) / ".git" / "48k" / f"{name}.npy"
    if cache.exists():
        return np.load(cache)
    with wave.open(str(paths[0])) as f:
        channels, width, rate, count = f.getparams()[:4]
        raw = np.frombuffer(f.readframes(count), np.uint8)
    if width != 3 or rate % RATE:
        raise ValueError(f"{name}: expected 24 bit at a multiple of 48 kHz")
    raw = raw.reshape(-1, 3)
    pcm = (raw[:, 0].astype(np.int32) << 8 | raw[:, 1].astype(np.int32) << 16 | raw[:, 2].astype(np.int32) << 24)
    samples = (pcm / 2. ** 31).reshape(-1, channels)
    step = rate // RATE
    if step > 1:
        # A windowed sinc, long enough to keep everything up to 20 kHz.
        n = np.arange(-32 * step, 32 * step + 1)
        taps = np.sinc(n / step * .92) * np.kaiser(len(n), 9.)
        taps /= taps.sum()
        samples = np.stack([convolve(c, taps)[32 * step:][:len(samples)][::step] for c in samples.T], 1)
    samples = samples.astype(np.float32)
    cache.parent.mkdir(exist_ok=True)
    scratch = cache.with_suffix(f".{getpid()}.npy")
    np.save(scratch, samples)
    scratch.replace(cache)
    return samples


def convolve(a, b):
    n = len(a) + len(b) - 1
    size = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(a, size) * np.fft.rfft(b, size), size)[:n]


def follow(x, seconds):
    """Smooth envelope without delay."""
    n = max(3, frames(seconds) | 1)
    peak = np.lib.stride_tricks.sliding_window_view(np.pad(np.abs(x), n // 2), n).max(1)
    window = np.hanning(n + 2)[1:-1]
    return np.convolve(np.pad(peak, n // 2, mode="edge"), window / window.sum(), "valid")


@lru_cache(maxsize=512)
def onsets(name):
    """Every separate shot in a recording, by the first strong front."""
    x = np.abs(load(name)).max(1)
    strong = np.flatnonzero(x > .30 * x.max())
    starts = [int(strong[0])]
    last = strong[0]
    for i in strong[1:]:
        if i - last > frames(.30):
            starts.append(int(i))
        last = i
    return tuple(starts)


def choices(names):
    """Take 1 uses the first shot of the first recording, take 2 that of the next one, and so on."""
    rows = [[(name, shot, channel) for shot in range(len(onsets(name))) for channel in range(load(name).shape[1])]
            for name in names]
    return [row[i] for i in range(max(map(len, rows))) for row in rows if i < len(row)]


def cut(name, shot, channel, seconds, semitones=0.):
    """One shot, played faster for a higher pitch, with its front at FRONT."""
    x = load(name)[:, channel]
    at = onsets(name)[shot]
    span = x[max(0, at - frames(.02)):at + frames(.06)]
    first = max(0, at - frames(.02)) + int(np.flatnonzero(np.abs(span) > .12 * np.abs(span).max())[0])
    speed = ratio(semitones)
    points = first + (np.arange(frames(seconds)) - frames(FRONT)) * speed
    if speed > 1.:
        x = lowpass(x[max(0, first - RATE // 10):first + int(frames(seconds) * speed) + 100], 22000. / speed)
        points = points - max(0, first - RATE // 10)
    base = np.floor(points).astype(int)
    f = points - base
    p = [np.where((base + k >= 0) & (base + k < len(x)), x[np.clip(base + k, 0, len(x) - 1)], 0.) for k in (-1, 0, 1, 2)]
    out = p[1] + .5 * f * (p[2] - p[0] + f * (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3] + f * (3 * (p[1] - p[2]) + p[3] - p[0])))
    # Another shot in the same file must not come back in the end.
    following = [o for o in onsets(name) if o > at + frames(.2)]
    if following:
        end = int((following[0] - first - frames(.02)) / speed)
        if end < len(out):
            out[max(0, end - frames(.1)):end] *= np.linspace(1., 0., min(end, frames(.1)))
            out[end:] = 0.
    return out / np.abs(out).max()


def spectrum(x, gain):
    """Filter with a gain per frequency and minimum phase, so nothing sounds before the front."""
    size = 1 << (len(x) + RATE // 4 - 1).bit_length()
    hz = np.fft.rfftfreq(size, 1 / RATE)
    magnitude = np.maximum(gain(hz), 1e-4)
    cepstrum = np.fft.irfft(np.log(magnitude), size)
    fold = np.zeros(size)
    fold[0] = fold[size // 2] = 1.
    fold[1:size // 2] = 2.
    return np.fft.irfft(np.fft.rfft(x, size) * np.exp(np.fft.rfft(cepstrum * fold)), size)[:len(x)]


def lowpass(x, hz, order=2):
    return spectrum(x, lambda f: 1 / np.sqrt(1 + (f / hz) ** (2 * order)))


def highpass(x, hz, order=2):
    return spectrum(x, lambda f: 1 / np.sqrt(1 + (hz / np.maximum(f, 1.)) ** (2 * order)))


def tone(x, points):
    if not points:
        return x
    hz, db = zip(*sorted(points))
    return spectrum(x, lambda f: 10 ** (np.interp(np.log(np.maximum(f, 10.)), np.log(hz), db) / 20))


def press(x, density):
    """Hold up the sound behind the front. The raw front is 40 dB above what follows."""
    level = follow(x, .005)
    return x * (level / level.max() + .0008) ** -density


def fade(x, seconds, bend=1.6):
    """Full for a moment, then down to silence at the end of the clip."""
    t = np.arange(len(x)) / RATE / seconds
    return x * np.cos(np.pi / 2 * np.clip((t - .12) / .88, 0., 1.)) ** (2 * bend)


def settle(x, seconds, bands=((130., 1.2, .7), (300., 1.5, .9), (650., 1.4, .8), (1300., 1.15, .5), (2800., .85, .3),
                              (None, .55, .14))):
    """Turn a recorded echo into an even roll. The field of the recordings has two walls that answer
    every shot after 0.2 and 0.87 seconds, which would give all guns away as one place.
    A band is its upper edge, the seconds to fall by 60 dB in a tail of 1.5 seconds and its level."""
    t = np.arange(len(x)) / RATE
    rest = x
    out = np.zeros(len(x))
    for edge, fall, level in bands:
        band = lowpass(rest, edge, 3) if edge else rest
        rest = rest - band
        around = follow(band, .014)
        band = band / (around + 1e-4 * around.max()) ** .92
        out += level * band / follow(band, .05).max() * np.exp(-6.9 * t / (fall * seconds / 1.5))
    return out


def unit(x):
    return x / np.abs(x).max()


def loudness(x):
    """Decibels over 400 ms, with the ear's weight on low and high tones."""
    power = np.abs(np.fft.rfft(x)) ** 2
    hz = np.maximum(np.fft.rfftfreq(len(x), 1 / RATE), 1.)
    weight = (1 + 1.5 / (1 + (1700. / hz) ** 2)) / (1 + (110. / hz) ** 4)
    return 10 * np.log10((power * weight).sum() * 2 / len(x) / frames(.4) + 1e-12)


def thicken(x, target):
    """Saturate until the shot is as loud as asked, while the peak stays the same."""
    low, high = .3, 14.
    for _ in range(12):
        drive = (low * high) ** .5
        y = unit(np.tanh(drive * x))
        low, high = (drive, high) if loudness(y) < target else (low, drive)
    return y


def sweep(length, start, end, decay):
    t = np.arange(length) / RATE
    hz = end + (start - end) * np.exp(-t / (decay * .55))
    return np.sin(2 * np.pi * np.cumsum(hz) / RATE) * np.exp(-t / decay) * np.minimum(1., t / .0012)


def strike(part, seconds=.12, semitones=0.):
    """The loudest contact of a handling recording, with a little of what comes before it."""
    x = load(part.file)
    channel = int(np.argmax(np.abs(x).max(0)))
    x = x[:, channel]
    at = int(np.argmax(np.abs(x)))
    speed = ratio(part.pitch + semitones)
    points = at + (np.arange(frames(seconds)) - frames(.006)) * speed
    out = np.interp(points, np.arange(len(x)), x, 0., 0.)
    out[:48] *= np.linspace(0., 1., 48)
    return fade(unit(highpass(out, 90.)), seconds, 1.)


def finish(x, level):
    x = highpass(x, 32.)
    x = x - x.mean() * np.hanning(len(x)) * 2
    ramp = min(len(x) // 3, frames(.012))
    x[-ramp:] *= .5 + .5 * np.cos(np.pi * np.arange(1, ramp + 1) / ramp)
    x[0] = x[-1] = 0.
    return x * level / np.abs(x).max()


# The recordings are dark. Every shot gets a little more bite.
VOICING = (100., 0.), (200., -2.), (450., 1.), (1200., 2.), (3500., 5.), (9000., 6.)


def spread(take, rng, width):
    """A pitch for this take, well away from that of the others."""
    return width * ((take * 2 % 5) / 2 - 1) + rng.uniform(-.06, .06)


def tint(x, rng, db):
    """No two shots are equally bright: a small own colour per take."""
    return tone(x, [(hz, rng.uniform(-db, db)) for hz in (90., 260., 700., 1800., 4500., 11000.)])


def world(gun, take, rng):
    """The dry shot, close by. No echo: the tail of the place is a sound of its own."""
    s = gun.SHOT
    pitch = s.pitch + spread(take, rng, .3)
    near = choices(s.near)
    body = choices(s.body)
    front = press(cut(*near[take % len(near)], s.seconds, pitch), s.density)
    under = press(cut(*body[(take * 2 + 1) % len(body)], s.seconds, pitch), s.density)
    # The front of the long recording is softened, so that two fronts never flam.
    under = lowpass(under, 5200.)
    mix = unit(front) + s.body_gain * rng.uniform(.85, 1.15) * unit(under)
    for delay, gain in s.fronts:
        n = frames(delay * rng.uniform(.94, 1.06))
        mix[n:] += gain * mix[:len(mix) - n].copy()
    if s.rasp[1]:
        t = np.arange(len(mix)) / RATE
        flutter = np.sin(2 * np.pi * s.rasp[0] * rng.uniform(.94, 1.06) * t + rng.uniform(0, 6.28))
        mix *= 1 - s.rasp[1] * .5 * (1 + flutter) * np.minimum(1., t / .004)
    mix = tint(tone(tone(mix, VOICING), s.tone), rng, 1.5)
    if s.crack:
        t = np.arange(len(mix)) / RATE
        mix = mix + (10 ** (s.crack / 20) - 1) * highpass(mix, 2000.) * np.exp(-(t / .004) ** 2)
    start, end, level, decay = s.thump
    mix = unit(fade(mix, s.seconds)) + .62 * level * sweep(len(mix), start * rng.uniform(.9, 1.1), end * rng.uniform(.94, 1.06), decay)
    mix = thicken(unit(mix), s.loud - 20 * np.log10(s.level))
    for part in s.parts:
        hit = strike(part, .10, rng.uniform(-.3, .3))
        n = frames(max(.001, part.seconds * rng.uniform(.96, 1.04)))
        hit = hit[:max(0, len(mix) - n)]
        mix[n:n + len(hit)] += s.action * part.gain * hit
    return finish(fade(mix, s.seconds, .7), s.level * rng.uniform(.97, 1.))


def local(gun, take, rng):
    """Only for the shooter: the working parts and the knock of the stock. No second report."""
    s = gun.SHOT
    length = min(.24, max([.13, *(p.seconds + .11 for p in s.parts)]))
    x = np.zeros(frames(length))
    knock = s.stock * (1. + .14 * (take - 1))
    x += .55 * sweep(len(x), knock * 1.7, knock * .8, .022 * (1. - .2 * (take - 1)))
    x += .28 * lowpass(rng.standard_normal(len(x)), 900.) * np.exp(-np.arange(len(x)) / frames(.018))
    for part in s.parts:
        hit = tint(strike(part, .11, spread(take, rng, .5)), rng, 3.)
        n = frames(max(.001, part.seconds * rng.uniform(.95, 1.05)))
        hit = hit[:max(0, len(x) - n)]
        x[n:n + len(hit)] += part.gain * rng.uniform(.88, 1.12) * hit
    return finish(np.tanh(1.3 * x), .29)


FAR_SECONDS = 1.05


def far(gun, take, rng):
    """The same gun from about 60 m: a dull report that rolls."""
    s = gun.SHOT
    rows = choices(s.far)
    pitch = (s.pitch if s.far_pitch is None else s.far_pitch) + rng.uniform(-.18, .18)
    raw = cut(*rows[take % len(rows)], FAR_SECONDS, pitch)
    x = press(raw, .30 + s.density * .3)
    t = np.arange(len(x)) / RATE
    roll = settle(raw, 1.2) * np.clip((t - .01) / .05, 0., 1.)
    x = unit(x) * np.clip((.13 - t) / .09, 0., 1.) + .42 * unit(roll)
    bass, top = s.thump[1], [(hz, db * .6) for hz, db in s.tone]
    x = tone(x, top)
    x = tone(x, [(bass, 3.), (400., 1.), (2000., -1.), (5000., -7.), (12000., -18.)])
    x = np.tanh(1.5 * unit(x))
    return finish(fade(x, FAR_SECONDS, 1.2), .50 * s.level / .55)


def dry(gun, take, rng):
    s = gun.SHOT
    name = s.dry[take % len(s.dry)]
    from .recipe import Part
    x = tint(strike(Part(0., name, 1., s.dry_pitch), .14, spread(take, rng, .5)), rng, 3.)
    return finish(x, .18)


SOUNDS = {"World": world, "Local": local, "Far": far, "Dry": dry}


def seed(*key):
    return np.random.default_rng(crc32("/".join(map(str, key)).encode()))


def make(gun, action, take):
    return SOUNDS[action](gun, take - 1, seed(gun.NAME, action, take))


def room(rng, seconds, size, dark):
    """Impulse response of a plain masonry room, without the direct sound."""
    n = frames(seconds)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    for _ in range(26):
        at = size * rng.uniform(.6, 6.) ** 1.15 / 343.
        i = frames(at)
        if i < n:
            out[i] += rng.choice((-1, 1)) * rng.uniform(.5, 1.) * .012 / at
    haze = rng.standard_normal(n) * np.exp(-6.9 * t / seconds) * np.minimum(1., t / .012) * .085
    return lowpass(out + haze, dark, 1)


def tail(kind, place, take):
    """What a street or a room adds after a shot of this kind, in stereo."""
    from .tails import TAILS
    t = TAILS[kind]
    rng = seed("Tail", kind, place, take)
    pitch = t.pitch + rng.uniform(-.2, .2)
    if place == "Outdoor":
        rows = [(name, shot) for shot in range(2) for name in t.outdoor if shot < len(onsets(name))]
        name, shot = rows[(take - 1) % len(rows)]
        sides = [settle(cut(name, shot, channel, t.seconds, pitch), t.seconds) for channel in (0, 1)]
        # The report itself is already in the shot: come up behind it.
        time = np.arange(frames(t.seconds)) / RATE
        rise = np.clip((time - .006) / .050, 0., 1.)
        sides = [side * rise for side in sides]
        sides = [tone(side, [(60., 1.), (300., 0.), (9000., -3.)]) for side in sides]
        length = t.seconds
    else:
        length = t.room
        name, shot, channel = choices(t.near)[(take - 1) % 4]
        blast = press(cut(name, shot, channel, .16, pitch), .45)
        blast = unit(fade(blast, .16))
        sides = [convolve(blast, room(rng, length, t.size, 3600.))[:frames(length)] for _ in range(2)]
    loudest = max(np.abs(side).max() for side in sides)
    shaped = [fade(np.tanh(1.4 * side / loudest), length, 1.3) for side in sides]
    top = max(np.abs(side).max() for side in shaped)
    return [finish(side, t.level * np.abs(side).max() / top) for side in shaped]

"""Synthesize original environment beds and surface responses without sample inputs."""

import json
from math import cos, exp, sin, tau
from random import Random

from sound import ASSETS, RATE, add, band, burst, finish, frames, gain, ring, rms, silence, write


def breeze(rng, n, hz, q, pace, depth):
    """Slowly changing air pressure, independent for each diffuse layer."""
    noise = band(rng, n, hz, q)
    start, prev = 0, 1
    while start < n:
        step = frames(rng.uniform(.55, 1.45) * pace)
        end = rng.uniform(1 - depth, 1 + depth)
        for i in range(min(step, n - start)):
            a = i / step
            noise[start + i] *= prev + (end - prev) * a * a * (3 - 2 * a)
        start += step
        prev = end
    return noise


def wrap(x, seconds):
    """Fold a warm tail over the cold start with an equal-power crossfade."""
    n = frames(seconds)
    overlap = len(x) - n
    for i in range(overlap):
        angle = tau * i / (4 * (overlap - 1))
        x[i] = x[n + i] * cos(angle) + x[i] * sin(angle)
    return x[:n]


def courtyard(rng, n):
    low = breeze(rng, n, 182, .94, 2.8, .32)
    air = breeze(rng, n, 485, .76, 1.7, .52)
    for _ in range(2):
        x = gain(low, .69)
        add(x, air, level=.32)
        add(x, breeze(rng, n, 301, .79, 2.15, .41), level=.54)
        add(x, breeze(rng, n, 1150, .66, 1.06, .48), level=.23)
        # Sparse leaves stirred in quick uneven groups.
        for at in (3.4, 8.3, 10.1, 17.5, 23.8):
            for _ in range(28):
                burst(x, rng, at + rng.random() ** 2 * 1.25, rng.uniform(2600, 5500),
                      1.3, .018, rng.uniform(.018, .095), rng.uniform(.018, .09))
        yield x


def rooftops(rng, n):
    road = breeze(rng, n, 137, 1.15, 3.8, .27)
    gust = breeze(rng, n, 430, 1.3, 2.8, .72)
    # Distant motors lose pitch while the tire wash rises and recedes.
    for at, duration, hz in ((2, 9, 112), (11, 6, 178), (22, 10, 124)):
        wash = band(rng, frames(duration), 350, 1.2)
        phase = 0
        for i in range(len(wash)):
            u = i / len(wash)
            phase += tau * hz * (1.09 - .18 * u + .007 * sin(tau * u)) / RATE
            wash[i] = sin(u * tau / 2) ** 3 * (
                .76 * wash[i] + .52 * sin(phase) + .31 * sin(phase * 2) + .14 * sin(phase * 3))
        add(road, wash, at)
    for _ in range(2):
        x = gain(road, .7)
        add(x, gust, level=.27)
        add(x, breeze(rng, n, 220, 1.4, 2.9, .52), level=.45)
        add(x, breeze(rng, n, 745, 1.2, 2.3, .61), level=.16)
        add(x, breeze(rng, n, 1920, .88, 1.8, .43), level=.065)
        yield x


def training(rng, n):
    # The low, slowly drifting rotor is common to both channels.
    duct = breeze(rng, n, 242, 2.1, 4.1, .17)
    phase = 0
    for i in range(n):
        t = i / RATE
        phase += tau * (94 + .38 * sin(tau * t / 8.3)) / RATE
        duct[i] *= 1 + .042 * sin(phase / 8)
        duct[i] += .49 * sin(phase) + .19 * sin(2 * phase) + .12 * sin(4 * phase)
    for _ in range(2):
        x = gain(duct, .69)
        add(x, breeze(rng, n, 119, 2.9, 3.2, .14), level=.39)
        add(x, breeze(rng, n, 535, 1.85, 2.2, .11), level=.38)
        add(x, breeze(rng, n, 1250, 1.1, 1.3, .12), level=.14)
        yield x


def bed(scene, render, seconds, level, cutoff):
    channels = []
    for x in render(Random(scene), frames(seconds + 3)):
        # Roll off distant sound before the fold to keep the cue band clear.
        alpha = 1 - exp(-tau * cutoff / RATE)
        state = 0
        for i, v in enumerate(x):
            state += alpha * (v - state)
            x[i] = state
        y = wrap(x, seconds)
        channels.append(gain(y, 10 ** (level / 20) / rms(y)))
    return channels


def bird(rng, variant):
    """A few distant, breathy notes with bent attacks and descending tails."""
    x = silence(.88)
    at = .002
    base = rng.uniform(1920, 2420)
    calls = [(1, .6, .83), (1.7, .76), (1.1,)]
    for j, scale in enumerate(calls[variant - 1]):
        length = rng.uniform(.083, .135) * scale
        tone = band(rng, frames(length), 3310, 1.35)
        start = rng.uniform(.79, 1.12)
        sweep = rng.uniform(.23, .6) * (-.55 if j == 1 else 1)
        phase = 0
        for i, noise in enumerate(tone):
            u = i / len(tone)
            pitch = start + sweep * sin(3.9 * u) + .04 * sin(23 * u)
            phase += tau * base * pitch / RATE
            env = sin(tau * u / 2) ** 1.55 * (1 + .18 * sin(37 * u))
            tone[i] = env * (sin(phase) + .12 * sin(phase * 2) + .13 * noise)
        add(x, tone, at, rng.uniform(.76, 1) * .79 ** j)
        add(x, tone, at + .041, .095)
        at += length + rng.uniform(.041, .128)
    return x


def canvas(rng, variant):
    x = silence(1.34)
    burst(x, rng, 0, 572, .86, .062, .23, .39)
    t = rng.uniform(.041, .121)
    for _ in range(variant + 2):
        pitch = rng.uniform(.83, 1.22)
        volume = rng.uniform(.4, 1)
        burst(x, rng, t, 267 * pitch, 1.65, .022, .048, .36 * volume)
        burst(x, rng, t + .008, 1150 * pitch, .66, .009, .038, .24 * volume)
        burst(x, rng, t + .013, 3400, .92, .021, .052, .13 * volume)
        t += rng.uniform(.049, .167)
    return x


def vent(rng, variant):
    x = silence(1.12)
    burst(x, rng, 0, 1150, 1.5, .091, .164, .22)
    t = .042
    for i in range(variant):
        # A flexing grille settles after a pressure change.
        pitch = rng.uniform(.91, 1.12)
        amount = 1 if i == 0 else rng.uniform(.13, .57)
        burst(x, rng, t, 553, 1.8, .0037, .024, .26 * amount)
        ring(x, t, 352 * pitch, .056, .18 * amount)
        ring(x, t, 1278 * pitch, .048, .105 * amount)
        burst(x, rng, t + .009, 2350, 1.35, .0031, .028, .112 * amount)
        t += rng.uniform(.083, .21)
    return x


def metal(x, rng, pitch, hit):
    # A small sheet responds with inharmonic modes and a loose fixing.
    impulse = 1 if hit else .56
    for hz, decay, level in [(327, .039, .58), (741, .071, .45), (1162, .092, .29),
                             (1781, .049, .32), (2629, .034, .13), (4202, .017, .09)]:
        ring(x, 0, hz * pitch * rng.uniform(.96, 1.04), decay * impulse, level * rng.uniform(.5, 1))
    burst(x, rng, 0, 840 * pitch, 1.3, .0006, .015, .35)
    burst(x, rng, 0, 3900, .86, .00025, .007 * impulse, .31)
    at = rng.uniform(.031, .064)
    ring(x, at, 2047 * pitch, .023, .11)
    burst(x, rng, at, 2700, 1.6, .0006, .009, .09)
    if hit:
        for _ in range(8):
            ring(x, rng.uniform(.001, .008), rng.uniform(1410, 5230), rng.uniform(.022, .063), .072)


def stone(x, rng, pitch, hit):
    # Blunt masonry compression and a brief rattle of mineral chips.
    burst(x, rng, 0, 298 * pitch, 1.14, .00075, .018, .77)
    burst(x, rng, 0, 1680 * pitch, .87, .0003, .009, .43)
    ring(x, 0, 517 * pitch, .007, .42)
    for _ in range(11 if hit else 4):
        t = rng.uniform(.002, .22 if hit else .07)
        burst(x, rng, t, rng.uniform(1200, 4300), 2.1, .0006, .008, .22 / (1 + 20 * t))


def wood(x, rng, pitch, hit):
    # A short knock excites the board, then finer fibres and splinters.
    for hz, decay, level in [(185, .031, 1.25), (435, .022, .81), (1192, .014, .47)]:
        ring(x, 0, hz * pitch, decay * rng.uniform(.74, 1.16), level * rng.uniform(.77, 1.25))
    burst(x, rng, 0, 740, 2.6, .0004, .014, .36)
    for _ in range(8 if hit else 2):
        t = rng.uniform(.001, .12 if hit else .032)
        hz = rng.uniform(1080, 2930)
        size = (.58 if hit else .19) * exp(-t * 15)
        ring(x, t, hz * .54, .006, size)
        burst(x, rng, t, hz, 1.82, .00018, .004, size)


def sand(x, rng, pitch, hit):
    # A soft pocket gives way under pressure. Grains arrive in a widening spray.
    if hit:
        burst(x, rng, 0, 158 * pitch, .91, .0014, .024, .67)
        burst(x, rng, 0, 650 * pitch, .63, .002, .033, .52)
    else:
        burst(x, rng, 0, 480 * pitch, .9, .009, .034, .32)
        burst(x, rng, rng.uniform(.019, .064), 1290 * pitch, 1.42, .017, .045, .18)
    burst(x, rng, .004, 3870 * pitch, .87, .011, rng.uniform(.047, .084), .23)
    for _ in range(196 if hit else 81):
        t = rng.random() ** 2 * .32 if hit else rng.uniform(.004, .192)
        level = rng.uniform(.03, .14) / (1 + 8 * t)
        burst(x, rng, t, rng.uniform(2140, 6810), 1.63, .00021, rng.uniform(.001, .004), level)


def surface(material, voice, hit, number):
    rng = Random(("Impact" if hit else "Contact") + material + str(number))
    # Spread the resonant bodies across distinct sizes, even for consecutive takes.
    pitch = (1.04, .89, 1.16, .97)[number - 1] + rng.uniform(-.023, .023)
    x = silence((.68 if material == "Metal" else .42) * rng.uniform(.93, 1.09))
    voice(x, rng, pitch, hit)
    if hit:
        burst(x, rng, 0, 158 * pitch, 1.45, .0011, .039, .48)
        burst(x, rng, 0, 2875 * pitch, .65, .00022, .012, .18 if material == "Sand" else .54)
    elif material != "Sand":
        burst(x, rng, .005, 1100 * pitch, .89, .004, .037, .14)
    peak = (-10 if hit else -15) - (3 if material == "Sand" else 0)
    return finish(x, peak + rng.uniform(-1, 1))


def main():
    cues = []

    def store(family, action, channels, loop=False):
        file = f"{family}/{action}.wav"
        write(ASSETS / file, *channels)
        cues.append(dict(id=f"Environment.{family}.{action}", file=file,
                         spatial=len(channels) == 1, loop=loop))

    scenes = [
        ("Courtyard", "Air", courtyard, 23, -36, 3800, "Bird", bird, -32),
        ("Rooftops", "Traffic", rooftops, 29, -36.5, 1470, "Canvas", canvas, -27),
        ("Training", "Room", training, 19, -38, 1110, "Vent", vent, -28),
    ]
    for family, name, render, seconds, rms_db, cutoff, detail, voice, peak in scenes:
        store(family, name, bed(family, render, seconds, rms_db, cutoff), True)
        for i in range(1, 4):
            rng = Random(detail + str(i))
            store(family, f"{detail}{i:02}", [finish(voice(rng, i), peak + rng.uniform(-1, 1))])
    for material, voice in [("Metal", metal), ("Stone", stone), ("Sand", sand), ("Wood", wood)]:
        for action in ("Contact", "Impact"):
            for n in range(1, 5):
                store(material, f"{action}{n:02}", [surface(material, voice, action == "Impact", n)])
    manifest = json.dumps({"cues": cues}, indent=2) + "\n"
    (ASSETS / "manifest.json").write_text(manifest, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

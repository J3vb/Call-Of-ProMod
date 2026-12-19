"""Rebuild the original Lockyard interface sources and private listening reels."""

import json
import math
import random
import struct
import wave
from math import exp, sin, tau
from pathlib import Path

RATE = 48000
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Audio/Interface"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"

# Variant count, seconds, sample peak in dBFS.
ACTIONS = {
    "Navigate": (4, .066, -16),
    "Select": (3, .136, -12.5),
    "Confirm": (2, .325, -12),
    "Cancel": (2, .197, -14),
    "Error": (2, .267, -13),
    "Connect": (2, .435, -13),
}

# Leave enough space to hear every release, then a short burst of navigation.
REEL = [
    (.24, "Navigate01"), (.50, "Navigate02"), (.76, "Navigate03"),
    (1.18, "Select01"), (1.63, "Select02"), (2.12, "Confirm01"),
    (2.81, "Cancel01"), (3.40, "Error01"), (4.11, "Connect01"),
    (5.00, "Navigate04"), (5.12, "Navigate02"), (5.24, "Navigate01"),
    (5.36, "Navigate03"), (5.66, "Select03"), (6.11, "Cancel02"),
    (6.62, "Error02"), (7.30, "Connect02"), (8.09, "Confirm02"),
]
DURATION = 8.8


def frame(seconds):
    return round(RATE * seconds)


def mode(track, at, hz, gain, attack, decay, bend=0):
    """A damped mode with an initial pitch displacement in cycles."""
    start = frame(at)
    for i in range(min(frame(8 * decay), len(track) - start)):
        t = i / RATE
        phase = hz * t + bend * (1 - exp(-t / .012))
        track[start + i] += gain * (1 - exp(-t / attack)) * exp(-t / decay) * sin(tau * phase)


def friction(track, rng, at, gain, low, high, attack, decay):
    """A band of moving air or contact noise between two low-pass cutoffs."""
    a, b = [1 - exp(-tau * f / RATE) for f in (low, high)]
    slow = fast = breeze = 0.
    start = frame(at)
    for i in range(min(frame(8 * decay), len(track) - start)):
        t = i / RATE
        white = 2 * rng.random() - 1
        slow += a * (white - slow)
        fast += b * (white - fast)
        breeze += b * (fast - slow - breeze)
        track[start + i] += gain * breeze * (1 - exp(-t / attack)) * exp(-t / decay)


def gesture(action, variant):
    """Brushed contact, spring return and damped iron. All feedback stays centred."""
    _, length, peak = ACTIONS[action]
    track = [0.] * frame(length)
    rng = random.Random(action + str(variant))
    pitch = rng.uniform(.94, 1.07)
    travel = rng.uniform(.89, 1.13)

    def key(at, weight, size):
        size *= pitch
        friction(track, rng, at, 2.1 * weight, 670, 4700 * size, .00075, .005)
        friction(track, rng, at + .003, 1.3 * weight, 260, 1670 * size, .001, .009)
        mode(track, at, 314 * size, .52 * weight, .00065, .006, .71)
        mode(track, at + .0007, 1068 * size, .21 * weight, .00045, .004)
        # A spring flexes and rattles against a second stop.
        delay = rng.uniform(.004, .011)
        friction(track, rng, at + delay, weight, 1400, 6200, .0005, .002)
        for f, strength in [(1860, .073), (2073, .086), (2900, .052)]:
            mode(track, at + delay, f * size, strength * weight, .001, .009, .49)

    def tine(at, hz, gain, decay):
        mode(track, at, hz, gain, .003, decay, .035)
        mode(track, at, hz * 2.013, gain * .31, .0016, decay * .58)
        mode(track, at, hz * 4.09, gain * .09, .001, decay * .35)

    if action == "Navigate":
        key(0, .66, 1.21)
        key(.009 * travel, rng.uniform(.18, .32), 1.04)
    elif action == "Select":
        key(0, .61, 1.09)
        key(.022 * travel, .91, .78)
        mode(track, .021 * travel, 142 * pitch, .52, .0015, .020, .58)
        tine(.023 * travel, 588 * pitch, .14, .019)
    elif action == "Confirm":
        key(0, .89, .88)
        tine(.002, 294, .28, .038)
        key(.065 * travel, .61, 1.12)
        tine(.065 * travel, 440, .27, .054)
        mode(track, .068 * travel, 220, .31, .006, .038)
    elif action == "Cancel":
        key(0, .72, 1.08)
        friction(track, rng, .003, 1.5, 360, 2320, .015, .023)
        key(.052 * travel, .64, .62)
        mode(track, .047 * travel, 171 * pitch, .44, .003, .026, 1.2)
    elif action == "Error":
        for at, gain in [(0, .9), (.105 * travel, .71)]:
            key(at, gain * .58, .72)
            for f in (148, 166):
                tine(at, f, .36 * gain, .041)
                mode(track, at, f * 3, .17 * gain, .002, .033, .25)
            friction(track, rng, at, gain, 560, 1850, .002, .021)
    elif action == "Connect":
        friction(track, rng, 0, 1.85, 430, 2250, .042, .072)
        for at, f, weight in [(0, 220, .77), (.088, 330, .45), (.214, 659, .36)]:
            key(at * travel, weight, f / 550 + .45)
            tine(at * travel, f, .21, .046)
    return finish([track], peak, .016)


def finish(channels, peak_db, fade):
    for track in channels:
        for n in range(frame(fade)):
            track[-1 - n] *= .5 - .5 * math.cos(math.pi * n / frame(fade))
    gain = 10 ** (peak_db / 20) / max(max(map(abs, channel)) for channel in channels)
    return [[x * gain for x in channel] for channel in channels]


def chamber(track, delays):
    """Short brick reflections dispersed through two all-pass delays."""
    wet = [0.] * len(track)
    for delay in delays:
        echo = [0.] * len(track)
        for i in range(delay, len(track)):
            echo[i] = .66 * track[i - delay] + .34 * echo[i - 1] + .39 * echo[i - delay]
            wet[i] += .19 * echo[i]
    for delay in (631, 223):
        memory = [0.] * delay
        for i, sample in enumerate(wet):
            slot = i % delay
            delayed = memory[slot]
            wet[i] = delayed - .57 * sample
            memory[slot] = sample + .57 * wet[i]
    return wet


def lockyard():
    """An uneven two-phrase miniature for felted wire, bowed bass and iron."""
    rng = random.Random(1729)
    left, right = [[0.] * frame(DURATION) for _ in range(2)]

    def pan(voice, at, position):
        start = frame(at)
        for i, sample in enumerate(voice, start):
            left[i] += sample * (1 - position)
            right[i] += sample * (1 + position)

    # A quiet swell beneath each phrase, open D moving to B flat.
    for at, root, level in [(0, 73.416, -8), (3.62, 58.270, -8), (6.14, 73.416, -10)]:
        voice = [0.] * min(frame(5.2), len(left) - frame(at))
        for ratio, strength in [(1, 1), (2, .75), (3, .46), (4, .21), (6, .10), (7, .055)]:
            mode(voice, 0, root * ratio, strength, .35, 1.69)
            mode(voice, .019, root * ratio * 1.004, strength * .39, .51, 1.25, .16)
        friction(voice, rng, 0, 1.3, 190, 1040, .33, 1.35)
        pan(finish([voice], level, .72)[0], at, -.07)

    # Score in seconds, Hz, hammer weight and stereo position.
    for at, hz, weight, position in [
        (.006, 146.83, .67, -.18), (.892, 220, .45, .16),
        (1.413, 349.23, .42, .24), (1.858, 329.63, .37, .1),
        (3.183, 261.63, .30, -.21), (3.865, 174.61, .65, -.14),
        (4.662, 293.66, .40, .27), (5.837, 220, .38, -.12),
        (6.386, 329.63, .26, .21), (6.992, 146.83, .50, -.14),
        (7.043, 293.66, .32, .14), (7.803, 440, .12, .36),
    ]:
        voice = [0.] * min(frame(3.4), len(left) - frame(at))
        # A soft mallet exciting a stretched string and a quieter companion wire.
        for ratio, level, decay in [(1, 1, .61), (2.002, .52, .43), (3.01, .26, .34),
                                    (4.03, .14, .23), (5.08, .069, .13), (7.19, .038, .09)]:
            mode(voice, 0, hz * ratio, level * weight, .006, decay, .015 * ratio)
        mode(voice, .001, hz * 1.003, .26 * weight, .016, .52)
        mode(voice, 0, hz * .5, .45 * weight, .002, .047, .12)
        friction(voice, rng, 0, weight * 1.5, 720, 3400, .002, .012)
        for i in range(frame(.1)):
            voice[-1 - i] *= i / frame(.1)
        pan(voice, at, position)

    # Isolated flecks of rain on the rail, behind the central menu sounds.
    for _ in range(42):
        at = rng.uniform(.21, 8.4)
        voice = [0.] * frame(.2)
        friction(voice, rng, 0, .12, 1800, 6200, .001, .008)
        mode(voice, 0, rng.uniform(830, 1810), .024, .002, .019, -.44)
        pan(voice, at, rng.uniform(-.91, .91))
    for channel, delays in [(left, (1871, 2377, 3061, 4001)), (right, (1579, 2251, 3313, 3709))]:
        for i, sample in enumerate(chamber(channel, delays)):
            channel[i] += sample
    return finish([left, right], -18, 1.15)


def write_wave(path, channels):
    samples = [round(x * 32768) for pair in zip(*channels, strict=True) for x in pair]
    if max(map(abs, samples)) >= 32767:
        raise ValueError(f"No headroom in {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setparams((len(channels), 2, RATE, 0, "NONE", "not compressed"))
        out.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def render():
    cues = []
    clips = {}
    for action, (count, _, _) in ACTIONS.items():
        for variant in range(1, count + 1):
            name = f"{action}{variant:02d}"
            clips[name] = gesture(action, variant)
            write_wave(SOURCE / f"{name}.wav", clips[name])
            cues.append(dict(id=f"Interface.Menu.{name}", file=f"{name}.wav", spatial=False, loop=False))
    music = lockyard()
    write_wave(SOURCE / "Lockyard.wav", music)
    cues.append(dict(id="Interface.Music.Lockyard", file="Lockyard.wav", spatial=False, loop=False))
    (SOURCE / "manifest.json").write_text(
        json.dumps({"cues": cues}, indent=2) + "\n", encoding="utf-8", newline="\n")

    dry = [0.] * frame(DURATION)
    for at, name in REEL:
        for i, sample in enumerate(clips[name][0], frame(at)):
            dry[i] += sample * 10 ** (4 / 20)  # Preview trim only.
    write_wave(PREVIEW / "Interface.wav", [dry])
    mix = [[s + m for s, m in zip(dry, side, strict=True)] for side in music]
    write_wave(PREVIEW / "Interface-Lockyard.wav", mix)
    times = "".join(f"00:{at:05.2f} {name}\n" for at, name in REEL)
    (PREVIEW / "Interface.txt").write_text(
        "Interface.wav and Interface-Lockyard.wav\n"
        "00:00.00 Lockyard (second file only)\n" + times, encoding="utf-8")


if __name__ == "__main__":
    render()

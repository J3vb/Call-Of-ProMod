"""Render the Interface bank and a private listening reel. No playback."""

import argparse
from array import array
import json
import math
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from audio_match.synth import RATE, Take, frames, limit, write_wave  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Audio/Interface"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"

GLASS = (1, .2, .08)
BAR = 115200  # 2.4 s, four beats at 100 per minute.
BARS = 16


def navigate(v, take):
    v.click(0, 2100, .7, 4)
    v.tone(0, v.near(1050), .34, 8, .3)
    v.click(13, 1600, .22, 3)


def select(v, take):
    v.click(0, 1900, .8, 4)
    v.click(26 + take, 1250, .55, 5)
    v.thump(26 + take, 165, .5, 14, 1.8, 5)


def confirm(v, take):
    v.click(0, 1700, .8, 4)
    v.thump(0, 120, .6, 24, 2, 7)
    v.tone(8, 587.33, .42, 26, 1.2, hold=34, shape=GLASS)
    v.tone(74, 880, .46, 44, 1.2, hold=44, shape=GLASS)


def cancel(v, take):
    v.click(0, 1300, .8, 5)
    v.tone(4, 587.33, .36, 16, 1.2, hold=24, shape=GLASS)
    v.tone(48, 440, .36, 28, 1.2, hold=26, shape=GLASS)


def error(v, take):
    for at in (0, 96):
        v.click(at, 700, .5, 6)
        v.tone(at, 155.56, .6, 14, 1.5, hold=46, shape=(1, .6, .5, .3, .26, .1, .12))
        v.tone(at, 164.81, .4, 14, 1.5, hold=46, shape=(1, .6, .5, .3, .2))


def connect(v, take):
    v.click(0, 1700, .7, 4)
    v.noise(10, 500, 1.1, .4, 70, 140, hold=190, to=3600, glide=190)
    for i, hz in enumerate((587.33, 587.33, 880, 1174.66)):
        v.tone(40 + 92 * i, hz, .4, 22 if i < 3 else 70, 1.2, hold=26, shape=GLASS)


def team(v, take):
    # A stamp on the roster.
    v.thump(0, 78, 1.05, 70)
    v.latch(2, 470, .5, 20)
    v.tone(6, 146.83, .4, 90, 5, hold=110, shape=(1, .5, .32, .2, .1))
    v.tone(6, 220, .3, 90, 5, hold=110, shape=(1, .4, .2, .1))
    v.tone(120, 587.33, .3, 90, 2, hold=60, shape=GLASS)
    v.room(.4, 320)


def outfit(v, take):
    # Sling, magazine and bolt, in the time it takes to look up.
    v.noise(0, 780, .7, .55, 30, 12, to=2300, glide=40)
    v.latch(68 + 5 * take, 540, .8, 18)
    v.thump(68 + 5 * take, 105, .7, 30, 2, 7)
    v.latch(172 + 7 * take, 980, .55, 13)
    v.latch(226 + 7 * take, 760, .9, 17)
    v.thump(226 + 7 * take, 130, .55, 24, 2, 6)
    v.room(.2, 160)


# Takes, longest length (ms), peak (dBFS) and renderer.
ACTIONS = {
    "Navigate": (4, 60, -15.5, navigate),
    "Select": (3, 140, -12.5, select),
    "Confirm": (2, 380, -12, confirm),
    "Cancel": (2, 240, -13, cancel),
    "Error": (2, 260, -13, error),
    "Connect": (2, 720, -13, connect),
    "Team": (2, 700, -10, team),
    "Class": (3, 480, -11, outfit),
}


class Track:
    """A stereo loop. Everything past the last bar returns at the first."""

    def __init__(self):
        self.length = BAR * BARS
        self.left, self.right = ([0.] * self.length for _ in range(2))

    def lay(self, samples, bar, pan=0., gain=1.):
        start, n = round(bar * BAR), self.length
        a, b = gain * math.sqrt((1 - pan) / 2), gain * math.sqrt((1 + pan) / 2)
        left, right = self.left, self.right
        for i, x in enumerate(samples, start):
            left[i % n] += a * x
            right[i % n] += b * x


def pad(hz, bars, seed, cutoff):
    """A slow string section: detuned saws opened by a low-pass filter."""
    rng = Random(seed)
    length = round(BAR * (bars + .75))
    out = [0.] * length
    for _ in range(5):
        step = 2 * hz * rng.uniform(.994, 1.006) / RATE
        phase = rng.uniform(-1, 1)
        for i in range(length):
            phase += step
            if phase >= 1:
                phase -= 2
            out[i] += phase
    low = high = 0.
    attack, release = BAR * .6, BAR * .75
    for i, x in enumerate(out):
        edge = min(1., i / attack, (length - 1 - i) / release)
        edge = edge * edge * (3 - 2 * edge)
        k = 1 - math.exp(-math.tau * (cutoff * (.35 + .65 * edge)) / RATE)
        low += k * (x - low)
        high += k * (low - high)
        out[i] = .2 * edge * high
    return out


def music():
    """Waiting for the match: a held D, a pulse and distant drums."""
    track = Track()

    def play(bar, name, length, draw, gain, pan=0., room=None):
        v = Take(name, length)
        draw(v)
        if room:
            v.room(*room)
        track.lay(v.samples, bar, pan, gain)

    # D minor, B flat, G minor, A. Four bars each, voiced low.
    chords = ((73.42, 146.83, 174.61, 220.), (58.27, 146.83, 174.61, 233.08),
              (49., 146.83, 196., 233.08), (55., 138.59, 164.81, 220.))
    for i, notes in enumerate(chords):
        for n, hz in enumerate(notes):
            for side in (-1, 1):
                track.lay(pad(hz, 4, f"pad{i}{n}{side}", 900 if n else 300), 4 * i,
                          side * (.12 if n == 0 else .3 + .18 * n), .115 if n else .085)

    # Muted bass on eighths. The third of each bar leans in.
    for bar in range(BARS):
        root = chords[bar // 4][0]
        for step in range(8):
            if bar % 4 == 3 and step > 5:
                continue
            weight = (1, .5, .62, .5, .85, .5, .66, .56)[step]
            play(bar + step / 8, f"bass{bar}{step}", 420, lambda v: v.tone(
                0, root, 1, 62, 3, hold=30, shape=(1, .62, .4, .22, .12, .06)), .2 * weight)

    # A clock in the room, moving to the other side every bar.
    for beat in range(4 * BARS):
        play(beat / 4, f"clock{beat}", 60, lambda v: v.click(0, 2700 if beat % 2 else 2300, 1, 3),
             .05, -.45 if beat // 4 % 2 else .45, (.8, 300))

    def drum(v):
        v.thump(0, 66, 1.3, 130, 2.2, 16)
        v.noise(0, 180, .6, .8, 60, 1)

    def rattle(v):
        v.noise(0, 2100, .6, .8, 34, .3)
        v.tone(0, 188, .5, 28, .5, start=1.4)

    for bar in range(BARS):
        play(bar, f"drum{bar}", 1500, drum, .34, 0, (.7, 1100, .25))
        if bar >= 4:
            play(bar + .625, f"drumb{bar}", 1500, drum, .2, -.1, (.7, 1100, .25))
        if bar >= 8:
            play(bar + .5, f"snare{bar}", 1300, rattle, .13, .12, (1.2, 1000, .4))
        if bar % 4 == 3:
            for i in range(6):
                play(bar + .625 + i / 16, f"fill{bar}{i}", 900, rattle, .035 + .014 * i,
                     .3 - .1 * i, (1., 800, .4))

    # A four-note call answered an octave lower. It never resolves in the menu.
    call = ((0, 440., 1.1), (1.25, 523.25, .5), (1.5, 587.33, 1.5), (3.25, 659.26, .6))
    for part, scale in ((4, 1), (8, 1), (12, 1), (14, .5)):
        for at, hz, bars in call:
            if part == 14 and at > 1.6:
                continue
            hz *= scale
            play(part + at * (1 if part < 14 else .9), f"call{part}{at}", 3800, lambda v: v.tone(
                0, hz, 1, 380, 12, hold=700 * bars, start=.992, glide=50, shape=(1, .34, .2, .1, .05)),
                .062, -.18 if scale == 1 else .2, (1., 1700, .35))

    top = max(max(map(abs, side)) for side in (track.left, track.right))
    sides = [[limit(1.15 * x / top) for x in side] for side in (track.left, track.right)]
    means = [sum(side) / len(side) for side in sides]
    top = max(max(abs(x - mean) for x in side) for side, mean in zip(sides, means))
    scale = 32767 * 10 ** (-9 / 20) / top
    return array("h", (round((x - mean) * scale) for pair in zip(*sides) for x, mean in zip(pair, means)))


def library():
    for action, (count, length, peak, draw) in ACTIONS.items():
        for take in range(1, count + 1):
            name = f"{action}{take:02d}"
            v = Take("Menu." + name, length)
            draw(v, take)
            yield name, v.finish(peak, 8)


# Seconds and take, at the speed of somebody setting up a match.
REEL = (
    (.3, "Navigate01"), (.52, "Navigate02"), (.74, "Navigate03"), (1.05, "Select01"),
    (1.7, "Navigate04"), (1.95, "Select02"), (2.7, "Error01"), (3.5, "Cancel01"),
    (4.1, "Select03"), (4.7, "Confirm01"), (5.5, "Connect01"), (6.9, "Team01"),
    (8., "Navigate02"), (8.2, "Navigate01"), (8.5, "Class01"), (9.5, "Class02"),
    (10.5, "Class03"), (11.4, "Confirm02"), (12.1, "Cancel02"), (12.8, "Error02"),
    (13.5, "Connect02"), (14.6, "Team02"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace generated sources")
    args = parser.parse_args()
    clips = dict(library())
    loop = music()
    if args.write:
        for old in SOURCE.glob("*.wav"):
            old.unlink()
        for name, pcm in clips.items():
            write_wave(SOURCE / f"{name}.wav", pcm)
        write_wave(SOURCE / "Staging.wav", loop, 2)
        cues = [dict(id=f"Interface.Menu.{name}", file=f"{name}.wav", spatial=False, loop=False) for name in clips]
        cues.append(dict(id="Interface.Music.Staging", file="Staging.wav", spatial=False, loop=True))
        (SOURCE / "manifest.json").write_text(json.dumps({"cues": cues}, indent=2) + "\n",
                                               encoding="utf-8", newline="\n")
    mix = array("h", [0]) * frames(15800)
    for at, name in REEL:
        for i, x in enumerate(clips[name], frames(1000 * at)):
            mix[i] += x
    write_wave(PREVIEW / "Interface.wav", mix)
    write_wave(PREVIEW / "Interface_Staging.wav", loop, 2)
    print(f"{len(clips)} one-shots and one loop. Preview folder: {PREVIEW}")


if __name__ == "__main__":
    main()

"""Render original Match one-shots and private audition reels. No playback."""

import argparse
from array import array
import json
import math
from pathlib import Path
from random import Random
import sys
import wave

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Audio/Match"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"
RATE = 48000


def frames(ms):
    return round(ms * RATE / 1000)


class Voice:
    """Times are in milliseconds. One deterministic stream per take."""

    def __init__(self, name, length):
        self.rng = Random(name)
        self.samples = [0.] * frames(length)
        self.pitch = self.rng.uniform(.976, 1.024)

    def ring(self, at, hz, gain, decay, attack=1, bend=0):
        """A struck mode, optionally starting sharp and settling exponentially."""
        start = frames(at)
        step = math.tau * hz / RATE
        drop = math.exp(-1 / frames(decay))
        rise = math.exp(-1 / frames(attack))
        level, edge, phase = gain, 1., 0.
        for i in range(start, min(len(self.samples), start + frames(9 * decay))):
            self.samples[i] += level * (1 - edge) * math.sin(phase)
            phase += step * (1 + bend * level / gain)
            level *= drop
            edge *= rise

    def brush(self, at, hz, q, gain, decay, attack=1):
        """Band-pass noise for impacts, friction and switch travel."""
        w = math.tau * hz / RATE
        alpha = math.sin(w) / (2 * q)
        b = alpha / (1 + alpha)
        a1, a2 = 2 * math.cos(w) / (1 + alpha), (alpha - 1) / (1 + alpha)
        prev = older = x1 = x2 = 0.
        drop, rise = math.exp(-1 / frames(decay)), math.exp(-1 / frames(attack))
        level, edge = gain / math.sqrt(b), 1.
        start = frames(at)
        for i in range(start, min(len(self.samples), start + frames(9 * decay))):
            x = self.rng.random() - .5
            y = b * (x - x2) + a1 * prev + a2 * older
            self.samples[i] += level * (1 - edge) * y
            prev, older, x1, x2 = y, prev, x, x1
            level *= drop
            edge *= rise

    def contact(self, at, hz, gain, decay):
        # A shell mode, two short flexural modes and the friction impulse.
        hz *= self.pitch
        self.ring(at, hz, gain, decay, .65, .14)
        self.ring(at + .4, hz * 2.71, .48 * gain, .6 * decay, .4, .04)
        self.ring(at, hz * 5.18, .24 * gain, .32 * decay, .3)
        self.brush(at, hz * 6, 1.3, gain, 4, .38)

    def chime(self, at, hz, gain, decay):
        # A damped bar with a very quiet beating partial, struck with felt.
        self.ring(at, hz, gain, decay, 4, .006)
        self.ring(at, hz + 3.8 * self.pitch, gain * .31, decay * .86, 6)
        self.ring(at, hz * 2.04, gain * .26, decay * .46, 2)
        self.ring(at, hz * 3.91, gain * .12, decay * .27, 1.6)
        self.brush(at, 1640, .9, gain * .65, 12, 2)

    def finish(self, peak_db):
        # DC blocker and a cosine release before measuring sample peak.
        previous = filtered = 0.
        for i, x in enumerate(self.samples):
            filtered = x - previous + .9968 * filtered
            previous = x
            edge = min(1., i / frames(.55), (len(self.samples) - 1 - i) / frames(18))
            self.samples[i] = filtered * (.5 - .5 * math.cos(math.pi * edge))
        scale = 32767 * 10 ** (peak_db / 20) / max(map(abs, self.samples))
        return array("h", (round(x * scale) for x in self.samples))


def round_mark(v, take, opening):
    v.brush(0, 620 if opening else 380, 1.1, .61, 58, 21)
    v.contact(18, 194, .8, 24)
    v.ring(20, 98, 1.1, 84, 6, .32)
    v.chime(24, 294 if opening else 441, .93, 82)
    v.chime(103 + 6 * take, 441 if opening else 294, .91, 123)
    v.chime(132 + 9 * take, 660 if opening else 147, .43, 102)


def pickup(v, take):
    v.brush(0, 1140, .84, .8, 45, 17)
    v.brush(36, 490, 1.25, .79, 45, 18)
    v.contact(34, 196, .76, 17)
    v.contact(86 + 3 * take, 368, 1., 11)
    v.contact(99 + 4 * take, 518, .44, 9)
    v.ring(99 + 4 * take, 2155, .15, 28)
    v.brush(120, 1660, 1.4, .41, 54, 18)


def drop(v, take):
    v.brush(0, 814, 1.25, .62, 49, 8)
    v.contact(7, 152, 1., 32)
    v.ring(9, 87 * v.pitch, 1.2, 42, 4, .48)
    v.brush(10, 290, 1.9, 1.26, 48, 3)
    v.contact(28 + 4 * take, 211, .74, 15)
    # Loose handle bouncing off the hard shell.
    for i, (at, gain) in enumerate(((81, .48), (133, .28), (165, .13))):
        bounce = at + take * (4 + 3 * i)
        v.contact(bounce, 388, gain, 9)
        v.ring(bounce, 2155 * v.pitch, .4 * gain, 24)
    v.brush(67, 980, 1.6, .36, 62, 8)


def key(v, pad):
    at = v.rng.uniform(3, 6)
    hz = 360 + 21 * pad
    v.brush(0, 1090, 1.2, .48, 10, 2)
    v.contact(at, hz, 1., 9)
    v.ring(at, 218, .72, 11, 1.1, .24)
    v.ring(at + 4, hz * 2.25, .44, 21, 3)
    v.contact(33 + 2 * pad, hz * 1.14, .32, 6)


def cancel(v, take):
    v.contact(0, 397, .74, 11)
    v.ring(4, 360 * v.pitch, .79, 29, 2, .83)
    v.brush(21, 790, 1., .86, 24, 6)
    v.contact(68 + take * 6, 231, .91, 16)


def relay(v, take, armed):
    v.contact(0, 273, .97, 13)
    v.contact(20 + take * 3, 476, .56, 7)
    v.chime(27 + 3 * take, 640 if armed else 960, .77, 42)
    at = 90 + 8 * take
    v.chime(at, 960 if armed else 640, .75, 56 + 6 * take)
    if armed:
        v.ring(at + 1, 1920, .19, 39, 3)
    else:
        v.chime(at + 75, 480, .62, 88)
        v.contact(at + 103, 176, .85, 24)
        v.brush(at + 100, 620, 1.1, .48, 32, 6)


def tick(v, take, late):
    pitch = 821 + (take - 2) * 12
    for at, level in ([(0, 1.), (94, .68)] if late else [(0, 1.)]):
        v.ring(at, pitch, level, 14 + take, 2, .045)
        v.ring(at, pitch * 2, (.17 + take * .06) * level, 12, 1)
        v.brush(at, 2190, 2.4, .56 * level, 5, .8)
        v.ring(at, 410 * v.pitch, .38 * level, 8 + take, 1)


def expired(v, take):
    # Short power collapse at a confirmed detonation. No simulated blast radius.
    v.ring(0, 438, .52, 33, 1.5, .88)
    v.contact(12, 227, .64, 13)
    at = 34 + take * 5
    v.brush(at, 574, .8, 1.1, 50, 2)
    v.ring(at, 74 * v.pitch, 1.37, 86, 5, .93)
    v.brush(at + 7, 147, 1.35, 1.54, 91, 8)
    v.brush(at + 35, 318, 1.3, .71, 79, 10)
    for i in range(7):
        v.contact(at + 35 * i + v.rng.uniform(9, 30), v.rng.uniform(302, 574),
                  .36 * .78 ** i, 9)


def hit(v, take):
    # Two opposed dry strikes. Leave space before the next 85 ms shot.
    v.contact(0, 478, .88, 6)
    v.brush(1, 2370, 1.35, .76, 7, .5)
    v.ring(4 + take, 1455 * v.pitch, .44, 9, .8, -.16)
    v.ring(6 + take, 717 * v.pitch, .56, 8, .7, .08)


def elimination(v, take):
    hit(v, take)
    at = 23 + take * 3
    v.contact(at, 306, .82, 11)
    v.ring(at, 770, .46, 26, 2, .035)
    v.ring(at + 12, 1155, .32, 25, 2)
    v.brush(at + 2, 1120, .94, .52, 16, 5)


def damage(v, take):
    # Soft fabric and a descending body resonance, no directional information.
    v.brush(0, 1110, 1., .57, 14, 1)
    v.brush(3, 322 * v.pitch, .8, 1., 28, 4)
    v.ring(1, 112 * v.pitch, 1., 30, 2, .66)
    v.ring(8 + take, 181 * v.pitch, .44, 22, 3, .31)
    v.brush(17 + take * 4, 658, 1.5, .49, 19, 9)


def spawn(v, take):
    v.brush(0, 740, .85, .68, 34, 12)
    v.contact(26 + 3 * take, 254, .71, 13)
    v.chime(40, 588, .48, 37)


def live(v, take, team):
    # One low pickup for individual play, a paired pickup for team play.
    v.brush(0, 530, 1.2, .58, 45, 14)
    v.ring(8, 110, 1., 69, 4, .26)
    v.contact(9, 187, .88, 21)
    if team:
        v.contact(70 + 3 * take, 234, .79, 18)
        v.chime(57 + 10 * take, 330, .72, 66)
    at = (134 if team else 65) + (11 if team else 4) * take
    v.chime(at, 494 if team else 588, .84, 99)
    v.ring(at, 247 if team else 294, .64, 79, 6)


def result(v, take, win):
    v.brush(0, 487, .93, .61, 93, 34)
    v.ring(19, 98, 1.2, 114, 7, .19)
    v.contact(20, 198, .78, 20)
    notes = (294, 441, 588) if win else (392, 330, 196)
    for i, hz in enumerate(notes):
        at = 26 + i * (104 + 6 * take)
        v.chime(at, hz, .84, 95 + i * 22)
        v.ring(at + 8, hz / 2, .44, 114, 13)


# Family and action, takes, length (ms), peak (dBFS), renderer and arguments.
SCORE = [
    ("Round.Start", 2, 680, -10, round_mark, True),
    ("Round.End", 2, 730, -10, round_mark, False),
    ("Case.Pickup", 3, 350, -12, pickup),
    ("Case.Drop", 3, 324, -11, drop),
    ("Case.Key", 7, 104, -14, key),
    ("Case.Cancel", 2, 186, -14, cancel),
    ("Case.Armed", 2, 390, -13, relay, True),
    ("Case.Tick", 3, 88, -18, tick, False),
    ("Case.Urgent", 3, 182, -18, tick, True),
    ("Case.Defused", 2, 600, -12, relay, False),
    ("Case.Expired", 2, 570, -11, expired),
    ("Combat.Hit", 4, 68, -16, hit),
    ("Combat.Elimination", 3, 166, -14, elimination),
    ("Combat.Damage", 4, 158, -13, damage),
    ("Respawn.Ready", 2, 222, -16, spawn),
    ("Deathmatch.Start", 2, 530, -11, live, False),
    ("TeamDeathmatch.Start", 2, 610, -11, live, True),
    ("Result.Win", 2, 940, -10, result, True),
    ("Result.Loss", 2, 940, -10, result, False),
]


def library():
    for action, count, length, peak, sound, *args in SCORE:
        for take in range(1, count + 1):
            name = f"{action}{take:02d}"
            v = Voice(name, length)
            sound(v, take, *args)
            yield name, v.finish(peak), sound is tick


def wav(path, pcm):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        if sys.byteorder != "little":
            pcm = pcm[:]
            pcm.byteswap()
        stream.writeframes(pcm.tobytes())


def hold(start, duration, reverse=False, stop=None):
    pads = [6, 1, 5, 3, 7, 2, 4]
    for i, pad in enumerate(reversed(pads) if reverse else pads):
        at = start + duration * (.12 + i * .82 / 6)
        if stop is None or at < stop:
            yield at, f"Case.Key{pad:02d}"


def round_demo():
    yield 200, "Round.Start01"
    yield 1050, "Case.Drop02"
    yield 1710, "Case.Pickup01"
    yield from hold(2200, 5000, stop=3740)
    yield 3740, "Case.Cancel01"
    yield from hold(4050, 5000)
    yield 9050, "Case.Armed02"
    # Cut the uneventful middle of the fuse. Resume at nine seconds left.
    for i in range(8):
        action = "Tick" if i < 4 else "Urgent"
        yield 10050 + i * 1000, f"Case.{action}{1 + i % 3:02d}"
    yield from hold(10650, 7000, reverse=True)
    yield 17650, "Case.Defused01"
    yield 18400, "Round.End02"


def combat_demo():
    # Two edits, each from one player's perspective. No weapon or world mix.
    yield 200, "Deathmatch.Start01"
    yield 1020, "Combat.Hit01"
    yield 1105, "Combat.Hit02"
    yield 1190, "Combat.Elimination01"
    yield 1710, "Combat.Damage01"
    yield 1930, "Combat.Damage02"
    yield 2440, "Result.Loss02"
    yield 3700, "TeamDeathmatch.Start02"
    yield 4590, "Respawn.Ready01"
    yield 5080, "Combat.Damage03"
    yield 5500, "Combat.Hit03"
    yield 5820, "Combat.Hit04"
    yield 5905, "Combat.Elimination03"
    yield 6400, "Result.Win01"


def expiry_demo():
    yield 200, "Case.Urgent03"
    yield 1200, "Case.Urgent01"
    yield 2200, "Case.Expired02"
    yield 2950, "Round.End01"


def reel(title, events, sounds):
    timeline = sorted((frames(t), name) for t, name in events)
    length = max(at + len(sounds[name]) for at, name in timeline) + frames(180)
    mix = [0] * length
    sheet = []
    for at, name in timeline:
        sheet.append(f"{at / RATE:06.3f} s   Match.{name}")
        for i, sample in enumerate(sounds[name], at):
            mix[i] += sample
    # Audition gain only. Preserve relative levels and leave 5 dB for playback.
    gain = 32767 * 10 ** (-5 / 20) / max(map(abs, mix))
    wav(PREVIEW / f"{title}.wav", array("h", (round(x * gain) for x in mix)))
    (PREVIEW / f"{title}.txt").write_text("\n".join(sheet) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace generated sources")
    args = parser.parse_args()
    cues = []
    sounds = {}
    for name, pcm, spatial in library():
        file = name.replace(".", "_") + ".wav"
        sounds[name] = pcm
        cues.append(dict(id="Match." + name, file=file, spatial=spatial, loop=False))
        if args.write:
            wav(SOURCE / file, pcm)
    if args.write:
        (SOURCE / "manifest.json").write_text(json.dumps({"cues": cues}, indent=2) + "\n",
                                               encoding="utf-8", newline="\n")
    reel("Match_Round", round_demo(), sounds)
    reel("Match_Combat", combat_demo(), sounds)
    reel("Match_Expiry", expiry_demo(), sounds)
    print(f"{len(sounds)} one-shots. Preview folder: {PREVIEW}")


if __name__ == "__main__":
    main()

"""Render the Match bank and its private listening reels. No playback."""

import argparse
from array import array
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from audio_match.synth import RATE, Take, frames, write_wave  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Audio/Match"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"

# One family of pitches for the whole match. D carries the good news, F and B flat the bad.
D2, A2, D3, F3, A3, BB3, D4, F4, A4, D5, E5, A5, D6 = (
    73.42, 110., 146.83, 174.61, 220., 233.08, 293.66, 349.23, 440., 587.33, 659.26, 880., 1174.66)
GLASS = (1, .22, .1, .03)
HORN = (1, .72, .5, .36, .24, .16, .1, .07)
PIEZO = (1, .06, .34, .03, .16, .02, .07)


def beep(v, at, hz, gain, length, shape=GLASS):
    """A clean display tone with a hard start and a short stop."""
    v.tone(at, hz, gain, 9, 1.2, hold=length, shape=shape)


def brass(v, at, chord, gain, hold, decay):
    """A short unison swell. Two detuned players per note."""
    for hz in chord:
        for side in (.9965, 1.0035):
            v.tone(at, hz * side, gain / len(chord), decay, 14, hold=hold, start=.985, glide=30, shape=HORN)


def countdown(v, take):
    v.click(0, 1500, .5, 5)
    beep(v, 1, A4, .8, 46)


def start(v, take):
    v.click(0, 1500, .55, 6)
    beep(v, 1, A5, .72, 150)
    v.thump(0, 74, .95, 110)
    v.noise(4, 1400, .7, .28, 120, 3, to=420, glide=90)
    v.room(.5, 420)


def solo_start(v, take):
    v.thump(0, 78, .95, 90)
    v.latch(4, 640, .4)
    beep(v, 40, D5, .62, 90)
    beep(v, 160, A5, .62, 120)
    v.room(.4, 340)


def team_start(v, take):
    v.thump(0, 76, 1., 90)
    v.thump(170, 76, 1., 100)
    v.latch(172, 560, .4)
    beep(v, 40, D5, .5, 80)
    beep(v, 210, A5, .55, 130)
    beep(v, 210, D5, .4, 130)
    v.room(.45, 380)


def won(v, take):
    v.thump(0, 76, .9, 95)
    beep(v, 6, D5, .55, 90)
    beep(v, 122, A5, .6, 190)
    beep(v, 122, D5, .32, 190)
    v.room(.5, 420)


def lost(v, take):
    v.thump(0, 68, 1., 115)
    beep(v, 6, A4, .55, 90)
    beep(v, 122, F4, .6, 200)
    v.tone(122, F3, .3, 60, 4, hold=140, shape=GLASS)
    v.room(.5, 420, .3)


def ended(v, take):
    v.thump(0, 72, .95, 110)
    beep(v, 6, D5, .6, 170)
    v.room(.45, 380, .35)


def warning(v, take):
    for at in (0, 130):
        v.click(at, 1700, .35, 4)
        beep(v, at, E5, .7, 60)


def last_alive(v, take):
    # A pulse in the chest, twice, under one thin held line.
    for at, gain in ((0, 1.), (190, .72), (820, .95), (1010, .66)):
        v.tone(at, 58, gain, 62, 3, start=1.9, glide=16, shape=(1, .55, .3, .12))
    v.tone(20, D5, .2, 420, 260, hold=420, shape=(1, .15))
    v.tone(20, D5 * 1.006, .16, 420, 300, hold=420, shape=(1, .1))
    v.room(.4, 500, .25)


def ready(v, take):
    v.latch(0, 900, .6, 14)
    beep(v, 46, D5, .5, 34)
    beep(v, 104, A5, .55, 60)


def victory(v, take):
    v.thump(0, 70, 1.2, 130)
    brass(v, 10, (D3, A3, D4), .8, 150, 60)
    v.thump(270, 70, .9, 80)
    brass(v, 275, (D3, A3, E5 / 2, A4), .8, 90, 50)
    v.thump(450, 70, 1.2, 180)
    v.noise(450, 5200, .5, .4, 170, 2)
    brass(v, 455, (D3, A3, D4, D4 * 1.2599, A4, D5), 1.25, 520, 330)
    v.drive(1.25)
    v.room(.7, 900)


def defeat(v, take):
    v.thump(0, 66, 1.2, 140)
    brass(v, 10, (D3, A3, F4), .85, 220, 90)
    v.thump(420, 62, 1.2, 210)
    brass(v, 425, (BB3 / 2, F3, D4), 1.05, 520, 380)
    v.tone(425, BB3 / 4, .5, 420, 20, hold=300, shape=(1, .4, .2))
    v.drive(1.2)
    v.room(.7, 950, .25)


def pickup(v, take):
    v.noise(0, 900, .7, .55, 32, 12, to=2400, glide=40)
    v.latch(58 + 4 * take, 520, .8, 18)
    v.click(96 + 5 * take, 1300, .4)
    v.thump(58 + 4 * take, 92, .7, 34)
    beep(v, 150 + 4 * take, D5, .3, 40)
    beep(v, 205 + 4 * take, A5, .3, 50)


def drop(v, take):
    v.thump(0, 62 + 8 * take, 1.2, 56)
    v.latch(1, 390, .85, 26)
    for i, (at, gain) in enumerate(((74, .4), (128, .24), (163, .13))):
        v.latch(at + take * (3 + 2 * i), 610, gain, 14)
    v.noise(12, 420, .7, .5, 40, 4)
    beep(v, 215, A4, .28, 40)
    beep(v, 268, D4, .28, 60)


def key(v, pad):
    v.click(0, 1150, .8, 5)
    beep(v, 4, 1318.5 * 2 ** ((pad - 4) / 12), .42, 52, PIEZO)
    v.click(70 + pad, 1500, .22, 3)


def cancel(v, take):
    v.click(0, 900, .7, 6)
    beep(v, 6, A4, .5, 45, PIEZO)
    beep(v, 70, D4, .5, 80, PIEZO)


def armed(v, take):
    # The lid locks, the device answers and everybody on the map knows.
    v.latch(0, 430, .8, 30)
    v.thump(0, 72, 1., 130)
    for i, hz in enumerate((D6, D6, D6 * 1.4983)):
        beep(v, 70 + i * 105, hz, .5, 150 if i == 2 else 55, PIEZO)
    v.tone(280, D2, .7, 260, 30, hold=120, shape=(1, .5, .3, .2, .1))
    v.room(.5, 560, .4)


def tick(v, take, hz):
    beep(v, 0, hz, .8, 34, PIEZO)
    v.click(0, 2400, .4, 2.5)
    v.tone(0, 310, .22, 8, .4)


def defused(v, take):
    v.click(0, 2600, .8, 5)
    v.latch(24, 760, .6, 16)
    v.tone(60, D5, .5, 90, 3, hold=60, start=2, glide=70, shape=PIEZO)
    v.thump(250, 76, .7, 90)
    beep(v, 262, D5, .5, 100)
    beep(v, 380, A5, .55, 200)
    v.tone(380, D5, .3, 70, 4, hold=200, shape=GLASS)
    v.room(.5, 520)


def expired(v, take):
    # Crack, pressure, fireball and falling debris.
    v.noise(0, 5200, .5, 4., 18, .05, to=1100, glide=24)
    v.noise(0, 1300, .5, 5., 150, .4, to=300, glide=170)
    v.noise(30, 380, .6, 5., 420, 20, to=130, glide=500)
    v.tone(0, 48, 1.7, 260, 1.5, start=3.4, glide=36, shape=(1, .5, .25))
    v.noise(90, 3000, .5, 1.6, 560, 80, to=700, glide=600)
    v.drive(3.2)
    for _ in range(26):
        at = 260 + 1500 * v.rng.random() ** 1.6
        v.click(at, v.rng.uniform(500, 2100), .12 * (1.2 - at / 1900), 7)
    v.room(.55, 1300, .22, 18)


def hit(v, take):
    # Two hard points of contact, over before the next shot of the fastest gun.
    v.noise(0, 5200, 1., 1.2, 2.2, .05)
    v.tone(0, v.near(2350, .012), .55, 7, .15, start=1.1, glide=3)
    v.tone(1, v.near(1570, .012), .45, 9, .2)
    v.click(15, v.near(1900), .38, 4)


def elimination(v, take):
    hit(v, take)
    v.thump(4 + take, 84 + 9 * take, 1.1, 38, 2.2, 9)
    v.latch(24 + take, 1050, .42, 26)
    v.tone(30, A5, .3, 60, 1.5, shape=GLASS)
    v.tone(30, D6, .26, 70, 1.5, shape=GLASS)


def damage(v, take):
    v.thump(0, 74 + 7 * take, 1.2, 34, 2.4, 10)
    v.noise(0, v.near(760, .2), .7, 1.3, 14, .3, to=260, glide=18)
    v.noise(9 + 2 * take, v.near(1500, .15), .8, .5, 16, 3)


def spawn(v, take):
    v.noise(0, 700, .7, .5, 34, 14, to=2600, glide=50)
    v.latch(52 + 3 * take, 820, .5, 12)
    beep(v, 60, A5, .4, 60)


# Family and action, takes, longest length (ms), peak (dBFS), renderer and arguments.
# Tones repeat exactly, because a player learns them. Contacts vary per take.
SCORE = [
    ("Round.Ready", 1, 320, -14, ready),
    ("Round.Countdown", 1, 160, -15, countdown),
    ("Round.Start", 1, 1000, -10, start),
    ("Round.Warning", 1, 320, -14, warning),
    ("Round.LastAlive", 1, 1900, -11, last_alive),
    ("Round.Won", 1, 1000, -10, won),
    ("Round.Lost", 1, 1000, -10, lost),
    ("Round.End", 1, 900, -10, ended),
    ("Case.Pickup", 3, 360, -12, pickup),
    ("Case.Drop", 3, 420, -11, drop),
    ("Case.Key", 7, 150, -15, key),
    ("Case.Cancel", 1, 260, -14, cancel),
    ("Case.Armed", 1, 1500, -10, armed),
    ("Case.Tick", 1, 110, -13, tick, 2093.),
    ("Case.Urgent", 1, 110, -13, tick, 2349.),
    ("Case.Critical", 1, 110, -13, tick, 2794.),
    ("Case.Defused", 1, 1300, -10, defused),
    ("Case.Expired", 2, 3000, -5, expired),
    ("Combat.Hit", 4, 80, -13, hit),
    ("Combat.Elimination", 3, 340, -10, elimination),
    ("Combat.Damage", 4, 190, -11, damage),
    ("Respawn.Ready", 2, 260, -14, spawn),
    ("Deathmatch.Start", 1, 1000, -10, solo_start),
    ("TeamDeathmatch.Start", 1, 1100, -10, team_start),
    ("Result.Win", 1, 2600, -8, victory),
    ("Result.Loss", 1, 2700, -8, defeat),
]


def library():
    for action, count, length, peak, sound, *args in SCORE:
        for take in range(1, count + 1):
            name = f"{action}{take:02d}"
            v = Take(name, length)
            sound(v, take, *args)
            yield name, v.finish(peak), sound is tick


def hold(start_ms, duration, reverse=False, stop=None):
    pads = [6, 1, 5, 3, 7, 2, 4]
    for i, pad in enumerate(reversed(pads) if reverse else pads):
        at = start_ms + duration * (.12 + i * .82 / 6)
        if stop is None or at < stop:
            yield at, f"Case.Key{pad:02d}"


def fuse(start_ms, first, last=0):
    """Beats of the fuse between two times left in milliseconds."""
    left = first
    while left > last:
        step = 1000 if left > 10000 else 500 if left > 5000 else 250
        yield start_ms + first - left, "Case." + ("Tick" if step == 1000 else "Urgent" if step == 500 else "Critical") + "01"
        left -= step


def round_demo():
    yield 200, "Round.Ready01"
    for i in range(3):
        yield 1200 + 1000 * i, "Round.Countdown01"
    yield 4200, "Round.Start01"
    yield 5600, "Case.Drop02"
    yield 6500, "Case.Pickup01"
    yield from hold(7000, 5000, stop=9000)
    yield 9000, "Case.Cancel01"
    yield from hold(9400, 5000)
    yield 14400, "Case.Armed01"
    # Cut the uneventful middle of the fuse. Resume at thirteen seconds left.
    yield from fuse(16200, 13000, 2500)
    yield from hold(19700, 7000, reverse=True)
    yield 26700, "Case.Defused01"
    yield 28100, "Round.Won01"


def combat_demo():
    # Two edits, each from one player's perspective. No weapon or world mix.
    yield 200, "Deathmatch.Start01"
    yield 1500, "Combat.Hit01"
    yield 1590, "Combat.Hit02"
    yield 1680, "Combat.Elimination01"
    yield 2500, "Combat.Damage01"
    yield 2700, "Combat.Damage02"
    yield 3500, "Respawn.Ready01"
    yield 4300, "TeamDeathmatch.Start01"
    yield 5700, "Combat.Hit03"
    yield 5850, "Combat.Elimination03"
    yield 6600, "Round.Warning01"
    yield 7500, "Round.LastAlive01"
    yield 9700, "Round.Lost01"
    yield 11000, "Result.Win01"
    yield 14000, "Result.Loss01"


def expiry_demo():
    yield from fuse(200, 6000)
    yield 6200, "Case.Expired01"
    yield 7600, "Round.Lost01"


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
    write_wave(PREVIEW / f"{title}.wav", array("h", (round(x * gain) for x in mix)))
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
            write_wave(SOURCE / file, pcm)
    if args.write:
        kept = {cue["file"] for cue in cues}
        for old in SOURCE.glob("*.wav"):
            if old.name not in kept:
                old.unlink()
        (SOURCE / "manifest.json").write_text(json.dumps({"cues": cues}, indent=2) + "\n",
                                               encoding="utf-8", newline="\n")
    reel("Match_Round", round_demo(), sounds)
    reel("Match_Combat", combat_demo(), sounds)
    reel("Match_Expiry", expiry_demo(), sounds)
    print(f"{len(sounds)} one-shots. Preview folder: {PREVIEW}")


if __name__ == "__main__":
    main()

"""Build the Match bank from recordings, and its private listening reels. No playback."""

import argparse
from array import array
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Audio/Match"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"
RATE = 48000


def frames(ms):
    return round(ms * RATE / 1000)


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
    yield 28400, "Round.Won01"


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


def reel(title, events, sounds, write_wave):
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
    parser.add_argument("--library", default=PREVIEW.with_name("AudioLibrary"), help="folder for the recordings")
    parser.add_argument("--write", action="store_true", help="replace the bank")
    args = parser.parse_args()
    from audio_match import cues as table, engine, score
    from audio_match.library import Library
    clip = Library(args.library)
    sounds = {name: engine.finish(x, peak) for name, x, peak in score.perform(clip)}
    if args.write:
        for old in SOURCE.glob("*.wav"):
            old.unlink()
        cues = []
        for name, pcm in sounds.items():
            file = name.replace(".", "_") + ".wav"
            engine.write_wave(SOURCE / file, pcm)
            cues.append(dict(id="Match." + name, file=file, spatial=table.spatial(name), loop=False))
        (SOURCE / "manifest.json").write_text(json.dumps({"cues": cues}, indent=2) + "\n",
                                               encoding="utf-8", newline="\n")
    reel("Match_Round", round_demo(), sounds, engine.write_wave)
    reel("Match_Combat", combat_demo(), sounds, engine.write_wave)
    reel("Match_Expiry", expiry_demo(), sounds, engine.write_wave)
    print(f"{len(sounds)} one-shots. Preview folder: {PREVIEW}")


if __name__ == "__main__":
    main()

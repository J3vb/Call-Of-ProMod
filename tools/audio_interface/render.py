"""Build the Interface bank from recordings, and a private listening reel. No playback."""

import argparse
from array import array
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "ArtSource/Audio/Interface"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"
RATE = 48000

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
    parser.add_argument("--library", default=PREVIEW.with_name("AudioLibrary"), help="folder for the recordings")
    parser.add_argument("--write", action="store_true", help="replace the bank")
    args = parser.parse_args()
    from audio_match import engine
    from audio_match.library import Library
    from audio_interface import score
    clip = Library(args.library)
    clips = {name: engine.finish(x, peak, .008) for name, x, peak in score.perform(clip)}
    left, right = score.Score(clip).music()
    gain = 32767 * 10 ** (-9 / 20) / max(abs(left).max(), abs(right).max())
    loop = array("h", (round(x * gain) for pair in zip(left, right) for x in pair))
    if args.write:
        for old in SOURCE.glob("*.wav"):
            old.unlink()
        for name, pcm in clips.items():
            engine.write_wave(SOURCE / f"{name}.wav", pcm)
        engine.write_wave(SOURCE / "Staging.wav", loop, 2)
        cues = [dict(id=f"Interface.Menu.{name}", file=f"{name}.wav", spatial=False, loop=False) for name in clips]
        cues.append(dict(id="Interface.Music.Staging", file="Staging.wav", spatial=False, loop=True))
        (SOURCE / "manifest.json").write_text(json.dumps({"cues": cues}, indent=2) + "\n",
                                               encoding="utf-8", newline="\n")
    mix = array("h", [0]) * (round(15.8 * RATE))
    for at, name in REEL:
        for i, x in enumerate(clips[name], round(RATE * at)):
            mix[i] += x
    engine.write_wave(PREVIEW / "Interface.wav", mix)
    engine.write_wave(PREVIEW / "Interface_Staging.wav", loop, 2)
    print(f"{len(clips)} one-shots and one loop. Preview folder: {PREVIEW}")


if __name__ == "__main__":
    main()

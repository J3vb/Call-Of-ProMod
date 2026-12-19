"""Build the movement bank and an offline audition using only Python 3.11+."""

import io
import json
import math
import struct
import wave
from pathlib import Path

from .foley import MODES, RATE, synthesize

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "ArtSource/Audio/Movement"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"


STEPS = {"Walk": 6, "Sprint": 6, "Soft": 6, "Stop": 3, "Jump": 3, "Land": 4}
FAMILIES = {surface: STEPS for surface in MODES}
FAMILIES["Gear"] = {"Shift": 4}
FAMILIES["Stance"] = {"Crouch": 3, "Prone": 3, "Rise": 3, "Crawl": 6}


def catalog():
    for family, actions in FAMILIES.items():
        for action, count in actions.items():
            for n in range(1, count + 1):
                yield f"Movement.{family}.{action}{n:02}"


def encode(samples, channels=1):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as file:
        file.setparams((channels, 2, RATE, 0, "NONE", "not compressed"))
        file.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return buffer.getvalue()


def demo():
    # Slower approach first, full-speed Field cycles in the second pass.
    for index, surface in enumerate(MODES):
        for n, offset in enumerate((0, 0.486, 0.95, 1.391)):
            yield 0.18 + index * 2.08 + offset, f"{surface}.Walk{n+1:02}", 0.0
    for n, variant in enumerate((2, 4, 1, 3)):
        yield 8.66 + n / 3, f"Concrete.Walk{variant:02}", -0.5 + n * 0.08
    for i, surface in enumerate(("Wood", "Metal", "Gravel", "Concrete")):
        for n, variant in enumerate((3, 1, 4, 2)):
            step = 4 * i + n
            yield 9.99 + step * 4 / 15, f"{surface}.Sprint{variant:02}", -0.25 + 0.052 * step
    yield 14.27, "Concrete.Stop01", 0.58
    yield 14.97, "Concrete.Jump01", 0.22
    yield 15.797, "Concrete.Land01", 0.0
    yield 16.65, "Gear.Shift01", 0.0
    yield 17.12, "Gear.Shift02", 0.0
    yield 17.72, "Gear.Shift03", 0.0


def low_stances():
    yield 0.18, "Concrete.Walk05", 0.0
    yield 0.65, "Concrete.Stop02", 0.0
    yield 1.15, "Stance.Crouch01", 0.0
    for i, surface in enumerate(MODES):
        for n, offset in enumerate((0, 0.428, 0.824)):
            yield 1.62 + 1.44 * i + offset, f"{surface}.Soft{n+1:02}", 0.0
    yield 7.44, "Stance.Prone02", 0.0
    for n, variant in enumerate((5, 2, 1, 6, 4, 3)):
        yield 8.16 + n * 0.5, f"Stance.Crawl{variant:02}", -0.5 + n * 0.2
    yield 11.30, "Stance.Rise03", 0.0
    yield 11.95, "Gear.Shift04", 0.0
    yield 12.63, "Gravel.Walk06", 0.0


def traversal():
    for i, surface in enumerate(MODES):
        start = 0.15 + 3.17 * i
        yield start, f"{surface}.Sprint05", -0.36
        yield start + 4 / 15, f"{surface}.Sprint06", -0.24
        yield start + 8 / 15, f"{surface}.Jump02", -0.1
        yield start + 8 / 15 + 0.827, f"{surface}.Land{i+1:02}", 0.22
        yield start + 1.73, f"{surface}.Walk06", 0.33
        yield start + 2.08, f"{surface}.Stop03", 0.39


def audition(events, sounds):
    frames = []
    timeline = []
    for when, name, pan in events:
        sound = sounds["Movement." + name]
        start = round(when * RATE)
        timeline.append(f"{start / RATE:06.3f} s  {name}")
        angle = math.pi * (1 + pan) / 4
        left, right = math.cos(angle), math.sin(angle)
        end = 2 * (start + len(sound))
        frames.extend([0.0] * (end - len(frames)))
        for offset, sample in enumerate(sound, start):
            frames[2 * offset] += left * sample
            frames[2 * offset + 1] += right * sample
    # One common +3.5 dB monitor trim. Keep the source level differences intact.
    monitor = 10 ** (3.5 / 20)
    return [round(x * monitor) for x in frames], "\n".join(timeline) + "\n"


DEMOS = {"Movement": demo, "MovementStance": low_stances, "MovementTraversal": traversal}


def main():
    sounds = {}
    cues = []
    for cue in catalog():
        _, family, name = cue.split(".")
        path = f"{family}/{name}.wav"
        sounds[cue] = synthesize(cue)
        (BANK / family).mkdir(parents=True, exist_ok=True)
        (BANK / path).write_bytes(encode(sounds[cue]))
        cues.append(dict(id=cue, file=path, spatial=True, loop=False))
    data = json.dumps({"cues": cues}, indent=2)
    (BANK / "manifest.json").write_text(data + "\n", encoding="utf-8", newline="\n")
    PREVIEW.mkdir(parents=True, exist_ok=True)
    for stem, sequence in DEMOS.items():
        samples, times = audition(sequence(), sounds)
        (PREVIEW / f"{stem}.wav").write_bytes(encode(samples, 2))
        (PREVIEW / f"{stem}.txt").write_text(times, encoding="utf-8")
    print(f"Rendered {len(cues)} cues and {len(DEMOS)} previews in {PREVIEW}")


if __name__ == "__main__":
    main()

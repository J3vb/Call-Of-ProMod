"""Rebuild the weapon sources or audition and verify a hydrated bank."""

import argparse
from array import array
import json
from pathlib import Path
import sys
import wave

from .bank import catalog, make
from .synthesis import RATE

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "ArtSource/Audio/Weapons"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"


def write(path, samples, channels=1):
    pcm = array("h", (round(x * 32767) for x in samples))
    if sys.byteorder != "little":
        pcm.byteswap()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setparams((channels, 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(pcm.tobytes())


def entries():
    for name, action, take in catalog():
        stem = f"{action}{take:02d}"
        yield (name, action, take), {
            "id": f"Weapons.{name}.{stem}",
            "file": f"{name}/{stem}.wav",
            "spatial": action not in ("ShotLocal", "Dry"),
            "loop": False,
        }


def build():
    cues = []
    for key, entry in entries():
        write(BANK / entry["file"], make(*key))
        cues.append(entry)
    (BANK / "manifest.json").write_text(json.dumps({"cues": cues}, indent=2) + "\n",
                                        encoding="utf-8", newline="\n")
    print(f"Rendered {len(cues)} mono WAVs")


def read():
    sources = {}
    manifest = json.loads((BANK / "manifest.json").read_text(encoding="utf-8"))
    if manifest != {"cues": [cue for _, cue in entries()]}:
        raise ValueError("Unexpected manifest")
    for key, cue in entries():
        with wave.open(str(BANK / cue["file"])) as f:
            if f.getparams()[:3] != (1, 2, RATE):
                raise ValueError(cue["id"])
            pcm = array("h", f.readframes(f.getnframes()))
            if len(pcm) != f.getnframes():
                raise ValueError(cue["id"])
        if sys.byteorder != "little":
            pcm.byteswap()
        sources[key] = [v / 32768 for v in pcm]
    return sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "moments", "preview", "check"])
    args = parser.parse_args()
    if args.command == "build":
        build()
    elif args.command == "moments":
        from .moments import write as moments
        moments()
    elif args.command == "preview":
        from .preview import preview
        preview(read(), PREVIEW, write)
    else:
        from .verify import verify
        verify(read(), BANK, PREVIEW)


if __name__ == "__main__":
    main()

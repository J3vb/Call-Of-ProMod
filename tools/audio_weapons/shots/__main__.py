"""Render, check or audition the shots. Needs numpy; only the repository checks do without it.

The committed WAVs are the source of the game. A render on another machine can differ in the last bit,
so build writes only what is missing. Name the guns to render again, or Tails."""

import argparse
from array import array
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import shutil
import sys
import wave

from . import KINDS, PLACES, TAIL_TAKES, TAKES, engine, entries, guns, library, manifest, sources, tails_table
from . import BANK, TABLE

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "CallOfProMod/Saved/GunRecordings"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"


def write(path, sides):
    pcm = array("h", (round(float(x) * 32767) for frame in zip(*sides) for x in frame))
    if sys.byteorder != "little":
        pcm.byteswap()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setparams((len(sides), 2, engine.RATE, 0, "NONE", "not compressed"))
        f.writeframes(pcm.tobytes())


def render(job):
    folder, name, bank = job
    engine.LIBRARY = folder
    if name in guns():
        for action, count in TAKES.items():
            for take in range(1, count + 1):
                write(bank / name / f"{action}{take:02d}.wav", [engine.make(guns()[name], action, take)])
        return
    kind = name.removeprefix("Tail")
    for place in PLACES:
        for take in range(1, TAIL_TAKES + 1):
            left, right = engine.tail(kind, place, take)
            write(bank / name / f"{place}Own{take:02d}.wav", [left, right])
            write(bank / name / f"{place}{take:02d}.wav", [left])


def build(folder, again, bank=BANK):
    names = [*guns(), *(f"Tail{kind}" for kind in KINDS)]
    unknown = set(again) - set(names) - {"Tails", "All"}
    if unknown:
        raise ValueError(f"No such gun: {', '.join(sorted(unknown))}")
    if "All" in again:
        again = names
    missing = {entry["file"].split("/")[0] for _, entry in entries() if not (bank / entry["file"]).exists()}
    wanted = [n for n in names if n in missing or n in again or "Tails" in again and n.startswith("Tail")]
    engine.LIBRARY = library.fetch(folder)
    with ProcessPoolExecutor() as pool:
        list(pool.map(render, ((engine.LIBRARY, name, bank) for name in wanted)))
    if bank.exists():
        for old in bank.iterdir():
            if old.is_dir() and old.name not in names:
                shutil.rmtree(old)
    for path, text in ((bank / "manifest.json", manifest()), (bank / "Sources.csv", sources()), (TABLE, tails_table())):
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"Rendered {len(wanted)} folders of {len(names)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "check", "preview"])
    parser.add_argument("again", nargs="*", help="Guns to render again, Tails or All")
    parser.add_argument("--recordings", type=Path, default=CACHE, help="Folder for the free recordings")
    args = parser.parse_args()
    if args.command == "build":
        build(args.recordings, args.again)
        return
    from . import verify
    clips = verify.read(BANK)
    if args.command == "check":
        verify.verify(clips)
    else:
        from .listen import preview
        preview(clips, PREVIEW, write, args.again)


if __name__ == "__main__":
    main()

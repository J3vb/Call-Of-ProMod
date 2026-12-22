"""Render, check or audition the reloads. Needs numpy, and ffmpeg to build.

The committed WAVs are the source of the game. A render on another machine can differ in the last bit,
so build writes only what is missing. Name the guns to render again, or All."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import shutil

from . import BANK, EVERY, engine, entries, manifest, recordings, sources
from ..shots import engine as shots
from ..shots.__main__ import CACHE, PREVIEW, write
from ..shots.library import fetch
from .recipe import CONTACTS


def render(job):
    folder, name, bank = job
    shots.LIBRARY = folder
    for action, contact in EVERY[name].items():
        for take in range(1, contact.takes + 1):
            write(bank / name / f"{action}{take:02d}.wav", [engine.make(name, action, contact, take)])


def build(folder, again, bank=BANK):
    unknown = set(again) - set(EVERY) - {"All"}
    if unknown:
        raise ValueError(f"No such gun: {', '.join(sorted(unknown))}")
    missing = {key[0] for key, entry in entries() if not (bank / entry["file"]).exists()}
    wanted = [name for name in EVERY if name in missing or name in again or "All" in again]
    library = fetch(folder, {name for name in recordings() if not name.startswith("cloth")})
    files = {entry["file"] for _, entry in entries()}
    for path in bank.glob("*/*.wav"):
        if path.relative_to(bank).as_posix() not in files or path.parent.name in wanted:
            path.unlink()
    with ProcessPoolExecutor() as pool:
        list(pool.map(render, ((library, name, bank) for name in wanted)))
    for old in bank.iterdir():
        if old.is_dir() and not any(old.iterdir()):
            shutil.rmtree(old)
    for path, text in (bank / "manifest.json", manifest()), (bank / "Sources.csv", sources()):
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"Rendered {len(wanted)} folders of {len(EVERY)}")


def preview(clips, names):
    """Every contact of a gun in the order of a reload, all takes after each other."""
    import numpy as np
    for name in names or EVERY:
        row = [clips[key] for key in sorted((k for k in clips if k[0] == name), key=lambda k: (CONTACTS.index(k[1]), k[2]))]
        gap = np.zeros(shots.frames(.35))
        out = np.concatenate([part for clip in row for part in (clip, gap)])
        write(PREVIEW / f"Reload_{name}.wav", [out * .5 / np.abs(out).max()])
        print(PREVIEW / f"Reload_{name}.wav")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "check", "preview"])
    parser.add_argument("again", nargs="*", help="Guns to render again or to hear, or All")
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
        preview(clips, [name for name in args.again if name != "All"])


if __name__ == "__main__":
    main()

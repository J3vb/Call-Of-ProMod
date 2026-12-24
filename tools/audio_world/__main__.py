"""Build, check or audition the movement and environment banks. Needs numpy, scipy and soundfile.

The committed WAVs are the source of the game. A render on another machine can differ in the last bit,
so build writes only what is missing. Name the families to render again, such as Snow.Walk, or All."""

import argparse
from array import array
from concurrent.futures import ProcessPoolExecutor
import csv
import io
import json
from pathlib import Path
import sys
import wave
import zlib

from . import BANKS, LICENCE, ROOT, environment, layers, library, movement
from .layers import RATE, np

CACHE = ROOT / "CallOfProMod/Saved/WorldRecordings"
PREVIEW = ROOT / "CallOfProMod/Saved/AudioPreview"
RECIPES = {"Movement": movement.CUES, "Environment": environment.CUES}


def write(path, sides):
    pcm = array("h", (round(float(x) * 32767) for frame in zip(*sides) for x in frame))
    if sys.byteorder != "little":
        pcm.byteswap()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setparams((len(sides), 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(pcm.tobytes())


def read(path):
    with wave.open(str(path)) as f:
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, f.getnchannels()) / 32768


def families():
    for bank, cues in RECIPES.items():
        if bank == "Environment":
            yield from ((bank, name, 0) for name in (*environment.BEDS, *environment.FIRES))
        yield from ((bank, name, count) for name, (count, _) in cues.items())


def files(name, count):
    path = name.replace(".", "/")
    return [f"{path}{n:02}.wav" for n in range(1, count + 1)] if count else [f"{path}.wav"]


def render(job):
    """Render one family and tell which recordings it used."""
    folder, bank, name, count, save = job
    layers.FOLDER = folder
    layers.USED.clear()
    for i, file in enumerate(files(name, count)):
        if count:
            # Every take has its own seed, so the takes can be rendered in any order.
            rng = np.random.default_rng(zlib.crc32(f"{bank}.{name}{i + 1:02}".encode()))
            sides = [RECIPES[bank][name][1](i, rng)]
        else:
            sides = environment.bed(name)
        if save:
            write(BANKS / bank / file, sides)
    return bank, name, sorted(layers.USED)


def build(folder, again):
    jobs = list(families())
    unknown = set(again) - {name for _, name, _ in jobs} - {"All"}
    if unknown:
        raise ValueError(f"No such family: {', '.join(sorted(unknown))}")
    folder = library.fetch(folder)
    wanted = [(folder, bank, name, count, "All" in again or name in again or
               any(not (BANKS / bank / file).exists() for file in files(name, count))) for bank, name, count in jobs]
    with ProcessPoolExecutor() as pool:
        used = list(pool.map(render, wanted))
    for bank in RECIPES:
        cues, listed = [], set()
        for owner, name, count in jobs:
            if owner == bank:
                for file in files(name, count):
                    listed.add(BANKS / bank / file)
                    cues.append(dict(id=f"{bank}.{file[:-4].replace('/', '.')}", file=file, spatial=count > 0 or name in environment.FIRES, loop=not count))
        for old in set((BANKS / bank).rglob("*.wav")) - listed:
            old.unlink()
        users = {}
        for owner, name, recordings in used:
            for recording in recordings if owner == bank else ():
                users.setdefault(recording, []).append(name)
        table = io.StringIO()
        rows = csv.writer(table, lineterminator="\n")
        rows.writerow(("Recording", "Maker", "Licence", "Link", "Used by"))
        for recording, names in sorted(users.items()):
            row = library.RECORDINGS[recording]
            rows.writerow((recording, row["Maker"], LICENCE, row["Page"], " ".join(names)))
        for file, text in (("manifest.json", json.dumps({"cues": cues}, indent=2) + "\n"), ("Sources.csv", table.getvalue())):
            (BANKS / bank / file).write_text(text, encoding="utf-8", newline="\n")
    print(f"Rendered {sum(job[-1] for job in wanted)} of {len(jobs)} families")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "check", "preview"])
    parser.add_argument("again", nargs="*", help="Families to render again, or All")
    parser.add_argument("--recordings", type=Path, default=CACHE, help="Folder for the free recordings")
    args = parser.parse_args()
    if args.command == "build":
        build(args.recordings, args.again)
        return
    from . import verify
    clips = {(bank, name): [read(BANKS / bank / file) for file in files(name, count)] for bank, name, count in families()}
    if args.command == "check":
        verify.verify(clips)
    else:
        verify.preview(clips, PREVIEW, write)


if __name__ == "__main__":
    main()

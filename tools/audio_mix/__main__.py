"""Check local banks and optionally prepare private review files. Never play audio."""

import argparse
import json
from pathlib import Path
import re
import subprocess

from .bank import BANKS, RESERVED, load_bank

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "CallOfProMod/Saved/AudioMix"


def import_plan(cues):
    """Create ImportAssets groups and an index without local filenames."""
    groups, index, packages = {}, [], set()
    for cue in cues:
        # Use the ID hierarchy to keep identically named leaves in different folders.
        parts = [*cue.id.split(".")[:-1], cue.path.stem]
        if not all(re.fullmatch(r"[a-zA-Z0-9_]+", part) and not RESERVED.fullmatch(part) for part in parts):
            raise ValueError(f"{cue.id}: expected Unreal-safe source stem and ID folders")
        dest = "/Game/Developers/AudioReview/" + "/".join(parts[:-1])
        package = dest + "/" + parts[-1]
        if package.casefold() in packages:
            raise ValueError(f"Conflicting package {package}")
        packages.add(package.casefold())
        groups.setdefault(dest, []).append(cue.path.as_posix())
        index.append(dict(id=cue.id, asset=package, spatial=cue.spatial, loop=cue.loop,
                          channels=cue.channels, frames=cue.frames))
    return {"ImportGroups": [dict(DestinationPath=dest, Filenames=files, FactoryName="/Script/AudioEditor.SoundFactory",
                                  bReplaceExisting=False, bSkipReadOnly=True)
                             for dest, files in groups.items()]}, index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("banks", nargs="*", type=Path, help="Bank folders, defaults to all")
    parser.add_argument("--prepare-import", action="store_true", help="Write local UE review settings")
    parser.add_argument("--demo", action="store_true", help="Render the reference scene using all banks")
    parser.add_argument("--rooms", action="store_true", help="Render steps and shots behind walls, without and with rooms")
    parser.add_argument("--probe", action="store_true", help="Render a synthetic test without any banks")
    args = parser.parse_args()
    try:
        if args.probe:
            if args.banks or args.prepare_import or args.demo or args.rooms:
                parser.error("--probe takes no other arguments")
            from .preview import probe
            probe(OUT)
            return
        cues = {}
        folders = args.banks or [ROOT / "ArtSource/Audio" / bank for bank in BANKS]
        if len({p.name for p in folders}) != len(folders):
            raise ValueError("Supply each bank once")
        for folder in folders:
            bank = load_bank(folder)
            print(f"{folder.name}: {len(bank)} cues, {sum(c.loop for c in bank)} loops")
            cues.update({cue.id: cue for cue in bank})
        if args.prepare_import:
            settings, index = import_plan(cues.values())
            OUT.mkdir(parents=True, exist_ok=True)
            for name, data in (("ImportSettings", settings), ("Catalog", index)):
                (OUT / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            print(f"Prepared {len(index)} review entries under {OUT}")
        if args.demo:
            from .preview import render
            render(cues, OUT)
        if args.rooms:
            from .preview import rooms
            rooms(cues, OUT)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

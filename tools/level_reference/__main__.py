"""Run from the root with python -B -m tools.level_reference manifest.json."""

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .atlas import publish
from .survey import ROOT, survey


def scene_file(source, scratch):
    """Resolve an LFS pointer from the local cache only, without smudging the checkout."""
    path = source
    expected = None
    if source.stat().st_size < 1024:
        pointer = re.fullmatch(r"version https://git-lfs.github.com/spec/v1\noid sha256:([a-f0-9]{64})\nsize (\d+)\n",
                               source.read_text(encoding="ascii"))
        if not pointer:
            raise ValueError(f"Invalid scene or LFS pointer: {source.name}")
        expected, size = pointer.groups()
        env = subprocess.check_output(["git", "lfs", "env"], cwd=ROOT, encoding="utf-8")
        cache = next(line.split("=", 1)[1] for line in env.splitlines() if line.startswith("LocalMediaDir="))
        payload = Path(cache) / expected[:2] / expected[2:4] / expected
        if not payload.is_file() or payload.stat().st_size != int(size):
            raise ValueError(f"Missing local LFS payload for {source.name}")
        path = scratch / source.name
        shutil.copyfile(payload, path)
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if expected and expected != digest:
        raise ValueError(f"Corrupt local LFS payload for {source.name}")
    return path, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Local list of survey inputs")
    parser.add_argument("--blender", default="blender", help="Path to Blender 5.3")
    parser.add_argument("--optix", action="store_true", help="Use NVIDIA OptiX for this process")
    args = parser.parse_args()
    specs = json.loads(args.manifest.read_text(encoding="utf-8"))
    if not specs:
        parser.error("Supply at least one survey")
    saved = ROOT / "CallOfProMod/Saved/LevelReference"
    saved.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y%m%d-%H%M%S-"), dir=saved))
    print(root, flush=True)
    names = []
    for spec in specs:
        placement = spec["placement"]
        if isinstance(placement, str):
            placement = json.loads((args.manifest.parent / placement).read_text(encoding="utf-8"))
        data = survey(spec, placement)
        name = data["name"]
        names.append(name)
        out = root / name
        out.mkdir()
        with tempfile.TemporaryDirectory(dir=out) as scratch:
            scene, data["sha256"] = scene_file(args.manifest.parent / spec["scene"], Path(scratch))
            (out / "survey.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
            print(f"{name} / {len(data['layout'])} placements / {len(data['rays'])} rays", flush=True)
            cmd = [args.blender, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
                   "-P", str(Path(__file__).with_name("render.py")), "--", str(scene),
                   str(out), "OPTIX" if args.optix else "CPU"]
            with (out / "blender.log").open("xb") as log:
                subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
    publish(root, names)
    print(root / "index.html")


if __name__ == "__main__":
    main()

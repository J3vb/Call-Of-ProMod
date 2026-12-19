"""Resolve Field dependencies read-only, including in pointer-only worktrees."""

import hashlib
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT / "ArtSource"
FOLDER = ART / "Weapons" / "Demolitions"
DOCS = ROOT / "docs" / "art" / "Demolitions"
WORK = HERE / ".work"


def mirror(arms=False):
    """Preserve the relative links in the Field masters in a private preview tree."""
    target = WORK / "ArtSource"
    paths = [Path("Materials") / f"T_Field_{k}.png" for k in ("BC", "N", "ORM")]
    if arms:
        paths += [Path("Characters/FieldModern.blend"), Path("Weapons/Demolitions/Osprey.blend")]
    for rel in paths:
        src = ART / rel
        if src.stat().st_size < 200:
            git = subprocess.check_output(
                ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                text=True, cwd=ROOT).strip()
            oid = src.read_text().split("oid sha256:")[1].splitlines()[0]
            if len(oid) != 64 or not all(c in "0123456789abcdef" for c in oid):
                raise ValueError(f"Bad LFS reference in {rel}")
            src = Path(git) / "lfs" / "objects" / oid[:2] / oid[2:4] / oid
            if not src.exists() or hashlib.sha256(src.read_bytes()).hexdigest() != oid:
                raise ValueError(f"Hydrate {rel} with Git LFS first")
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    return target

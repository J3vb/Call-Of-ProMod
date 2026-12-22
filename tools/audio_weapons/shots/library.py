"""Fetch the recordings that the gun files use. CC0 1.0: https://github.com/buddingmonkey/FreeFirearmsSFXLibrary"""

from pathlib import Path
import subprocess

URL = "https://github.com/buddingmonkey/FreeFirearmsSFXLibrary"
LICENCE = "CC0 1.0"
COMMIT = "beb2f4041f3d6740fa0aeaf0e71159bd65a78c1b"


def names():
    """Every recording that a gun file or a tail names, with its users."""
    from . import guns
    from .tails import TAILS
    found = {}
    for gun in guns().values():
        s = gun.SHOT
        for name in (*s.near, *s.body, *s.far, *s.dry, *(part.file for part in s.parts)):
            found.setdefault(name, set()).add(gun.NAME)
    for kind, tail in TAILS.items():
        for name in (*tail.outdoor, *tail.near):
            found.setdefault(name, set()).add(f"Tail{kind}")
    return found


def whole(path):
    """A stopped download can leave an empty or a short file."""
    if not path.exists():
        return False
    with path.open("rb") as f:
        head = f.read(8)
    return head[:4] == b"RIFF" and path.stat().st_size >= int.from_bytes(head[4:], "little")


def fetch(folder, wanted=None):
    """The recordings of the shots, or the ones you name."""
    folder = Path(folder)

    def git(*args, **options):
        return subprocess.run(["git", "-C", str(folder), *args], check=True, text=True, **options)

    if not (folder / ".git").exists():
        folder.mkdir(parents=True, exist_ok=True)
        git("init", "-q")
        git("config", "gc.auto", "0")
        git("remote", "add", "origin", URL)
    if subprocess.run(["git", "-C", str(folder), "cat-file", "-e", COMMIT], capture_output=True).returncode:
        git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", COMMIT)
    paths = git("ls-tree", "-r", "--name-only", COMMIT, "Master Tracks", capture_output=True).stdout.splitlines()
    index = {Path(p).stem: p for p in paths if p.endswith(".wav")}
    missing = [index[name] for name in sorted(wanted or names()) if not whole(folder / index[name])]
    if missing:
        git("checkout", "-q", COMMIT, "--", *missing)
    return folder

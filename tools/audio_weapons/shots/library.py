"""Fetch the recordings that the gun files use. CC0 1.0: https://github.com/buddingmonkey/FreeFirearmsSFXLibrary"""

from pathlib import Path
import subprocess

URL = "https://github.com/buddingmonkey/FreeFirearmsSFXLibrary"
COMMIT = "beb2f4041f3d6740fa0aeaf0e71159bd65a78c1b"


def names():
    from . import guns
    from .tails import TAILS
    found = set()
    for gun in guns().values():
        s = gun.SHOT
        found.update(s.near, s.body, s.far, s.dry, (part.file for part in s.parts))
    for tail in TAILS.values():
        found.update(tail.outdoor, tail.near)
    return found


def fetch(folder):
    folder = Path(folder)

    def git(*args, **options):
        return subprocess.run(["git", "-C", str(folder), *args], check=True, text=True, **options)

    if not (folder / ".git").exists():
        folder.mkdir(parents=True, exist_ok=True)
        git("init", "-q")
        git("remote", "add", "origin", URL)
    if subprocess.run(["git", "-C", str(folder), "cat-file", "-e", COMMIT], capture_output=True).returncode:
        git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", COMMIT)
    paths = git("ls-tree", "-r", "--name-only", COMMIT, "Master Tracks", capture_output=True).stdout.splitlines()
    index = {Path(p).stem: p for p in paths if p.endswith(".wav")}
    wanted = [index[name] for name in sorted(names()) if not (folder / index[name]).exists()]
    if wanted:
        git("checkout", "-q", COMMIT, "--", *wanted)
    return folder

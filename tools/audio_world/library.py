"""The recordings, their makers and where they come from. Every one is CC0 1.0."""

import csv
import hashlib
from pathlib import Path
import subprocess

URL = "https://github.com/RezAIT00/rezsfx"
COMMIT = "2c8beb3a016d0521ad2eb37ee7902fe5ad49e1c9"
INDEX = Path(__file__).with_name("recordings.csv")

with INDEX.open(encoding="utf-8", newline="") as source:
    RECORDINGS = {row["Name"]: row for row in csv.DictReader(source)}


def path(folder, name):
    return Path(folder) / RECORDINGS[name]["File"]


def fetch(folder):
    """Download only the listed recordings of one fixed commit and check every byte."""
    folder = Path(folder)

    def git(*args, **options):
        return subprocess.run(["git", "-C", str(folder), *args], check=True, text=True, **options)

    if not (folder / ".git").exists():
        folder.mkdir(parents=True, exist_ok=True)
        git("init", "-q")
        git("remote", "add", "origin", URL)
    if subprocess.run(["git", "-C", str(folder), "cat-file", "-e", COMMIT], capture_output=True).returncode:
        git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", COMMIT)
    missing = [row["File"] for name, row in RECORDINGS.items() if not path(folder, name).exists()]
    if missing:
        git("checkout", "-q", COMMIT, "--", *missing)
    for name, row in RECORDINGS.items():
        if hashlib.sha256(path(folder, name).read_bytes()).hexdigest() != row["SHA256"]:
            raise ValueError(f"{name} differs from the checked recording")
    return folder

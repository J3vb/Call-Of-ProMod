"""Fetch the CC0 recordings behind the Match and Interface banks. Needs git, ffmpeg and numpy."""

import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

RATE = 48000
URL = "https://github.com/RezAIT00/rezsfx"
COMMIT = "2c8beb3a016d0521ad2eb37ee7902fe5ad49e1c9"
SOURCES = Path(__file__).with_name("sources.json")


def sources():
    """Short name to file, maker, source page, licence and SHA-256."""
    return json.loads(SOURCES.read_text(encoding="utf-8"))


class Library:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.sources = sources()
        self.used = set()
        self.cache = {}
        self.fetch()

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.folder), *args], check=True)

    def fetch(self):
        missing = [s["file"] for s in self.sources.values() if not (self.folder / s["file"]).exists()]
        if not missing:
            return
        if not (self.folder / ".git").exists():
            self.folder.mkdir(parents=True, exist_ok=True)
            self.git("init", "-q")
            self.git("remote", "add", "origin", URL)
        self.git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", COMMIT)
        self.git("checkout", "-q", COMMIT, "--", *missing)

    def __call__(self, name, start=0., stop=None):
        """Mono samples at 48 kHz with their peak at 1. Times are in seconds."""
        self.used.add(name)
        if name not in self.cache:
            source = self.sources[name]
            path = self.folder / source["file"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
                raise ValueError(f"{path} is not the recorded file")
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE),
                                  "-f", "f32le", "-"], check=True, capture_output=True).stdout
            self.cache[name] = np.frombuffer(raw, "<f4").astype(float)
        x = self.cache[name][round(start * RATE):None if stop is None else round(stop * RATE)]
        return x / np.abs(x).max()

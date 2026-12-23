"""Validate one source bank without loading its sample data into memory."""

from dataclasses import dataclass
import json
from pathlib import Path
import re
import stat
import struct

BANKS = ("Weapons", "Shots", "Movement", "Match", "Environment", "Interface")
IDENTIFIER = re.compile(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+")
RESERVED = re.compile(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", re.I)


@dataclass(frozen=True)
class Cue:
    id: str
    path: Path
    spatial: bool
    loop: bool
    channels: int
    frames: int


def _unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def _source(folder, name):
    path = folder.parent
    for part in (folder.name, *name.split("/")):
        if (not part or part.endswith((".", " ")) or re.search(r'[\\:<>"|?*\x00-\x1f]', part)
                or RESERVED.fullmatch(part.split(".")[0])):
            raise ValueError(f"Unsafe bank path {name!r}")
        path /= part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Linked bank path {name!r}")
    if not path.is_file():
        raise ValueError(f"Expected a regular file for {name!r}")
    return path


def _wave_info(path):
    # Check exact bit depth and chunk lengths. wave.getsampwidth() rounds
    # bits up to whole bytes and getnframes() rounds partial frames down.
    size = path.stat().st_size
    with path.open("rb") as stream:
        header = stream.read(12)
        if header.startswith(b"version http"):
            raise ValueError("Missing Git LFS payload")
        if size < 12 or header != b"RIFF" + (size - 8).to_bytes(4, "little") + b"WAVE":
            raise ValueError("Invalid RIFF/WAVE header or file length")
        channels = frames = 0
        while stream.tell() < size:
            tag, length = struct.unpack("<4sI", stream.read(8))
            end = stream.tell() + length + length % 2
            if end > size:
                raise ValueError("Incomplete WAV chunk")
            if tag == b"fmt ":
                if channels or length != 16:
                    raise ValueError("Invalid WAV format chunk")
                codec, channels, rate, speed, align, bits = struct.unpack("<HHIIHH", stream.read(16))
                if (codec != 1 or channels not in (1, 2) or rate != 48000 or bits != 16
                        or align != channels * 2 or speed != rate * align):
                    raise ValueError("Expected 48 kHz mono or stereo PCM16")
            elif tag == b"data":
                if not channels or frames or not length or length % (2 * channels):
                    raise ValueError("Expected one nonempty WAV data chunk with complete frames")
                frames = length // (2 * channels)
            else:
                # The staged game loader uses a fixed 44-byte PCM header.
                raise ValueError("Unexpected WAV chunk outside the playback format")
            stream.seek(end)
        if not frames:
            raise ValueError("Missing WAV data")
        return channels, frames


def load_bank(folder: Path) -> list[Cue]:
    """Return checked cues in manifest order, raising ValueError for invalid input."""
    folder = folder.absolute()
    if folder.name not in BANKS:
        raise ValueError(f"Unknown audio bank {folder.name!r}")
    context = "manifest.json"
    try:
        manifest = _source(folder, context)
        data = json.loads(manifest.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_keys)
        entries = data.get("cues") if isinstance(data, dict) else None
        if not isinstance(entries, list) or not entries:
            raise ValueError("Expected a nonempty cues array")
        cues, seen = [], set()
        for index, item in enumerate(entries):
            context = f"cues[{index}]"
            if not isinstance(item, dict):
                raise ValueError("Expected a cue object")
            key, name = item.get("id"), item.get("file")
            if not isinstance(key, str) or not IDENTIFIER.fullmatch(key) or not key.startswith(folder.name + "."):
                raise ValueError(f"Invalid cue ID {key!r}")
            context = key
            if key.casefold() in seen:
                raise ValueError("Duplicate cue ID")
            seen.add(key.casefold())
            if not isinstance(name, str) or not name.endswith(".wav"):
                raise ValueError("Expected a relative .wav path")
            spatial, loop = item.get("spatial"), item.get("loop")
            if not isinstance(spatial, bool) or not isinstance(loop, bool):
                raise ValueError("Expected boolean spatial and loop flags")
            path = _source(folder, name)
            channels, frames = _wave_info(path)
            if spatial and channels != 1:
                raise ValueError("Spatial cues must be mono")
            cues.append(Cue(key, path, spatial, loop, channels, frames))
        return cues
    except (OSError, ValueError, struct.error, OverflowError) as error:
        raise ValueError(f"{folder.name}/{context}: {error}") from error

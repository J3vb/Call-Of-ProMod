"""Look for private data in a recorded demo. Run it on the PC that recorded the file."""

import argparse
import getpass
from pathlib import Path
import re
import socket
import sys

ROOT = Path(__file__).resolve().parents[1]
ADDRESS = re.compile(rb"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])")
SHORTEST = 4


def shifts(data):
    """Unreal packs replicated data in bits, so text can start at any bit of a byte."""
    whole = int.from_bytes(data, "little")
    for bit in range(8):
        yield (whole >> bit).to_bytes(len(data), "little")


def scan(data, texts, version=""):
    """Return the labels of the private texts in the data. Never the texts themselves."""
    found = set()
    wanted = [(label, form) for label, text in texts.items()
              for form in (text.lower().encode("utf-8"), text.lower().encode("utf-16-le"))]
    for view in shifts(data):
        lower = view.lower()
        found.update(label for label, form in wanted if form in lower)
        # Two-byte text becomes one-byte text without its zeros.
        for plain in (view, view.replace(b"\0", b"")):
            for match in ADDRESS.findall(plain):
                parts = match.decode().split(".")
                if match.decode() != version and all(int(part) < 256 for part in parts):
                    found.add("an IP address")
    return sorted(found)


def own_texts():
    texts = {"the Windows name": getpass.getuser(), "the computer name": socket.gethostname()}
    try:
        for number, entry in enumerate(socket.getaddrinfo(socket.gethostname(), None), 1):
            texts[f"own address {number}"] = entry[4][0].split("%")[0]
    except OSError:
        pass
    return texts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("demo", type=Path, nargs="+")
    parser.add_argument("--text", action="append", default=[], help="another text that must not be in the file")
    args = parser.parse_args()
    texts = own_texts()
    texts.update({f"--text number {number}": text for number, text in enumerate(args.text, 1)})
    for label in [label for label, text in texts.items() if len(text) < SHORTEST]:
        print(f"Not checked, too short to tell apart from other data: {label}")
        del texts[label]
    version = (ROOT / "GameVersion.txt").read_text(encoding="utf-8").strip()
    failed = False
    for demo in args.demo:
        found = scan(demo.read_bytes(), texts, version)
        print(f"{demo.name}: " + (f"FOUND {', '.join(found)}" if found else f"clean, {len(texts)} texts checked"))
        failed |= bool(found)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())

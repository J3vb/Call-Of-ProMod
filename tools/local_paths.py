"""Find and remove the checkout path in Unreal packages.

Unreal 5.9 stores the full path of every imported LOD file, and Python cannot change it. Close the
editor and run `python tools/local_paths.py --fix` after an import, before the commit. Without --fix
it only reports. A path keeps its length, because Unreal stores the length in front of the text.
A cleaned LOD path no longer finds its FBX file, so reimport with import_equipment.py, not per LOD.
"""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "CallOfProMod/Content/ProMod"
KINDS = {".uasset", ".umap"}


def pattern(folder):
    """The folder with any slashes, also doubled ones from JSON, as single or two byte text."""
    parts = [part for part in re.split(r"[\\/]+", str(folder)) if part]
    lead = "/" if str(folder).startswith("/") else ""
    found = []
    for encode, slash in ((lambda text: text.encode(), rb"[\\/]{1,2}"),
                          (lambda text: text.encode("utf-16-le"), rb"(?:[\\/]\x00){1,2}")):
        found.append(re.escape(encode(lead)) + slash.join(re.escape(encode(part)) for part in parts) + b"(?=[\\\\/])")
    return re.compile(b"|".join(found), re.IGNORECASE)


def neutral(match):
    """Same number of characters, but only ./ steps: ./././ArtSource/..."""
    old = match.group()
    wide = b"\0" in old
    size = len(old) // 2 if wide else len(old)
    text = "./" * (size // 2) + "." if size % 2 else ".//" + "./" * (size // 2 - 2) + "."
    return text.encode("utf-16-le" if wide else "ascii")


def scan(path, folder=ROOT, home=None, fix=False):
    """Return how many paths were found, and how many are left."""
    data = path.read_bytes()
    clean, count = pattern(folder).subn(neutral, data)
    other = len(pattern(home or Path.home()).findall(clean))
    if not count:
        return other, other
    if not fix:
        return count + other, count + other
    if len(clean) != len(data):
        raise RuntimeError(f"Size changed for {path.name}")
    path.write_bytes(clean)
    return count + other, other


def main(args):
    fix = "--fix" in args
    places = [Path(arg).resolve() for arg in args if arg != "--fix"] or [CONTENT]
    files = sorted(file for place in places for file in ([place] if place.is_file() else place.rglob("*"))
                   if file.suffix in KINDS)
    if not files:
        raise SystemExit("No Unreal packages found")
    left = 0
    for file in files:
        found, rest = scan(file, fix=fix)
        left += rest
        if found:
            print(f"{file.name}: {found} local paths, {rest} left")
    print(f"Checked {len(files)} packages, {left} local paths left")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

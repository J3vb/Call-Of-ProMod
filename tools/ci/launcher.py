"""Build and run the offline Windows launcher suite with an installed .NET 8 SDK."""

import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import time
import zlib


ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "Launcher/Tests"
SCREENS = "unreleased settings-nl install update transfer interrupted interrupted-nl ready-nl ready rollback".split()
SUMMARY = re.compile(rb"PASS  ([0-9]+) assertions\. No network or game processes used\.")


def verify_output(output):
    lines = [line for line in output.splitlines() if line.startswith(b"PASS  ")]
    summary = SUMMARY.fullmatch(lines[-1]) if lines else None
    if (not summary or int(summary[1]) < 76 or int(summary[1]) != len(lines) - 1
            or any(SUMMARY.fullmatch(line) for line in lines[:-1])):
        raise ValueError("Missing or incomplete launcher results, expected at least 76 assertions")
    print(summary[0].decode("ascii"))


def complete_png(data, size):
    if not data.startswith(b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", *size)):
        return False
    offset = 8
    has_pixels = False
    while offset + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + length
        if end + 4 > len(data) or zlib.crc32(data[offset + 4:end]) != struct.unpack_from(">I", data, end)[0]:
            return False
        offset = end + 4
        if kind == b"IDAT" and length:
            has_pixels = True
        if kind == b"IEND":
            return has_pixels and length == 0 and offset == len(data)
    return False


def verify_captures(folder, started):
    for name in SCREENS:
        path = folder / f"{name}.png"
        size = (744, 418) if name == "rollback" else (1280, 720)
        if path.stat().st_mtime_ns < started or not complete_png(path.read_bytes(), size):
            raise ValueError(f"Stale or invalid WPF capture: {name}")
    print(f"Checked {len(SCREENS)} fresh WPF captures")


def main():
    # SDK discovery starts at the CLI working directory. Keep the selection
    # temporary, including when a newer SDK is installed alongside .NET 8.
    with tempfile.TemporaryDirectory() as work:
        sdk = {"version": "8.0.100", "rollForward": "latestFeature", "allowPrerelease": False}
        Path(work, "global.json").write_text(json.dumps({"sdk": sdk}), encoding="utf-8")
        version = subprocess.check_output(["dotnet", "--version"], cwd=work).strip()
        if not version.startswith(b"8.0."):
            raise ValueError("Expected the .NET 8 SDK")
        print("SDK", version.decode("ascii"), flush=True)
        subprocess.run(["dotnet", "build", TESTS, "-c", "Release", "-m:1"], cwd=work, check=True)

    started = time.time_ns()
    output = subprocess.check_output(["dotnet", TESTS / "bin/Release/net8.0-windows/Tests.dll"], cwd=ROOT)
    verify_output(output)
    verify_captures(ROOT / "Launcher/out/checks", started)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Launcher checks failed: {error}")

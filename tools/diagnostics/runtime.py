"""Exercise actual Unreal travel and network failures against a loopback-only socket."""

from datetime import datetime
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile

from check import EVENTS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from unreal import PROJECT, ROOT, engine_dir


def records(folder):
    version = (ROOT / "GameVersion.txt").read_bytes().strip()
    sessions = {}
    for path in sorted(folder.glob("Game-*.log")):
        for line in path.read_bytes().splitlines(keepends=True):
            utc, build, session, component, code, message = line.split(b"\t")
            datetime.strptime(utc.decode("ascii"), "%Y-%m-%dT%H:%M:%SZ")
            if (version != build or not re.fullmatch(rb"[0-9a-f]{16}", session) or component != b"Game" or
                    code + b"\t" + message[:-1] not in EVENTS or not line.endswith(b"\n")):
                raise ValueError("Unexpected support data")
            sessions.setdefault(session, []).append(code)
    return sessions


def main():
    override = os.environ.get("UE_ROOT")
    editor = engine_dir(Path(override) if override else None) / "Binaries/Win64/UnrealEditor-Cmd.exe"
    with tempfile.TemporaryDirectory() as temporary, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as silent:
        root = Path(temporary)
        logs = root / "CallOfProMod/Saved/Diagnostics"
        # Reserve a port so no other program receives the connection attempt.
        silent.bind(("127.0.0.1", 0))
        connect = f"-ExecCmds=open 127.0.0.1:{silent.getsockname()[1]}?Name=PRIVATE_MARKER"
        sessions = {}
        def play(case, seconds, data, *options):
            subprocess.run([
                editor, PROJECT, "-game", "-NoSound", "-NullRHI", "-RenderOffscreen", "-NoSplash",
                "-NoP4", "-NoLiveCoding", "-unattended", "-NoCrashDialog", "-NoLoadingScreen",
                "-NoScreenMessages", "-NoMessaging", "-NoAnalytics", f"-AbsLog={root}/{case}.log",
                f"-seconds={seconds}", *options,
            ], creationflags=subprocess.CREATE_NO_WINDOW, env={**os.environ, "LOCALAPPDATA": str(data), "TMP": temporary},
                timeout=120, check=True)

        for case, seconds, options, expected in (
                ("offline", 5, ["-ProModOffline"], b"G203"),
                ("timeout", 23, [], b"G102")):
            play(case, seconds, root, *options, connect)
            after = records(logs)
            added = after.keys() - sessions.keys()
            if len(added) != 1 or any(after.get(key) != data for key, data in sessions.items()):
                raise ValueError("Expected one new session with previous sessions intact")
            codes = after[added.pop()]
            print(case, [code.decode("ascii") for code in codes], flush=True)
            if codes[0] != b"G001" or codes[-1] != b"G002" or b"G003" not in codes or expected not in codes:
                raise ValueError("Missing game lifecycle or failure event")
            sessions = after

        matches = [path.read_bytes() for path in logs.glob("Match-*.log")]
        if len(matches) != 1 or b"Connection failed" not in matches[0] or any(
                private in matches[0] for private in (b"PRIVATE_MARKER", b"127.0.0.1")):
            raise ValueError("Expected one match log with the failed connection and no private data")
        print("match log: failed connection recorded without its address")

        blocked = root / "blocked"
        marker = blocked / "CallOfProMod/Saved/Diagnostics"
        marker.parent.mkdir(parents=True)
        marker.write_bytes(b"keep")
        play("blocked", 3, blocked)
        if marker.read_bytes() != b"keep" or b"seconds to LoadMap(" not in (root / "blocked.log").read_bytes():
            raise ValueError("Expected map load with unavailable diagnostics and untouched data")
        print("blocked storage: map loaded and existing data preserved")


if __name__ == "__main__":
    main()

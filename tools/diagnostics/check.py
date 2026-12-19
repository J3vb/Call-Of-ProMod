"""Windows only. Run python tools/diagnostics/check.py with VS C++ Build Tools installed."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import date
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
MODULE = HERE.parents[1] / "CallOfProMod/Source/CallOfProMod"
VERSION = (HERE.parents[1] / "GameVersion.txt").read_bytes()
if not re.fullmatch(rb"(?:(?:0|[1-9][0-9]{0,3})\.){3}[1-9][0-9]{0,8}(?:\r?\n)?", VERSION):
    raise ValueError("Invalid GameVersion.txt")
VERSION = VERSION.rstrip(b"\r\n")
STAMP = b"2026-03-01T22:59:59Z"
EVENTS = (
    b"G001\tGame started", b"G002\tGame stopped", b"G003\tMap loaded",
    b"G101\tConnection lost", b"G102\tConnection timed out", b"G103\tGame version mismatch",
    b"G104\tConnection failed", b"G201\tMap missing", b"G202\tMap load failed", b"G203\tTravel failed",
)


def line(session, event=0, stamp=STAMP):
    return b"\t".join((stamp, VERSION, session, b"Game", EVENTS[event])) + b"\n"


ROW = line(b"0123456789abcdef")


def build(folder):
    vswhere = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
    vcvars = subprocess.check_output([
        vswhere, "-latest", "-products", "*", "-requires", "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
        "-find", r"VC\Auxiliary\Build\vcvars64.bat", "-utf8",
    ], encoding="utf-8-sig", creationflags=subprocess.CREATE_NO_WINDOW, timeout=30).strip()
    if not vcvars:
        raise RuntimeError("Visual Studio x64 C++ tools not found")
    settings = subprocess.check_output(
        ["cmd.exe", "/d", "/u", "/c", "call", vcvars, ">nul", "&&", "set"],
        encoding="utf-16le", creationflags=subprocess.CREATE_NO_WINDOW, timeout=60)
    env = {}
    for row in settings.splitlines():
        key, separator, value = row.partition("=")
        if key and separator:
            env[key.upper()] = value
    compiler = shutil.which("cl.exe", path=env["PATH"])
    if not compiler:
        raise RuntimeError("vcvars64.bat did not locate cl.exe")
    binary = folder / "GameLogProbe.exe"
    subprocess.run([
        compiler, "/nologo", "/std:c++17", "/EHsc", "/W4", "/WX", "/DPROMOD_LOG_TEST=1",
        f'/DPROMOD_GAME_VERSION="{VERSION.decode("ascii")}"', "/I", MODULE, HERE / "GameLogProbe.cpp",
        MODULE / "Diagnostics/GameLog.cpp", "ole32.lib", f"/Fe:{binary}",
    ], env=env, cwd=folder, creationflags=subprocess.CREATE_NO_WINDOW, check=True, timeout=90)
    return binary


class GameLogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        output = cls.enterClassContext(tempfile.TemporaryDirectory())
        cls.probe = build(Path(output))

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.logs = self.root / "CallOfProMod/Saved/Diagnostics"
        self.today = self.logs / "Game-2026-03-01.log"
        self.tomorrow = self.logs / "Game-2026-03-02.log"

    def write(self, script, expected=None, processes=1):
        # All writers exist before any gets input, including on slow machines.
        with ExitStack() as stack, ThreadPoolExecutor(max_workers=processes) as pool:
            workers = [stack.enter_context(subprocess.Popen(
                [self.probe, self.root], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                env={**os.environ, "LOCALAPPDATA": str(self.root)}, creationflags=subprocess.CREATE_NO_WINDOW,
            )) for _ in range(processes)]
            try:
                results = [pool.submit(worker.communicate, script, timeout=30) for worker in workers]
                for worker, result in zip(workers, results):
                    output, _ = result.result()
                    self.assertEqual(worker.returncode, 0)
                    self.assertEqual(output, expected if expected is not None else b"1" * len(script))
            finally:
                for worker in workers:
                    if worker.poll() is None:
                        worker.kill()

    def session(self, row):
        session = row.split(b"\t")[2]
        self.assertRegex(session, rb"\A[0-9a-f]{16}\Z")
        return session

    def test_midnight_clock_rollback_restart_and_schema(self):
        self.write(b"0123456789m0")
        data = self.today.read_bytes()
        first = self.session(data)
        self.assertEqual(data, b"".join(line(first, i) for i in range(10)) + line(first))
        after = self.tomorrow.read_bytes()
        self.assertEqual(after, line(first, 2, b"2026-03-01T23:00:00Z"))
        self.write(b"0")
        added = self.today.read_bytes()[len(data):]
        second = self.session(added)
        self.assertNotEqual(first, second)
        self.assertEqual(self.today.read_bytes(), data + line(second))
        self.assertEqual(self.tomorrow.read_bytes(), after)

    def test_system_clock(self):
        before = date.today()
        self.write(b"s")
        files = list(self.logs.iterdir())
        self.assertEqual(len(files), 1)
        self.assertIn(files[0].name, {f"Game-{day}.log" for day in (before, date.today())})
        row = files[0].read_bytes()
        self.assertRegex(row, rb"\A\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\t")
        self.assertEqual(row, line(self.session(row), stamp=row[:20]))

    def test_simultaneous_processes(self):
        self.write(b"2" * 64, processes=4)
        sessions = Counter()
        for row in self.today.read_bytes().splitlines(keepends=True):
            session = self.session(row)
            self.assertEqual(row, line(session, 2))
            sessions[session] += 1
        self.assertEqual(sorted(sessions.values()), [64] * 4)

    def test_daily_cap(self):
        self.logs.mkdir(parents=True)
        seed = ROW * (1048576 // len(ROW) - 1)
        self.today.write_bytes(seed)
        self.write(b"00m", b"101")
        data = self.today.read_bytes()
        self.assertEqual(data, seed + line(self.session(data[len(seed):])))
        self.assertLessEqual(len(data), 1048576)
        self.assertTrue(self.tomorrow.is_file())

    def test_retention_and_unrelated_files(self):
        self.logs.mkdir(parents=True)
        old = self.logs / "Game-2026-02-15.log"
        old.write_bytes(ROW.replace(STAMP, b"2026-02-15T12:00:00Z"))
        recent = self.logs / "Game-2026-02-16.log"
        recent_data = ROW.replace(STAMP, b"2026-02-16T12:00:00Z")
        recent.write_bytes(recent_data)
        keep = ["Game-2026-03-02.log", "Launcher-2025-01-01.log",
                "Game-2025-02-29.log", "Game-2024-01-01.log.bak", "Other.log"]
        for name in keep:
            (self.logs / name).write_bytes(ROW)
        self.write(b"0")
        self.assertFalse(old.exists())
        self.assertEqual(recent.read_bytes(), recent_data)
        for name in keep:
            self.assertEqual((self.logs / name).read_bytes(), ROW)

    def test_out_of_window_rows_prevent_expiry_and_append(self):
        self.logs.mkdir(parents=True)
        old = self.logs / "Game-2026-02-15.log"
        misplaced = ROW.replace(STAMP, b"2026-02-15T12:00:00Z") + ROW
        old.write_bytes(misplaced)
        for stamp in (b"2026-02-28T09:59:59Z", b"2026-03-02T14:00:00Z"):
            data = ROW + ROW.replace(STAMP, stamp)
            self.today.write_bytes(data)
            self.write(b"0", b"0")
            self.assertEqual(self.today.read_bytes(), data)
            self.assertEqual(old.read_bytes(), misplaced)

    def test_valid_offset_boundaries(self):
        self.logs.mkdir(parents=True)
        data = ROW.replace(STAMP, b"2026-02-28T10:00:00Z") + ROW.replace(STAMP, b"2026-03-02T13:59:59Z")
        self.today.write_bytes(data)
        self.write(b"0")
        after = self.today.read_bytes()
        self.assertEqual(after, data + line(self.session(after[len(data):])))

    def test_case_insensitive_lookalikes(self):
        self.logs.mkdir(parents=True)
        files = {
            "Game-2026-03-01.LOG": ROW,
            "game-2026-03-02.log": ROW,
            "Game-2026-02-15.LOG": ROW.replace(STAMP, b"2026-02-15T12:00:00Z"),
        }
        for name, data in files.items():
            (self.logs / name).write_bytes(data)
        self.write(b"0m", b"00")
        self.assertEqual({path.name: path.read_bytes() for path in self.logs.iterdir()}, files)

    def test_read_only_then_recovery(self):
        self.logs.mkdir(parents=True)
        self.today.write_bytes(ROW)
        self.today.chmod(stat.S_IREAD)
        try:
            self.write(b"0m", b"01")
            self.assertEqual(self.today.read_bytes(), ROW)
            self.assertTrue(self.tomorrow.is_file())
        finally:
            self.today.chmod(stat.S_IWRITE)
        self.write(b"0")
        self.assertTrue(self.today.read_bytes().startswith(ROW))

    def test_foreign_content_even_under_game_filename(self):
        self.logs.mkdir(parents=True)
        old = self.logs / "Game-2025-01-01.log"
        for invalid in (ROW.replace(b"Game started", b"unrecognized"),
                        ROW.replace(STAMP, b"2026-02-31T12:23:34Z"), ROW.replace(STAMP, b"2026-03-01T24:60:60Z")):
            data = ROW + invalid
            old_data = data.replace(b"2026-03-01T", b"2025-01-01T")
            old.write_bytes(old_data)
            self.today.write_bytes(data)
            self.write(b"0m", b"01")
            self.assertEqual(old.read_bytes(), old_data)
            self.assertEqual(self.today.read_bytes(), data)

    def test_ancestor_with_existing_rename_access(self):
        self.write(b"p", b"0")
        self.assertFalse(self.logs.exists())
        self.write(b"0")
        self.assertTrue(self.today.is_file())

    def test_hard_links(self):
        self.logs.mkdir(parents=True)
        target = self.root / "other.log"
        target.write_bytes(ROW)
        old = self.logs / "Game-2025-01-01.log"
        old.hardlink_to(target)
        self.today.hardlink_to(target)
        self.write(b"0m", b"01")
        self.assertEqual(target.read_bytes(), ROW)
        self.assertTrue(old.samefile(target))
        self.assertTrue(self.today.samefile(target))

    def test_junction_in_parent(self):
        target = self.root / "other"
        target.mkdir()
        junction = self.root / "CallOfProMod"
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", junction.name, target.name], cwd=self.root,
                       check=True, creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL, timeout=10)
        try:
            self.write(b"0", b"0")
            self.assertEqual(list(target.iterdir()), [])
        finally:
            junction.rmdir()


if __name__ == "__main__":
    unittest.main(verbosity=2)

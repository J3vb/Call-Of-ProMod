"""Regression cases for incomplete and failed launcher runs on hosted Windows."""

from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zlib

from . import launcher


def result(count):
    return b"PASS  case\r\n" * count + f"PASS  {count} assertions. No network or game processes used.\r\n".encode()


def png(width, height):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    pixels = zlib.compress(bytes((width + 1) * height))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("sys.stdout"))

    def test_require_complete_assertions_and_allow_growth(self):
        launcher.verify_output(result(76))
        launcher.verify_output(result(77))
        for invalid in (b"", result(0), result(75), result(76).split(b"\n", 1)[1],
                        b"PASS  case\n" * 76, result(76) + result(76)):
            with self.subTest(length=len(invalid)), self.assertRaises(ValueError):
                launcher.verify_output(invalid)

    def test_failure_stops_before_capture_checks(self):
        with patch.object(subprocess, "check_output", return_value=b"8.0.428") as command, \
                patch.object(subprocess, "run") as build, patch.object(launcher, "verify_captures") as captures:
            failure = subprocess.CalledProcessError(1, "dotnet")
            build.side_effect = failure
            with self.assertRaises(subprocess.CalledProcessError):
                launcher.main()
            command.assert_called_once()
            self.assertTrue(build.call_args.kwargs["check"])
            build.side_effect = None
            command.side_effect = [b"8.0.428", failure]
            with self.assertRaises(subprocess.CalledProcessError):
                launcher.main()
            captures.assert_not_called()

    def test_missing_stale_and_wrong_size_capture(self):
        with tempfile.TemporaryDirectory() as work, patch.object(launcher, "SCREENS", ["rollback"]):
            folder = Path(work)
            path = folder / "rollback.png"
            with self.assertRaises(FileNotFoundError):
                launcher.verify_captures(folder, 0)
            good = png(744, 418)
            for bad in (png(1280, 720), good[:24], good[:-12], good[:33] + good[-12:], good[:-1] + b"x"):
                path.write_bytes(bad)
                with self.assertRaises(ValueError):
                    launcher.verify_captures(folder, 0)
            path.write_bytes(good)
            launcher.verify_captures(folder, 0)
            with self.assertRaises(ValueError):
                launcher.verify_captures(folder, path.stat().st_mtime_ns + 1)

"""Exercise the failure paths without installing Unreal on hosted runners."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import unreal


class ReportTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "index.json"
        self.tests = [
            {"fullTestPath": name, "state": "Success", "errors": 0}
            for name in sorted(unreal.REQUIRED_TESTS)
        ]
        self.report = {
            "reportCreatedOn": "2026.12.17-20.01.01",
            "tests": self.tests, "succeeded": len(self.tests), "succeededWithWarnings": 0,
            "failed": 0, "notRun": 0, "inProcess": 0,
        }

    def read_report(self, started_ns=0):
        self.path.write_text(json.dumps(self.report), encoding="utf-8-sig")
        return unreal.verify_report(self.path, started_ns)

    def test_completed_suite_with_warning(self):
        self.report["succeeded"] -= 1
        self.report["succeededWithWarnings"] += 1
        self.assertEqual(self.read_report(), sorted(unreal.REQUIRED_TESTS))

    def test_missing_corrupt_and_stale_reports(self):
        with self.assertRaises(FileNotFoundError):
            unreal.verify_report(self.path, 0)
        self.path.write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            unreal.verify_report(self.path, 0)
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.read_report(started_ns=2**63 - 1)
        self.report["reportCreatedOn"] = "2001.01.01-00.00.00"
        with self.assertRaisesRegex(ValueError, "Stale automation results"):
            self.read_report(started_ns=1_600_000_000_000_000_000)

    def test_bad_results_even_with_green_totals(self):
        for state in ("Fail", "InProcess", "NotRun", "Skipped", "Unknown"):
            self.tests[0]["state"] = state
            with self.subTest(state=state), self.assertRaises(ValueError):
                self.read_report()
        self.tests[0].update(state="Success", errors=1)
        with self.assertRaises(ValueError):
            self.read_report()

    def test_empty_incomplete_and_duplicate_suites(self):
        for tests in ([], self.tests[1:], self.tests + self.tests[:1]):
            self.report.update(tests=tests, succeeded=len(tests))
            with self.subTest(tests=tests), self.assertRaises(ValueError):
                self.read_report()

    def test_inconsistent_totals(self):
        for key in ("failed", "notRun", "inProcess", "succeededWithWarnings"):
            with patch.dict(self.report, {key: 1}), self.subTest(key=key), self.assertRaises(ValueError):
                self.read_report()


class CommandTests(unittest.TestCase):
    def test_nonzero_process_status_fails(self):
        with self.assertRaises(subprocess.CalledProcessError) as failure:
            unreal.run([sys.executable, "-c", "raise SystemExit(17)"], timeout=10)
        self.assertEqual(failure.exception.returncode, 17)

    @patch.dict(os.environ, {"SystemRoot": "Windows"})
    @patch("subprocess.run")
    @patch("subprocess.Popen")
    def test_timeout_stops_the_process_tree(self, popen, taskkill):
        process = popen.return_value
        process.pid = 123
        process.wait.side_effect = subprocess.TimeoutExpired("editor", 1)
        with self.assertRaises(subprocess.TimeoutExpired):
            unreal.run(["editor"], timeout=1)
        process.wait.assert_called_once_with(timeout=1)
        self.assertEqual(taskkill.call_args.args[0][1:], ["/PID", "123", "/T", "/F"])

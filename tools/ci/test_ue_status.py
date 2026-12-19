"""No network or GitHub credentials. Exercise the publisher with a fake API."""

from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import unreal
from . import ue_status


SHA = "a" * 40
MERGE = "b" * 40


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.pull = {"state": "open", "base": {"ref": "main", "repo": {"full_name": ue_status.REPO}},
                     "head": {"sha": SHA}, "mergeable": True, "merge_commit_sha": MERGE}
        self.posts = []

        def fake_api(endpoint, *args):
            if endpoint == "pulls/7":
                return self.pull
            self.assertEqual(args[:2], ("--method", "POST"))
            fields = dict(arg.split("=", 1) for arg in args[3::2])
            self.assertEqual(fields["context"], "Unreal Win64")
            self.posts.append((endpoint, fields["state"]))
            return fields

        self.api = self.enterContext(patch.object(ue_status, "api", side_effect=fake_api))

    def test_exact_revision_and_fresh_build(self):
        for revision in (SHA, MERGE):
            ue_status.publish("start", "7", revision)
            ue_status.publish("finish", "7", revision, "success", revision)
            self.assertEqual(self.posts[-2:], [(f"statuses/{revision}", state) for state in ("pending", "success")])

    def test_no_success_for_failed_or_incomplete_build(self):
        for result, proof in (("skipped", SHA), ("cancelled", SHA), ("failure", SHA), (None, SHA),
                              ("success", None), ("success", MERGE), ("success", "")):
            with self.subTest(result=result, proof=proof), self.assertRaises(ValueError):
                ue_status.publish("finish", "7", SHA, result, proof)
            self.assertEqual(self.posts[-1], (f"statuses/{SHA}", "failure"))

    def test_stale_review_and_invalid_input_never_publish(self):
        for pr, sha in (("7", "HEAD"), ("7", SHA[:7]), ("7/../8", SHA), ("7", SHA + "\n")):
            with self.assertRaises(ValueError):
                ue_status.publish("start", pr, sha)
        self.api.assert_not_called()
        for change in ({"state": "closed"}, {"head": {"sha": "c" * 40}},
                       {"base": {"ref": "dev"}}):
            with patch.dict(self.pull, change), self.assertRaises(ValueError):
                ue_status.publish("finish", "7", SHA, "success", SHA)
        with patch.dict(self.pull, mergeable=None), self.assertRaises(ValueError):
            ue_status.publish("start", "7", MERGE)
        self.assertFalse(self.posts)

    def test_unavailable_api_fails(self):
        self.api.side_effect = subprocess.CalledProcessError(1, ["gh"])
        with self.assertRaises(subprocess.CalledProcessError):
            ue_status.publish("start", "7", SHA)

    @patch("subprocess.check_output")
    def test_clean_revision(self, git):
        git.side_effect = [SHA.encode() + b"\n", b""]
        unreal.verify_revision(SHA)
        for expected, answers in (("HEAD", []), (SHA, [MERGE.encode()]), (SHA, [SHA.encode(), b"M file"]),
                                  (SHA, [SHA.encode(), b"?? new.cpp"])):
            git.side_effect = answers
            with self.subTest(expected=expected, answers=answers), self.assertRaises(ValueError):
                unreal.verify_revision(expected)


class VerificationTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "Build").mkdir()
        (root / "Build/InstalledBuild.txt").touch()
        self.output = root / "step-output"
        windows = SimpleNamespace(name="nt", getenv={"GITHUB_OUTPUT": str(self.output)}.get,
                                  environ={"GITHUB_OUTPUT": str(self.output)})
        self.enterContext(patch.object(unreal, "os", windows))
        self.enterContext(patch.object(unreal, "PROJECT", root / "game.uproject"))
        self.enterContext(patch.object(unreal, "engine_dir", return_value=root))
        self.enterContext(patch.object(sys, "argv", ["unreal.py", "--clean", "--revision", SHA]))
        self.enterContext(patch("sys.stdout"))
        self.revision = self.enterContext(patch.object(unreal, "verify_revision"))
        self.run = self.enterContext(patch.object(unreal, "run"))
        self.report = self.enterContext(patch.object(unreal, "verify_report", return_value=unreal.REQUIRED_TESTS))

    def test_only_complete_build_emits_sha(self):
        unreal.main()
        commands = [call.args[0] for call in self.run.call_args_list]
        self.assertEqual(commands[0], ["git", "lfs", "fsck"])
        self.assertIn("--hydrated", commands[1])
        self.assertEqual([cmd[1] for cmd in commands[2:6]],
                         ["CallOfProModEditor"] * 2 + ["CallOfProMod"] * 2)
        for index in range(2, 6):
            self.assertIn("-WaitMutex", commands[index])
            self.assertEqual("-Clean" in commands[index], index in (2, 4))
        self.assertIn("-NullRHI", commands[6])
        self.report.assert_called_once()
        self.assertEqual(self.revision.call_count, 3)
        self.assertEqual(self.output.read_text(), f"verified_sha={SHA}\n")

    def test_no_proof_for_shortcut_or_failure(self):
        with patch.object(sys, "argv", ["unreal.py", "--tests-only", "--revision", SHA]), \
                patch("sys.stderr"), self.assertRaises(SystemExit) as error:
            unreal.main()
        self.assertEqual(error.exception.code, 2)
        self.run.assert_not_called()
        self.run.side_effect = [None] * 5 + [subprocess.CalledProcessError(1, "Game")]
        with self.assertRaises(subprocess.CalledProcessError):
            unreal.main()
        self.report.assert_not_called()
        self.run.side_effect = None
        self.report.side_effect = ValueError("Missing tests")
        with self.assertRaisesRegex(ValueError, "Missing tests"):
            unreal.main()
        self.report.side_effect = None
        self.revision.side_effect = [None, None, ValueError("HEAD changed")]
        with self.assertRaisesRegex(ValueError, "HEAD changed"):
            unreal.main()
        self.assertFalse(self.output.exists())

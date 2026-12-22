"""Exercise the actual hosted verdict and the public/private workflow boundary."""

import json
import os
import re
import subprocess
import sys
import textwrap
import unittest
from unittest.mock import patch

import check
from .audit import ACTIONS, audit


WORKFLOWS = check.ROOT / ".github/workflows"
CHECKS = (WORKFLOWS / "checks.yml").read_text(encoding="utf-8")
JOBS = {"rules", "assets", "match", "ui", "automation", "tools", "launcher"}


class GateTests(unittest.TestCase):
    def test_required_results(self):
        # Execute the checkout-free Python step with GitHub-shaped dependencies.
        script = textwrap.dedent(CHECKS.split("  repository:\n")[1].split("        run: |\n")[1])

        def passes(results):
            run = subprocess.run([sys.executable, "-I", "-c", script], capture_output=True, timeout=10,
                                 env={**os.environ, "RESULTS": json.dumps(results)})
            return run.returncode == 0

        good = {name: {"result": "success", "outputs": {}} for name in JOBS}
        self.assertTrue(passes(good))
        self.assertFalse(passes({}))
        for name in JOBS:
            with self.subTest(missing=name):
                self.assertFalse(passes({k: v for k, v in good.items() if k != name}))
        for job in ("match", "launcher"):
            for result in ("skipped", "cancelled", "failure", "neutral", "", None):
                with self.subTest(job=job, result=result):
                    self.assertFalse(passes({**good, job: {"result": result}}))
        self.assertFalse(passes({**good, "assets": {}}))

    def test_public_jobs(self):
        self.assertIn("on:\n  push:\n    branches: [main]\n  pull_request:\n  merge_group:\n\n", CHECKS)
        self.assertIn("\npermissions:\n  contents: read\n\njobs:\n", CHECKS)
        self.assertIn("concurrency:\n  group: checks-${{ github.event.pull_request.number || github.sha }}\n"
                      "  cancel-in-progress: true\n", CHECKS)
        for path in WORKFLOWS.glob("*.y*ml"):
            names = re.findall(r"""(?im)^\s*name:\s*['"]?Repository checks['"]?\s*(?:#.*)?$""",
                               path.read_text(encoding="utf-8"))
            self.assertEqual(len(names), int(path.name == "checks.yml"), path.name)
        self.assertNotRegex(CHECKS, r"pull_request_target|self-hosted|continue-on-error|secrets\.|: write")
        jobs, gate = CHECKS.split("  repository:\n")
        self.assertIn("    if: always()\n", gate)
        self.assertIn("      - if: cancelled()\n        run: exit 1", gate)
        self.assertIn("RESULTS: ${{ toJSON(needs) }}", gate)
        self.assertNotIn("uses:", gate)
        self.assertEqual(set(re.search(r"needs: \[(.+)\]", gate)[1].split(", ")), JOBS)
        self.assertEqual(set(re.findall(r"^  (\w+):$", jobs.split("jobs:\n")[1], re.M)), JOBS)
        for group in JOBS:
            body = jobs.split(f"  {group}:\n")[1].split("\n\n")[0]
            self.assertIn("persist-credentials: false", body)
            self.assertRegex(body, r"actions/checkout@[0-9a-f]{40}\b")
            self.assertNotIn("if:", body)
            if group == "launcher":
                self.assertIn("runs-on: windows-2025", body)
                self.assertIn("lfs: false", body)
                self.assertIn("timeout-minutes: 8", body)
                images = ",".join(f"CallOfProMod/Resources/FrontEnd/{art}.png" for art in ("Lockyard", "Wordmark"))
                self.assertIn(f'run: git lfs pull --include="{images}"\n', body)
                self.assertIn("run: python tools/ci/launcher.py", body)
            else:
                self.assertIn("runs-on: ubuntu-24.04", body)
                self.assertIn(f"run: python3 tools/check.py --group {group}", body)

    def test_private_runner_is_manual_and_separate(self):
        workflow = (WORKFLOWS / "unreal.yml").read_text(encoding="utf-8")
        self.assertIn("on:\n  workflow_dispatch:", workflow)
        self.assertNotRegex(workflow, r"(?m)^  (pull_request.*|push|workflow_run|workflow_call):|continue-on-error")
        runner = workflow.split("  unreal:\n")[1].split("\n  finish:\n")[0]
        self.assertNotRegex(runner, r"secrets\.|GH_TOKEN|create-github-app-token")
        for marker in ("needs: start", "github.event.repository.private", "!github.event.repository.fork",
                       "github.repository == vars.UE_MIRROR", "github.ref == 'refs/heads/main'", "github.ref_protected",
                       "vars.ENABLE_UE_CI == 'true'", "environment: trusted-unreal", "persist-credentials: false",
                       "ref: refs/tags/reviewed/${{ inputs.revision }}", "$head -cne $env:REVISION",
                       "lfs: true", '--clean --revision "$env:REVISION"'):
            self.assertIn(marker, runner)
        self.assertEqual(workflow.count("environment: ue-status"), 2)
        self.assertIn("needs.unreal.outputs.verified", workflow)
        self.assertIn("needs.unreal.result", workflow)

    def test_missing_and_skipped_suites_fail(self):
        with patch.object(unittest.defaultTestLoader, "discover", return_value=unittest.TestSuite()):
            with self.assertRaisesRegex(ValueError, "Missing regression tests"):
                check.run_tests("match")
        skipped = unittest.FunctionTestCase(lambda: self.skipTest("compiler missing"))
        with patch.object(unittest.defaultTestLoader, "discover", return_value=unittest.TestSuite([skipped])), \
                patch.dict(check.REQUIRED_CASES, tools={skipped.id()}), patch("sys.stderr"):
            with self.assertRaisesRegex(ValueError, "skipped"):
                check.run_tests("tools")


class ProtectionTests(unittest.TestCase):
    def test_strict_protection_and_bypass(self):
        source = {"context": "Repository checks", "app_id": ACTIONS}
        protection = {
            "required_status_checks": {"strict": True, "checks": [source]},
            "required_pull_request_reviews": {"required_approving_review_count": 0},
            "enforce_admins": {"enabled": True}, "required_conversation_resolution": {"enabled": True},
            "allow_deletions": {"enabled": False}, "allow_force_pushes": {"enabled": False},
        }
        runners = {"total_count": 0}
        defaults = {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": False}
        audit(protection, runners, defaults)
        for change in ({"enforce_admins": {"enabled": False}},
                       {"required_pull_request_reviews": {"bypass_pull_request_allowances": {"users": ["user"]}}},
                       {"required_status_checks": {"strict": False, "checks": [source]}},
                       {"required_status_checks": {"strict": True, "checks": [dict(source, app_id=-1)]}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit({**protection, **change}, runners, defaults)
        with self.assertRaises(ValueError):
            audit(protection, {"total_count": 1}, defaults)
        with self.assertRaisesRegex(ValueError, "Unreal Win64"):
            audit(protection, runners, defaults, 123)
        protection["required_status_checks"]["checks"].append({"context": "Unreal Win64", "app_id": 123})
        audit(protection, runners, defaults, 123)

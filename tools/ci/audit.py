"""Read the public repository's branch protection and CI isolation settings."""

import argparse
import json
import subprocess
import sys


REPO = "J3vb/Call-Of-ProMod"
ACTIONS = 15368


def read(endpoint):
    return json.loads(subprocess.check_output(
        ["gh", "api", "--hostname", "github.com", "--method", "GET", f"repos/{REPO}/{endpoint}"], timeout=30))


def audit(protection, runners, defaults, unreal_app=None):
    checks = protection.get("required_status_checks") or {}
    reviews = protection.get("required_pull_request_reviews") or {}
    expected = {"Repository checks": ACTIONS}
    if unreal_app is not None:
        if unreal_app <= 0 or unreal_app == ACTIONS:
            raise ValueError("Provide the dedicated Unreal GitHub App's numeric ID")
        expected["Unreal Win64"] = unreal_app
    issues = []
    for context, app in expected.items():
        sources = [entry.get("app_id") for entry in checks.get("checks", []) if entry["context"] == context]
        if sources != [app]:
            issues.append(f"Require {context} from app {app}")
    if checks.get("strict") is not True:
        issues.append("Require an up-to-date branch")
    if not reviews or any(reviews.get("bypass_pull_request_allowances", {}).values()):
        issues.append("Require PRs without bypass allowances")
    for field, value in (("enforce_admins", True), ("required_conversation_resolution", True),
                         ("allow_force_pushes", False), ("allow_deletions", False)):
        if protection.get(field, {}).get("enabled") is not value:
            issues.append(f"Expected {field} enabled={value}")
    if runners.get("total_count") != 0:
        issues.append("Check public self-hosted runner access")
    if (defaults.get("default_workflow_permissions") != "read" or
            defaults.get("can_approve_pull_request_reviews") is not False):
        issues.append("Use read-only defaults and disable Actions PR approval")
    if issues:
        raise ValueError("\n".join(issues))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unreal-app-id", type=int, help="Also require Unreal Win64 from this app")
    args = parser.parse_args()
    protection = read("branches/main/protection")
    print("Required checks:", (protection.get("required_status_checks") or {}).get("checks"))
    audit(protection, read("actions/runners"), read("actions/permissions/workflow"), args.unreal_app_id)
    print("Classic main protection, runner count and token defaults passed.")
    if args.unreal_app_id is None:
        print("Unreal enforcement was not checked. Supply --unreal-app-id after activation.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Audit failed: {error}")

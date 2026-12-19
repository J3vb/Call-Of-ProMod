"""Publish only from a protected private mirror's hosted controller jobs."""

import json
import os
import re
import subprocess
import sys


REPO = "J3vb/Call-Of-ProMod"
CONTEXT = "Unreal Win64"


def api(endpoint, *args):
    data = subprocess.check_output(["gh", "api", "--hostname", "github.com", f"repos/{REPO}/{endpoint}",
                                    *args], timeout=30)
    return json.loads(data)


def publish(phase, pr, sha, result=None, verified=None):
    if not re.fullmatch(r"[1-9][0-9]*", pr) or not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Provide the PR number and the full reviewed SHA")
    pull = api(f"pulls/{pr}")
    if pull["state"] != "open" or pull["base"]["ref"] != "main" or pull["base"]["repo"]["full_name"] != REPO:
        raise ValueError("Expected an open pull request targeting main")
    if sha != pull["head"]["sha"] and not (pull["mergeable"] is True and sha == pull["merge_commit_sha"]):
        raise ValueError("Revision is no longer the PR head or its current test merge")

    if phase == "start":
        state = "pending"
    elif phase == "finish":
        state = "success" if result == "success" and verified == sha else "failure"
    else:
        raise ValueError("Unknown phase")

    description = f"UE 5.9 Editor, Game and automation (PR #{pr})"
    response = api(f"statuses/{sha}", "--method", "POST", "-f", f"context={CONTEXT}",
                   "-f", f"state={state}", "-f", f"description={description}")
    if response["context"] != CONTEXT or response["state"] != state or state == "failure":
        raise ValueError("Unreal verification or status publication failed")


if __name__ == "__main__":
    if os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        sys.exit("Start a fresh trusted dispatch instead of rerunning old jobs")
    publish(sys.argv[1], os.environ["PR_NUMBER"], os.environ["REVISION"],
            os.getenv("BUILD_RESULT"), os.getenv("VERIFIED_SHA"))

"""Print a read-only JSON plan, or apply an approved texture plan with UE 5.9."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from .plan import PROJECT, ROOT, approved_plan, plan, require


def run_editor(editor, manifest, reviewed):
    script = Path(__file__).with_name("ue_import.py").resolve()
    command = [editor, PROJECT, "-run=pythonscript", f"-script={script}",
               "-EnablePlugins=PythonScriptPlugin", "-unattended", "-NullRHI", "-NoSound",
               "-NoP4", "-NoLiveCoding", "-stdout"]
    with tempfile.TemporaryDirectory(prefix="promod-import-") as directory:
        receipt = Path(directory) / "receipt.json"
        env = dict(os.environ, PROMOD_MANIFEST=str(manifest.resolve()),
                   PROMOD_APPROVAL=reviewed["plan_sha256"], PROMOD_RECEIPT=str(receipt))
        subprocess.run(command, cwd=ROOT, env=env, timeout=1200, check=True)
        require(receipt.is_file(), "no import receipt, check the Unreal Python plugin and editor log")
        report = json.loads(receipt.read_text(encoding="utf-8"))
        targets = {entry["target"] for entry in reviewed["assets"]}
        require(isinstance(report, dict) and report.get("plan_sha256") == reviewed["plan_sha256"]
                and isinstance(report.get("results"), dict) and report["results"].keys() == targets
                and all(s in ("created", "verified") for s in report["results"].values()),
                "incomplete or incorrect Unreal import receipt")
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--apply", metavar="PLAN_SHA256", help="allow new packages for this exact plan")
    parser.add_argument("--engine", type=Path, default=os.getenv("UE_ROOT"), help="UE_5.9 directory")
    args = parser.parse_args()
    if args.apply is None:
        result = plan(args.manifest)
    else:
        reviewed = approved_plan(args.manifest, args.apply)
        require(os.name == "nt", "apply requires the Windows UE 5.9 editor")
        from tools.unreal import engine_dir
        editor = engine_dir(args.engine) / "Binaries/Win64/UnrealEditor-Cmd.exe"
        result = run_editor(editor, args.manifest, reviewed)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Asset pipeline failed: {error}")

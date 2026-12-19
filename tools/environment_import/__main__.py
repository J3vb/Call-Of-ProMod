"""Plan a kit delivery or apply its exact digest in a disposable UE 5.9 project."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from .plan import ROOT, TARGET, check_measurements, checked_path, plan, require, workspace

PROJECT = {"FileVersion": 3, "EngineAssociation": "5.9", "Plugins": [
    {"Name": name, "Enabled": True} for name in ("PythonScriptPlugin", "EditorScriptingUtilities")
]}


def inventory(folder):
    """Fingerprint every package and reject maps, side products and foreign content."""
    content = checked_path(folder, "Content")
    files = {}
    for path in content.rglob("*"):
        path = checked_path(content, path.relative_to(content).as_posix())
        if path.is_file():
            require(path.suffix == ".uasset" and path.parent == content / TARGET.removeprefix("/Game/"),
                    f"unexpected file in disposable Content: {path.name}")
            files[path.stem] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def verify(reviewed, before, after, receipt):
    names = {a["name"] for key in ("meshes", "materials", "textures") for a in reviewed[key]}
    expected = {key: "verified" if key in before else "created" for key in names}
    require(after.keys() == names and before.items() <= after.items(), "unexpected or changed packages")
    require(isinstance(receipt, dict) and receipt.get("plan_sha256") == reviewed["plan_sha256"]
            and receipt.get("results") == expected, "wrong or incomplete editor receipt")
    require(receipt.get("instances") == {a["name"]: 2 for a in reviewed["meshes"]},
            "instance verification missing")
    check_measurements(reviewed["meshes"], receipt.get("meshes"))


def apply(editor, args, reviewed):
    folder = workspace(args.slot)
    require(not args.input or folder != workspace(args.input), "use a separate output slot")
    project = checked_path(folder, "Kit.uproject")
    if folder.exists():
        require(project.is_file() and json.loads(project.read_text(encoding="utf-8")) == PROJECT,
                "not a disposable kit workspace")
    else:
        (folder / "Content").mkdir(parents=True)
        project.write_text(json.dumps(PROJECT), encoding="utf-8")
    before = inventory(folder)
    state = checked_path(folder, "packages.json")
    if before or state.exists():
        require(state.is_file() and json.loads(state.read_text(encoding="utf-8")) == before,
                "incomplete or edited collection, use a fresh slot")
    names = {item["name"] for k in ("textures", "materials", "meshes") for item in reviewed[k]}
    require(before.keys() <= names, "foreign packages, use a fresh slot")
    run = Path(tempfile.mkdtemp(prefix="run_", dir=folder))
    log = run / "editor.log"
    print(f"Evidence: {run}", file=sys.stderr, flush=True)
    env = dict(os.environ, KIT_SLOT=args.slot, KIT_INPUT=args.input or "", KIT_RUN=run.name,
               KIT_PLAN=args.apply, KIT_RENDER=str(int(args.render)))
    script = Path(__file__).with_name("editor.py").resolve().as_posix()
    command = [editor, project, "-run=pythonscript", f"-script={script}", f"-ABSLOG={log}",
               "-unattended", "-NoSound", "-NoP4", "-NoLiveCoding", "-NoSplash", "-NoAnalytics",
               "-WaitMutex", "-Multiprocess"]
    command += ["-AllowCommandletRendering", "-RenderOffscreen"] if args.render else ["-NullRHI"]
    with (run / "console.log").open("xb") as stream:
        subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT,
                       timeout=1200, check=True)
    receipt = json.loads((run / "receipt.json").read_text(encoding="utf-8"))
    after = inventory(folder)
    verify(reviewed, before, after, receipt)
    if args.render:
        require((run / "preview.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), "missing PNG")
    receipt.update(packages=after)
    (run / "verified.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    if before != after:
        (run / "packages.json").write_text(json.dumps(after, indent=2), encoding="utf-8")
        (run / "packages.json").replace(state)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--input", help="alternate input workspace below Saved/EnvironmentImport")
    parser.add_argument("--apply", metavar="PLAN_SHA256")
    parser.add_argument("--slot", default="Trial", help="disposable project name below Saved/EnvironmentImport")
    parser.add_argument("--render", action="store_true", help="also capture the two arrangements with the GPU")
    parser.add_argument("--engine", type=Path, default=os.getenv("UE_ROOT"))
    args = parser.parse_args()
    result = plan(workspace(args.input) if args.input else ROOT)
    if args.apply is not None:
        require(result["plan_sha256"] == args.apply, "plan changed or incorrect digest")
        from tools.unreal import engine_dir
        require(os.name == "nt", "apply needs a Windows UE 5.9 installation")
        editor = engine_dir(args.engine) / "Binaries/Win64/UnrealEditor-Cmd.exe"
        result = apply(editor, args, result)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Environment import failed: {error}")

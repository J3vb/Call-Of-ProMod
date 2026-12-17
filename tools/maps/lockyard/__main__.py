"""Generate Lockyard offline and optionally start a dedicated Unreal Editor process."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

from .analysis import analyze
from .layout import scene
from .plan import draw


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2] / "CallOfProMod"
OUTPUT = PROJECT / "Saved" / "Lockyard"
PRESETS = ("blockout", "village", "flat")


def definition(preset):
    data = scene()
    if preset == "blockout":
        data["parts"] = [part for part in data["parts"]
                         if part["collision"] or part["name"] in ("Site", "Channel", "Race")]
    used = {p["material"] for p in data["parts"]}
    data["materials"] = {key: value for key, value in data["materials"].items() if key in used}
    return data


def export(preset, folder):
    data = definition(preset)
    report = analyze(data)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "plan.svg").write_text(draw(data, report), encoding="utf-8", newline="\n")
    for name, content in (("scene", data), ("report", report)):
        (folder / f"{name}.json").write_text(json.dumps(content, indent=2, allow_nan=False) + "\n",
                                             encoding="utf-8", newline="\n")
    print(f"{folder} / {len(data['parts'])} parts, {len(data['materials'])} materials, "
          f"{report['spawn_rays']} blocked spawn rays")
    print(f"Sampled first sight: {report['contact']['sprint_s']} s sprint")
    print(f"Rotation: {report['timings']['A-B']['walk_s']} s walk", flush=True)
    return data


def generate(editor, folder, preset, data):
    if not editor.is_file():
        raise FileNotFoundError(f"Expected the UnrealEditor executable at {editor}")
    level = "L_Lockyard_" + preset.title()
    target = PROJECT / "Content" / "ProMod" / "Maps" / "Lockyard" / (level + ".umap")
    materials = PROJECT / "Content" / "ProMod" / "Materials" / "Environment" / "Lockyard" / level
    if target.exists() or materials.exists():
        raise FileExistsError(f"Review existing {level} and its materials in the editor first")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        receipt = Path(temp) / "verified.json"
        env = dict(os.environ, LOCKYARD_PRESET=preset, LOCKYARD_RECEIPT=str(receipt))
        subprocess.run([str(editor.resolve()), str(PROJECT / "CallOfProMod.uproject"),
                        "-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities",
                        f"-ExecutePythonScript={HERE / 'editor.py'}", "-unattended", "-NoSplash",
                        "-NoSound", "-NoP4"], check=True, env=env, timeout=1800)
        # Some editor versions exit successfully even if the Python script raised.
        if not receipt.is_file() or not target.is_file():
            raise RuntimeError(f"No verified {level}. Check Saved/Logs/CallOfProMod.log")
        result = json.loads(receipt.read_text(encoding="utf-8"))
        if result != {"level": level, "parts": len(data["parts"]), "starts": len(data["starts"])}:
            raise RuntimeError(f"Unexpected editor receipt: {result}")
    print(f"Saved and checked {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preset", choices=PRESETS, default="blockout")
    parser.add_argument("--editor", type=Path, help="Path to UE 5.9 UnrealEditor.exe")
    args = parser.parse_args()
    folder = OUTPUT / args.preset
    data = export(args.preset, folder)
    if args.editor:
        generate(args.editor, folder, args.preset, data)


if __name__ == "__main__":
    main()

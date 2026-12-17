"""Fast checks for a staged checkout, including CI without hydrated LFS objects."""

import configparser
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import unittest

from unreal import PROJECT, REQUIRED_TESTS, ROOT

ASSETS = set("uasset umap ubulk uexp uptnl fbx glb blend abc usd usdc usdz psd tga tif tiff png jpg jpeg exr hdr wav ogg flac mp3 mp4 mov".split())
POINTER = re.compile(rb"version https://git-lfs.github.com/spec/v1\noid sha256:[0-9a-f]{64}\nsize [1-9]\d*\n")
ROLES = set("integration_lead movement weapons netcode levels technical_art audio ui_ux "
            "performance qa build_ci independent_review".split())
FORBIDDEN = re.compile(
    r"(?i)(^|/)(\.env(?:\..*)?|\.vs|\.vscode|\.idea|__pycache__|DerivedDataCache|"
    r"Binaries|Saved|Intermediate|Content/Developers|DefaultCrypto\.ini|DefaultEncryption\.ini|"
    r".*\.(?:key|pem|pfx|p12|keystore|jks|snk|mobileprovision|slnx?|code-workspace|dll|exe|pdb))(/|$)"
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args, data=b""):
    return subprocess.check_output(["git", *args], input=data)


def check_assets(paths):
    # Read Git objects directly. A smudged binary in a developer checkout is normal.
    assets = sorted(p for p in paths if Path(p).suffix[1:].lower() in ASSETS)
    require(assets, "Missing source assets")
    names = "\0".join(assets).encode() + b"\0"
    attrs = git("check-attr", "--cached", "-z", "--stdin", "filter", data=names).split(b"\0")
    for path, value in zip(assets, attrs[2::3], strict=True):
        require(value == b"lfs", f"Missing LFS filter for {path}")
    query = "".join(f":{p}\n" for p in assets).encode()
    sizes = git("cat-file", "--batch-check=%(objectsize)", data=query).splitlines()
    for path, size in zip(assets, sizes, strict=True):
        require(size.isdigit() and int(size) < 256, f"Expected an LFS pointer for {path}")
    blobs = iter(git("cat-file", "--batch", data=query).split(b"\n"))
    for path in assets:
        next(blobs)  # Git object header
        pointer = b"\n".join(next(blobs) for _ in range(3)) + b"\n"
        require(POINTER.fullmatch(pointer) and next(blobs) == b"", f"Invalid LFS pointer for {path}")
    print(f"Checked {len(assets)} LFS pointers")


def check_agents(paths):
    names = set()
    for path in sorted(p for p in paths if p.startswith(".codex/")):
        data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
        name = data.get("name")
        require(path == f".codex/agents/{name}.toml", f"Unexpected Codex config {path}")
        for field in ("description", "developer_instructions"):
            require(isinstance(data.get(field), str) and data[field].strip(), f"{path} lacks {field}")
        require(data.keys() <= {"name", "description", "developer_instructions", "features"},
                f"Unexpected overrides in {path}")
        features = data.get("features", {})
        require(isinstance(features, dict) and all(v is False for v in features.values()),
                f"Only disabled features allowed in {path}")
        names.add(name)
    require(ROLES <= names, f"Missing Codex roles {ROLES - names}")
    print(f"Checked {len(names)} Codex roles")


def check_project(paths):
    project = json.loads(PROJECT.read_text(encoding="utf-8-sig"))
    require(project["EngineAssociation"] == "5.9", "Expected Unreal Engine 5.9")
    require(any(m["Name"] == "CallOfProMod" and m["Type"] == "Runtime" for m in project["Modules"]),
            "Missing CallOfProMod runtime module")
    base = PROJECT.parent
    config = configparser.ConfigParser(strict=False, interpolation=None)
    config.read([base / "Config" / f"Default{name}.ini" for name in ("Engine", "Input")],
                encoding="utf-8-sig")
    maps = config["/Script/EngineSettings.GameMapsSettings"]
    level = "/Game/FirstPerson/Lvl_FirstPerson.Lvl_FirstPerson"
    for key in ("GameDefaultMap", "EditorStartupMap"):
        require(maps[key] == level, f"Unexpected {key}")
    require(maps["GlobalDefaultGameMode"] ==
            "/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode.BP_FirstPersonGameMode_C",
            "Wrong startup game mode")
    inputs = config["/Script/Engine.InputSettings"]
    require(inputs["DefaultPlayerInputClass"] == "/Script/EnhancedInput.EnhancedPlayerInput" and
            inputs["DefaultInputComponentClass"] == "/Script/EnhancedInput.EnhancedInputComponent",
            "Enhanced Input disabled")
    required = ["CallOfProMod.uproject", "Source/CallOfProMod.Target.cs", "Source/CallOfProModEditor.Target.cs",
                "Source/CallOfProMod/CallOfProMod.Build.cs", "Source/CallOfProMod/CallOfProMod.cpp",
                "Content/FirstPerson/Lvl_FirstPerson.umap", "Content/Input/IMC_Default.uasset",
                "Content/Input/IMC_MouseLook.uasset", "Config/DefaultEngine.ini", "Config/DefaultInput.ini"]
    required += [f"Content/FirstPerson/Blueprints/BP_FirstPerson{kind}.uasset"
                 for kind in ("Character", "GameMode", "PlayerController")]
    required += [f"Content/Input/Actions/IA_{action}.uasset" for action in ("Move", "Jump", "Look", "MouseLook")]
    for item in required:
        require(f"CallOfProMod/{item}" in paths, f"Missing tracked file {item}")
    require(any(p.startswith("CallOfProMod/Content/__ExternalActors__/FirstPerson/Lvl_FirstPerson/")
                for p in paths), "Missing World Partition actors")
    suites = "\n".join(Path(p).read_text(encoding="utf-8-sig") for p in paths
                       if p.startswith("CallOfProMod/Source/CallOfProMod/Tests/") and p.endswith(".cpp"))
    for name in REQUIRED_TESTS:
        require(re.search(r'IMPLEMENT_\w+_AUTOMATION_TEST\(\s*\w+,\s*"' + re.escape(name) + '"', suites),
                f"Missing required test {name}")


def main():
    os.chdir(ROOT)
    paths = set(git("ls-files", "-z").decode().split("\0")[:-1])
    require(len(paths) == len({p.casefold() for p in paths}), "Windows path case collision")
    for path in paths:
        require(not FORBIDDEN.search(path) and not re.search(r"[\r\n]", path), f"Unsafe path {path!r}")
        if path.lower().endswith(".ini"):
            for content in (git("show", ":" + path), Path(path).read_bytes()):
                require(not re.search(r"(?im)^[ \t]*(SecurityToken|Password|ApiKey|ClientSecret)[ \t]*=[ \t]*\S",
                                      content.decode("utf-8-sig")), f"Possible credential in {path}")
    check_assets(paths)
    check_project(paths)
    check_agents(paths)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tools"))
    require(suite.countTestCases() > 0, "No Python tests discovered")
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError, configparser.Error, subprocess.SubprocessError) as error:
        sys.exit(f"Check failed: {error}")

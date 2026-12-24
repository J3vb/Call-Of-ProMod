"""Fast checks for a staged checkout, including CI without hydrated LFS objects."""

import argparse
import configparser
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import unittest

from ci.registration import check_registration
from unreal import PROJECT, REQUIRED_TESTS, ROOT

ASSETS = set("uasset umap ubulk uexp uptnl fbx glb blend abc usd usdc usdz psd tga tif tiff png jpg jpeg exr hdr wav ogg flac mp3 mp4 mov".split())
POINTER = re.compile(rb"version https://git-lfs.github.com/spec/v1\noid sha256:([0-9a-f]{64})\nsize ([1-9]\d*)\n")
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


def check_assets(paths, hydrated=False):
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
    blobs = io.BytesIO(git("cat-file", "--batch", data=query))
    for path, size in zip(assets, sizes, strict=True):
        require(blobs.readline().endswith(b" blob " + size + b"\n"), f"Unexpected Git object for {path}")
        match = POINTER.fullmatch(blobs.read(int(size)))
        require(match and blobs.read(1) == b"\n", f"Invalid LFS pointer for {path}")
        if hydrated:
            with open(path, "rb") as payload:
                require(os.fstat(payload.fileno()).st_size == int(match[2]) and
                        hashlib.file_digest(payload, "sha256").hexdigest() == match[1].decode(),
                        f"Missing or corrupt LFS payload for {path}")
    require(not blobs.read(), "Unexpected data after LFS pointers")
    print(f"Checked {len(assets)} LFS pointers" + (" and payloads" if hydrated else ""))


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
    version = "GameVersion.txt"
    build = base / "Source/CallOfProMod/CallOfProMod.Build.cs"
    if version in paths or version in build.read_text(encoding="utf-8-sig"):
        require(version in paths, f"Missing tracked file {version}")
        identity = game_version(git("show", ":" + version))
        require(identity == game_version(Path(version).read_bytes()), "Staged and local game versions disagree")
        print(f"Game version {identity}")


def game_version(content):
    match = re.fullmatch(rb"((?:(?:0|[1-9][0-9]{0,3})\.){3}[1-9][0-9]{0,8})(?:\r?\n)?", content)
    require(match, "Expected ASCII major.minor.patch.build in GameVersion.txt")
    return match[1].decode("ascii")


def check_paths(paths):
    require(len(paths) == len({p.casefold() for p in paths}), "Windows path case collision")
    for path in paths:
        require(not FORBIDDEN.search(path) and not re.search(r"[\r\n]", path), f"Unsafe path {path!r}")
        if path.lower().endswith(".ini"):
            for content in (git("show", ":" + path), Path(path).read_bytes()):
                require(not re.search(r"(?im)^[ \t]*(SecurityToken|Password|ApiKey|ClientSecret)[ \t]*=[ \t]*\S",
                                      content.decode("utf-8-sig")), f"Possible credential in {path}")


def check_playable_assets(paths):
    required = {f"CallOfProMod/Resources/FrontEnd/{name}.png"
                for name in ("Crash", "Wawa", "Training", "Lockyard", "Wordmark",
                             "RadarCrash", "RadarWawa", "RadarTraining")}
    arsenal = Path("CallOfProMod/Source/CallOfProMod/Equipment/FieldWeapons.h").read_text(encoding="utf-8")
    rows = re.findall(r'\.Model = TEXT\("(\w+)"\)(?:(?!\.Model = ).)*?(?:\.ScopePart = TEXT\("(\w+)"\)|\.Standard)', arsenal, re.S)
    require(rows, "No weapons found in FieldWeapons.h")
    required.update(f"CallOfProMod/Resources/FrontEnd/Weapons/{scope or model}.png" for model, scope in rows)
    required.update(f"CallOfProMod/Resources/FrontEnd/Weapon{name}.png" for name in ("Marks", "Small"))
    crash = "CallOfProMod/Content/ProMod/Maps/Crash"
    required.add(f"{crash}/Meshes/SM_TerraceKitchen.uasset")
    required.update(f"{crash}/Textures/T_Detail_{kind}_{layer}.uasset"
                    for kind in ("ground", "brick", "plaster", "wood") for layer in ("M", "N"))
    required.update(f"CallOfProMod/Content/ProMod/Maps/{name}/Lvl_{name}.umap"
                    for name in ("Crash", "Wawa"))
    required.update(f"CallOfProMod/Content/ProMod/Weapons/Field/SKM_{name}.uasset"
                    for name in ("Alder", "Kestrel"))
    required.update(f"CallOfProMod/Content/ProMod/Weapons/Field/Impacts/{prefix}_FieldImpacts.uasset"
                    for prefix in ("M", "T"))
    # Without this material the smoke hides names, but nobody sees a cloud.
    required.add("CallOfProMod/Content/ProMod/Weapons/Field/Smoke/M_FieldSmoke.uasset")
    required.update(f"CallOfProMod/Content/ProMod/Weapons/Field/Blast/M_Field{name}.uasset"
                    for name in ("Blast", "Shard", "Spark", "Scorch"))
    required.update(f"CallOfProMod/Content/ProMod/Weapons/Field/Flashbang/M_Field{name}.uasset"
                    for name in ("Flashbang", "FlashSpark"))
    # Without this material a shot has no muzzle flash.
    required.add("CallOfProMod/Content/ProMod/Weapons/Field/Flash/M_FieldFlash.uasset")
    required.update(f"CallOfProMod/Content/ProMod/Weapons/Field/Debris/M_Field{name}.uasset"
                    for name in ("Dust", "Chip"))
    # Without these materials things break on Crash, but nobody sees glass or its pieces.
    required.update(f"CallOfProMod/Content/ProMod/Weapons/Field/Breaking/M_Field{name}.uasset"
                    for name in ("Pane", "Shard", "Board", "Scar"))
    # Without these materials the helicopter wreck on Crash keeps its still flames.
    required.update(f"CallOfProMod/Content/ProMod/Weapons/Field/Fire/M_Wreck{name}.uasset"
                    for name in ("Flame", "Smoke", "Coal"))
    require(required <= paths, f"Missing playable assets: {sorted(required - paths)}")


# Route newly discovered modules to tools unless they have a dedicated job.
MODULES = {"test_match_rules": "match", "test_bot_paths": "match", "test_competitive_hud": "ui", "asset_pipeline.test_pipeline": "assets"}
REQUIRED_CASES = {
    "match": {"test_match_rules.MatchRuleTests.test_match_rules", "test_bot_paths.BotPathTests.test_paths"},
    "ui": {f"test_competitive_hud.CompetitiveHudTests.test_{name}"
           for name in ("presentation_and_controls", "preview_modes", "match_adapter")},
    "assets": {"asset_pipeline.test_pipeline.Pipeline.test_delivery_example_and_dependencies"},
    "tools": {"test_unreal.ReportTests.test_empty_incomplete_and_duplicate_suites",
              "test_unreal.CommandTests.test_timeout_stops_the_process_tree",
              "ci.test_registration.RegistrationTests.test_new_case_requires_registration",
              "ci.test_ue_status.StatusTests.test_no_success_for_failed_or_incomplete_build",
              "ci.test_ue_status.VerificationTests.test_no_proof_for_shortcut_or_failure",
              "ci.test_integrity.IntegrityTests.test_exact_pointer_and_payload",
              "ci.test_launcher.LauncherTests.test_require_complete_assertions_and_allow_growth",
              "ci.test_gate.GateTests.test_required_results"},
}


def cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


def run_tests(group):
    discovered = unittest.defaultTestLoader.discover(str(ROOT / "tools"))
    selected = [test for test in cases(discovered)
                if not group or MODULES.get(type(test).__module__, "tools") == group]
    required = REQUIRED_CASES[group] if group else set.union(*REQUIRED_CASES.values())
    missing = required - {test.id() for test in selected}
    require(not missing, f"Missing regression tests: {sorted(missing)}")
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(selected))
    require(result.wasSuccessful() and result.testsRun == len(selected), "Regression tests failed or incomplete")
    if group or sys.platform == "linux":
        require(not result.skipped and not result.expectedFailures, "Required tests skipped or marked expected failure")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=("rules", "automation", *REQUIRED_CASES),
                        help="Run one hosted job, rejecting skipped tests")
    parser.add_argument("--hydrated", action="store_true", help="Also hash all checked-out LFS payloads")
    args = parser.parse_args()
    group = args.group
    if args.hydrated and group not in (None, "assets"):
        parser.error("--hydrated requires the asset checks")
    os.chdir(ROOT)
    paths = set(git("ls-files", "-z").decode().split("\0")[:-1])
    if group in (None, "rules"):
        check_paths(paths)
        check_project(paths)
        check_agents(paths)
    if group in (None, "automation"):
        check_registration(paths, REQUIRED_TESTS)
    if group in (None, "assets"):
        check_playable_assets(paths)
        check_assets(paths, args.hydrated)
        subprocess.run([sys.executable, "-B", "ArtSource/Environments/Crash/verify.py"], check=True, timeout=90)
    if group in (None, "tools"):
        for path in sorted(paths):
            if path.endswith(".py"):
                compile(Path(path).read_bytes(), path, "exec")
    if not group or group in REQUIRED_CASES:
        run_tests(group)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, KeyError, ValueError, configparser.Error, subprocess.SubprocessError) as error:
        sys.exit(f"Check failed: {error}")

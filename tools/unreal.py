"""Build CallOfProMod for Win64 Development and run its editor automation suite."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "CallOfProMod" / "CallOfProMod.uproject"
PREFIX = "CallOfProMod."
REQUIRED_TESTS = {
    "CallOfProMod.Audio.Bank",
    "CallOfProMod.Audio.Footsteps",
    "CallOfProMod.Audio.Network",
    "CallOfProMod.Audio.Presentation",
    "CallOfProMod.Audio.Rooms",
    "CallOfProMod.FirstPerson.StartupMap",
    "CallOfProMod.FirstPerson.DesktopInput",
    "CallOfProMod.Impacts.Crash",
    "CallOfProMod.Impacts.Debris",
    "CallOfProMod.Impacts.Training",
    "CallOfProMod.Impacts.Wawa",
    "CallOfProMod.Movement.GroundResponse",
    "CallOfProMod.Movement.DesktopKeys",
    "CallOfProMod.Movement.Mantle",
    "CallOfProMod.Movement.MatchMotion",
    "CallOfProMod.Movement.MatchPawn",
    "CallOfProMod.Movement.StrafeJump",
    "CallOfProMod.Movement.PawnIntegration",
    "CallOfProMod.Objective.Case",
    "CallOfProMod.Equipment.ClassHeadgear",
    "CallOfProMod.Equipment.Factions",
    "CallOfProMod.Equipment.FieldBurst",
    "CallOfProMod.Equipment.FieldDamage",
    "CallOfProMod.Equipment.FieldFeedback",
    "CallOfProMod.Equipment.FieldHandling",
    "CallOfProMod.Equipment.FieldHands",
    "CallOfProMod.Equipment.FieldHitbox",
    "CallOfProMod.Equipment.FieldShot",
    "CallOfProMod.Equipment.FieldStride",
    "CallOfProMod.Equipment.FieldWeapons",
    "CallOfProMod.Field.Blast",
    "CallOfProMod.Field.FlashBlast",
    "CallOfProMod.Field.Grenades",
    "CallOfProMod.Field.GrenadeFlight",
    "CallOfProMod.Field.SmokeGaps",
    "CallOfProMod.Field.Physics",
    "CallOfProMod.Field.SmokeMelee",
    "CallOfProMod.Match.CombatView",
    "CallOfProMod.Match.FieldScore",
    "CallOfProMod.Match.BotScorePIE",
    "CallOfProMod.Match.FieldScorePIE",
    "CallOfProMod.Equipment.FieldPractice",
    "CallOfProMod.Equipment.FieldTuning",
    "CallOfProMod.UI.FrontEnd",
    "CallOfProMod.UI.Loadouts",
    "CallOfProMod.UI.LevelSelection",
    "CallOfProMod.UI.Settings",
    "CallOfProMod.UI.SettingsHome",
    "CallOfProMod.UI.TrainingSettings",
    "CallOfProMod.Wawa.Court",
    "CallOfProMod.Wawa.FieldPractice",
    "CallOfProMod.Crash.Arsenal",
    "CallOfProMod.Crash.Breaking",
    "CallOfProMod.Crash.FieldPractice",
    "CallOfProMod.Crash.Fire",
    "CallOfProMod.Crash.Ladder",
    "CallOfProMod.Crash.Mantle",
    "CallOfProMod.Crash.Mood",
    "CallOfProMod.Crash.Traversal",
    "CallOfProMod.Replays.Files",
    "CallOfProMod.Replays.Killcam",
    "CallOfProMod.SearchDestroy.BotDuel",
    "CallOfProMod.SearchDestroy.Bots",
    "CallOfProMod.SearchDestroy.CasePIE",
    "CallOfProMod.SearchDestroy.CrashFFAPIE",
    "CallOfProMod.SearchDestroy.CrashTDMPIE",
    "CallOfProMod.SearchDestroy.Damage",
    "CallOfProMod.SearchDestroy.Drill",
    "CallOfProMod.SearchDestroy.DrillCrash",
    "CallOfProMod.SearchDestroy.DuelPIE",
    "CallOfProMod.SearchDestroy.FiveVsFive",
    "CallOfProMod.SearchDestroy.FreeForAll",
    "CallOfProMod.SearchDestroy.MatchReload",
    "CallOfProMod.SearchDestroy.KnifeRound",
    "CallOfProMod.SearchDestroy.Netcode",
    "CallOfProMod.SearchDestroy.RespawnResults",
    "CallOfProMod.SearchDestroy.RespawnSlots",
    "CallOfProMod.SearchDestroy.Weapons",
    "CallOfProMod.Servers.Browser",
    "CallOfProMod.Servers.Lobby",
}


def engine_dir(root):
    roots = [root] if root else [
        base / "Epic Games" / "UE_5.9" for base in (Path(os.environ["ProgramFiles"]), Path.home())
    ]
    for candidate in roots:
        engine = candidate.resolve() / "Engine"
        version_file = engine / "Build/Build.version"
        if version_file.is_file():
            version = json.loads(version_file.read_text(encoding="utf-8-sig"))
            if (version.get("MajorVersion"), version.get("MinorVersion")) == (5, 9):
                return engine
    raise ValueError("Set UE_ROOT or --engine to the UE_5.9 folder containing Engine.")


def run(command, timeout):
    print("+", subprocess.list2cmdline(command), flush=True)
    process = subprocess.Popen(command, cwd=ROOT)
    try:
        code = process.wait(timeout=timeout)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        # Build.bat launches dotnet and compiler children. Stop this tree only.
        try:
            subprocess.run(
                [Path(os.environ["SystemRoot"]) / "System32/taskkill.exe",
                 "/PID", str(process.pid), "/T", "/F"],
                timeout=15, check=True,
            )
        except (OSError, subprocess.SubprocessError) as error:
            print(f"Could not stop the entire process tree: {error}", file=sys.stderr)
        finally:
            if process.poll() is None:
                process.kill()
        raise
    if code:
        raise subprocess.CalledProcessError(code, command)


def verify_report(path, started_ns):
    if path.stat().st_mtime_ns < started_ns:
        raise ValueError(f"Stale automation report: {path}")
    report = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(report, dict) or not isinstance(report.get("tests"), list) or not report["tests"]:
        raise ValueError("No automation results")
    # UE 5.9 writes a UTC timestamp with second precision. Copying an old file
    # into the new session can update its mtime without changing this value.
    created = datetime.strptime(str(report.get("reportCreatedOn")), "%Y.%m.%d-%H.%M.%S")
    if created.replace(tzinfo=timezone.utc).timestamp() < started_ns // 1_000_000_000:
        raise ValueError(f"Stale automation results: {path}")

    passed = set()
    for test in report["tests"]:
        if not isinstance(test, dict):
            raise ValueError("Malformed automation result")
        name = test.get("fullTestPath")
        if not isinstance(name, str) or not name.startswith(PREFIX) or name in passed:
            raise ValueError(f"Unexpected or duplicate test: {name}")
        if test.get("state") != "Success" or type(test.get("errors")) is not int or test["errors"] != 0:
            raise ValueError(f"{name}: state={test.get('state')}, errors={test.get('errors')}")
        passed.add(name)

    missing = REQUIRED_TESTS - passed
    if missing:
        raise ValueError("Missing tests: " + ", ".join(sorted(missing)))
    # UE counts warnings separately and omits skipped cases from the counters.
    for key in ("succeeded", "succeededWithWarnings", "failed", "notRun", "inProcess"):
        if type(report.get(key)) is not int or report[key] < 0:
            raise ValueError(f"Invalid test counter: {key}")
        if key in ("failed", "notRun", "inProcess") and report[key]:
            raise ValueError(f"{key}: {report[key]}")
    if report["succeeded"] + report["succeededWithWarnings"] != len(passed):
        raise ValueError("Test totals disagree with the individual results")
    return sorted(passed)


def verify_revision(expected):
    """Run on a disposable checkout, before and after building the approved revision."""
    if not re.fullmatch(r"[a-f0-9]{40}", expected):
        raise ValueError("A full lowercase commit SHA is required")
    head = subprocess.check_output(["git", "rev-parse", "--verify", "HEAD"], cwd=ROOT, timeout=30)
    if head.strip() != expected.encode():
        raise ValueError("HEAD differs from the approved revision")
    if subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT, timeout=120):
        raise ValueError("Expected a clean checkout of the approved revision")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=os.getenv("UE_ROOT"), help="UE_5.9 directory")
    parser.add_argument("--timeout", type=int, default=1200, help="Seconds per command (default 1200)")
    parser.add_argument("--revision", help="Require a clean checkout of this SHA and full clean builds")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--clean", action="store_true", help="Clean project targets before building")
    mode.add_argument("--tests-only", action="store_true", help="Use existing editor binaries")
    args = parser.parse_args()
    if os.name != "nt" or args.timeout <= 0:
        parser.error("Use Windows and a positive timeout in seconds.")
    if args.revision is not None:
        if not args.clean:
            parser.error("--revision requires --clean and cannot reuse editor binaries")
        verify_revision(args.revision)
        run(["git", "lfs", "fsck"], args.timeout)
        run([sys.executable, "-B", "tools/check.py", "--hydrated"], args.timeout)
        verify_revision(args.revision)
    engine = engine_dir(args.engine)
    if args.clean and not (engine / "Build/InstalledBuild.txt").is_file():
        parser.error("Cleaning is supported only with an installed engine.")

    reports = PROJECT.parent / "Saved/Automation"
    reports.mkdir(parents=True, exist_ok=True)
    session = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=reports))
    print(f"Logs and report: {session}", flush=True)
    if not args.tests_only:
        for target in ("CallOfProModEditor", "CallOfProMod"):
            base = [engine / "Build/BatchFiles/Build.bat", target, "Win64", "Development",
                    f"-Project={PROJECT}", "-WaitMutex", "-NoEngineChanges"]
            if args.clean:
                run([*base, "-Clean", "-CleanGenerated", "-SkipPreBuildTargets",
                     f"-Log={session}/{target}-Clean.log"], args.timeout)
                base.extend(["-NoUBTMakefiles", "-NoArtifactReads", "-NoCache"])
            run([*base, "-NoHotReloadFromIDE", f"-Log={session}/{target}.log"], args.timeout)

    started_ns = time.time_ns()
    run([
        engine / "Binaries/Win64/UnrealEditor-Cmd.exe", PROJECT, "-unattended", "-NullRHI",
        "-NoSound", "-NoSplash", "-NoP4", "-NoLiveCoding", "-stdout",
        f"-AbsLog={session}/Editor.log", f"-ReportExportPath={session}",
        f"-ExecCmds=Automation RunTests StartsWith:{PREFIX};Quit",
    ], args.timeout)
    for name in verify_report(session / "index.json", started_ns):
        print(f"PASS {name}")
    if args.revision is not None:
        verify_revision(args.revision)
        print(f"Verified Win64 Editor, Game and automation at {args.revision}")
        if os.getenv("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                print(f"verified_sha={args.revision}", file=output)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Unreal verification failed: {error}")

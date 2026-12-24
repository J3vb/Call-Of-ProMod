"""Prepare the files of a release on Windows. Nothing here signs or publishes.

    python tools/release.py game --out D:/release-0.1.0.9
    python tools/release.py launcher --public-key D:/keys/public.der --out D:/launcher

Launcher/README.md describes the whole route.
"""

import argparse
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

from check import game_version
from local_paths import neutral, pattern
from unreal import PROJECT, ROOT, engine_dir, run

SHIPPING = Path("CallOfProMod/Binaries/Win64/CallOfProMod-Win64-Shipping.exe")
NOTICES = {"LICENSE.txt": "LICENSE", "NOTICE.txt": "NOTICE.md", "UnrealEngine-LICENSE.txt": "LICENSES/UnrealEngine/LICENSE.txt"}
ASSET_LIMIT = 2 << 30
# SubjectPublicKeyInfo header of an uncompressed P-256 point.
P256 = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200") + b"\x04"


def skipped(path):
    """Files Unreal stages that players don't need. The packer refuses anything else it doesn't know."""
    return (path.suffix.lower() in {".pdb", ".log", ".dmp"} or path.name.startswith(("Manifest_", "CrashReportClient"))
            or path.parts[:3] == ("Engine", "Extras", "Redist"))


def user_folder(home):
    """The last two parts, such as Users/name. Unreal also stores them behind a relative path."""
    return Path(*home.parts[-2:])


def check_private(folder, home):
    """Stop if a user folder is left in any file, as single or two byte text with any slashes."""
    parent, name = user_folder(home).parts
    needles = [(parent + slash + name).encode(code).lower()
               for slash in ("/", "\\", "//", "\\\\") for code in ("utf-8", "utf-16-le")]
    overlap = max(map(len, needles)) - 1
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        with path.open("rb") as file:
            tail = b""
            while block := file.read(16 << 20):
                data = tail + block.lower()
                if any(needle in data for needle in needles):
                    raise ValueError(f"A Windows user folder is left in {path.relative_to(folder)}. Do not publish this build.")
                tail = data[-overlap:]


@contextmanager
def bundled_dotnet(engine):
    """Unreal's scripts pick the ARM64 .NET on such a PC, but Unreal only ships the x64 one."""
    folder = engine / "Binaries/ThirdParty/DotNet"
    versions = sorted(folder.glob("*/win-x64/dotnet.exe"))
    if ("ARM" not in os.environ.get("PROCESSOR_IDENTIFIER", "").upper() or "UE_DOTNET_DIR" in os.environ
            or not versions or list(folder.glob("*/win-arm64/dotnet.exe"))):
        yield
        return
    dotnet = versions[-1].parent
    before = dict(os.environ)
    os.environ.update({"UE_DOTNET_VERSION": dotnet.parent.name, "UE_DOTNET_ARCH": "win-x64", "UE_DOTNET_DIR": str(dotnet),
                       "DOTNET_ROOT": str(dotnet), "DOTNET_MULTILEVEL_LOOKUP": "0", "DOTNET_ROLL_FORWARD": "LatestMajor",
                       "PATH": str(dotnet) + os.pathsep + os.environ.get("PATH", "")})
    try:
        yield
    finally:
        # The packer needs the normal .NET 8 SDK again.
        os.environ.clear()
        os.environ.update(before)


def require_sdk(folder):
    dotnet = shutil.which("dotnet")
    if not dotnet or b"8.0." not in subprocess.check_output([dotnet, "--list-sdks"]):
        raise ValueError(f"Install the .NET 8 SDK to pack the release. The cleaned game is in {folder}")


def prepare(source, target, home=None):
    """Copy a packaged Shipping build without debug files and local paths, and add version and notices."""
    if not (source / SHIPPING).is_file():
        raise ValueError("Expected a packaged Shipping build. The launcher does not start a Development build.")
    target.mkdir()
    home = home or Path.home()
    folders = [pattern(folder) for folder in (home, ROOT, user_folder(home))]
    for path in sorted(source.rglob("*")):
        name = path.relative_to(source)
        if not path.is_file() or skipped(name):
            continue
        copy = target / name
        copy.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix.lower() not in {".exe", ".dll"}:
            shutil.copyfile(path, copy)
            continue
        old = data = path.read_bytes()
        for folder in folders:
            data = folder.sub(neutral, data)
        if len(data) != len(old):
            raise ValueError(f"Size changed for {name}")
        copy.write_bytes(data)
    shutil.copyfile(ROOT / "GameVersion.txt", target / "GameVersion.txt")
    for name, original in NOTICES.items():
        shutil.copyfile(ROOT / original, target / name)
    check_private(target, home)


def plain_zip(package, target):
    """Join the parts into one zip for players without the launcher. GitHub takes files under 2 GiB."""
    parts = sorted(package.glob("CallOfProMod-Win64.zip*"))
    if not parts:
        raise ValueError(f"No game archive in {package}")
    size = sum(part.stat().st_size for part in parts)
    if size >= ASSET_LIMIT:
        print(f"No single zip: {size} bytes is too large for one file on GitHub.")
        return
    with target.open("xb") as output:
        for part in parts:
            with part.open("rb") as file:
                shutil.copyfileobj(file, output, 16 << 20)
    print(f"{target.name} SHA-256: {file_hash(target)}")


def file_hash(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest().upper()


def game(args):
    version = game_version((ROOT / "GameVersion.txt").read_bytes())
    source = args.packaged
    if not source and subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT).strip():
        raise ValueError("Commit or remove local changes first. A release must match one commit.")
    args.out.mkdir()
    if not source:
        engine = engine_dir(args.engine)
        command = [engine / "Build/BatchFiles/RunUAT.bat", "BuildCookRun", f"-project={PROJECT}", "-noP4",
                   "-platform=Win64", "-clientconfig=Shipping", "-build", "-cook", "-stage", "-pak", "-iostore", "-package",
                   "-archive", f"-archivedirectory={args.out / 'unreal'}", "-unattended", "-utf8output"]
        with bundled_dotnet(engine):
            run(command + (["-ubtargs=-NoUBA"] if args.no_uba else []), args.timeout)
        source = args.out / "unreal/Windows"
    prepare(source, args.out / "game")
    require_sdk(args.out / "game")
    run(["dotnet", "run", "--project", "Launcher/Pack", "-c", "Release", "--", args.out / "game", args.out / "package"], args.timeout)
    plain_zip(args.out / "package", args.out / f"CallOfProMod-{version}.zip")
    print(f"Unsigned release {version} is in {args.out / 'package'}")


def launcher(args):
    key = args.public_key.resolve()
    data = key.read_bytes()
    if len(data) != 91 or not data.startswith(P256):
        raise ValueError("Expected a public P-256 key in DER format.")
    args.out.mkdir()
    folder = args.out / "CallOfProMod-Launcher"
    run(["dotnet", "publish", "Launcher/App", "-c", "Release", "-r", "win-x64", "--self-contained", "true",
         "-p:PublishSingleFile=true", "-p:IncludeNativeLibrariesForSelfExtract=true", "-p:EnableCompressionInSingleFile=true",
         "-p:DebugType=None", "-p:DebugSymbols=false", "-p:EnableWindowsTargeting=true", f"-p:PublisherKey={key}", "-o", folder], args.timeout)
    shutil.copyfile(ROOT / "NOTICE.md", folder / "NOTICE.txt")
    archive = Path(shutil.make_archive(str(folder), "zip", args.out, folder.name))
    print(f"Public key SHA-256: {hashlib.sha256(data).hexdigest().upper()}")
    print(f"{archive.name} SHA-256: {file_hash(archive)}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--timeout", type=int, default=7200, help="Seconds per command")
    commands = parser.add_subparsers(dest="command", required=True)
    part = commands.add_parser("game", help="Build, clean and pack the game")
    part.add_argument("--engine", type=Path, default=os.getenv("UE_ROOT"), help="UE_5.9 directory")
    part.add_argument("--packaged", type=Path, help="Use this packaged Windows folder of the same commit instead of building")
    part.add_argument("--no-uba", action="store_true", help="Build without Unreal Build Accelerator")
    part.set_defaults(work=game)
    other = commands.add_parser("launcher", help="Build the launcher with the public key inside")
    other.add_argument("--public-key", type=Path, required=True)
    other.set_defaults(work=launcher)
    for item in (part, other):
        item.add_argument("--out", type=lambda text: Path(text).resolve(), required=True, help="New folder outside the repository")
    args = parser.parse_args(argv)
    if args.out.is_relative_to(ROOT):
        raise ValueError("Choose an output folder outside the repository.")
    args.work(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"Release failed: {error}")

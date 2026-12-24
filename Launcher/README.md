# Call Of ProMod for Windows

The WPF launcher checks the [latest stable release](https://docs.github.com/en/rest/releases/releases#get-the-latest-release)
of [J3vb/Call-Of-ProMod](https://github.com/J3vb/Call-Of-ProMod/releases). It needs no GitHub account, Unreal Editor or admin rights.
It reads releases without signing in, so the repository and its releases must be public.
The launcher updates the game. It does not update itself.

## Run locally

Use Windows x64, the .NET 8 SDK and a checkout with the two original front-end PNGs.
Run these commands at the repository root.

```powershell
git lfs pull --include="CallOfProMod/Resources/FrontEnd/Lockyard.png,CallOfProMod/Resources/FrontEnd/Wordmark.png"
dotnet build Launcher/Tests -c Release -m:1
dotnet Launcher/Tests/bin/Release/net8.0-windows/Tests.dll
dotnet run --project Launcher/App -c Release
```

The default build has **no publisher key**. It can check GitHub and display the interface.
It cannot verify, install or launch a game. The test runner creates a temporary P-256 signer
in memory, builds two successive packages and a third recovery case from inert text,
and substitutes an HTTP handler and a process-start recorder. It exercises the real WPF
actions, packer, storage and verification on disk, including cancelled, short and corrupt
downloads. It never connects to GitHub or executes a fixture. Inspect rendered client areas
in `Launcher/out/checks/`. The diagnostics fixtures need a local Windows volume with
hard link support. They use a controlled clock, two hidden test processes and a
substitute for Explorer. No Unreal automation registration is required.

To produce a standalone preview without a key, run the following command. The first build
needs the Microsoft runtime packs from NuGet. Keep the executable, LICENSE and notices together.
Use `tools/release.py launcher` for the build that players get.

```powershell
dotnet publish Launcher/App -c Release -r win-x64 --self-contained true `
  -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true `
  -p:EnableCompressionInSingleFile=true -p:DebugType=None -p:DebugSymbols=false `
  -o Launcher/out/preview
```

For a trusted build, use `tools/release.py launcher` with the publisher's reviewed **public**
ECDSA P-256 SubjectPublicKeyInfo in binary DER. It prints the key's fingerprint. Compare it
with the one from `keygen` before you share the launcher.
The key is embedded at build time. There is no runtime key, path or URL override. Keep the
private key out of Git and build machines. A key rotation requires a trusted launcher
replacement and a migration plan for cached signatures. Verify and sign the launcher
separately before distribution. The project [license](../LICENSE) and
[artwork notice](../NOTICE.md#front-end) cover the project code and original images.

## Player controls

- The gear opens **Settings** in the same window. English is the default. Choose
  Nederlands to switch immediately. The launcher stores the choice in its own
  `language.json`. Missing settings and translations fall back to English.
  Press Escape to return or cancel an operation.
- The first installation shows its folder. **Choose another folder** opens the Windows folder
  dialog. The game goes into a `CallOfProMod` folder in there, which must be new or empty.
  **Move game** in Settings copies the installed builds to another folder, verifies them,
  switches and then removes the old copies. Updates stay in the chosen folder.
- **Install** starts the first download. **Automatic updates** on startup defaults
  to enabled. The choice is saved with the installation. Uncheck it to review future
  downloads first. **Check for updates** in Settings always checks manually.
  **Patch notes** opens the project's GitHub Releases page in the default browser.
  **Verify files** checks the active installation without launching it.
  **Game folder** opens the active game directory in Windows Explorer.
- **Play** requires an exact match to the signed release checked in this session.
  The launcher verifies all installed files before each start. That takes time on large
  builds. Changed files block launch. Check again to repair from the matching release.
- **Play offline** explicitly starts the verified local build with `-ProModOffline`.
  Unavailable, failed or mismatched updates never start the game automatically.
  Both launch paths pass `-ProModExpectedBuild=major.minor.patch.build` and use the fixed
  Shipping executable directly with `-installed -SaveToUserDir`. Multiplayer enforcement
  belongs to the game. Integrate and test its offline and expected-build switches, exact
  server admission, LAN filtering and direct-connect checks before shipping.
- A dropped download continues behind the last received byte, with up to five retries in a
  row. Closing or cancelling starts the download from the beginning next time.
- The launcher starts the game directly, without Unreal's start program. It first checks for
  the Microsoft Visual C++ runtime 14.44 or newer and shows the download address if a PC lacks it.
- **Restore previous** verifies the previous build before switching. This also turns
  automatic updates off so the next startup keeps the restored version.

## Support logs

Open **Settings → Support logs** to select individual launcher or game days.
**Export selected** creates a local `Support-<id>.zip` in
`%LOCALAPPDATA%\CallOfProMod\Saved\Diagnostics`. **Open folder** opens that
directory. Review the ZIP before sharing it yourself. Nothing is sent automatically.
Delete exports yourself when you no longer need them.

The launcher appends to `Launcher-YYYY-MM-DD.log` by local date, up to 1 MiB per
day. On first use each day, it removes recognized launcher logs older than the
current and preceding 13 local days. The game manages its own `Game-YYYY-MM-DD.log`.
Locked, damaged or inaccessible files can leave gaps. Logging failures do not
block normal launcher operations.

Each UTF-8 record ends in LF and contains six tab-separated fields in order.
They are UTC time (`yyyy-MM-ddTHH:mm:ssZ`), four-part product version, a random
16-digit hexadecimal code for this session, component, event code and fixed English
status. See [launcher events](Core/SupportEvents.cs) and the [game event list and
validation rules](Core/SupportFormat.cs). Export rebuilds only recognized records
from the selected days in the retention window. It skips malformed or unknown
entries and creates no archive if none qualify.

## Local data and recovery

The game library lives in `%LOCALAPPDATA%\CallOfProModLauncher`. Its records, language and
backups always stay there. The game builds do too, unless the player chose another folder;
`current.json` then names it for each build. Other accounts on the PC may be able to write to such
a folder, so the launcher verifies every file before each start there as well. Each transaction uses
a fresh GUID directory. The launcher checks free space for the archive, unpacked files
and a margin, downloads and verifies all parts, then extracts into staging. It verifies
the entire tree before a same-volume directory rename and atomic replacement of
`current.json`. A separate `recovery.json` can recover a missing or malformed pointer.
Only the chosen prior verified version is offered for rollback. An exclusive file handle
serializes changes. Updates never patch installed files in place.

A game started by the launcher uses the settings in `%LOCALAPPDATA%\CallOfProMod\Saved`, for every
version. It does not find the settings of older friends builds, which saved in their own folder.

Before the first start of each installation, local `Config/**/*.ini` and
`SaveGames/**/*.sav` under `%LOCALAPPDATA%\CallOfProMod\Saved` are copied to
`Backups/<installation-id>` when present. Screenshots stay in the original profile.
The launcher never restores or deletes profile files. To recover a setting, close the
game, preserve the current profile, then compare and copy only the needed backup files.
Treat these backups as private.

An update removes older launcher-owned game copies and folders left by an interrupted
download. It keeps the active build, the build behind **Restore previous**, the profile and
`Backups`. It removes nothing if a state file is unreadable, and it skips a copy that is still
running. The next update tries again. If both state files are damaged, preserve the library and restore
a known-good state file or start a fresh library. A new library has no local release history.

## Game release contract

1. Integrate the multiplayer project's repository-root `GameVersion.txt` and compiled
   version checks. Use exactly one ASCII line like `0.1.0.1`, optionally ending in LF
   or CRLF. Each of the first three fields is 0–9999 and the fourth is 1–999999999.
   Use no leading zeroes, prefix or suffix. Increase the fourth field on every distinct
   package, including changes to maps or rules. Never reuse a build number or move a
   release tag. The launcher rejects older versions and a changed archive under the
   same build number relative to the highest installed release, including after rollback.
2. Build clean Win64 Shipping output in an isolated trusted release checkout. Stage the
   matching checkout's `GameVersion.txt` at the package root. Verify the compiled game
   reports that same value before signing. The packer compares the two text files and
   hashes the executable. It cannot infer an Unreal compile definition from a binary.
   Confirm network refusal with mismatched builds and both launcher switches.
3. Check the cooked asset list first. Releases include the Crash and Wawa maps by decision
   of the repository owner. Their rights were not reviewed, see [NOTICE.md](../NOTICE.md#local-map-studies).
   Keep other restricted content out of every public build.
   The packer cannot inspect the contents of cooked containers. Keep all required game,
   engine and third-party notices with distributable builds.
4. The input folder must contain `CallOfProMod/Binaries/Win64/CallOfProMod-Win64-Shipping.exe`
   and cooked `CallOfProMod/Content/Paks/*.pak`. The top-level bootstrapper
   `CallOfProMod.exe` is optional and is never started. Exclude prerequisites,
   crash-report executables, source, debug output, profiles and scripts. DLLs belong in
   binary directories. Check [Package.cs](Core/Package.cs) for the file allowlist.
   Validate actual Shipping output against it before approving a release.
5. From a clean checkout, build, clean and pack the game with the command below. It makes a
   Shipping build and leaves out debug files, installers and the crash reporter. It also replaces
   local folders inside the executable, adds the version and notices, and stops if a Windows user
   folder is left in any file. Add `--packaged <Windows
   folder>` to reuse an existing Shipping package of the same commit. The folder after `--out` must be new.

```powershell
python tools/release.py game --out D:/release
```

6. Review `game` and `package` in that folder, then sign. The tool checks the archive against
   the manifest, signs the **exact manifest bytes** with ECDSA P-256 and SHA-256, and tests the
   signature against the public key. Create the key once. Keep the private key and its password
   in two safe places outside Git. Whoever has both can publish a game to every launcher.
   Losing them means everyone needs a new launcher.

```powershell
dotnet run --project Launcher/Pack -- keygen <new-private.pem> <new-public.der>
dotnet run --project Launcher/Pack -- sign D:/release/package <private.pem> <public.der>
python tools/release.py launcher --public-key <public.der> --out D:/launcher
```

   The manifest contains `Version`, `ArchiveSize`, `ArchiveSha256` and `Files` with `Path`,
   `Size` and `Sha256`. Digests are uppercase hexadecimal. The archive digest covers all parts
   concatenated in numeric order. The signature is binary ASN.1 DER.
7. A stable GitHub release needs a tag exactly equal to the full version, both metadata
   files and `CallOfProMod-Win64.zip` up to 1 GiB. Larger archives use consecutive
   `.zip.001`, `.zip.002` and subsequent 1 GiB parts with a shorter final part as needed.
   Limits are 64 GiB compressed, 128 GiB extracted, 40,000 files and an 8 MiB manifest.
   Nothing here publishes. A maintainer must authorize any publication.
   The launcher ignores other files in the release. Add `CallOfProMod-Launcher.zip` and, for
   players without the launcher, the single `CallOfProMod-<version>.zip` that the game command
   makes next to `package`. It has the same content as the parts. Players unpack it and start
   `CallOfProMod.exe`, and it does not update itself. Only share a zip made by this command:
   other packages still contain local folders.
8. Try installing, updating and starting without publishing. The command below opens the real
   launcher window with a signed package folder in place of GitHub. It breaks the first large
   download halfway once, to show that it continues. Use a new folder for the test library.
   Run it again with a newer package and the same folder to test the update. The library, the
   game's settings and the backups all stay in that folder, apart from the player's own.

```powershell
dotnet publish Launcher/Tests -c Release -r win-x64 --self-contained true -o D:/launcher-trial
D:/launcher-trial/Tests.exe --local-release D:/release/package <public.der> D:/trial-library
```

   `Tests.exe --local-round <older package> <newer package> <public.der> <new folder>` does a full
   round by itself without a visible window: choose a folder, play, update, play, move, restore and
   play offline. It starts the real game three times for 40 seconds and leaves the player's settings alone.

9. Before the first public release, install through the launcher on a PC or Windows Sandbox
   without Visual Studio or Unreal, and play one online match. The launcher has no Windows code
   signing certificate, so SmartScreen warns on first start.

The client uses [GitHub release asset IDs](https://docs.github.com/en/rest/releases/assets#get-a-release-asset)
over HTTPS, with one optional redirect to a named GitHub asset host. It ignores source
archives and arbitrary download URLs. The publisher signature authenticates the manifest
before archive downloads. Exact signed membership, file lengths, hashes and Windows
path rules apply during extraction and launch. This assumes a trusted launcher, signing
process and Windows user account. It cannot protect against code already controlling
that account, an untrustworthy signing key, or a stale but valid first release presented
to a fresh installation.

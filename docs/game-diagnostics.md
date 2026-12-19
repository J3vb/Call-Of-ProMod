# Game support

## Use the local console

Open the main menu (default **M** during play), then press **F6** or the
controller's top face button. Type one word or use Up/Down to select it.
Press Enter or the bottom face button to run it. F6, right-click or the
right face button closes support. The menu remains open. Focus loss clears
the prompt. This interface is also compiled for Shipping.

| Command | Result |
| --- | --- |
| `help` | List the five local commands. |
| `version` | Display the compiled game version from GameVersion.txt. |
| `status` | Show standalone, host or client and whether the last log entry was saved. |
| `ping` | Show the client's existing server ping sample if available. No probe is sent. |
| `logs` | Show the portable Windows path and filename pattern. |

Support has no command history, engine command forwarding, RPCs or upload.
In Development, tilde still opens Unreal's separate developer console,
including `ProMod.Host`. Support does not enable that console in Shipping.

## What gets saved

The Windows game and launcher share `%LOCALAPPDATA%\CallOfProMod\Saved\Diagnostics\`.
Game files are named `Game-YYYY-MM-DD.log` by local calendar day. Each event
is one UTF-8 line without a BOM, terminated by LF. The six tab-separated fields
are UTC (`yyyy-MM-ddTHH:mm:ssZ`), the four-part product version, a temporary
session code (16 lowercase hexadecimal digits), `Game`, code and fixed status.
No optional fields. The launcher can use these exact pairs to validate game
lines before a player manually exports them.

| Code | Status |
| --- | --- |
| G001 | Game started |
| G002 | Game stopped |
| G003 | Map loaded |
| G101 | Connection lost |
| G102 | Connection timed out |
| G103 | Game version mismatch |
| G104 | Connection failed |
| G201 | Map missing |
| G202 | Map load failed |
| G203 | Travel failed |

The game creates a fresh session code for each game instance. It records
startup, initialized maps, network and travel failures, and normal shutdown.
A crash or forced termination can leave a session without G002. Map names,
connection details, player input and engine error text never enter these
records. The writer operates independently of Unreal logging.

The writer appends across restarts, checking the local date on every event.
Each game file is limited to 1 MiB. On the first event of a local day the
game expires recognized game logs older than today and the previous 13 days.
Future dates are left alone if the clock moves backwards. It skips linked,
read-only, unrecognized or inaccessible files. A write failure drops the
entry and the next event retries. Only local fixed Windows drives are
supported. A support log is optional and cannot prevent play.

Use the launcher's manual export to share only validated entries for the
days you choose. Review the export before sending it yourself. Keep ordinary
Unreal logs private. They may include paths, addresses and other personal data.

## Verification

Run `python tools/diagnostics/check.py` from the repository root on Windows
with the project's Visual Studio C++ Build Tools. The probe compiles the same
writer in a temporary directory. It exercises local midnight, clock rollback,
restart, simultaneous processes, size and retention limits, foreign content,
read-only storage, hard links, a junction and a parent open for renaming.

`python tools/unreal.py` runs the support checks in the existing
`CallOfProMod.UI.FrontEnd` PIE case. Editor automation redirects game logs
under the project's ignored Saved directory. After building, close the
editor and run `python tools/diagnostics/runtime.py`. Three hidden game sessions
use temporary local data. One rejects network travel in offline mode, another
connects to a silent socket reserved on loopback, and the last starts with
the diagnostics directory blocked by an existing file. The test checks the
failure codes, session boundaries, allowed fields and continued map loading.
It needs no external service.

Add `-SupportScreen` to the [offscreen front end run](ui/front-end.md#capture-the-interface)
to capture `Saved/FrontEnd/Support.png`. For a manual test, open Home,
run all five commands, try an invalid word, switch focus, and verify that
the previous selection and movement locks survive. Return to play and
confirm movement, firing and the scoreboard are available again.

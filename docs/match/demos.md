# Demos

The game records every online match on each player's own PC and can play it back later.
It uses Unreal's replay system with local files. The code is in `Replays/`.

## Watch a demo

Open **Demos** on the title menu and choose a match. The first row turns recording on or
off for the next match. The demo starts in the view of the player who recorded it.

| Key | Action |
| --- | --- |
| Space | Pause and go on. At the end, start again. |
| Left / Right | 10 seconds back or forward |
| Up / Down | Speed: 0.25, 0.5, 1, 2 or 4 times |
| Left / right click | Next or previous player |
| Enter | Free camera on or off |
| W, A, S, D, Q, E, Shift | Fly, down, up, faster. These follow your own key bindings. |
| Tab | Scoreboard |
| Esc, twice | Back to the title menu |

## What is recorded

- Recording starts with the knife round, the strat time or the first live round, whichever comes
  first, and ends five seconds after the match. The warm-up and the wait before a match are left out. Solo practice is never recorded.
- A demo holds what that PC received. The host's demo is the most complete.
- The game records 30 samples per second. Unreal's default of 8 is too coarse for a shooter.
- The files are `Demo-<date>-<time>.replay` in `%LOCALAPPDATA%\CallOfProMod\Saved\Demos`. The game
  keeps the newest 10 and only deletes files with this exact name pattern. Move a demo to another
  folder to keep it. It doesn't record with less than 1 GB of free disk space.
- A demo only plays in the game version that made it.

## Privacy

Nothing is sent anywhere. The callsigns and the kill list are in the file, because players see them
in the match too. The account id is left out, and the game never writes a Windows name, a computer
name or an address into a demo. To check a file on the PC that recorded it:

```
python tools/demo_check.py "%LOCALAPPDATA%\CallOfProMod\Saved\Demos\Demo-20261223-120000.replay"
```

Add `--text` for every other name or address that must not be in it, such as those of the host.
Run this check again after a change to replicated data.

Only open demos from people you trust. Unreal's reader is not made for hostile files.

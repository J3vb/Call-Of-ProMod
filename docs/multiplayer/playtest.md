# Automatic play test

`tools/playtest.py` plays a whole Search & Destroy match on Crash with several
game processes on one Windows PC. They connect over real sockets on `127.0.0.1`
and use keys like a player does. It then writes a report in plain Dutch, with
pictures, the match log and the Unreal log of every player.

Close the editor and run:

```
python tools/playtest.py --build --engine "C:\Program Files\Epic Games\UE_5.9"
```

`--build` builds the editor target first. Leave it out when that is up to date.
Set `UE_ROOT` to leave out `--engine`. The exit code is 0 without errors, 1 when
something is wrong or was not reached and 2 when the test could not start.

| Option | Use |
| --- | --- |
| `--match standard` | Default. Every weapon with an own model. Expected to take five to ten minutes. |
| `--match promod` | The knife round, classes and their weapons, all 20 rounds, half time and a timeout. Expected to take about ten minutes. |
| `--exe <CallOfProMod.exe>` | Test a packaged Development build, such as the one for friends. Shipping builds have no test agent. |
| `--players 2-10` | Number of processes. The default is 4. |
| `--pairing 1-5` | Team pairing, once `ProMod.Host` accepts one. |
| `--minutes` | Hard stop, 12 minutes for standard and 22 for ProMod. |

The report is in `CallOfProMod/Saved/PlayTest/<time>/verslag/verslag.html`.
`verslag.zip` next to it holds the same files. Folders, the name
of the PC and the name of the Windows user are replaced in the logs. Look at a report before sharing it in public.

## What it plays

1. One player types the address in Direct Connect. The others connect directly.
   All of them choose a team in the menu, and in ProMod a class. Each one has to
   stand in the warm-up at once and then readies up.
2. In ProMod: the knife round. The fire button must not shoot, one strike has to
   kill, nothing may count, and the winners pick a side. They defend with G in the
   first match and attack with F in the next one.
3. The players divide the weapons. Each weapon is selected, aimed, fired and reloaded.
4. Plant at A and defuse. Plant at B and wait for the explosion. After the sides
   change the other team plants at B and that bomb is defused.
5. Walk, sprint, crouch, prone, lean and jump, compared between player and host.
   Throw a flash and a frag at an opponent.
6. A joined player shoots an opponent. Everybody has to see the kill.
7. One player leaves with **Disconnect** in the menu and returns. Another process is killed and a new one joins.
8. The sides change, the match ends, and the next match has to begin with everybody in it.

After every round it compares the score, result and round number between all
players. A failed menu step is reported, then done directly, so one fault does
not hide the rest. The host moves players to the test spots and ends the
remaining rounds itself, since walking across the map would take too long.

Time in which a game stands still for more than a second does not count for the
waiting times. The report mentions stops of more than two seconds. A stop in
which a player changes server or map is loading, so that one is only in the timeline. A busy PC and
a hitch in the game look the same here, so repeat the test on a quiet PC.

It does not judge looks, sound or feel. It does not cover Team Deathmatch,
Deathmatch, two real PCs, the internet, or lag. The first two processes draw
pictures off screen. The others run without graphics.

## How it works

`Diagnostics/PlayTestAgent.cpp` is off unless the game starts with
`-PlayTest=<folder> -unattended`. It is not in Shipping builds. It reads commands
from a file in that folder and writes what this player's game knows as one JSON
line per tenth of a second. It opens no network port. All decisions are in
the Python script. `tools/test_playtest.py` runs that script against a small
imitation of the game, so a green check there says nothing about Unreal.

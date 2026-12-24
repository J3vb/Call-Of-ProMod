"""Play the whole test against a small imitation of the game. This checks the script, not Unreal."""

import contextlib
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import playtest
from playtest import DEFUSED, DETONATION, ELIMINATION, KNIFE, LIVE, MATCH_OVER, PLANTED, ROUND_OVER, TIMEOUT, WARM_UP


MODELS = [0, 1, 2, 3, 5]
NAMES = ["GUN A", "GUN B", "PISTOL C", "GUN D", "GUN E", "GUN F"]
KINDS = [[0, 1], [3], [4], [5]]
SITES = {"a": [185, 2500, 8], "b": [-4690, -1040, 0]}


class Body:
    def __init__(self, slot, gun):
        self.at = [3975., -2246., 110.] if slot <= 5 else [-5593., -855., 110.]
        self.yaw, self.pitch, self.health, self.blind, self.jump = 180 if slot <= 5 else 0, 0, 100, 0, -1
        self.gun, self.sidearm, self.ammo = gun, 2, {i: 10 for i in range(len(NAMES))}
        self.crouch = self.prone = False
        self.frags = self.flashes = 1
        self.gone = 0
        self.reload = None


class FakeGame:
    """One process. The world lives in FakeMachine, so all players share it."""

    def __init__(self, machine, player, folder):
        self.machine, self.name, self.host = machine, player.name, player.host
        self.draws, self.folder, self.log = player.draws, folder, folder.parent / f"{player.name}.log"
        self.expected, self.code, self.net = False, None, "alone"
        self.page, self.index, self.typed, self.held = "home", 0, "", {}
        self.slot, self.kind, self.callsign, self.ready, self.kills = 0, 255, player.name[:3], False, 0
        self.next_gun, self.body, self.corpse, self.born = 0, None, None, machine.time
        self.late, self.left, self.picked = [], None, False
        self.log.write_text("[2026.12.22-10.00.00:000][  1]LogInit: Display: started\n"
                            "LogNet: Login request: ?Name=My-PC-0976975A401A58E0226902B29D20F9FE userId: "
                            "NULL:My-PC-0976975A401A58E0226902B29D20F9FE platform: NULL\nLogInit: Computer: My-PC\n"
                            "LogFileCache: Scanning 'D:/Game/Content/Developers/JosVriend/Collections/' took 0.01s\n", encoding="utf-8")
        self.match_log("started")

    def match_log(self, last):
        (self.folder / "Match-1.log").write_text(f"header\n10:00:00.000  {last}\n", encoding="utf-8")

    def exit_code(self):
        return self.code

    def kill(self):
        self.code = 1
        self.machine.lost[self.name] = (self.machine.time + 20, self)

    def send(self, line):
        verb, *args = line.split()
        world, body = self.machine, self.body
        if verb == "quit":
            self.code = 0
            self.match_log("          closed   the game closed normally")
        elif verb == "key":
            if args[0] not in self.held:
                self.press(args[0])
            self.held[args[0]] = world.time + float(args[1])
        elif verb == "name":
            self.callsign = args[0]
        elif verb == "connect":
            self.connect(args[0])
        elif verb == "leave":
            self.leave()
        elif verb == "class":
            self.kind = int(args[0])
        elif verb == "arms":
            self.next_gun = int(args[1])
        elif verb == "timeout":
            world.timeout = 1 if self.slot <= 5 else 2
        elif verb == "look" and body:
            body.pitch, body.yaw = float(args[0]), float(args[1])
        elif verb == "place" and self.host:
            other = world.at_slot(int(args[0]))
            if other and other.body:
                other.body.at, other.body.yaw = [float(value) for value in args[1:4]], float(args[4])
        elif verb == "remove" and self.host:
            world.hurt(world.at_slot(int(args[0])), 1000)
        elif verb == "shot":
            (self.folder / args[0]).write_bytes(b"picture")

    def connect(self, address):
        if address == self.machine.address:
            self.net, self.page = "client", "team"

    def leave(self):
        self.net, self.page, self.slot, self.body, self.left = "alone", "home", 0, None, self.machine.time
        self.late, self.kind, self.picked = [], 255, False

    def press(self, key):
        world, body = self.machine, self.body
        if self.page == "home" and key == "Enter" and self.index == 3:
            self.page, self.index = "servers", 0
        elif self.page == "servers" and key in playtest.DIGITS.values() and self.typed is not None:
            self.typed += next(letter for letter, name in playtest.DIGITS.items() if name == key)
        elif self.page == "servers" and key == "Enter" and self.typed:
            self.connect(self.typed)
        elif self.page in ("home", "servers") and key == "Down":
            self.index += 1
        elif self.page == "team" and key == "Enter":
            taken = {game.slot for game in world.online()}
            self.slot = next(slot for slot in (range(6, 11) if self.index else range(1, 6)) if slot not in taken)
            self.page, self.index = "classes", 0
        elif self.page == "team":
            self.index = int(key == "Right")
        elif self.page == "classes" and key == ("Enter" if world.promod else "Five"):
            self.kind, self.page, self.picked = 0 if world.promod else 255, "play", True
        elif self.page == "play" and key == "Escape":
            self.page = "home"
        elif self.page == "home" and key == "Six" and self.net == "client":
            self.page = "leave"
        elif self.page == "leave" and key == "Two" and "disconnect" not in world.faults:
            self.leave()
        elif key == "F" and world.paused:
            self.ready = not self.ready
        elif key in ("F", "G") and world.phase == ROUND_OVER and not world.round and (self.slot <= 5) == (world.winner == 1):
            if "no pick" not in world.faults:
                world.first, world.until = world.winner if key == "F" else 3 - world.winner, world.time
        if self.page != "play" or not body or world.phase not in (LIVE, PLANTED, KNIFE):
            return
        if world.phase == KNIFE and "knife shoots" not in world.faults:
            for other in world.online() if key == "LeftMouseButton" else ():
                if other.body and other is not self and math.dist(other.body.at, body.at) < 163:
                    world.hurt(other, 135, self)
            return
        if key == "Gamepad_DPad_Left":
            body.gun = MODELS[(MODELS.index(body.gun) + 1) % len(MODELS)]
        elif key in ("One", "Two"):
            body.gun = self.next_gun if key == "One" else body.sidearm
        elif key == "LeftMouseButton" and body.ammo[body.gun]:
            body.ammo[body.gun] -= 1
            for other in world.online():
                if other.body and other is not self and -20 < body.pitch < 0 and math.dist(other.body.at, body.at) < 500:
                    world.hurt(other, 40, self)
        elif key == "R" and "reload" not in world.faults:
            body.reload = world.time + 1
        elif key == "C":
            body.crouch = not body.crouch
        elif key == "X":
            body.prone = not body.prone
        elif key == "SpaceBar":
            body.jump = world.time + .5
        elif key in ("Four", "Five"):
            frag = key == "Four"
            setattr(body, "frags" if frag else "flashes", 0)
            world.grenades.append((world.time + 1.5, frag, self))
        elif key == "F" and world.dropped and math.dist(world.case, body.at) < 200:
            world.dropped, world.carrier = False, self

    def step(self):
        body, now = self.body, self.machine.time
        for key in [key for key, end in self.held.items() if now >= end]:
            del self.held[key]
        if not body:
            return
        if body.reload and now >= body.reload:
            body.ammo[body.gun], body.reload = 10, None
        body.blind = max(0, body.blind - .02)
        if "W" in self.held:
            body.at[0] -= 60 if "LeftShift" in self.held else 40

    def poll(self):
        world, now = self.machine, self.machine.time
        if self.code is not None or now - self.born < 5:
            return None
        self.step()
        if "slow menu" in world.faults and self.net == "alone" and self.left and now - self.left < 7:
            return None
        if "stall" in world.faults and self.name == "SPELER-2" and world.round == 1 and world.until - now > 99:
            return None
        state = {"t": now, "map": "Lvl_Crash", "net": "host" if self.host else self.net, "page": self.page, "busy": False,
                 "status": "No route", "draws": self.draws, "models": MODELS, "weapons": NAMES, "classes": KINDS, "sidearms": [2]}
        if state["net"] != "alone":
            state.update(slot=self.slot, pick=not self.slot, carrier=world.carrier is self, match=world.view(self))
        self.late.append(json.loads(json.dumps(state)))
        # The network brings the match to a client a moment later.
        return self.late.pop(0) if self.host or len(self.late) > 2 else None


class FakeMachine:
    def __init__(self, folder, promod=False, faults=()):
        self.folder, self.promod, self.faults, self.address = folder, promod, faults, "127.0.0.1:17777"
        self.time, self.games, self.lost = 0., [], {}
        self.round, self.phase, self.score, self.result, self.winner = 0, WARM_UP, [0, 0], 0, 0
        self.until, self.paused, self.timeout, self.bomb = None, True, 0, None
        self.first = 1
        self.grenades, self.dropped, self.case, self.carrier, self.hold = [], False, [3900, -2000, 5], None, 0

    def now(self):
        return self.time

    def start(self, player, address, promod):
        folder = self.folder / f"{player.name}-data"
        folder.mkdir()
        game = FakeGame(self, player, folder)
        if player.host:
            game.page = "team"
        self.games.append(game)
        return game

    def online(self):
        gone = {name for name, (end, _) in self.lost.items() if self.time >= end}
        return [game for game in self.games if (game.host or game.net == "client") and game.code != 0 and game.name not in gone]

    def at_slot(self, slot):
        return next((game for game in self.online() if game.slot == slot), None)

    @property
    def attackers(self):
        return self.first if self.round <= (10 if self.promod else 6) else 3 - self.first

    def hurt(self, game, amount, by=None):
        if game and game.body:
            game.body.health -= amount
            if game.body.health <= 0:
                game.body.gone, game.body.health = self.time + 1.5, 0
                game.corpse, game.body = game.body, None
                if by and self.phase != KNIFE:
                    by.kills += 1

    def settle(self, winner, result):
        knife = self.phase == KNIFE
        self.score[winner - 1] += not knife or "knife counts" in self.faults
        self.winner, self.result, self.bomb = winner, result, None
        over = self.round == 20 if self.promod else max(self.score) == 7
        self.phase, self.until = MATCH_OVER if over else ROUND_OVER, self.time + (15 if over or knife else 5)

    def begin(self):
        knife = self.promod and self.phase == WARM_UP and "no knife" not in self.faults
        self.round += not knife
        self.phase, self.until, self.result, self.winner, self.grenades = KNIFE if knife else LIVE, self.time + 105, 0, 0, []
        self.dropped, self.carrier = self.promod and not knife, None
        for game in self.online():
            if game.slot:
                game.body = Body(game.slot, game.next_gun)
                if not self.promod and not self.carrier and (game.slot <= 5) == (self.attackers == 1):
                    self.carrier = game

    def sleep(self, seconds):
        self.time += seconds
        if "crash" in self.faults and self.round == 2:
            game = next(game for game in self.games if game.name == "SPELER-3")
            if game.code is None:
                # The server frees the seat of a lost connection later, as after a kill.
                game.code = 3
                self.lost[game.name] = (self.time + 20, game)
        if "stuck" in self.faults and self.round == 1 and self.phase == ROUND_OVER:
            return
        for grenade in [entry for entry in self.grenades if self.time >= entry[0]]:
            self.grenades.remove(grenade)
            for game in self.online():
                if grenade[1] and game.slot > 5 and "frag kills team" in self.faults:
                    self.hurt(game, 1000, grenade[2])
                elif game.body and game is not grenade[2] and math.dist(game.body.at, grenade[2].body.at) < 900:
                    if grenade[1]:
                        self.hurt(game, 1000 if "frag kills" in self.faults else 60, grenade[2])
                    else:
                        game.body.blind = 1
        if self.phase == WARM_UP and "no warm-up" not in self.faults:
            for game in self.online():
                if game.slot and game.body is None and self.can_spawn(game):
                    game.body = Body(game.slot, game.next_gun)
        if self.phase in (WARM_UP, ROUND_OVER) and (self.until is None or self.time >= self.until):
            if self.phase == ROUND_OVER and self.promod and not self.paused and (self.round == 10 or self.timeout):
                self.paused = True
                for game in self.online():
                    game.ready = False
            seated = [game for game in self.online() if game.slot]
            if self.paused and seated and all(game.ready for game in seated) and len({game.slot <= 5 for game in seated}) == 2:
                self.paused, self.timeout = False, 0
            if not self.paused and len({game.slot <= 5 for game in seated}) == 2:
                self.begin()
        elif self.phase in (LIVE, PLANTED, KNIFE):
            sides = {side: [game for game in self.online() if game.body and (game.slot <= 5) == (side == 1)] for side in (1, 2)}
            holding = next((game for side in sides.values() for game in side if "F" in game.held), None)
            site = next((name for name, at in SITES.items() if holding and math.dist(at, holding.body.at) < 200), None)
            self.hold = self.hold + seconds if site else 0
            defenders = 3 - self.attackers
            if self.phase == LIVE and self.hold > 5 and self.carrier is holding:
                self.phase, self.until, self.bomb, self.carrier = PLANTED, self.time + 45, site, None
            elif self.phase == PLANTED and self.hold > 7 and holding in sides[defenders]:
                self.settle(defenders, DEFUSED)
            elif self.time >= self.until:
                self.settle(*((self.attackers, DETONATION) if self.phase == PLANTED else (defenders, TIMEOUT)))
            elif not sides[1] or not sides[2]:
                self.settle(1 if sides[1] else 2, ELIMINATION)
        elif self.phase == MATCH_OVER and self.time >= self.until and "no next match" not in self.faults:
            self.__dict__.update(phase=WARM_UP, round=0, score=[0, 0], until=self.time + 5, paused=True, first=1)
            for game in self.online():
                game.ready, game.kills, game.body = False, 0, None

    def can_spawn(self, game):
        return game.picked

    def view(self, watcher):
        blue = self.score[0] + (self.faults == ("score",) and watcher.name == "SPELER-2")
        players = []
        for game in self.online():
            entry = {"slot": game.slot, "name": game.callsign, "class": game.kind, "spawns": self.can_spawn(game),
                     "ready": game.ready, "kills": game.kills, "alive": game.body is not None}
            # Only the host knows at once that a body on the ground is no player anymore.
            body = game.body
            if not body and not watcher.host and game.corpse and self.time < game.corpse.gone:
                body, entry["alive"] = game.corpse, True
            if body:
                height = 50 if self.time < body.jump else 0
                entry.update(at=[body.at[0], body.at[1], body.at[2] + height], yaw=body.yaw, health=body.health, crouch=body.crouch,
                             prone=body.prone, sprint="LeftShift" in game.held, lean=int("E" in game.held) - int("Q" in game.held),
                             gun=body.gun, ammo=body.ammo[body.gun], reloading=bool(body.reload), blind=body.blind,
                             aim=float("RightMouseButton" in game.held), frags=body.frags, flashes=body.flashes)
            players.append(entry)
        return {"phase": self.phase, "round": self.round, "left": (self.until or 0) - self.time, "blue": blue,
                "orange": self.score[1], "attackers": self.attackers, "result": self.result, "winner": self.winner,
                "paused": self.paused, "timeout": self.timeout, "promod": self.promod, "dropped": self.dropped,
                "case": self.case, **SITES, "players": players,
                "grenades": [{"frag": frag, "at": [0, 0, 0]} for _, frag, _ in self.grenades]}


class PlayTestTests(unittest.TestCase):
    def play(self, *faults, promod=False, players=4):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        machine = FakeMachine(self.folder, promod, faults)
        test = playtest.PlayTest(machine, players, promod)
        with contextlib.redirect_stdout(io.StringIO()):
            test.play()
            self.code = playtest.write_report(test, machine.games, self.folder, "build")
        self.page = (self.folder / "verslag/verslag.html").read_text(encoding="utf-8")
        self.texts = [entry["text"] for entry in test.problems]
        return test

    def assert_clean(self, test):
        self.assertEqual(self.texts, [])
        expected = {name for name in playtest.STEPS if test.promod or name not in playtest.PROMOD_ONLY}
        self.assertEqual({name for name, good in test.steps.items() if good}, expected)
        self.assertEqual(self.code, 0)
        self.assertIn("Geen fouten gevonden", self.page)

    def test_standard_match_without_problems(self):
        test = self.play()
        self.assert_clean(test)
        self.assertIn("GUN E", self.page)
        self.assertLess(test.machine.now(), 480)
        with zipfile.ZipFile(self.folder / "verslag.zip") as archive:
            names = archive.namelist()
        self.assertTrue({"verslag.html", "HOST.log", "HOST-Match-1.log", "SPELER-3-T.log"} <= set(names))
        self.assertGreater(sum(name.endswith(".png") for name in names), 10)
        log = (self.folder / "verslag/HOST.log").read_text(encoding="utf-8")
        self.assertIn("Name=<pc> userId: NULL:<pc> platform", log)
        self.assertNotIn("My-PC", log)
        self.assertIn("Content/Developers/<user>/Collections", log)
        self.assertNotIn("JosVriend", log)

    def test_promod_match_without_problems(self):
        test = self.play(promod=True)
        self.assert_clean(test)
        self.assertTrue(all(not player.guns for player in test.players))

    def test_faults_in_the_knife_round_are_reported(self):
        for fault, text in (("no knife", "voor ronde 1 begint geen knife round"), ("knife shoots", "kan schieten in de knife round"),
                            ("knife counts", "de knife round telt mee"), ("no pick", "een kant kiezen met G")):
            with self.subTest(fault):
                test = self.play(fault, promod=True)
                self.assertTrue(any(text in entry for entry in self.texts), self.texts)
                self.assertFalse(test.steps[playtest.KNIFE_ROUND])
                self.assertTrue(test.steps["Match uitspelen"])

    def test_only_promod_hosts_with_a_knife_round(self):
        host = playtest.Player("HOST", playtest.BLUE, host=True)
        for pairing, promod, command in ((None, False, "ProMod.Host Crash SD OFF"), (3, False, "ProMod.Host Crash SD OFF 3"),
                                         (None, True, "ProMod.Host Crash SD ON 1 KNIFE"), (3, True, "ProMod.Host Crash SD ON 3 KNIFE")):
            machine = playtest.Machine(Path("run"), "game", [], pairing)
            self.assertTrue(machine.arguments(host, "127.0.0.1:17777", promod, Path("home"))[-1].endswith("," + command))

    def test_missing_warm_up_is_reported(self):
        self.play("no warm-up")
        self.assertTrue(any("HOST: staat na 5 seconden nog niet in de warm-up" in text for text in self.texts), self.texts)
        self.assertEqual(self.code, 1)

    def test_six_players(self):
        self.assert_clean(self.play(players=6))

    def test_broken_reload_names_the_weapon(self):
        self.play("reload")
        self.assertTrue(any("herladen met GUN A werkt niet" in text for text in self.texts), self.texts)
        self.assertEqual(self.code, 1)

    def test_crashed_player_does_not_stop_the_match(self):
        test = self.play("crash")
        self.assertTrue(any("SPELER-3: het spel stopte vanzelf (code 3)" in text for text in self.texts), self.texts)
        self.assertGreater(test.round, 2 if not test.steps.get("Match uitspelen") else 0)

    def test_broken_disconnect_is_reported_and_the_match_goes_on(self):
        test = self.play("disconnect")
        self.assertEqual(self.texts, ["SPELER-4: Disconnect in het menu brengt de speler niet terug in het hoofdmenu."])
        self.assertTrue(test.steps["Weggaan en opnieuw meedoen"])

    def test_different_score_is_reported(self):
        self.play("score")
        self.assertTrue(any("SPELER-2: ziet na ronde 1 een andere stand" in text for text in self.texts), self.texts)

    def test_missing_next_round_or_match_still_gives_a_report(self):
        self.play("stuck")
        self.assertTrue(any("de volgende ronde begint niet" in text for text in self.texts), self.texts)
        self.assertIn("niet getest", self.page)
        self.play("no next match")
        self.assertIn("na de match begint geen nieuwe match.", self.texts)

    def test_log_findings_and_private_paths(self):
        lines = ["[2026.12.22-10.00.00:000][  1]LogNet: Error: lost", "[2026.12.22-10.00.01:000][  9]LogNet: Error: lost",
                 "LogHttpListener: Error: HttpListener unable to bind to 127.0.0.1:8000",
                 "LogModelContextProtocol: Error: MCP server listener could not start on port 8000. See",
                 "Ensure condition failed: Slot", "LogTemp: Display: Error: no"]
        self.assertEqual(playtest.log_findings("\n".join(lines)),
                         [(playtest.CAREFUL, "LogNet: Error: lost"), (playtest.WRONG, "Ensure condition failed: Slot")])
        with patch("platform.node", return_value="Jos-Laptop"), patch.dict("os.environ", USERNAME="Jos de Vriend"):
            clean = playtest.private(Path("/x/run"))
        self.assertEqual(clean("Instance: 1 (JOS-LAPTOP-960), JosLaptop"), "Instance: 1 (<pc>-960), <pc>")
        self.assertEqual(clean(f"/X/run/a {Path.home()}/b"), "<test>/a <home>/b")

        self.assertEqual(clean('Metadata set : loginid="4a0c"\nLogInit: MachineId=4a0c\nRegisterDevice: DeviceId=0 Name=Keys'),
                         'Metadata set : loginid="<id>"\nLogInit: MachineId=<id>\nRegisterDevice: DeviceId=0 Name=Keys')
        self.assertEqual(clean("/Developers/JosdeVriend/x, Jos de Vriend, JosdeVriendin"), "/Developers/<user>/x, <user>, JosdeVriendin")

    def test_grenades_land_before_the_target_in_an_open_yard(self):
        for (pitch, reach), promod in ((playtest.THROW, False), (playtest.PROMOD_THROW, True)):
            speed, loft, gravity = (2387.6, 304.8, 2032) if promod else (1120, 180, 980)
            angle, dt = math.radians(pitch), .002
            x, z, vx, vz = 28 * math.cos(angle), 154 + 28 * math.sin(angle), speed * math.cos(angle), speed * math.sin(angle) + loft
            for _ in range(int(1.45 / dt)):
                vz -= gravity * dt
                x, z = x + vx * dt, z + vz * dt
                if z < 6 and vz < 0:
                    z, vx, vz = 6, vx * .5, vz * -.4
                    if math.hypot(vx, vz) < 70:
                        break
            self.assertTrue(200 < reach - x < 320 and x > 350, (promod, x))

    def test_standing_still_is_no_missing_player(self):
        self.play("stall")
        self.assertEqual(len(self.texts), 1, self.texts)
        self.assertIn("Het langst bij SPELER-2, 6 seconden in ronde 1", self.texts[0])
        self.assertEqual(self.code, 0)

    def test_shooting_after_a_deadly_frag(self):
        for fault in ("frag kills", "frag kills team"):
            with self.subTest(fault):
                self.assert_clean(self.play(fault))

    def test_loading_the_menu_is_no_hitch(self):
        test = self.play("slow menu")
        self.assert_clean(test)
        self.assertTrue(any("stil bij het wisselen van server of map" in text for _, text in test.story))

    def test_command_line_keeps_spaces_in_values(self):
        line = playtest.command_line("C:/My UE/Game.exe", ["C:/My Game/Game.uproject", "-game", "-PlayTest=C:/My Game/x"])
        self.assertEqual(line, '"C:/My UE/Game.exe" "C:/My Game/Game.uproject" -game -PlayTest="C:/My Game/x"')

    def test_real_process_reads_and_writes_lines(self):
        with tempfile.TemporaryDirectory() as name:
            home = Path(name) / "X-data"
            home.mkdir()
            script = ("import pathlib,sys,time; h=pathlib.Path(sys.argv[1]); c=h/'commands.txt'\n"
                      "while b'quit\\n' not in c.read_bytes(): time.sleep(.01)\n"
                      "(h/'state.jsonl').write_bytes(b'{\"t\":1}\\n{\"t\":2}\\n{\"t\"')")
            game = playtest.GameProcess("X", home, [sys.executable, "-c", script, str(home)], None)
            self.assertIsNone(game.poll())
            game.send("quit")
            self.assertEqual(game.process.wait(20), 0)
            self.assertEqual(game.poll(), {"t": 2})
            self.assertIsNone(game.poll())


if __name__ == "__main__":
    unittest.main()

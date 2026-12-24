"""Play a whole Search and Destroy match with several game processes on this PC and report what went wrong.

The report is in Dutch, for the players. See docs/multiplayer/playtest.md."""

import argparse
from datetime import datetime
import html
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
import zipfile

import unreal


WAITING, LIVE, PLANTED, ROUND_OVER, MATCH_OVER, STRATEGY, WARM_UP, KNIFE = range(8)
ELIMINATION, TIMEOUT, DETONATION, DEFUSED = range(1, 5)
BLUE, ORANGE = 1, 2
TEAMS = {BLUE: "Blue", ORANGE: "Orange"}
CLASSES = ("Assault", "Spec Ops", "Demolitions", "Sniper")
CLASS_LIMITS = (5, 2, 1, 1)
NO_CLASS = 255
DIGITS = dict(zip("0123456789.:", "Zero One Two Three Four Five Six Seven Eight Nine Period Colon".split()))
# An open strip of Crash and the attackers' start, both as a pawn centre in cm with a yaw.
RANGE = (3700, -2246, 110)
AWAY = (3975, -2246, 110, 180)
# The open yard behind that start. Flat, and nothing solid within three metres of the thrower or on the way to the target.
YARD = (5200, -2200, 110)
# Aim down, so that the grenade stops about three metres before the target: pitch and distance to the target in cm.
THROW, PROMOD_THROW = (-55, 650), (-65, 850)
# A game that reports nothing for this long stands still. The report mentions the longer ones.
STALL, LONG_STALL = 1, 2
WRONG, CAREFUL = "fout", "let op"
BASICS = ("Lopen, sprinten, bukken, liggen, leunen en springen", "Flash", "Frag")
DEFUSE = {site: f"Bom op {site.upper()} plaatsen en onschadelijk maken" for site in "ab"}
SHOOTING = "Iemand neerschieten"
KNIFE_ROUND = "Knife round en een kant kiezen"
STEPS = ("Spelen via het menu en Direct Connect", "Team kiezen", "Class kiezen", "Direct spawnen in de warm-up",
         "Klaar melden", KNIFE_ROUND, "Alle wapens",
         *BASICS, DEFUSE["a"], "Bom laten ontploffen", DEFUSE["b"], SHOOTING, "Weggaan en opnieuw meedoen", "Uitvallen en opnieuw meedoen",
         "Time-out", "Van kant wisselen", "Match uitspelen", "Volgende match laden", "Netjes afsluiten")
PROMOD_ONLY = {KNIFE_ROUND, "Time-out"}


class Stop(Exception):
    """The match cannot go on. The report is still written."""


class Player:
    def __init__(self, name, team, host=False, draws=False, menu=False):
        self.name, self.team, self.host, self.draws, self.menu = name, team, host, draws, menu
        self.game = None
        self.state = {}
        self.heard = 0.
        self.stall = 0.
        self.seat = None
        self.away = False
        self.guns = []
        self.wanted = None

    def send(self, *words):
        self.game.send(" ".join(str(word) for word in words))

    def key(self, key, seconds=.08):
        self.send("key", key, seconds)

    def look(self, pitch, yaw):
        self.send("look", pitch, yaw)

    @property
    def slot(self):
        return self.state.get("slot", 0)

    @property
    def match(self):
        return self.state.get("match", {})

    def sees(self, slot):
        return next((entry for entry in self.match.get("players", ()) if slot and entry["slot"] == slot), {})

    @property
    def me(self):
        return self.sees(self.slot)

    @property
    def alive(self):
        # A body lies on the field for a moment after a death.
        return self.me.get("alive", False) and self.me.get("health", 1) > 0

    @property
    def playing(self):
        return self.alive and self.match.get("phase") in (LIVE, PLANTED, KNIFE)


def distance(a, b):
    return math.dist(a, b) if a and b else math.inf


class PlayTest:
    """The match itself. Everything that waits is a generator, one step per tick of every process."""

    def __init__(self, machine, players=4, promod=False, minutes=None, address="127.0.0.1:17777"):
        self.machine, self.promod, self.address = machine, promod, address
        self.limit = 60 * (minutes or (22 if promod else 12))
        self.half = 10 if promod else 6
        self.first = BLUE
        self.players = [Player("HOST" if i == 0 else f"SPELER-{i + 1}", BLUE if i % 2 == 0 else ORANGE,
                               host=i == 0, draws=i < 2, menu=i == 1) for i in range(players)]
        self.host = self.players[0]
        self.problems, self.steps, self.story, self.pictures = [], {}, [], []
        self.round = 0
        self.gun_count = 0
        self.stopping = False
        self.gathering = True
        self.stalled = 0.
        self.stalls = []
        self.without_model = []

    # Report

    def say(self, text):
        self.story.append((self.machine.now(), text))
        print(f"{self.machine.now():6.0f} s  {text}", flush=True)

    def step(self, name, good):
        self.steps[name] = bool(good) and self.steps.get(name, True)

    def problem(self, text, who=None, level=WRONG):
        label = f"{who.name}: {text}" if who else text
        if any(entry["text"] == label for entry in self.problems):
            return
        picture = self.picture(label, who) if self.host.game else None
        self.problems.append({"level": level, "time": self.machine.now(), "round": self.round, "text": label, "picture": picture})
        self.say(f"{level.upper()}: {label}")

    def picture(self, caption, who=None):
        who = who if who and who.draws and who in self.players else self.host
        if not who.state.get("draws") or who.game.exit_code() is not None:
            return None
        name = f"{len(self.pictures) + 1:02d}-{who.name.lower()}.png"
        who.send("shot", name)
        self.pictures.append((who, name, caption))
        return name

    # Time

    def tick(self):
        before = self.machine.now()
        self.machine.sleep(.1)
        now = self.machine.now()
        if any(player.state and player.game and now - player.heard > STALL for player in self.players):
            self.stalled += now - before
        for player in list(self.players):
            if not player.game:
                continue
            state = player.game.poll()
            if state:
                # Loading a map takes a while too, but then the player was not in a match yet.
                gap = now - player.heard
                if player.match and gap > LONG_STALL:
                    loading = any(state.get(key) != player.state.get(key) for key in ("net", "map"))
                    self.say(f"{player.name} stond {gap:.0f} seconden stil" + (" bij het wisselen van server of map." if loading else "."))
                    if not loading:
                        self.stalls.append((gap, player.name, self.round))
                player.state, player.heard = state, now
            code = player.game.exit_code()
            if code is not None and not self.stopping:
                self.players.remove(player)
                self.problem(f"het spel stopte vanzelf (code {code}). Kijk in {player.game.name}.log.", player)
                if player.host:
                    raise Stop("de host is weg")
                continue
            if now - player.heard > 90 and not self.stopping:
                self.players.remove(player)
                self.problem("het spel geeft al 90 seconden geen antwoord.", player)
                player.game.kill()
                if player.host:
                    raise Stop("de host reageert niet")
                continue
            if player.seat and not self.stopping:
                next(player.seat)
        if now > self.limit and not self.stopping:
            raise Stop(f"de test duurde langer dan {self.limit / 60:.0f} minuten")

    def run(self, work):
        while True:
            try:
                next(work)
            except StopIteration as end:
                return end.value
            self.tick()

    def until(self, test, seconds):
        """The time in which a game stands still does not count, so a busy PC is no error of the game."""
        end = self.machine.now() - self.stalled + seconds
        while not test():
            if self.machine.now() - self.stalled >= end:
                return False
            yield
        return True

    def pause(self, seconds):
        yield from self.until(lambda: False, seconds)

    @staticmethod
    def together(*works):
        """Run several scenes at the same time."""
        works = list(works)
        while works:
            for work in list(works):
                try:
                    next(work)
                except StopIteration:
                    works.remove(work)
            if works:
                yield

    # Joining. This runs for every player during the whole test, so a late or returning player needs nothing else.

    def start(self, player):
        player.game = self.machine.start(player, self.address, self.promod)
        player.state, player.heard, player.away = {}, self.machine.now(), False
        player.seat = self.take_seat(player)

    def take_seat(self, player):
        named = -math.inf
        while True:
            yield
            state = player.state
            if player.away or not state or state.get("busy"):
                continue
            if not player.host and state["net"] != "client":
                yield from self.join(player)
                continue
            match, me = player.match, player.me
            if not match:
                continue
            if state.get("pick"):
                # The match starts once both teams have a player and all are ready. Blue waits until everybody has arrived.
                if not self.gathering or player.team != BLUE:
                    yield from self.pick_team(player)
                continue
            if not me:
                continue
            if me["name"] != player.name and self.machine.now() - named > 5:
                named = self.machine.now()
                player.send("name", player.name)
            if me["class"] == NO_CLASS and (match["promod"] or not me["spawns"]):
                yield from self.pick_class(player)
            elif match["paused"] and me["spawns"] and not me["ready"]:
                if match["phase"] == WARM_UP:
                    spawned = yield from self.until(lambda: player.me.get("alive") or player.match.get("phase") != WARM_UP, 5)
                    self.step("Direct spawnen in de warm-up", spawned)
                    if not spawned:
                        self.problem("staat na 5 seconden nog niet in de warm-up.", player)
                yield from self.pause(.5)
                if player.me.get("ready"):
                    continue
                player.key("F")
                if (yield from self.until(lambda: player.me.get("ready") or not player.match.get("paused"), 4)):
                    self.step("Klaar melden", True)
                else:
                    self.step("Klaar melden", False)
                    self.problem("klaar melden met F werkt niet.", player)

    def join(self, player):
        if player.menu:
            player.menu = False
            if not (yield from self.until(lambda: player.state["page"] == "home", 20)):
                self.problem("het hoofdmenu verschijnt niet na het starten.", player)
            yield from self.pause(1)
            for key in ("Down", "Down", "Down", "Enter"):
                player.key(key)
                yield from self.pause(.3)
            found = yield from self.until(lambda: player.state["page"] == "servers", 3)
            for key in ("Down", "Down", "Enter", *(DIGITS[letter] for letter in self.address)):
                player.key(key, .05)
                yield from self.pause(.2)
            self.picture("Het adres van de host is ingetypt bij Direct Connect.", player)
            yield from self.pause(.3)
            player.key("Enter")
            joined = found and (yield from self.until(lambda: player.state["net"] == "client", 40))
            self.step("Spelen via het menu en Direct Connect", joined)
            if joined:
                self.say(f"{player.name} doet mee via het menu.")
                return
            self.problem(f"meedoen via Server Browser en Direct Connect lukt niet. Melding: {player.state['status']}", player)
        player.send("connect", self.address)
        yield from self.pause(1)
        if (yield from self.until(lambda: player.state["net"] == "client", 40)):
            self.say(f"{player.name} doet mee.")
        else:
            self.problem(f"verbinden met de host lukt niet. Melding: {player.state['status']}", player)
            player.send("leave")
            yield from self.pause(5)

    def pick_team(self, player):
        opened = yield from self.until(lambda: player.state["page"] == "team" or not player.state.get("pick"), 8)
        if not opened:
            self.problem("het scherm om een team te kiezen verschijnt niet.", player)
        yield from self.pause(.5)
        player.key("Left" if player.team == BLUE else "Right")
        yield from self.pause(.2)
        player.key("Enter")
        good = yield from self.until(lambda: player.slot > 0, 6)
        self.step("Team kiezen", opened and good)
        if not good:
            self.problem(f"team {TEAMS[player.team]} kiezen in het menu werkt niet.", player)
            player.send("team", player.team)
            yield from self.until(lambda: player.slot > 0, 6)
        elif (BLUE if player.slot <= 5 else ORANGE) != player.team:
            self.step("Team kiezen", False)
            self.problem(f"koos {TEAMS[player.team]}, maar zit in het andere team.", player)

    def chosen(self, player):
        return lambda: player.me.get("class", NO_CLASS) != NO_CLASS if self.promod else bool(player.me.get("spawns"))

    def pick_class(self, player):
        # A standard match offers the own loadout on key five, with every weapon.
        chosen = self.chosen(player)
        opened = yield from self.until(lambda: player.state["page"] == "classes" or chosen(), 8)
        if not opened:
            self.problem("het scherm om een class te kiezen verschijnt niet.", player)
        yield from self.pause(.5)
        player.key("Enter" if self.promod else "Five")
        good = yield from self.until(chosen, 6)
        self.step("Class kiezen", opened and good)
        if not good:
            self.problem("een class kiezen in het menu werkt niet.", player)
            player.send(*("class", 0) if self.promod else ("loadout", 0, 0))
            yield from self.until(chosen, 6)

    # Rounds

    def live(self, wait=150):
        """Wait for the next live round with everybody in it."""
        old = self.round
        match = lambda: self.host.match
        seated = []

        def begins():
            if match().get("phase") == LIVE and match()["round"] != old:
                return True
            seated[:] = [player for player in self.players if player.slot]
            return False

        if not (yield from self.until(begins, wait)):
            self.problem(f"de volgende ronde begint niet binnen {wait} seconden.")
            raise Stop("er begint geen nieuwe ronde")
        self.round = match()["round"]
        self.say(f"Ronde {self.round} begint, stand Blue {match()['blue']} - {match()['orange']} Orange.")
        expected = self.first if self.round <= self.half else BLUE + ORANGE - self.first
        if match()["attackers"] != expected:
            self.problem(f"in ronde {self.round} valt het verkeerde team aan.")
        if self.round == self.half + 1:
            self.step("Van kant wisselen", match()["attackers"] == expected)
        # The others hear of the new round a little later than the host. Until then they still see the old one.
        for player in seated:
            if player in self.players and not (yield from self.until(
                    lambda: (player.playing and player.match["round"] == self.round) or match()["phase"] != LIVE, 3)):
                self.problem(f"staat niet in het veld bij het begin van ronde {self.round}.", player)

    def finish(self, winner, result=ELIMINATION):
        """Wait for the end of the round and compare what every player sees."""
        host = self.host
        if not (yield from self.until(lambda: host.match["phase"] in (ROUND_OVER, MATCH_OVER), 6)):
            self.problem(f"ronde {self.round} stopt niet terwijl die voorbij hoort te zijn.")
            raise Stop("de ronde stopt niet")
        seen = lambda player: [player.match.get(name) for name in ("round", "blue", "orange", "result", "winner")]
        if winner and [host.match["winner"], host.match["result"]] != [winner, result]:
            self.problem(f"ronde {self.round} hoort gewonnen te zijn door {TEAMS[winner]}, maar het spel zegt iets anders.")
        # The score stays up for at least five seconds.
        for player in [entry for entry in self.players if not entry.host and entry.slot]:
            if not (yield from self.until(lambda: seen(player) == seen(host), 2)):
                self.problem(f"ziet na ronde {self.round} een andere stand of uitslag dan de host.", player)

    def clear(self, winner):
        """End a round fast. The host takes the other team out."""
        for player in self.players:
            if player.team != winner and self.host.sees(player.slot).get("alive"):
                self.host.send("remove", player.slot)
        # A lost connection can leave a player without a process on the field.
        known = {player.slot for player in self.players}
        for entry in self.host.match["players"]:
            if entry["alive"] and entry["slot"] not in known and (entry["slot"] <= 5) != (winner == BLUE):
                self.host.send("remove", entry["slot"])
        yield from self.finish(winner)

    def place(self, player, x, y, z, yaw):
        self.host.send("place", player.slot, x, y, z, yaw)
        yield from self.pause(.5)

    def living(self, team):
        """The host knows of a death first, so it has to agree."""
        return [player for player in self.players if player.team == team and player.playing
                and self.host.sees(player.slot).get("alive")]

    def pair(self, shooter_team):
        """One living player of each team, with a joined player as the first choice for the active part."""
        shooters, targets = self.living(shooter_team), self.living(ORANGE + BLUE - shooter_team)
        return (shooters[-1], targets[0]) if shooters and targets else (None, None)

    # The knife round, in ProMod before round one

    def knife_round(self, winner, attack):
        """One team wins with the knife and picks its side. Nothing of it may count."""
        host, count = self.host, len(self.problems)
        self.first = BLUE
        started = yield from self.until(lambda: host.match.get("phase") in (KNIFE, STRATEGY, LIVE), 150)
        if not started or host.match["phase"] != KNIFE:
            self.step(KNIFE_ROUND, False)
            self.problem("voor ronde 1 begint geen knife round.")
            return
        self.say("De knife round begint.")
        for player in list(self.players):
            if player.slot and not (yield from self.until(lambda: player.playing, 3)):
                self.problem("staat niet in het veld bij het begin van de knife round.", player)
        striker, victim = self.pair(winner)
        if striker:
            yield from self.strike(striker, victim)
        else:
            self.problem("in de knife round mist een team een speler.")
        yield from self.clear(winner)
        if host.match["blue"] + host.match["orange"] or any(entry["kills"] for entry in host.match["players"]):
            self.problem("de knife round telt mee voor de stand of de kills.")
        picker = next((player for player in reversed(self.players) if player.team == winner and player.slot), None)
        key = "F" if attack else "G"
        if picker:
            picker.key(key)
        # Without a pick the round only starts after fifteen seconds, with Blue as attackers.
        if picker and (yield from self.until(lambda: host.match["round"] == 1, 5)):
            expected = winner if attack else BLUE + ORANGE - winner
            self.say(f"{picker.name} kiest {'aanvallen' if attack else 'verdedigen'} voor {TEAMS[winner]}.")
            if host.match["attackers"] != expected:
                self.problem(f"{TEAMS[winner]} koos een kant met {key}, maar het verkeerde team valt aan.")
            self.first = host.match["attackers"]
        else:
            self.problem(f"een kant kiezen met {key} na de knife round werkt niet.", picker)
        self.step(KNIFE_ROUND, len(self.problems) == count)

    def strike(self, striker, victim):
        """The fire button may only use the knife: nothing happens at 3.6 metres, and one strike kills up close."""
        slot = victim.slot
        dead = lambda: not self.host.sees(slot).get("alive")
        yield from self.place(striker, *RANGE, 180)
        yield from self.place(victim, RANGE[0] - 360, *RANGE[1:], 0)
        striker.look(-7, 180)
        yield from self.pause(.5)
        ammo, health = striker.me.get("ammo"), self.host.sees(slot).get("health")
        striker.key("LeftMouseButton", .1)
        yield from self.pause(1.2)
        if dead() or self.host.sees(slot).get("health") != health or striker.me.get("ammo") != ammo:
            self.problem("kan schieten in de knife round.", striker)
        if dead():
            return
        yield from self.place(victim, RANGE[0] - 110, *RANGE[1:], 0)
        self.picture(f"{striker.name} valt {victim.name} aan met het mes.", victim)
        for _ in range(3):
            striker.key("LeftMouseButton", .1)
            if (yield from self.until(dead, 1.2)):
                self.say(f"{striker.name} raakt {victim.name} met het mes.")
                return
        self.problem(f"kan {victim.name} op 1,1 meter niet raken met het mes.", striker)

    # Weapons

    def share_guns(self):
        facts = self.host.state
        self.without_model = [name for i, name in enumerate(facts["weapons"]) if i not in facts["models"]]
        if self.promod:
            pairs = [(kind, gun) for kind, guns in enumerate(facts["classes"]) for gun in guns]
            sidearms = facts["sidearms"]
            for i, (kind, gun) in enumerate(pairs):
                self.players[i % len(self.players)].guns.append((kind, gun, sidearms[i % len(sidearms)]))
            self.gun_count = len(pairs) + len(sidearms)
        else:
            guns, size = facts["models"], math.ceil(len(facts["models"]) / len(self.players))
            for i, player in enumerate(self.players):
                player.guns = list(guns[i * size:(i + 1) * size])
            self.gun_count = len(guns)
        self.say(f"{self.gun_count} wapens te testen.")

    def label(self, gun):
        names = self.host.state.get("weapons", ())
        return names[gun] if gun is not None and 0 <= gun < len(names) else "geen wapen"

    def arm(self):
        """ProMod: take the next class and weapon for the next round, within the limits of a team."""
        taken = {}
        for player in self.players:
            count = taken.setdefault(player.team, [0] * len(CLASSES))
            choice = next((entry for entry in player.guns if count[entry[0]] < CLASS_LIMITS[entry[0]]), None)
            player.wanted = choice
            count[choice[0] if choice else 0] += 1
        # Free the scarce classes first.
        for player in sorted(self.players, key=lambda entry: -CLASS_LIMITS[entry.wanted[0] if entry.wanted else 0]):
            if player.wanted:
                player.send("arms", *player.wanted)
                player.send("class", player.wanted[0])
            else:
                player.send("class", 0)

    def test_guns(self, player, spare=20):
        """Each player tests an own share, for as long as this round allows."""
        if self.promod:
            wanted, player.wanted = player.wanted, None
            if not wanted or not player.playing:
                return
            kind, gun, sidearm = wanted
            if player.me["class"] != kind:
                return
            player.guns.remove(wanted)
            for key, expected in (("One", gun), ("Two", sidearm)):
                player.key(key)
                if (yield from self.until(lambda: player.me.get("gun") == expected or not player.playing, 2)):
                    yield from self.try_gun(player, expected)
                else:
                    self.step("Alle wapens", False)
                    self.problem(f"koos {self.label(expected)} bij {CLASSES[kind]}, maar heeft {self.label(player.me.get('gun'))}.", player)
            return
        while player.guns and player.playing and (self.host.match["phase"] == PLANTED or self.host.match["left"] > spare):
            gun = player.guns[0]
            for _ in range(3 * len(self.host.state["models"])):
                if player.me.get("gun") == gun or not player.playing:
                    break
                before = player.me.get("gun")
                player.key("Gamepad_DPad_Left")
                yield from self.until(lambda: player.me.get("gun") != before, 1)
            if not player.playing:
                return
            if player.me.get("gun") != gun:
                player.guns.pop(0)
                self.step("Alle wapens", False)
                self.problem(f"kan {self.label(gun)} niet pakken.", player)
            elif (yield from self.try_gun(player, gun)):
                player.guns.pop(0)

    def try_gun(self, player, gun):
        """Aim, fire into the ground and reload. False means that the round ended first."""
        name = self.label(gun)
        mine = lambda key: player.me.get(key, 0)
        yield from self.pause(.6)
        player.look(-55, player.me.get("yaw", 0))
        player.key("RightMouseButton", 1.6)
        aims = yield from self.until(lambda: mine("aim") > .8, 1.5)
        before = mine("ammo")
        fired = False
        for _ in range(3):
            if not player.playing:
                return False
            player.key("LeftMouseButton", .1)
            fired = yield from self.until(lambda: mine("ammo") < before, 1)
            if fired:
                break
        if player.draws and fired:
            self.picture(f"{name}, net geschoten.", player)
        yield from self.pause(.4)
        left, reloaded = mine("ammo"), False
        for _ in range(4):
            if not player.playing:
                return False
            player.key("R")
            reloaded = yield from self.until(lambda: mine("ammo") > left, 1.5)
            if not reloaded and mine("reloading"):
                reloaded = yield from self.until(lambda: mine("ammo") > left, 9)
            if reloaded:
                break
        if not player.playing:
            return False
        yield from self.until(lambda: not mine("reloading"), 5)
        for good, text in ((aims, "richten"), (fired, "schieten"), (reloaded or not fired, "herladen")):
            if not good:
                self.problem(f"{text} met {name} werkt niet.", player)
        self.step("Alle wapens", aims and fired and reloaded)
        return True

    # Scenes

    def movement(self):
        player = next((entry for entry in self.players if not entry.host and entry.playing), None)
        if not player:
            self.say("Bewegingen overgeslagen: geen andere speler dan de host staat in het veld.")
            return
        self.say(f"{player.name} probeert de bewegingen.")
        good = True

        def expect(text, test, seconds=1.5):
            """The player and the host have to agree, or others see something else on their screen."""
            nonlocal good
            for who, where in ((player, "op het eigen scherm"), (self.host, "bij de host")):
                if not (yield from self.until(lambda: test(who.sees(player.slot)), seconds)) and player.playing:
                    good = False
                    self.problem(f"{text} is niet te zien {where}.", player)

        yield from self.place(player, *RANGE, 180)
        start = player.me.get("at")
        player.key("W", .7)
        yield from expect("lopen", lambda seen: 100 < distance(seen.get("at"), start) < 2000)
        yield from self.pause(.8)
        gap = distance(player.me.get("at"), self.host.sees(player.slot).get("at"))
        if gap > 60 and player.playing:
            good = False
            self.problem(f"staat bij de host {gap:.0f} cm verderop dan op het eigen scherm.", player)
        yield from self.place(player, *RANGE, 180)
        player.key("W", 1.2)
        yield
        player.key("LeftShift", 1.1)
        yield from expect("sprinten", lambda seen: seen.get("sprint"), .9)
        yield from self.pause(1.2)
        for key, field, text in (("C", "crouch", "bukken"), ("X", "prone", "liggen")):
            player.key(key)
            yield from expect(text, lambda seen: seen.get(field))
            if player.draws:
                self.picture(f"{text.capitalize()}.", player)
            yield from self.pause(.6)
            player.key(key)
            yield from expect(f"opstaan na {text}", lambda seen: seen and not seen.get("crouch") and not seen.get("prone"), 2)
            yield from self.pause(.3)
        for key, text in (("Q", "links leunen"), ("E", "rechts leunen")):
            player.key(key, .9)
            yield from expect(text, lambda seen: seen.get("lean"), .7)
            yield from self.pause(.8)
        height = player.me.get("at", (0, 0, 0))[2]
        player.key("SpaceBar")
        yield from expect("springen", lambda seen: seen.get("at", (0, 0, 0))[2] > height + 15, .9)
        yield from self.pause(.8)
        self.step("Lopen, sprinten, bukken, liggen, leunen en springen", good)

    def grenade(self, frag):
        thrower, victim = self.pair(BLUE)
        if not thrower:
            self.say(f"{'Frag' if frag else 'Flash'} overgeslagen: niet van elk team staat iemand in het veld.")
            return
        name, key, field = ("Frag", "Four", "frags") if frag else ("Flash", "Five", "flashes")
        pitch, reach = PROMOD_THROW if self.promod else THROW
        yield from self.place(thrower, *YARD, 180)
        yield from self.place(victim, YARD[0] - reach, *YARD[1:], 0)
        thrower.look(pitch, 180)
        victim.look(0, 0)
        yield from self.pause(.4)
        if not thrower.me.get(field):
            self.step(name, False)
            self.problem(f"heeft geen {name.lower()} bij het begin van de ronde.", thrower)
            return
        health = victim.me.get("health", 0)
        thrower.key(key, .06)
        good = True
        for who in list(self.players):
            seen = lambda: any(entry["frag"] == frag for entry in who.match.get("grenades", ()))
            if not (yield from self.until(seen, 1)):
                good = False
                self.problem(f"ziet de {name.lower()} van {thrower.name} niet vliegen.", who)
        if thrower.me.get(field):
            good = False
            self.problem(f"houdt de {name.lower()} na het gooien.", thrower)
        hit = (lambda: not victim.alive or victim.me["health"] < health) if frag else (lambda: victim.me.get("blind", 0) > .15)
        if not (yield from self.until(hit, 5)):
            good = False
            self.problem(f"merkt niets van een {name.lower()} die ongeveer 3 meter voor de voeten hoort te stoppen. Kijk op de beelden waar die bleef.", victim, CAREFUL)
        self.picture(f"{name} van {thrower.name} naar {victim.name}.", victim)
        yield from self.pause(.5)
        self.step(name, good)

    def carry(self):
        """The attacker with the bomb case. In ProMod it lies on the ground first."""
        attackers = self.host.match["attackers"]
        carrier = lambda: next((entry for entry in self.living(attackers) if entry.state.get("carrier")), None)
        yield from self.until(carrier, 1)
        for _ in range(3):
            if carrier() or not self.host.match["dropped"] or not self.living(attackers):
                break
            player = self.living(attackers)[-1]
            x, y, z = self.host.match["case"]
            yield from self.place(player, x, y, z + 105, 0)
            player.key("F")
            yield from self.until(carrier, 2)
        if not carrier():
            self.problem("geen enkele aanvaller heeft de bomkoffer, en oppakken lukt niet.")
        return carrier()

    def hold(self, player, site, seconds, done):
        x, y, z = self.host.match[site]
        yield from self.place(player, x - 120, y, z + 105, 0)
        yield from self.pause(.4)
        player.key("F", seconds)
        yield from self.pause(seconds / 2)
        self.picture(f"{player.name} is bezig bij bomplek {site.upper()}.", player)
        return (yield from self.until(done, seconds / 2 + 2))

    def plant(self, site):
        planter = yield from self.carry()
        if not planter:
            return None
        if not (yield from self.hold(planter, site, 6, lambda: self.host.match["phase"] == PLANTED)):
            self.problem(f"de bom plaatsen op {site.upper()} lukt niet.", planter)
            return None
        for player in list(self.players):
            if player.slot and not (yield from self.until(lambda: player.match.get("phase") == PLANTED, 2)):
                self.problem(f"ziet niet dat de bom op {site.upper()} geplaatst is.", player)
        self.say(f"{planter.name} heeft de bom op {site.upper()} geplaatst.")
        yield from self.place(planter, *AWAY)
        return planter

    def defuse_round(self, site="a"):
        attackers = self.host.match["attackers"]
        name = DEFUSE[site]
        planter = yield from self.plant(site)
        defenders = self.living(BLUE + ORANGE - attackers)
        if not planter or not defenders:
            self.step(name, False)
            yield from self.clear(attackers)
            return
        good = yield from self.hold(defenders[0], site, 8, lambda: self.host.match["phase"] != PLANTED)
        self.step(name, good)
        if not good:
            self.problem("de bom onschadelijk maken lukt niet.", defenders[0])
            yield from self.until(lambda: self.host.match["phase"] != PLANTED, 45)
        yield from self.finish(BLUE + ORANGE - attackers if good else None, DEFUSED)

    def explosion_round(self, site="b"):
        attackers = self.host.match["attackers"]
        name = "Bom laten ontploffen"
        if not (yield from self.plant(site)):
            self.step(name, False)
            yield from self.clear(attackers)
            return
        # Nobody stays near the bomb. The wait is long enough for more weapons.
        busy = [] if self.promod else [self.test_guns(player) for player in self.players]
        yield from self.together(self.until(lambda: self.host.match["phase"] != PLANTED, 50), *busy)
        good = self.host.match["phase"] != PLANTED
        self.step(name, good)
        self.picture("Net na de ontploffing.")
        yield from self.finish(attackers, DETONATION)

    def shooting_round(self, winner=BLUE):
        """A joined player shoots somebody. This covers aim, hits, damage and the kill on every screen."""
        shooter, victim = self.pair(winner)
        if not shooter:
            yield from self.clear(winner)
            return
        yield from self.place(shooter, *RANGE, 180)
        yield from self.place(victim, RANGE[0] - 360, *RANGE[1:], 0)
        shooter.look(-7, 180)
        slot = victim.slot
        shooter.key("RightMouseButton", 12)
        yield from self.pause(1)
        self.picture(f"{shooter.name} richt op {victim.name}.", shooter)
        dead = lambda: not self.host.sees(slot).get("alive")
        if dead() or not shooter.playing:
            shooter.key("RightMouseButton", 0)
            self.say("Neerschieten overgeslagen: een van de twee was al dood voor het eerste schot.")
            yield from self.clear(winner)
            return
        kills = self.host.sees(shooter.slot).get("kills", 0)
        for _ in range(16):
            if dead():
                break
            shooter.key("LeftMouseButton", .1)
            yield from self.until(dead, .45)
        good = dead()
        shooter.key("RightMouseButton", 0)
        if not good:
            self.problem(f"kan {victim.name} op 3,6 meter niet neerschieten. "
                         f"{victim.name} heeft nog {self.host.sees(slot).get('health', 0):.0f} health.", shooter)
        else:
            for who in list(self.players):
                if who.slot and not (yield from self.until(lambda: who.sees(shooter.slot).get("kills", 0) > kills, 2)):
                    good = False
                    self.problem(f"ziet de kill van {shooter.name} niet op het scorebord.", who)
            self.say(f"{shooter.name} schiet {victim.name} neer.")
        self.step(SHOOTING, good)
        yield from self.clear(winner)

    def comes_back(self, player, name):
        back = lambda: any(entry["name"] == player.name and entry["slot"] for entry in self.host.match["players"])
        good = yield from self.until(back, 60)
        self.step(name, good)
        if not good:
            self.problem("komt niet terug in de match.", player)
        else:
            self.say(f"{player.name} is terug.")

    def leave_and_return(self):
        player, name = self.players[-1], "Weggaan en opnieuw meedoen"
        if player.host:
            return
        self.say(f"{player.name} verlaat de server.")
        player.away = True
        home = lambda: player.state["net"] == "alone" and player.state["page"] == "home"
        player.key("Escape")
        yield from self.until(lambda: player.state["page"] == "home", 3)
        player.key("Six")
        yield from self.until(lambda: player.state["page"] == "leave", 3)
        player.key("Two")
        if not (yield from self.until(home, 20)):
            self.problem("Disconnect in het menu brengt de speler niet terug in het hoofdmenu.", player)
            player.send("leave")
            yield from self.until(home, 20)
        gone = lambda: all(entry["name"] != player.name for entry in self.host.match["players"])
        if not (yield from self.until(gone, 10)):
            self.problem(f"de host houdt de plek van {player.name} bezet nadat die wegging.")
        player.away = False
        yield from self.comes_back(player, name)

    def drop_and_return(self):
        """The hard way: the process is gone at once, as with a crash or a lost connection."""
        joined = [player for player in self.players if not player.host and not player.draws]
        if not joined:
            return
        old, name = joined[0], "Uitvallen en opnieuw meedoen"
        self.say(f"{old.name} valt plots uit.")
        self.players.remove(old)
        old.game.expected = True
        old.game.kill()
        new = Player(f"{old.name}-T", old.team)
        new.guns = old.guns
        self.players.append(new)
        self.start(new)
        gone = lambda: all(entry["name"] != old.name for entry in self.host.match["players"])
        if not (yield from self.until(gone, 35)):
            self.problem(f"de host houdt de plek van {old.name} na 35 seconden nog bezet.")
        yield from self.comes_back(new, name)

    def timeout(self):
        player = self.living(ORANGE)[-1] if self.living(ORANGE) else self.host
        player.send("timeout")
        good = True
        for who in list(self.players):
            if not (yield from self.until(lambda: who.match.get("timeout") == player.team, 2)):
                good = False
                self.problem(f"ziet de time-out van {TEAMS[player.team]} niet.", who)
        self.say(f"{TEAMS[player.team]} vraagt een time-out. Die begint na deze ronde.")
        self.step("Time-out", good)

    def guns_together(self):
        yield from self.together(*(self.test_guns(player) for player in list(self.players)))

    # The whole match

    def match(self):
        self.start(self.host)
        if not (yield from self.until(lambda: self.host.state.get("net") == "host" and self.host.match, 240)):
            raise Stop("de host start de match niet")
        self.say(f"De host staat klaar op {self.host.state['map']}.")
        for player in self.players[1:]:
            self.start(player)
        if not (yield from self.until(lambda: all(player.match for player in self.players), 240)):
            self.problem("niet iedereen is na 4 minuten op de server.")
        self.gathering = False
        ready = lambda player: player.slot and self.chosen(player)()
        if not (yield from self.until(lambda: all(map(ready, self.players)), 40)):
            self.problem("niet iedereen heeft na 40 seconden een team en een class.")
        self.share_guns()
        if self.promod:
            self.arm()
            yield from self.knife_round(ORANGE, attack=False)
        basics = (self.movement, lambda: self.grenade(False), lambda: self.grenade(True))
        # Quiet scenes come first in a round. The last one ends it.
        plan = {
            1: ((self.guns_together,), self.defuse_round),
            2: ((), self.explosion_round),
            3: (basics, self.shooting_round),
            4: ((self.leave_and_return,), None),
            5: ((self.drop_and_return,), None),
            6: ((self.guns_together,), self.shooting_round),
        }
        while True:
            yield from self.live()
            quiet, ending = plan.get(self.round, ((), None))
            if self.round > 6:
                # A round can end early. Try again what was not reached.
                quiet = [scene for scene, name in zip(basics, BASICS) if name not in self.steps]
                if self.round > self.half and DEFUSE["b"] not in self.steps:
                    ending = lambda: self.defuse_round("b")
                elif SHOOTING not in self.steps:
                    ending = self.shooting_round
            for scene in quiet:
                if self.host.match["phase"] == LIVE:
                    yield from scene()
            if self.promod:
                if self.round == 7:
                    yield from self.timeout()
                yield from self.guns_together()
            elif self.round > 6 and any(player.guns for player in self.players):
                yield from self.guns_together()
            if self.host.match["phase"] not in (LIVE, PLANTED):
                yield from self.finish(None)
            else:
                # Blue stays one round short of an early end until the sides have changed.
                yield from (ending() if ending else self.clear(BLUE))
            if self.promod:
                self.arm()
            if self.host.match["phase"] == MATCH_OVER:
                break
        self.step("Match uitspelen", True)
        self.say(f"Match voorbij, Blue {self.host.match['blue']} - {self.host.match['orange']} Orange.")
        yield from self.pause(1.5)
        for player in self.players[:2]:
            self.picture("De eindstand.", player)
        left = {self.label(entry[1] if self.promod else entry) for player in self.players for entry in player.guns}
        if left:
            self.problem(f"niet aan toe gekomen: {', '.join(sorted(left))}.", level=CAREFUL)
        yield from self.next_match()

    def next_match(self):
        fresh = lambda: self.host.match.get("phase") not in (None, MATCH_OVER) and not self.host.match["blue"] + self.host.match["orange"]
        name = "Volgende match laden"
        if not (yield from self.until(fresh, 90)):
            self.step(name, False)
            self.problem("na de match begint geen nieuwe match.")
            return
        self.round = 0
        count = len(self.problems)
        if self.promod:
            # The other choice, which swaps the usual sides.
            yield from self.knife_round(ORANGE, attack=True)
        yield from self.live()
        yield from self.pause(1)
        self.picture("De volgende match.")
        self.step(name, len(self.problems) == count and all(player.alive for player in self.players))
        self.say(f"De volgende match draait op {self.host.state['map']} met {len(self.players)} spelers.")

    def play(self):
        try:
            self.run(self.match())
        except Stop as reason:
            self.problem(f"de test is eerder gestopt: {reason}.")
        except KeyboardInterrupt:
            self.problem("de test is met de hand gestopt.")
        finally:
            self.close()

    def close(self):
        self.stopping = True
        if self.stalls:
            seconds, name, at = max(self.stalls)
            self.problem(f"het spel stond {len(self.stalls)} keer langer dan {LONG_STALL} seconden stil. Het langst bij {name}, "
                         f"{seconds:.0f} seconden in ronde {at}. Dat komt door een drukke pc of door een hapering in het spel. "
                         "Test nog eens terwijl de pc niets anders doet.", level=CAREFUL)
        good = True
        running = [player for player in reversed(self.players) if player.game]
        # Give the last pictures a moment.
        self.run(self.pause(1.5))
        for player in running:
            if player.game.exit_code() is None:
                player.send("quit")
                if not self.run(self.until(lambda: player.game.exit_code() is not None, 25)):
                    good = False
                    self.problem("sluit niet af en is hard gestopt.", player)
                    player.game.kill()
            if player.game.exit_code() and not player.game.expected:
                good = False
        self.step("Netjes afsluiten", good)


# Real processes

class GameProcess:
    def __init__(self, name, folder, command, environment):
        self.name, self.folder, self.expected = name, folder, False
        self.log = folder.parent / f"{name}.log"
        self.commands, self.answers = folder / "commands.txt", folder / "state.jsonl"
        self.commands.touch()
        self.read, self.rest = 0, b""
        self.process = subprocess.Popen(command, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def send(self, line):
        # The game can have the file open for reading at this moment.
        for attempt in range(50):
            try:
                with self.commands.open("ab") as file:
                    file.write(line.encode() + b"\n")
                return
            except PermissionError:
                time.sleep(.01)
        raise OSError(f"{self.commands.name} stays locked")

    def poll(self):
        """The newest complete state, or None without a new one."""
        try:
            with self.answers.open("rb") as file:
                file.seek(self.read)
                data = file.read()
        except (FileNotFoundError, PermissionError):
            return None
        self.read += len(data)
        *lines, self.rest = (self.rest + data).split(b"\n")
        return json.loads(lines[-1]) if lines else None

    def exit_code(self):
        return self.process.poll()

    def kill(self):
        self.process.kill()
        self.process.wait(20)


def command_line(program, arguments):
    """Unreal reads -Name="a value". The usual quoting puts the quote before the dash, and Unreal then stops at a space."""
    def quote(argument):
        name, equals, value = argument.partition("=")
        if " " not in argument:
            return argument
        return f'{name}="{value}"' if equals else f'"{argument}"'
    return " ".join([f'"{program}"', *map(quote, arguments)])


class Machine:
    """This PC: real time and real game processes, each with its own settings, logs and network port."""

    def __init__(self, folder, program, first, pairing=None):
        self.folder, self.program, self.first, self.pairing = folder, program, first, pairing
        self.begin, self.games = time.monotonic(), []

    def now(self):
        return time.monotonic() - self.begin

    def sleep(self, seconds):
        time.sleep(seconds)

    def arguments(self, player, address, promod, home):
        ip, port = address.split(":")
        number = len(self.games)
        run = [f"t.MaxFPS {60 if player.draws else 30}"]
        if player.host:
            # The knife round is the word after the team pairing.
            pairing = self.pairing or (1 if promod else None)
            run.append(" ".join(["ProMod.Host Crash SD", "ON" if promod else "OFF", *([str(pairing)] if pairing else []),
                                 *(["KNIFE"] if promod else [])]))
        display = (["-RenderOffscreen", "-windowed", "-ResX=1280", "-ResY=720", "-ForceRes"] if player.draws else ["-NullRHI"])
        return [*self.first, "-unattended", "-Multiprocess", "-NoSound", "-NoSplash", "-NoP4", "-NoLiveCoding",
                "-NoCrashDialog", "-NoLoadingScreen", "-NoScreenMessages", *display,
                f"-MULTIHOME={ip}", f"-port={int(port) + number}", f"-PlayTest={home.as_posix()}",
                f"-userdir={(home / 'user').as_posix()}/", f"-AbsLog={(self.folder / player.name).as_posix()}.log",
                f"-ExecCmds={','.join(run)}"]

    def start(self, player, address, promod):
        home = self.folder / f"{player.name}-data"
        home.mkdir()
        command = command_line(self.program, self.arguments(player, address, promod, home))
        game = GameProcess(player.name, home, command, {**os.environ, "LOCALAPPDATA": str(home)})
        self.games.append(game)
        return game

    def close(self):
        for game in self.games:
            if game.exit_code() is None:
                game.kill()


# Report

def private(folder):
    """Replace folders and names of this PC, so the report can be shared."""
    places = {str(folder): "<test>", str(unreal.ROOT): "<game>", str(Path.home()): "<home>"}
    places.update({name.replace("\\", "/"): mark for name, mark in places.items()})

    def spellings(*names):
        """Unreal can leave out or replace the punctuation of a name. A name of one or two letters is also part of other text."""
        found = {spelling for name in names for spelling in (name, *(re.sub(r"[^A-Za-z0-9]", mark, name) for mark in ("", "_")))}
        found = "|".join(re.escape(name) for name in sorted(found, key=len, reverse=True) if len(name) > 2)
        return re.compile(rf"(?<![A-Za-z0-9])(?:{found})(?![A-Za-z0-9])", re.IGNORECASE) if found else None

    names = ((spellings(platform.node(), os.environ.get("COMPUTERNAME", "")), "<pc>"),
             (spellings(Path.home().name, os.environ.get("USERNAME", "")), "<user>"))

    def clean(text):
        for place in sorted(places, key=len, reverse=True):
            text = re.sub(re.escape(place), lambda _: places[place], text, flags=re.IGNORECASE)
        # A player without an account is called after the computer, with an ID behind it.
        text = re.sub(r"(Name=|NULL:)[^\s?&:,]+-[0-9A-Fa-f]{32}", r"\1<pc>", text)
        text = re.sub(r"(LogInit: (?:Computer|User): |LogInit: DeviceId=)[^\r\n]+", r"\1<pc>", text)
        # The anonymous ID of this Windows installation, with and without quotes.
        text = re.sub(r"\b((?:Machine|Login|EpicAccount)Id=\"?)[^\s\"?&,]+", r"\1<id>", text, flags=re.IGNORECASE)
        # The editor has a folder per Windows user in the project.
        text = re.sub(r"(Content[/\\]Developers[/\\])[^/\\'\"\r\n]+", r"\1<user>", text)
        for pattern, mark in names:
            text = pattern.sub(mark, text) if pattern else text
        return text
    return clean


def read_text(path):
    return path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""


# Every editor process wants the port of the editor's MCP server. Only the first one can have it, and no player needs it.
HARMLESS = re.compile(r"LogHttpListener: Error: HttpListener unable to bind to 127\.0\.0\.1:"
                      r"|LogModelContextProtocol: Error: MCP server listener could not start")


def log_findings(text):
    """(level, line) for crashes and errors in one Unreal log, each different line once."""
    found = {}
    for line in text.splitlines():
        line = re.sub(r"^\[[\d.:-]+\]\[\s*\d+\]", "", line).strip()
        if re.search(r"Fatal error|Ensure condition failed|Assertion failed|Unhandled Exception", line):
            found.setdefault(line[:300], WRONG)
        elif re.search(r"^\w+: Error: ", line) and not HARMLESS.match(line):
            found.setdefault(line[:300], CAREFUL)
    return [(level, line) for line, level in found.items()]


def check_logs(test, games, clean):
    """Read what the players cannot see. Returns the cleaned logs by file name."""
    logs = {}
    for game in games:
        text = clean(read_text(game.log))
        logs[f"{game.name}.log"] = text
        findings = log_findings(text)
        for level, line in findings[:10]:
            test.problems.append({"level": level, "time": None, "round": None, "picture": None,
                                  "text": f"{game.name}, in het log: {line}"})
        if len(findings) > 10:
            test.problems.append({"level": CAREFUL, "time": None, "round": None, "picture": None,
                                  "text": f"{game.name}: nog {len(findings) - 10} andere meldingen, zie {game.name}.log."})
        matches = sorted(game.folder.rglob("Match-*.log"))
        problem = None
        if not matches:
            problem = "er is geen match log gemaakt."
        for path in matches:
            text = clean(read_text(path))
            logs[f"{game.name}-{path.name}"] = text
            closed = bool(text.strip()) and " closed " in text.strip().splitlines()[-1]
            if path == matches[-1] and not closed and not game.expected:
                problem = "het match log eindigt niet met closed, dus het spel is niet netjes gestopt."
        if problem:
            test.problems.append({"level": WRONG, "time": None, "round": None, "picture": None, "text": f"{game.name}: {problem}"})
    return logs


def write_report(test, games, folder, build):
    clean = private(folder)
    logs = check_logs(test, games, clean)
    files = {}
    for player, name, caption in test.pictures:
        path = player.game.folder / name
        if path.is_file():
            files[name] = (path, caption)
    text = lambda value: html.escape(clean(str(value)))
    wrong = [entry for entry in test.problems if entry["level"] == WRONG]
    careful = [entry for entry in test.problems if entry["level"] == CAREFUL]
    steps = [name for name in STEPS if test.promod or name not in PROMOD_ONLY]
    missed = [name for name in steps if name not in test.steps]
    result = f"{len(wrong)} fouten gevonden" if len(wrong) != 1 else "1 fout gevonden"
    if not wrong:
        result = "Geen fouten gevonden" + (", maar niet alles is getest" if missed else "")

    def when(entry):
        if entry["time"] is None:
            return ""
        return f"<small>{entry['time'] / 60:.0f} min, ronde {entry['round']}</small> "

    def image(name):
        return f'<a href="{text(name)}"><img src="{text(name)}" alt=""></a>' if name in files else ""

    def listing(entries):
        return "".join(f"<li>{when(entry)}{text(entry['text'])}{image(entry['picture'])}</li>" for entry in entries)

    marks = {True: ("goed", "✓"), False: ("mis", "✗"), None: ("niet", "niet getest")}
    rows = "".join(f'<tr class="{marks[test.steps.get(name)][0]}"><td>{text(name)}</td><td>{marks[test.steps.get(name)][1]}</td></tr>'
                   for name in steps)
    parts = [f"<h1>{text(result)}</h1><p>Search and Destroy op Crash, {'ProMod' if test.promod else 'standaard'}, "
             f"{len(games)} keer het spel gestart, {test.machine.now() / 60:.0f} minuten. {text(build)}</p>"]
    if wrong:
        parts.append(f"<h2>Fout</h2><ol>{listing(wrong)}</ol>")
    if careful:
        parts.append(f"<h2>Let op</h2><ol>{listing(careful)}</ol>")
    parts.append(f"<h2>Wat is getest</h2><table>{rows}</table>")
    if test.without_model:
        parts.append(f"<p>Nog zonder eigen model, dus niet getest: {text(', '.join(test.without_model))}.</p>")
    parts.append("<h2>Verloop</h2><ul>" + "".join(f"<li><small>{at:.0f} s</small> {text(line)}</li>" for at, line in test.story) + "</ul>")
    parts.append("<h2>Beelden</h2><div>" + "".join(
        f"<figure>{image(name)}<figcaption>{text(caption)}</figcaption></figure>" for name, (_, caption) in files.items()) + "</div>")
    parts.append("<h2>Logs</h2><ul>" + "".join(f'<li><a href="{text(name)}">{text(name)}</a></li>' for name in logs) + "</ul>")
    style = ("body{font:16px/1.5 system-ui;max-width:1000px;margin:2rem auto;padding:0 1rem;background:#14171a;color:#e8e8e8}"
             "a{color:#8cc4ff}small{color:#a0a8b0}img{display:block;width:100%;max-width:640px;margin:.5rem 0}"
             "td{padding:.2rem 1.5rem .2rem 0}.goed td+td{color:#7ddc8a}.mis{color:#ff8f7a}.niet{color:#f0c060}figure{margin:1rem 0}")
    page = (f'<!doctype html><html lang="nl"><meta charset="utf-8"><title>{text(result)}</title>'
            f"<style>{style}</style>{''.join(parts)}</html>")
    report = folder / "verslag"
    report.mkdir()
    (report / "verslag.html").write_text(page, encoding="utf-8")
    for name, content in logs.items():
        (report / name).write_text(content, encoding="utf-8")
    for name, (path, _) in files.items():
        (report / name).write_bytes(path.read_bytes())
    archive = folder / "verslag.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for path in sorted(report.iterdir()):
            target.write(path, path.name)
    print(f"\n{result}.")
    for entry in wrong + careful:
        print(f"  {entry['level']}: {clean(entry['text'])}")
    for name in missed:
        print(f"  niet getest: {name}")
    print(f"Verslag: {report / 'verslag.html'}\nOm te delen: {archive}")
    return 1 if wrong or missed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--match", choices=("standard", "promod"), default="standard",
                        help="standard tests every weapon, promod tests classes, ready-up, the knife round and the timeout")
    parser.add_argument("--players", type=int, choices=range(2, 11), default=4, metavar="2-10", help="Game processes, 4 by default")
    parser.add_argument("--exe", type=Path, help="Test this packaged Development game instead of the editor build")
    parser.add_argument("--build", action="store_true", help="Build the editor target first, with the editor closed")
    parser.add_argument("--engine", type=Path, help="UE_5.9 folder, also read from UE_ROOT")
    parser.add_argument("--pairing", type=int, choices=range(1, 6), help="Team pairing for the host, once the game supports it")
    parser.add_argument("--minutes", type=float, help="Stop after this time, 12 or 22 by default")
    parser.add_argument("--port", type=int, default=17777, help="First of the local UDP ports")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("This runs the Windows game.")
    if args.exe and args.build:
        parser.error("--build is for the editor build, not for --exe")
    if args.exe:
        program, first = args.exe.resolve(), []
        if not program.is_file():
            parser.error("--exe is not a file")
    else:
        root = args.engine or (Path(os.environ["UE_ROOT"]) if os.environ.get("UE_ROOT") else None)
        engine = unreal.engine_dir(root)
        if args.build:
            unreal.run([engine / "Build/BatchFiles/Build.bat", "CallOfProModEditor", "Win64", "Development",
                        f"-Project={unreal.PROJECT}", "-WaitMutex", "-NoEngineChanges", "-NoHotReloadFromIDE"], 3600)
        program = engine / "Binaries/Win64/UnrealEditor-Cmd.exe"
        first = [str(unreal.PROJECT), "-game"]
    folder = unreal.PROJECT.parent / "Saved/PlayTest" / datetime.now().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    build = "Verpakt spel" if args.exe else "Editor build"
    build += f", versie in deze map {read_text(unreal.ROOT / 'GameVersion.txt').strip()}"
    machine = Machine(folder, program, first, args.pairing)
    test = PlayTest(machine, args.players, args.match == "promod", args.minutes, f"127.0.0.1:{args.port}")
    try:
        test.play()
    finally:
        machine.close()
    return write_report(test, machine.games, folder, build)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"De test kon niet starten: {error}", file=sys.stderr)
        sys.exit(2)

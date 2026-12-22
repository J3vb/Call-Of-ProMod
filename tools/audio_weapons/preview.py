"""Offline listening sketches. Keep all space, panning and distance out of the sources."""

from math import exp, sqrt, tau
from random import Random

from .bank import CADENCE, LEAD, PROFILES
from .synthesis import RATE, frames

# Delay to first return, second return, diffuse decay, overall send and damping.
ROOMS = {"Training": (.018, .032, .073, .21, 4300),
         "Wawa": (.042, .077, .139, .34, 3000),
         "Crash": (.087, .154, .181, .28, 2300)}


def soften(data, hz):
    a = 1 - exp(-tau * hz / RATE)
    y = 0.
    for x in data:
        y += (x - y) * a
        yield y


class Demo:
    def __init__(self, sources):
        self.bank = sources
        self.channels = [[], []]
        self.notes = []

    def mark(self, start, label):
        self.notes.append(f"00:{start:05.2f}  {label}")

    def add(self, data, at, gain=1., pan=0.):
        start = frames(at)
        for side, channel in zip((-1, 1), self.channels):
            scale = gain * sqrt(1 + side * pan)
            channel.extend([0.] * (start + len(data) - len(channel)))
            for i, x in enumerate(data, start):
                channel[i] += x * scale

    def cue(self, name, action, at, take=1, gain=1., pan=0.):
        self.add(self.bank[name, action, take], at, gain, pan)

    def steps(self, name, at, *steps, gain=1., pan=0.):
        """Contacts by name and moment, as the game plays them."""
        for i, (action, moment) in enumerate(steps):
            voice = name if (name, action, 1) in self.bank else "Common"
            self.cue(voice, action, at + moment - LEAD, i % 3 + 1, gain, pan)

    def fire(self, name, at, take, room=None, pan=0., owner=False):
        world = self.bank[name, "ShotWorld", take]
        if owner:
            self.cue(name, "ShotLocal", at, (take - 1) % 4 + 1)
        if pan:
            self.add(list(soften(world, 3300)), at, .69, pan)
        else:
            self.add(world, at)
        if room:
            first, second, decay, gain, hz = ROOMS[room]
            wall = list(soften(world, hz))
            self.add(wall, at + first, gain, -.62)
            self.add(wall, at + second, gain * .74, .53)
            rng = Random(room)
            diffuse = list(soften(wall, 1450))
            for i in range(32):
                t = (i + rng.random()) / 8
                level = gain * rng.choice((-.41, .41)) * exp(-t)
                self.add(diffuse, at + second + decay * t, level, rng.uniform(-.91, .91))

    def save(self, path, write):
        peak = max(max(map(abs, channel)) for channel in self.channels)
        scale = .43 / peak
        samples = (x * scale for pair in zip(*self.channels, strict=True) for x in pair)
        write(path, samples, 2)
        path.with_suffix(".txt").write_text("\n".join(self.notes) + "\n", encoding="utf-8")
        print(path.name, f"{len(self.channels[0]) / RATE:.2f} s, peak -7.33 dBFS")
        print("\n".join(self.notes))


BOLT = ("BoltOpen", .51), ("BoltClosed", .78)
PUMP = ("BoltOpen", .36), ("BoltClosed", .52)
MAGAZINE = ("MagazineOut", .45), ("MagazineIn", 1.25)
STRIP = ("BoltOpen", .48), ("ClipIn", .99), ("RoundsIn", 1.30), ("BoltClosed", 1.91)


def preview(bank, directory, write):
    d = Demo(bank)
    d.mark(.25, "Kestrel / dry world, then owner with local layer at 0.96")
    d.fire("Kestrel", .25, 1)
    d.fire("Kestrel", .96, 1, owner=True)
    d.mark(1.7, "Alder / dry world, then owner with bolt cycle at 2.64")
    d.fire("Alder", 1.7, 1)
    d.fire("Alder", 2.64, 1, owner=True)
    d.steps("Alder", 2.64, *BOLT)
    d.mark(3.92, "Kestrel / switch, Training owner burst at 4.52")
    d.cue("Kestrel", "Switch", 3.92)
    for i, take in enumerate([2, 4, 5, 3]):
        d.fire("Kestrel", 4.52 + CADENCE["Kestrel"] * i, take, "Training", owner=True)
    d.mark(5.58, "Kestrel / dry trigger, reload at 5.94")
    d.cue("Kestrel", "Dry", 5.58)
    d.steps("Kestrel", 5.94, *MAGAZINE)
    d.mark(7.46, "Wawa / Kestrel left, Alder right at 8.44")
    for i, take in enumerate([8, 5, 7]):
        d.fire("Kestrel", 7.46 + CADENCE["Kestrel"] * i, take, "Wawa", -.63)
    d.fire("Alder", 8.44, 3, "Wawa", .54)
    d.steps("Alder", 8.44, *BOLT, gain=.46, pan=.54)
    d.mark(9.78, "Alder / switch, dry trigger, manual reload at 10.74")
    d.cue("Alder", "Switch", 9.78)
    d.cue("Alder", "Dry", 10.4)
    d.steps("Alder", 10.74, *STRIP)
    d.mark(13.3, "Crash / Alder owner, Kestrel answering right at 14.48")
    d.fire("Alder", 13.3, 4, "Crash", owner=True)
    d.steps("Alder", 13.3, *BOLT)
    for i, take in enumerate([3, 5, 1, 6, 8]):
        d.fire("Kestrel", 14.48 + CADENCE["Kestrel"] * i, take, "Crash", .64)
    d.save(directory / "Weapons_Field.wav", write)

    d = Demo(bank)
    d.mark(.25, "Harrier / dry world, Training owner pair at 1.00")
    d.fire("Harrier", .25, 1)
    for i, take in enumerate([2, 4]):
        d.fire("Harrier", 1. + CADENCE["Harrier"] * i, take, "Training", owner=True)
    d.mark(1.97, "Harrier / dry click, empty reload at 2.1")
    d.cue("Harrier", "Dry", 1.97)
    d.steps("Harrier", 2.1, ("MagazineOut", .26), ("MagazineIn", .9), ("BoltClosed", 1.2))
    d.mark(3.55, "Shrike / switch, dry world at 4.14, owner burst at 4.82")
    d.cue("Shrike", "Switch", 3.55)
    d.fire("Shrike", 4.14, 1)
    for i, take in enumerate([2, 8, 3, 5, 6, 1]):
        d.fire("Shrike", 4.82 + CADENCE["Shrike"] * i, take, "Wawa", owner=True)
    d.mark(5.88, "Shrike / reload, Wawa burst from left at 7.27")
    d.steps("Shrike", 5.88, ("MagazineOut", .4), ("MagazineIn", 1.1))
    for i, take in enumerate([4, 2, 7, 5]):
        d.fire("Shrike", 7.27 + CADENCE["Shrike"] * i, take, "Wawa", -.67)
    d.mark(8.42, "Osprey / dry world, then owner and pump at 9.55")
    d.fire("Osprey", 8.42, 1)
    d.fire("Osprey", 9.55, 2, owner=True)
    d.steps("Osprey", 9.55, *PUMP)
    d.mark(10.80, "Osprey / two shell inserts, isolated pump at 12.18")
    d.steps("Osprey", 10.80, ("RoundIn", .3), ("RoundIn", .87))
    d.steps("Osprey", 12.0, *PUMP)
    d.mark(13.12, "Crash / Harrier right, Osprey owner at 13.94")
    d.fire("Harrier", 13.12, 3, "Crash", .55)
    d.fire("Osprey", 13.94, 4, "Crash", owner=True)
    d.steps("Osprey", 13.94, *PUMP)
    d.save(directory / "Weapons_Studies.wav", write)

    d = Demo(bank)
    at = .25
    for name, label, steps in (
            ("Alder", "Magpie full clip into an empty rifle", (("ClipIn", .82), ("RoundsIn", 1.15), ("BoltClosed", 1.28))),
            ("Alder", "Magpie with rounds left", (("BoltOpen", .46), ("ClipOut", .5), ("ClipIn", 1.47), ("RoundsIn", 1.8), ("BoltClosed", 1.93))),
            ("Alder", "Merlin, three single rounds", (("BoltOpen", .48), ("RoundIn", .96), ("RoundIn", 1.40), ("RoundIn", 1.84), ("BoltClosed", 2.41))),
            ("Kestrel", "Kestrel from empty", (("MagazineOut", .37), ("MagazineIn", 1.36), ("BoltClosed", 1.73))),
            ("Kestrel", "Grouse from empty", (("CoverOpen", 1.04), ("BoxOut", 1.72), ("BoxIn", 3.55), ("CoverShut", 4.68), ("BoltOpen", 5.8), ("BoltClosed", 6.))),
            ("Harrier", "Puffin, six rounds at once", (("BarrelOpen", .58), ("CasesOut", .66), ("RoundsIn", 1.82), ("BarrelShut", 2.24)))):
        d.mark(at, label)
        d.steps(name, at, *steps)
        at += steps[-1][1] + .8
    d.save(directory / "Weapons_Handling.wav", write)

    d = Demo(bank)
    for i, name in enumerate(PROFILES):
        at = .25 + 2.15 * i
        d.mark(at, f"{name} / two owner takes, no room or separate action")
        d.fire(name, at, 1, owner=True)
        d.fire(name, at + 1.05, 2, owner=True)
    d.save(directory / "Weapons_AB.wav", write)

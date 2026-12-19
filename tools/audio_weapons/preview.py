"""Offline listening sketches. Keep all space, panning and distance out of the sources."""

from math import exp, sqrt, tau
from random import Random

from .bank import CADENCE, PROFILES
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


def preview(bank, directory, write):
    d = Demo(bank)
    d.mark(.25, "Kestrel / dry world, then owner with local layer at 0.96")
    d.fire("Kestrel", .25, 1)
    d.fire("Kestrel", .96, 1, owner=True)
    d.mark(1.7, "Alder / dry world, then owner with bolt cycle at 2.64")
    d.fire("Alder", 1.7, 1)
    d.fire("Alder", 2.64, 1, owner=True)
    d.cue("Alder", "Bolt", 2.64)
    d.mark(3.92, "Kestrel / switch, Training owner burst at 4.52")
    d.cue("Kestrel", "Switch", 3.92)
    for i, take in enumerate([2, 4, 5, 3]):
        d.fire("Kestrel", 4.52 + CADENCE["Kestrel"] * i, take, "Training", owner=True)
    d.mark(5.58, "Kestrel / dry trigger, reload at 5.94")
    d.cue("Kestrel", "Dry", 5.58)
    d.cue("Kestrel", "Reload", 5.94)
    d.mark(7.46, "Wawa / Kestrel left, Alder right at 8.44")
    for i, take in enumerate([8, 5, 7]):
        d.fire("Kestrel", 7.46 + CADENCE["Kestrel"] * i, take, "Wawa", -.63)
    d.fire("Alder", 8.44, 3, "Wawa", .54)
    d.cue("Alder", "Bolt", 8.44, 3, .46, .54)
    d.mark(9.78, "Alder / switch, dry trigger, manual reload at 10.74")
    d.cue("Alder", "Switch", 9.78)
    d.cue("Alder", "Dry", 10.4)
    d.cue("Alder", "Reload", 10.74)
    d.mark(12.1, "Crash / Alder owner, Kestrel answering right at 13.28")
    d.fire("Alder", 12.1, 4, "Crash", owner=True)
    d.cue("Alder", "Bolt", 12.1, 2)
    for i, take in enumerate([3, 5, 1, 6, 8]):
        d.fire("Kestrel", 13.28 + CADENCE["Kestrel"] * i, take, "Crash", .64)
    d.save(directory / "Weapons_Field.wav", write)

    d = Demo(bank)
    d.mark(.25, "Harrier / dry world, Training owner pair at 1.00")
    d.fire("Harrier", .25, 1)
    for i, take in enumerate([2, 4]):
        d.fire("Harrier", 1. + CADENCE["Harrier"] * i, take, "Training", owner=True)
    d.mark(1.97, "Harrier / dry click, reload and slide at 2.26")
    d.cue("Harrier", "Dry", 1.97)
    d.cue("Harrier", "Reload", 2.26)
    d.mark(3.55, "Shrike / switch, dry world at 4.14, owner burst at 4.82")
    d.cue("Shrike", "Switch", 3.55)
    d.fire("Shrike", 4.14, 1)
    for i, take in enumerate([2, 8, 3, 5, 6, 1]):
        d.fire("Shrike", 4.82 + CADENCE["Shrike"] * i, take, "Wawa", owner=True)
    d.mark(5.88, "Shrike / reload, Wawa burst from left at 7.27")
    d.cue("Shrike", "Reload", 5.88)
    for i, take in enumerate([4, 2, 7, 5]):
        d.fire("Shrike", 7.27 + CADENCE["Shrike"] * i, take, "Wawa", -.67)
    d.mark(8.42, "Osprey / dry world, then owner and pump at 9.55")
    d.fire("Osprey", 8.42, 1)
    d.fire("Osprey", 9.55, 2, owner=True)
    d.cue("Osprey", "Pump", 9.89)
    d.mark(10.80, "Osprey / two shell inserts, isolated pump at 12.18")
    d.cue("Osprey", "Reload", 10.80, 2)
    d.cue("Osprey", "Reload", 11.39, 3)
    d.cue("Osprey", "Pump", 12.18, 3)
    d.mark(13.12, "Crash / Harrier right, Osprey owner at 13.94")
    d.fire("Harrier", 13.12, 3, "Crash", .55)
    d.fire("Osprey", 13.94, 4, "Crash", owner=True)
    d.cue("Osprey", "Pump", 14.28, 2)
    d.save(directory / "Weapons_Studies.wav", write)

    d = Demo(bank)
    for i, name in enumerate(PROFILES):
        at = .25 + 2.15 * i
        d.mark(at, f"{name} / two owner takes, no room or separate action")
        d.fire(name, at, 1, owner=True)
        d.fire(name, at + 1.05, 2, owner=True)
    d.save(directory / "Weapons_AB.wav", write)

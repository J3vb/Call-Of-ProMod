"""Offline listening sketch of the handling. Keep all space, panning and distance out of the sources."""

from math import sqrt

from .bank import LEAD
from .synthesis import RATE, frames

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

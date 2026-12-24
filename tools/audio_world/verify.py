"""Measure the rendered banks and lay out listening mixes."""

from itertools import combinations

from .environment import BEDS, FIRES
from .layers import RATE, frames, loudness, np, ratio
from .movement import SURFACES

BED_PEAK, PEAK = .26, .50


def likeness(a, b):
    """Highest correlation of two takes within 2 ms."""
    n = min(len(a), len(b))
    size = 1 << (2 * n).bit_length()
    both = np.fft.irfft(np.fft.rfft(a[:n], size) * np.conj(np.fft.rfft(b[:n], size)), size)
    return np.abs(np.r_[both[:97], both[-96:]]).max() / np.sqrt((a[:n] ** 2).sum() * (b[:n] ** 2).sum())


def verify(clips):
    trouble = []
    for (bank, name), takes in clips.items():
        tag = f"{bank}.{name}"
        loop = name in BEDS or name in FIRES
        levels = [loudness(take[:, 0]) for take in takes]
        for take in takes:
            if not .005 < np.abs(take).max() < (BED_PEAK if loop else PEAK) or np.abs(take.mean(0)).max() > 1e-3:
                trouble.append(f"{tag}: peak {np.abs(take).max():.3f} or offset")
            if loop:
                steps = np.abs(np.diff(take, axis=0))
                if (np.abs(take[0] - take[-1]) > np.percentile(steps, 99.9, axis=0)).any():
                    trouble.append(f"{tag}: the loop clicks")
            else:
                if take[0, 0] or take[-1, 0]:
                    trouble.append(f"{tag}: open ends")
                start = np.flatnonzero(np.abs(take[:, 0]) > .02 * np.abs(take).max())[0] / RATE
                if start > (.01):
                    trouble.append(f"{tag}: starts after {start:.3f} s")
        if max(levels) - min(levels) > 3:
            trouble.append(f"{tag}: takes differ {max(levels) - min(levels):.1f} dB")
        if len(takes) > 1:
            close = max(likeness(a[:, 0], b[:, 0]) for a, b in combinations(takes, 2))
            if close > .9:
                trouble.append(f"{tag}: two takes are nearly the same, {close:.2f}")
        print(f"{tag}: {len(takes)} x {np.mean([len(t) for t in takes]) / RATE:.2f} s, {np.mean(levels):.1f} dB")
    # Nobody may win by standing on another floor.
    for action in ("Walk", "Sprint", "Soft", "Jump", "Land"):
        levels = [np.mean([loudness(t[:, 0]) for t in clips["Movement", f"{s}.{action}"]]) for s in SURFACES]
        if max(levels) - min(levels) > 1.5:
            trouble.append(f"{action} differs {max(levels) - min(levels):.1f} dB between the surfaces")
    print(f"{sum(map(len, clips.values()))} clips, {sum(t.size for c in clips.values() for t in c) * 2 / 1e6:.1f} MB")
    if trouble:
        raise ValueError("\n".join(trouble))


class Tape:
    def __init__(self):
        self.parts, self.at = [], .3

    def add(self, clip, pause, pan=0.):
        sides = clip if clip.shape[1] == 2 else clip * np.sqrt([(1 - pan) / 2, (1 + pan) / 2])
        self.parts.append((sides, self.at))
        self.at += pause

    def sides(self):
        out = np.zeros((max(frames(at) + len(x) for x, at in self.parts), 2))
        for x, at in self.parts:
            out[frames(at):frames(at) + len(x)] += x
        return out.T * ratio(-2) / np.abs(out).max()


def preview(clips, folder, write):
    def play(tape, bank, name, count, pause, gap=.6):
        takes = clips[bank, name]
        for i in range(count):
            tape.add(takes[i % len(takes)], pause, (-1) ** i * .15)
        tape.at += gap

    steps, moves, hits, grenades = Tape(), Tape(), Tape(), Tape()
    for surface in SURFACES:
        for action, count, pause in (("Walk", 5, .333), ("Sprint", 6, .267), ("Jump", 1, .8), ("Land", 1, .6)):
            play(steps, "Movement", f"{surface}.{action}", count, pause, .1)
        steps.at += .8
    for name, count, pause in (("Ladder.Mount", 1, .7), ("Ladder.Rung", 6, .45), ("Stance.Crouch", 2, .8), ("Stance.Prone", 2, 1.2),
                               ("Stance.Crawl", 4, .6), ("Stance.Rise", 2, .8), ("Gear.Shift", 2, .7), ("Body.Hit", 3, .5),
                               ("Body.Fall", 2, 1.2), ("Body.HardLand", 2, 1.), ("Melee.Swing", 3, .8)):
        play(moves, "Movement", name, count, pause)
    for name in ("Stone", "Metal", "Wood", "Sand", "Glass", "Fabric", "Snow"):
        play(hits, "Environment", f"{name}.Impact", 4, .6)
    for name in ("Crack", "Whiz", "Ricochet"):
        play(hits, "Environment", f"Bullet.{name}", 4, .8)
    for name, count, pause in (("Grenade.Throw", 2, .8), ("Grenade.BounceHard", 2, .5), ("Grenade.BounceMetal", 2, .5),
                               ("Grenade.BounceWood", 2, .5), ("Grenade.BounceSoft", 2, .5), ("Frag.Burst", 2, 3.6), ("Frag.Far", 2, 2.),
                               ("Flash.Burst", 2, 1.6), ("Flash.Far", 2, 1.4), ("Smoke.Release", 1, 3.4)):
        play(grenades, "Environment", name, count, pause)
    for name, tape in (("WorldSteps", steps), ("WorldMoves", moves), ("WorldHits", hits), ("WorldGrenades", grenades)):
        write(folder / f"{name}.wav", tape.sides())
    for name in ("Courtyard.Air", "Rooftops.Traffic", "Training.Room"):
        write(folder / f"World{name.split('.')[0]}.wav", clips["Environment", name][0].T * ratio(12))
    fire = clips["Environment", "Wreck.Fire"][0]
    write(folder / "WorldFire.wav", (np.r_[fire, fire] * ratio(10)).repeat(2, 1).T)
    print(f"Listening mixes are in {folder}")

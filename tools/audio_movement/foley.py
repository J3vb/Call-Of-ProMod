"""Dry, seeded mono foley. Time parameters are in milliseconds, pitches in Hz."""

import math
import random

RATE = 48000
MS = RATE // 1000


class Contact:
    def __init__(self, cue, length):
        rng = random.Random(cue)
        self.uniform = rng.uniform
        self.random = rng.random
        self.signal = [0.0] * (length * MS)

    def band(self, start, attack, decay, hz, q, weight):
        """A contact pulse exciting a constant-energy band of noise."""
        w = math.tau * hz / RATE
        alpha = math.sin(w) / (2 * q)
        a = 2 * math.cos(w) / (1 + alpha)
        b = (alpha - 1) / (1 + alpha)
        gain = weight * math.sqrt(12 * alpha / (1 + alpha))
        env = 1.0
        release = math.exp(-1 / (decay * MS))
        onset = math.exp(-1 / (attack * MS))
        rise = 1.0
        x1 = x2 = y1 = y2 = 0.0
        first = round(start * MS)
        last = min(len(self.signal), first + round(decay * 6 * MS))
        for i in range(first, last):
            x = self.random() - 0.5
            y = x - x2 + a * y1 + b * y2
            x2, x1 = x1, x
            y2, y1 = y1, y
            self.signal[i] += gain * y * (1 - rise) * env
            rise *= onset
            env *= release

    def mode(self, start, decay, hz, weight, bend=0.0):
        """Short free vibration, optionally with a relaxing sole under pressure."""
        first = round(start * MS)
        last = min(len(self.signal), first + round(decay * 7 * MS))
        w = math.tau * hz / RATE
        phase = self.uniform(-math.pi, math.pi)
        gain = weight
        release = math.exp(-1 / (decay * MS))
        rise = 1.0
        onset = math.exp(-1 / (min(1.7, decay / 8) * MS))
        for i in range(first, last):
            self.signal[i] += math.sin(phase) * gain * (1 - rise)
            phase += w * (1 + bend)
            bend *= 0.998
            gain *= release
            rise *= onset

    def rub(self, start, span, weight, center):
        """Uneven overlapping strokes from ridges on a sole or folds in fabric."""
        u = self.uniform
        for i in range(13):
            t = (i + u(0, 0.9)) / 13
            pressure = math.sin(math.pi * t) * weight * u(0.35, 1)
            self.band(start + span * t, u(0.7, 3), span * u(0.06, 0.17),
                      center * u(0.43, 1.8), u(0.7, 2.4), pressure)

    def grit(self, start, span, weight, count):
        """Clusters of stones dislodged under the tread, including a few late chips."""
        u = self.uniform
        for _ in range(count):
            t = self.random() ** 1.7
            size = u(0.3, 1)
            at = start + span * t
            pressure = weight * (1 - 0.65 * t) * u(0.25, 1)
            hz = u(650, 2000) / size
            self.band(at, 0.15, 5 * size, hz, u(1.3, 4), pressure)
            self.mode(at, 3 * size, hz * 1.4, pressure * 0.75)

    def fabric(self, start, weight):
        u = self.uniform
        self.rub(start, u(82, 123), weight, 950)
        self.rub(start + 48, u(80, 119), 0.48 * weight, 3200)
        # A soft buckle against nylon and a much smaller return strike.
        at = start + u(51, 101)
        for offset, strength in ((0, 1), (u(16, 37), 0.48)):
            self.band(at + offset, 0.6, 9, 590, 1.5, 1.1 * strength * weight)
            self.band(at + offset, 0.2, 5, 2900, 1.9, strength * weight)
            self.mode(at + offset, 8, u(1540, 1670), 0.82 * strength * weight)

    def pcm(self, level):
        """Filter rumble, match energy over a fixed reference time, round loud crests."""
        last = hp = lp = 0.0
        samples = []
        for i, x in enumerate(self.signal):
            hp = 0.993 * (hp + x - last)
            last = x
            lp += 0.70 * (hp - lp)
            edge = min(1, i / (MS * 0.6), (len(self.signal) - 1 - i) / (MS * 24))
            samples.append(lp * edge * edge * (3 - 2 * edge))
        energy = math.sqrt(math.fsum(x * x for x in samples) / (MS * 150))
        gain = 10 ** (level / 20) / energy
        pcm = [round(16384 * math.tanh(2 * gain * x)) for x in samples]
        # Leave a short, tapered tail beyond the final -60 dBFS crossing.
        end = max(i for i, x in enumerate(pcm) if abs(x) >= 33) + 32 * MS
        pcm = pcm[:end]
        for i in range(12 * MS):
            pcm[-1 - i] = round(pcm[-1 - i] * i / (12 * MS))
        return pcm


# (frequency, decay time, relative amplitude). Board flex is short and hollow.
# A plate carries smaller, inharmonic modes into the space between steps.
MODES = {
    "Concrete": [(201, 12, 0.32), (489, 7, 0.22), (1220, 4, 0.18)],
    "Wood": [(158, 33, 0.85), (306, 26, 0.63), (528, 16, 0.53),
             (786, 11, 0.39), (1295, 8, 0.22)],
    "Metal": [(238, 37, 0.54), (419, 44, 0.40), (692, 60, 0.30),
              (1042, 53, 0.24), (1569, 62, 0.21), (2211, 45, 0.18),
              (3104, 27, 0.17), (4517, 16, 0.12)],
    "Gravel": [(271, 9, 0.17), (590, 5, 0.13)],
}
LEVELS = {"Walk": -24, "Sprint": -21.5, "Soft": -32,
          "Jump": -24, "Stop": -23.5, "Land": -20.5}


def step(surface, action, cue):
    landing = action == "Land"
    sprint = action == "Sprint"
    soft = action == "Soft"
    pushing = action == "Jump"
    braking = action == "Stop"
    c = Contact(cue, 420 if landing else 315 if surface == "Metal" or braking else 260)
    u = c.uniform
    scale = u(0.92, 1.08)
    roll = u(21, 33) if sprint else u(39, 55)
    if pushing:
        roll = u(62, 79)
    if soft:
        roll = u(52, 73)
    if braking or landing:
        roll = u(27, 46)
    # Load, then roll onto the ball. A jump reverses that pressure curve.
    strikes = [(0, 0.56 if pushing else 1.0), (roll, 1.0 if pushing else u(0.46, 0.8))]
    if landing:
        strikes.append((roll + u(31, 57), 0.58))
        c.fabric(84, 0.132)
    # A careful step transfers weight over the sole with very little heel slap.
    if soft:
        strikes = [(0, 0.59), (roll, 0.73)]
    bite = 0.37 if soft else 1.0
    attack = 2.8 if soft else 1.0
    for at, pressure in strikes:
        depth = u(0.86, 1.14) * (1.25 if landing else 1)
        c.mode(at + 1, 19 * depth, u(83, 117) / depth,
               0.86 * pressure * bite, 0.55)
        c.band(at, 2 * attack, 19 * depth, 149 * scale, 0.98, 0.60 * pressure)
        c.band(at, 0.8 * attack, 12, u(310, 560), 1.04, 0.38 * pressure)
        c.band(at, 0.45 * attack, 8, u(980, 1800), 1.28, 0.26 * pressure * bite)
        c.band(at + u(0, 2), 0.25, 6, 3300 * scale, 1.2, 0.15 * pressure * bite)
        for hz, decay, amplitude in MODES[surface]:
            c.mode(at, decay * u(0.83, 1.14), hz * scale * u(0.985, 1.015),
                   amplitude * u(0.55, 1.25) * pressure * bite)
        if surface == "Gravel":
            c.grit(at, u(60, 113), 0.49 * pressure * bite, 37)
        elif surface == "Concrete":
            c.grit(at, u(41, 74), 0.205 * pressure * bite, 8)
        elif surface == "Wood":
            c.band(at + u(3, 10), 0.7, 14, 809 * scale, 3.1, 0.31 * pressure)
        elif surface == "Metal":
            c.band(at + u(6, 14), 0.4, 13, 2530 * scale, 3.6, 0.21 * pressure * bite)
    drag = 0.34 if braking else 0.235 if pushing else u(0.079, 0.141)
    start = roll * (0.25 if braking else 0.82)
    span = 166 if braking else u(55, 93)
    c.rub(start, span, drag, 1030 if surface == "Wood" else 1680)
    if surface == "Gravel":
        c.grit(start + 13, span + 45, drag * 2.9 * bite, 41)
    if braking:
        c.band(46, 12, 48, 480, 1.1, 0.19)
    # Keep bright stone impacts from dominating the more muted boards.
    trim = -1.0 if surface == "Gravel" else 0.0
    return c.pcm(LEVELS[action] + trim + u(-0.65, 0.65))


def posture(action, cue):
    """Couple cloth movement to a change in load on the knees and forearms."""
    c = Contact(cue, 540 if action == "Prone" else 370)
    u = c.uniform
    if action == "Prone":
        c.rub(0, 190, 0.42, 870)
        for at, weight in ((u(70, 105), 0.94), (u(217, 267), 1.16), (u(297, 333), 0.72)):
            c.band(at, 3, 25, u(110, 178), 1.2, weight)
            c.band(at, 1.7, 17, u(420, 625), 1.5, weight * 0.59)
            c.rub(at, 104, weight * 0.39, 1300)
        c.fabric(246, 0.33)
        level = -28.5
    elif action == "Crawl":
        c.band(0, 3, 22, u(170, 265), 1.3, 0.72)
        c.rub(0, u(104, 151), 0.55, 840)
        c.rub(u(53, 89), 171, 0.4, 1880)
        c.band(u(127, 179), 7, 35, 229, 1.1, 0.55)
        level = -33.5
    elif action == "Rise":
        c.band(0, 3, 22, u(198, 250), 1.2, 0.51)
        c.rub(0, 123, 0.63, 580)
        c.rub(88, 136, 0.54, 2060)
        c.fabric(102, 0.36)
        level = -31
    elif action == "Crouch":
        c.rub(0, 145, 0.59, 1780)
        c.rub(46, 127, 0.59, 725)
        c.band(u(140, 171), 4, 22, 185, 0.91, 1.04)
        c.fabric(75, 0.31)
        level = -31
    else:
        raise ValueError(action)
    return c.pcm(level + u(-0.5, 0.5))


def synthesize(cue):
    _, family, name = cue.split(".")
    if family == "Gear":
        c = Contact(cue, 310)
        c.fabric(0, 1)
        return c.pcm(-32.5)
    if family == "Stance":
        return posture(name[:-2], cue)
    return step(family, name[:-2], cue)

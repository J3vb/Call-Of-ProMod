"""How each match cue is built from recordings. Times are in seconds, levels in dB."""

import numpy as np

from .engine import RATE, at, decay, drive, fade, front, high, layer, low, press, room, tone, tune
from .cues import CUES


class Score:
    def __init__(self, clip):
        self.clip = clip

    # Shared building blocks.

    def drum(self, tuning=0., seconds=.5, skin=0.):
        """A big low drum: a deep head, a tom body and the hard front of a kick."""
        c = self.clip
        return layer(1.4,
                     (0, at(decay(tune(front(c("deep-drum")), tuning - 1), seconds), -10)),
                     (0, at(decay(tune(front(c("tom")), tuning - 3), seconds * .8), -11)),
                     (0, at(decay(high(tune(front(c("rock-kick")), tuning), 90), .35), -15 + skin)),
                     (0, at(decay(high(tune(front(c("snare-off")), tuning - 7), 160), .3), -20 + skin)))

    def cello(self, semitones, hold, end=.35):
        x = tune(self.clip("cello-d2", .27, 3.4), semitones)
        return fade(x, end, .012, hold + end)

    def trumpet(self, semitones, hold, end=.25):
        """The held part of one trumpet note, pushed into a stab."""
        x = tune(self.clip("trumpet-e4", .43, 1.5), semitones)
        return fade(press(x, .5, .05), end, .016, hold + end)

    def chord(self, notes, hold, end=.3):
        """Semitones from D4. Notes start a few milliseconds apart, like players do."""
        parts = [(.004 * (i % 3), at(self.trumpet(n - 2 + (.05, -.06, 0)[i % 3], hold, end), -14 - .8 * i))
                 for i, n in enumerate(notes)]
        return tone(layer(hold + end + .05, *parts), (150, 2), (700, 2), (2500, -2), (7000, -7))

    def piezo(self, seconds, semitones=0.):
        """The buzzer of a real microwave oven, cut to a short beep."""
        x = tune(self.clip("microwave-beep", .458, .96), semitones)
        return fade(x, .008, .0012, seconds)

    # Round.

    def countdown(self, take):
        c = self.clip
        return layer(.16, (0, at(decay(front(c("clock-tock", .98)), .1), -14)),
                     (0, at(decay(tune(front(c("switch-2")), -3), .05), -20)),
                     (0, at(decay(low(tune(front(c("tom")), 5), 300), .08), -19)))

    def start(self, take):
        """One hit that says go: war drum, slammed steel and a dark cymbal."""
        c = self.clip
        x = layer(1.7, (0, at(self.drum(0, .55, 2), -9)),
                  (.001, at(tune(front(c("metal-slam")), -4), -16)),
                  (.002, at(decay(high(tune(front(c("dark-crash")), -3), 300), .75), -21)),
                  (.0, at(self.chord((-12, -5, 0), .16, .3), -16)),
                  (.0, at(self.cello(0, .22, .5), -17)))
        return drive(room(x, .5, 1.5), 1.5)

    def solo_start(self, take):
        c = self.clip
        x = layer(1.3, (0, at(self.drum(2, .35, 3), -10)),
                  (.0, at(tune(front(c("metal-close"), near=.03), -3), -17)),
                  (.0, at(decay(high(front(c("junk-crash")), 500), .4), -23)))
        return drive(room(x, .4, 1.1), 1.4)

    def team_start(self, take):
        c = self.clip
        x = layer(1.6, (0, at(self.drum(2, .25, 3), -13)), (.17, at(self.drum(0, .45, 3), -9)),
                  (.17, at(tune(front(c("metal-slam")), -2), -18)),
                  (.17, at(decay(high(tune(front(c("dark-crash")), -1), 300), .55), -22)))
        return drive(room(x, .45, 1.3), 1.4)

    def won(self, take):
        x = layer(1.9, (0, at(self.drum(3, .3, 1), -13)), (0, at(self.chord((-12, -5, 0), .07, .12), -18)),
                  (.19, at(self.drum(0, .5, 2), -8)), (.19, at(self.chord((-12, -5, 0, 4, 7), .2, .6), -15)),
                  (.19, at(self.cello(0, .3, .6), -20)),
                  (.19, at(decay(high(front(self.clip("dark-crash")), 400), .8), -24)))
        return drive(room(x, .5, 1.6), 1.4)

    def lost(self, take):
        x = layer(2., (0, at(self.drum(0, .35, 0), -12)), (0, at(self.chord((-12, -5, -2), .09, .15), -19)),
                  (.24, at(self.drum(-3, .7, 0), -8)), (.24, at(low(self.chord((-16, -9, -4), .25, .75), 2200, 1), -16)),
                  (.24, at(self.cello(-4, .4, .8), -18)))
        return drive(room(x, .55, 1.8, damp=1800), 1.4)

    def ended(self, take):
        x = layer(1.5, (0, at(self.drum(-1, .5, 0), -10)), (0, at(self.chord((-12, -5, 0), .15, .5), -18)),
                  (0, at(self.cello(0, .2, .6), -20)))
        return drive(room(x, .5, 1.5), 1.3)

    def warning(self, take):
        c = self.clip
        tick = layer(.12, (0, at(self.piezo(.05, -7), -18)), (0, at(decay(front(c("switch-1")), .04), -20)))
        return layer(.32, (0, tick), (.13, tick))

    def last_alive(self, take):
        """Two heartbeats on a soft drum over one bowed low note."""
        beat = layer(.6, (0, at(front(self.clip("deep-drum")), -12)), (0, at(low(front(self.clip("tom")), 900, 1), -12)))
        parts = [(t, at(decay(tune(beat, s), .22), g)) for t, s, g in
                 ((0, 1, -9), (.21, -1, -12), (.86, 1, -10), (1.07, -1, -13))]
        bow = tune(self.clip("cello-d2", .3, 3.3), -5)
        bow = fade(low(bow, 900, 1), .9, .5, 2.)
        return drive(room(layer(2.3, (.05, at(bow, -27)), *parts), .5, 1.4, damp=1500, rumble=60), 2.2)

    def ready(self, take):
        c = self.clip
        return layer(.4, (0, at(front(c("metal-latch")), -15)), (.0, at(decay(tune(front(c("button-2")), 2), .12), -18)),
                     (.075, at(self.piezo(.07, 2), -21)))

    # Bomb.

    def key(self, pad):
        c = self.clip
        press_ = tune(front(c("button-1" if pad % 2 else "button-2")), pad * .35)
        return layer(.16, (0, at(decay(press_, .07), -15)),
                     (.012, at(self.piezo(.055, (pad - 4) * .5 + 1), -19)))

    def cancel(self, take):
        c = self.clip
        return layer(.32, (0, at(decay(front(c("button-2")), .12), -15)), (.03, at(self.piezo(.06, -3), -20)),
                     (.115, at(self.piezo(.09, -8), -19)))

    def armed(self, take):
        """The latch snaps shut, the bomb answers and a low hit rolls over the map."""
        c = self.clip
        x = layer(2., (0, at(drive(low(front(c("handcuffs-1", .3), threshold=.05), 9000), 4), -20)),
                  (.0, at(drive(front(c("metal-close"), near=.03), 3), -14)),
                  (.0, at(tune(front(c("metal-slam")), -5), -14)),
                  (.0, at(self.drum(-2, .7, -2), -10)),
                  (.0, at(decay(tune(front(c("cannon")), -2), .6), -17)))
        x = room(x, .5, 1.7, damp=1900)
        beeps = [(.16 + i * .11, at(self.piezo(.06 if i < 2 else .16, 0 if i < 2 else 5), -17)) for i in range(3)]
        return drive(layer(2., (0, x), *beeps), 1.3)

    def tick(self, take, semitones):
        """A buzzer inside a closed metal case, with the relay that switches it."""
        c = self.clip
        beep = self.piezo(.05, semitones)
        case = decay(tune(high(front(c("hammer-1")), 500), 3), .05)
        return layer(.13, (0, at(beep, -11)), (0, at(decay(front(c("switch-2")), .02), -21)),
                     (.001, at(case, -26)))

    def defused(self, take):
        """Snip, the lock springs open, the buzzer dies and the hit says it is over."""
        c = self.clip
        dying = tune(self.clip("microwave-beep", .458, .96), 0)
        steps = np.cumsum(2 ** (np.linspace(0, -17, round(.2 * RATE)) / 12))
        dying = fade(np.interp(steps, np.arange(len(dying)), dying), .06, .002)
        x = layer(1.9, (0, at(drive(low(tune(front(c("scissors")), -5), 9000), 4), -17)),
                  (.0, at(decay(front(c("switch-2")), .05), -19)),
                  (.045, at(dying, -21)),
                  (.21, at(front(c("lock-open", .45)), -14)),
                  (.33, at(self.drum(1, .45, 0), -9)), (.33, at(self.chord((-12, -5, 0, 7), .15, .55), -17)),
                  (.33, at(self.cello(0, .2, .6), -21)))
        return drive(room(x, .4, 1.4), 1.3)

    def pickup(self, take):
        c = self.clip
        belt = [c("belt-1", .5), c("belt-2", .45), c("buckle-5")][take - 1]
        cloth = front(c(f"cloth-{take}"), threshold=.3)
        x = layer(.5, (0, at(fade(tune(cloth, -3), .1, .002, .3), -15)),
                     (.07, at(drive(tune(front(belt), -2), 3), -15)),
                     (.075, at(decay(low(tune(front(c("soft-hit-1")), take), 500), .1), -15)),
                     (.16 + .01 * take, at(decay(front(c("metal-latch")), .08), -19)))
        return drive(x, 1.8)

    def drop(self, take):
        """A heavy canvas bag with metal inside."""
        c = self.clip
        x = layer(.65, (0, at(decay(tune(front(c(f"punch-{take}")), -6), .2), -11)),
                  (0, at(decay(tune(front(c("leather-drop"), near=.03), -4), .2), -14)),
                  (.012, at(tune(front(c(f"tools-{take}")), -3), -17)),
                  (.004, at(decay(tune(front(c(f"metal-hit-{take}")), -7), .1), -17)))
        return drive(room(x, .2, .5), 1.3)

    def expired(self, take):
        """Crack, pressure, fire, and glass and rubble that keep falling."""
        c = self.clip
        t = 4 if take == 1 else 0
        body = front(c("explosion-glass", .3), threshold=.2)
        cannon = front(c("cannon", .1))
        blast = front(c("explosion-dark", .1))
        boom = front(c("booms", 2.2, 3.5) if take == 1 else c("booms", 3.6), threshold=.2)
        rubble = c("explosion-rubble", 1.95)
        x = layer(4.2, (0, at(decay(high(tune(front(c("bang")), -2 - take), 180), .14), -4)),
                  (0, at(decay(front(c("gun-room")), .25), -7)),
                  (.004, at(decay(tune(body, -3 - t / 4), 1.5, .12), -7)),
                  (.002, at(decay(tune(cannon, -4 + t / 4), .9, .08), -8)),
                  (.01, at(decay(tune(blast, -5), 1.6, .1), -10)),
                  (.0, at(low(tune(boom, -5 if take == 1 else -3), 140), -9)),
                  (.45, at(press(fade(high(rubble, 900), .7, .5), .6), -25)),
                  (.55, at(press(high(c("glass-smash"), 1500), .6), -30)),
                  (1.05, at(high(tune(c("rock-fall-1" if take == 1 else "rock-fall-2"), -3), 600), -29)),
                  (1.5, at(high(tune(c("rock-fall-2" if take == 1 else "rock-fall-1"), 0), 700), -32)))
        x = drive(press(x, .22, .03), 2.6)
        x = tone(room(x, .3, 2.6, damp=1500, rumble=90), (50, -2), (200, 0), (1200, 4), (4000, 5), (12000, 2))
        return fade(x, 1.1, 0, 4.)

    # Hits.

    def hit(self, take):
        """Short, dry and bright, so it cuts through the gun that causes it."""
        c = self.clip
        turn = (0, 1.1, -1.2, 2.)[take - 1]
        x = layer(.08, (0, at(decay(tune(high(front(c("hammer-2")), 1200), turn - 5), .03), -12)),
                  (0, at(decay(tune(front(c("light-hit-1" if take % 2 else "light-hit-2")), 9 + turn), .025), -13)),
                  (.0, at(decay(tune(front(c("switch-2")), turn + 3), .03), -14)),
                  (.018, at(decay(tune(front(c("scissors")), turn - 6), .02), -19)))
        return drive(x, 1.6)

    def elimination(self, take):
        c = self.clip
        turn = (0, -1.3, 1.4)[take - 1]
        x = layer(.45, (0, at(self.hit(take), -11)),
                  (.003, at(decay(tune(front(c(f"punch-{take}")), -2 + turn), .13), -10)),
                  (.02, at(decay(tune(high(front(c("hammer-hit")), 500), turn), .13), -16)),
                  (.055, at(decay(tune(high(front(c("hammer-hit")), 500), 5 + turn), .2), -17)))
        return drive(room(x, .15, .5), 1.5)

    def damage(self, take):
        c = self.clip
        x = layer(.26, (0, at(decay(tune(front(c(f"punch-{(take - 1) % 3 + 1}")), (-4, -1, -6, 2)[take - 1]), .09), -10)),
                  (0, at(decay(tone(tune(front(c("leather-drop"), near=.02), take), (200, -4), (900, 3)), .07), -15)),
                  (.006, at(fade(high(tune(c(f"cloth-{(take + 1) % 3 + 1}", .08), take - 2), 500), .08, .003, .16), -21)))
        return drive(x, 1.6)

    def spawn(self, take):
        c = self.clip
        cloth = front(c(f"cloth-{take}"), threshold=.3)
        x = layer(.42, (0, at(fade(tune(cloth, -1), .1, .002, .25), -16)),
                     (.09, at(drive(front(c("belt-1", .5) if take == 1 else c("buckle-5")), 3), -17)),
                     (.17, at(decay(front(c("metal-latch")), .07), -16)),
                     (.17, at(decay(low(tune(front(c("soft-hit-1")), 3), 600), .07), -17)))
        return drive(x, 1.8)

    # Match.

    def victory(self, take):
        crash = at(decay(high(front(self.clip("dark-crash")), 300), 1.6), -21)
        x = layer(4., (0, at(self.drum(2, .4, 1), -12)), (0, at(self.chord((-12, -5, 0), .12, .15), -17)),
                  (.3, at(self.drum(2, .3, 1), -13)), (.3, at(self.chord((-10, -3, 2), .06, .1), -17)),
                  (.45, at(self.drum(2, .3, 1), -12)), (.45, at(self.chord((-8, -1, 4), .06, .1), -16)),
                  (.6, at(self.drum(0, .8, 2), -7)), (.6, at(self.chord((-12, -5, 0, 4, 7, 12), .4, 1.2), -13)),
                  (.6, at(self.cello(0, .7, 1.4), -18)), (.6, at(self.cello(7, .5, 1.2), -23)), (.6, crash))
        return drive(room(x, .6, 2.2), 1.4)

    def defeat(self, take):
        x = layer(4.2, (0, at(self.drum(0, .5, 0), -11)), (0, at(low(self.chord((-12, -5, 3), .15, .4), 2600, 1), -17)),
                  (0, at(self.cello(0, .2, .4), -20)),
                  (.6, at(self.drum(-1, .5, 0), -12)), (.6, at(low(self.chord((-14, -7, 0), .15, .4), 2200, 1), -17)),
                  (.6, at(self.cello(-2, .2, .4), -20)),
                  (1.2, at(self.drum(-4, 1., 0), -7)), (1.2, at(low(self.chord((-16, -9, -4), .4, 1.4), 1800, 1), -15)),
                  (1.2, at(self.cello(-4, .7, 1.5), -16)))
        return drive(room(x, .6, 2.4, damp=1700), 1.35)


def perform(clip):
    """Name, samples and peak of every cue."""
    score = Score(clip)
    for action, count, peak, method, *args in CUES:
        for take in range(1, count + 1):
            yield f"{action}{take:02d}", getattr(score, method)(take, *args), peak
